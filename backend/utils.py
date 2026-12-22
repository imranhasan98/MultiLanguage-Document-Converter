from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from .config import SUPPORTED_EXTENSIONS


def sanitize_filename(filename: str) -> str:
    """Keep Unicode characters (e.g. Bengali/Arabic) safe while stripping path traversal and illegal Windows chars."""
    name = os.path.basename(filename or "document").strip()
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = name.strip(". ")
    if not name:
        return "document"
    if len(name) > 160:
        stem, ext = os.path.splitext(name)
        name = stem[: 160 - len(ext)] + ext
    return name


def build_output_filename(original_name: str, target_code: str) -> str:
    clean = sanitize_filename(original_name)
    stem, ext = os.path.splitext(clean)
    safe_code = re.sub(r"[^A-Za-z0-9_-]", "", target_code) or "translated"
    return f"{stem}_{safe_code}{ext.lower()}"


def content_disposition_header(filename: str) -> str:
    ascii_fallback = re.sub(r"[^\x20-\x7e]", "_", filename).replace('"', "_")
    encoded = quote(filename, safe="")
    return f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{encoded}"


def get_mime_type(ext: str) -> str:
    info = SUPPORTED_EXTENSIONS.get(ext.lower())
    return info["mime"] if info else "application/octet-stream"


def format_bytes(size: int) -> str:
    units = ["B", "KB", "MB", "GB"]
    val = float(size)
    for unit in units:
        if val < 1024 or unit == units[-1]:
            return f"{val:.1f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024
    return f"{size} B"


def find_libreoffice() -> Optional[str]:
    """Locate LibreOffice soffice binary if installed (used for legacy .doc/.xls/.ppt conversion)."""
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def convert_legacy_office(input_bytes: bytes, src_ext: str, target_ext: str) -> bytes:
    """Convert .doc/.xls/.ppt to .docx/.xlsx/.pptx using LibreOffice if installed."""
    soffice = find_libreoffice()
    if not soffice:
        raise RuntimeError(
            f"Legacy {src_ext} files require LibreOffice for automatic conversion. "
            f"Please save the file as {target_ext} in Microsoft Office and re-upload."
        )
    target_fmt = target_ext.lstrip(".")
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = Path(tmpdir) / f"input{src_ext}"
        src_path.write_bytes(input_bytes)
        proc = subprocess.run(
            [soffice, "--headless", "--convert-to", target_fmt, "--outdir", tmpdir, str(src_path)],
            capture_output=True,
            text=True,
            timeout=90,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"LibreOffice conversion failed: {proc.stderr or proc.stdout}")
        out_path = Path(tmpdir) / f"input{target_ext}"
        if not out_path.exists():
            raise RuntimeError("LibreOffice finished without producing the converted file.")
        return out_path.read_bytes()
