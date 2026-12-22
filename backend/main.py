from __future__ import annotations

import os
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import (
    APP_NAME,
    APP_VERSION,
    FRONTEND_DIR,
    LEGACY_OFFICE_MAP,
    MAX_UPLOAD_BYTES,
    MAX_UPLOAD_MB,
    SUPPORTED_EXTENSIONS,
)
from .detector import detect_language
from .fonts import font_status_summary
from .jobs import job_manager
from .languages import get_language, normalize_target_code, search_languages
from .processors import inspect_document
from .translator import translator_service
from .utils import (
    content_disposition_header,
    convert_legacy_office,
    find_libreoffice,
    format_bytes,
    sanitize_filename,
)

app = FastAPI(
    title=f"{APP_NAME} Document Translator API",
    version=APP_VERSION,
    description="Modern layout-preserving multilingual document translation API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DetectTextRequest(BaseModel):
    text: str


class TranslateTextRequest(BaseModel):
    text: str
    target: str
    source: str = "auto"


async def _read_and_validate_upload(upload: UploadFile) -> tuple[str, str, bytes, list[str]]:
    """Read uploaded bytes, enforce limits, and transparently upgrade legacy Office files if possible."""
    raw_name = sanitize_filename(upload.filename or "document")
    ext = os.path.splitext(raw_name)[1].lower()
    warnings: list[str] = []

    if ext in LEGACY_OFFICE_MAP:
        target_ext = LEGACY_OFFICE_MAP[ext]
        data = await upload.read()
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, f"File exceeds the {MAX_UPLOAD_MB} MB upload limit.")
        try:
            data = convert_legacy_office(data, ext, target_ext)
            raw_name = os.path.splitext(raw_name)[0] + target_ext
            ext = target_ext
            warnings.append(f"Converted legacy Office file to {target_ext.upper()} automatically.")
        except Exception as exc:
            raise HTTPException(415, str(exc))
        return raw_name, ext, data, warnings

    if ext not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS.keys()))
        raise HTTPException(
            415,
            f"Unsupported file type '{ext or 'unknown'}'. Supported formats: {allowed}",
        )

    data = await upload.read()
    if not data:
        raise HTTPException(400, "Uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"File exceeds the {MAX_UPLOAD_MB} MB upload limit.")
    return raw_name, ext, data, warnings


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": APP_NAME,
        "version": APP_VERSION,
        "max_upload_mb": MAX_UPLOAD_MB,
        "supported_extensions": sorted(SUPPORTED_EXTENSIONS.keys()),
        "libreoffice_available": bool(find_libreoffice()),
        "fonts": font_status_summary(),
    }


@app.get("/api/languages")
def list_languages(
    q: str = Query(default="", description="Search by English name, native name, alias, or ISO code"),
    popular: bool = Query(default=False, description="Return only popular languages"),
):
    items = search_languages(query=q, popular_only=popular)
    return {"count": len(items), "languages": items}


@app.post("/api/detect-language")
async def api_detect_language(
    text: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
):
    if text and text.strip():
        return {"detected": detect_language(text), "sample": text.strip()[:300]}

    if file is not None:
        raw_name, ext, data, warnings = await _read_and_validate_upload(file)
        try:
            meta = inspect_document(data, ext)
        except Exception as exc:
            raise HTTPException(400, f"Could not inspect document: {exc}")
        sample = meta.pop("sample_text", "")
        detected = detect_language(sample)
        return {
            "filename": raw_name,
            "ext": ext,
            "detected": detected,
            "sample": sample[:350],
            "metadata": meta,
            "warnings": warnings,
        }

    raise HTTPException(400, "Provide either 'text' or 'file' to detect language.")


@app.post("/api/detect-text")
def api_detect_text(payload: DetectTextRequest):
    if not payload.text.strip():
        raise HTTPException(400, "Text cannot be empty.")
    return {"detected": detect_language(payload.text)}


@app.post("/api/translate-text")
def api_translate_text(payload: TranslateTextRequest):
    if not payload.text.strip():
        raise HTTPException(400, "Text cannot be empty.")
    target = normalize_target_code(payload.target)
    if not get_language(target):
        raise HTTPException(400, f"Unsupported target language code: '{payload.target}'.")
    detected = detect_language(payload.text) if payload.source == "auto" else None
    translated = translator_service.translate_one(payload.text, target=target, source=payload.source)
    return {
        "source": payload.source,
        "detected": detected,
        "target": target,
        "translated": translated,
    }


@app.post("/api/inspect")
async def api_inspect(file: UploadFile = File(...)):
    raw_name, ext, data, warnings = await _read_and_validate_upload(file)
    try:
        meta = inspect_document(data, ext)
    except Exception as exc:
        raise HTTPException(400, f"Could not read this {ext.upper()} file: {exc}")

    sample = meta.pop("sample_text", "")
    detected = detect_language(sample)
    if meta.get("is_scanned"):
        warnings.append(
            "This PDF appears to be scanned/image-only with very little selectable text. OCR is needed for full translation."
        )

    staged = job_manager.stage_upload(
        original_name=raw_name,
        ext=ext,
        data=data,
        detected_source=detected,
        metadata=meta,
    )
    fmt = SUPPORTED_EXTENSIONS[ext]
    return {
        "file_id": staged.file_id,
        "filename": staged.original_name,
        "ext": staged.ext,
        "category": fmt["category"],
        "format_label": fmt["label"],
        "size": staged.size,
        "size_human": format_bytes(staged.size),
        "detected": detected,
        "metadata": meta,
        "sample": sample[:360],
        "warnings": warnings,
    }


@app.post("/api/translate")
async def api_translate(
    target: str = Form(...),
    source: str = Form(default="auto"),
    file_id: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    preserve_layout: bool = Form(default=True),
    translate_sheet_names: bool = Form(default=False),
):
    norm_target = normalize_target_code(target)
    if not norm_target or not get_language(norm_target):
        raise HTTPException(400, f"Please choose a valid target language (got '{target}').")

    norm_source = "auto"
    if source and source.strip().lower() != "auto":
        src_lang = get_language(source)
        norm_source = src_lang.code if src_lang else source.strip()

    if file is not None and (file.filename or "").strip():
        raw_name, ext, data, _warnings = await _read_and_validate_upload(file)
    elif file_id:
        staged = job_manager.get_upload(file_id.strip())
        if not staged or not staged.path.exists():
            raise HTTPException(404, "Staged file expired. Please upload your document again.")
        raw_name = staged.original_name
        ext = staged.ext
        data = staged.path.read_bytes()
    else:
        raise HTTPException(400, "Please upload a document first.")

    job = job_manager.create_and_start_job(
        data=data,
        original_name=raw_name,
        ext=ext,
        target_code=norm_target,
        source_code=norm_source,
        preserve_layout=preserve_layout,
        translate_sheet_names=translate_sheet_names,
    )
    return JSONResponse(status_code=202, content=job.to_dict())


@app.get("/api/jobs")
def api_list_jobs():
    return {"jobs": job_manager.list_jobs()}


@app.get("/api/jobs/{job_id}")
def api_get_job(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(404, "Translation job not found.")
    return job.to_dict()


@app.delete("/api/jobs/{job_id}")
def api_delete_job(job_id: str):
    deleted = job_manager.delete_job(job_id)
    if not deleted:
        raise HTTPException(404, "Translation job not found.")
    return {"deleted": True, "job_id": job_id}


@app.get("/api/download/{job_id}")
def api_download(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(404, "Translation job not found.")
    if job.status != "completed" or not job.output_path or not job.output_path.exists():
        raise HTTPException(409, "Translated file is not ready yet.")
    return FileResponse(
        path=str(job.output_path),
        media_type=job.mime,
        headers={"Content-Disposition": content_disposition_header(job.output_name)},
    )


# Serve brand-new frontend SPA
app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR)), name="assets")


@app.get("/")
def serve_index():
    return FileResponse(str(FRONTEND_DIR / "index.html"))
