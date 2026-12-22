from __future__ import annotations

import os
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .config import (
    JOB_TTL_MINUTES,
    OUTPUTS_DIR,
    TRANSLATION_WORKERS,
    UPLOADS_DIR,
    UPLOAD_TTL_MINUTES,
)
from .languages import get_language, normalize_target_code
from .processors import translate_document
from .utils import build_output_filename, format_bytes, get_mime_type, sanitize_filename


@dataclass
class StagedUpload:
    file_id: str
    original_name: str
    ext: str
    size: int
    path: Path
    detected_source: dict
    metadata: dict
    created_at: float = field(default_factory=time.time)


@dataclass
class TranslationJob:
    job_id: str
    original_name: str
    output_name: str
    ext: str
    mime: str
    source_code: str
    target_code: str
    target_name: str
    preserve_layout: bool
    status: str = "queued"  # queued | processing | completed | failed
    stage: str = "Queued…"
    progress: int = 0
    input_size: int = 0
    output_size: int = 0
    output_path: Optional[Path] = None
    error: Optional[str] = None
    warnings: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    finished_at: Optional[float] = None

    def to_dict(self) -> dict:
        elapsed_ms = 0
        if self.started_at:
            end = self.finished_at or time.time()
            elapsed_ms = int((end - self.started_at) * 1000)
        return {
            "job_id": self.job_id,
            "original_name": self.original_name,
            "output_name": self.output_name,
            "ext": self.ext,
            "source_code": self.source_code,
            "target_code": self.target_code,
            "target_name": self.target_name,
            "preserve_layout": self.preserve_layout,
            "status": self.status,
            "stage": self.stage,
            "progress": self.progress,
            "input_size": self.input_size,
            "input_size_human": format_bytes(self.input_size),
            "output_size": self.output_size,
            "output_size_human": format_bytes(self.output_size) if self.output_size else None,
            "elapsed_ms": elapsed_ms,
            "error": self.error,
            "warnings": self.warnings,
            "stats": self.stats,
            "created_at": self.created_at,
            "download_url": f"/api/download/{self.job_id}" if self.status == "completed" else None,
        }


class JobManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._uploads: dict[str, StagedUpload] = {}
        self._jobs: dict[str, TranslationJob] = {}

    def stage_upload(
        self,
        original_name: str,
        ext: str,
        data: bytes,
        detected_source: dict,
        metadata: dict,
    ) -> StagedUpload:
        self.cleanup()
        file_id = uuid.uuid4().hex
        safe_name = sanitize_filename(original_name)
        path = UPLOADS_DIR / f"{file_id}{ext}"
        path.write_bytes(data)
        staged = StagedUpload(
            file_id=file_id,
            original_name=safe_name,
            ext=ext,
            size=len(data),
            path=path,
            detected_source=detected_source,
            metadata=metadata,
        )
        with self._lock:
            self._uploads[file_id] = staged
        return staged

    def get_upload(self, file_id: str) -> Optional[StagedUpload]:
        with self._lock:
            return self._uploads.get(file_id)

    def create_and_start_job(
        self,
        data: bytes,
        original_name: str,
        ext: str,
        target_code: str,
        source_code: str = "auto",
        preserve_layout: bool = True,
        translate_sheet_names: bool = False,
    ) -> TranslationJob:
        self.cleanup()
        job_id = uuid.uuid4().hex[:16]
        norm_target = normalize_target_code(target_code)
        lang_info = get_language(norm_target)
        target_name = lang_info.name if lang_info else norm_target
        clean_src = (source_code or "auto").strip() or "auto"
        output_name = build_output_filename(original_name, norm_target)
        job = TranslationJob(
            job_id=job_id,
            original_name=sanitize_filename(original_name),
            output_name=output_name,
            ext=ext.lower(),
            mime=get_mime_type(ext),
            source_code=clean_src,
            target_code=norm_target,
            target_name=target_name,
            preserve_layout=preserve_layout,
            input_size=len(data),
        )
        with self._lock:
            self._jobs[job_id] = job

        t = threading.Thread(
            target=self._run_job,
            args=(job, data, translate_sheet_names),
            daemon=True,
        )
        t.start()
        return job

    def _run_job(self, job: TranslationJob, data: bytes, translate_sheet_names: bool) -> None:
        job.status = "processing"
        job.started_at = time.time()
        job.stage = "Preparing document…"
        job.progress = 3

        def _on_progress(stage: str, pct: int) -> None:
            with self._lock:
                job.stage = stage
                job.progress = max(job.progress, min(99, pct))

        try:
            out_bytes, stats = translate_document(
                data=data,
                ext=job.ext,
                target=job.target_code,
                source=job.source_code,
                preserve_layout=job.preserve_layout,
                translate_sheet_names=translate_sheet_names,
                on_progress=_on_progress,
            )
            out_path = OUTPUTS_DIR / f"{job.job_id}_{job.output_name}"
            out_path.write_bytes(out_bytes)
            with self._lock:
                job.output_path = out_path
                job.output_size = len(out_bytes)
                job.stats = stats
                job.warnings = stats.get("warnings", [])
                job.progress = 100
                job.stage = "Translation complete — ready to download!"
                job.status = "completed"
                job.finished_at = time.time()
        except Exception as exc:
            with self._lock:
                job.status = "failed"
                job.error = str(exc)[:500]
                job.stage = "Translation failed"
                job.finished_at = time.time()

    def get_job(self, job_id: str) -> Optional[TranslationJob]:
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self, limit: int = 20) -> list[dict]:
        with self._lock:
            items = sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)
            return [j.to_dict() for j in items[:limit]]

    def delete_job(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.pop(job_id, None)
        if not job:
            return False
        if job.output_path and job.output_path.exists():
            try:
                job.output_path.unlink()
            except Exception:
                pass
        return True

    def cleanup(self) -> None:
        now = time.time()
        upload_cutoff = now - (UPLOAD_TTL_MINUTES * 60)
        job_cutoff = now - (JOB_TTL_MINUTES * 60)

        expired_uploads: list[Path] = []
        expired_outputs: list[Path] = []

        with self._lock:
            for fid in [k for k, v in self._uploads.items() if v.created_at < upload_cutoff]:
                expired_uploads.append(self._uploads.pop(fid).path)
            for jid in [
                k
                for k, v in self._jobs.items()
                if v.created_at < job_cutoff and v.status in ("completed", "failed")
            ]:
                out = self._jobs.pop(jid).output_path
                if out:
                    expired_outputs.append(out)

        for p in expired_uploads + expired_outputs:
            try:
                if p.exists():
                    os.remove(p)
            except Exception:
                pass


job_manager = JobManager()
