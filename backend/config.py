from __future__ import annotations

import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

IS_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))

FRONTEND_DIR = BASE_DIR / "frontend"
if IS_VERCEL:
    STORAGE_DIR = Path(tempfile.gettempdir()) / "linguaflow"
else:
    STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
OUTPUTS_DIR = STORAGE_DIR / "outputs"

UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

APP_NAME = "LinguaFlow"
APP_VERSION = "2.0.0"

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

JOB_TTL_MINUTES = int(os.getenv("JOB_TTL_MINUTES", "120"))
UPLOAD_TTL_MINUTES = int(os.getenv("UPLOAD_TTL_MINUTES", "60"))

TRANSLATION_WORKERS = max(1, min(8, int(os.getenv("TRANSLATION_WORKERS", "2"))))
TRANSLATION_CHUNK_CHARS = max(500, min(4800, int(os.getenv("TRANSLATION_CHUNK_CHARS", "4200"))))
TRANSLATION_RETRIES = max(1, min(5, int(os.getenv("TRANSLATION_RETRIES", "3"))))
TRANSLATION_CACHE_SIZE = max(1000, int(os.getenv("TRANSLATION_CACHE_SIZE", "15000")))

SUPPORTED_EXTENSIONS = {
    ".pdf": {"category": "PDF", "label": "PDF Document", "mime": "application/pdf"},
    ".docx": {
        "category": "Word",
        "label": "Word Document",
        "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
    ".xlsx": {
        "category": "Excel",
        "label": "Excel Workbook",
        "mime": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    },
    ".xlsm": {
        "category": "Excel",
        "label": "Excel Macro Workbook",
        "mime": "application/vnd.ms-excel.sheet.macroEnabled.12",
    },
    ".pptx": {
        "category": "PowerPoint",
        "label": "PowerPoint Presentation",
        "mime": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    },
    ".txt": {"category": "Text", "label": "Plain Text", "mime": "text/plain; charset=utf-8"},
    ".md": {"category": "Text", "label": "Markdown", "mime": "text/markdown; charset=utf-8"},
    ".csv": {"category": "Data", "label": "CSV Spreadsheet", "mime": "text/csv; charset=utf-8"},
    ".tsv": {"category": "Data", "label": "TSV Spreadsheet", "mime": "text/tab-separated-values; charset=utf-8"},
    ".html": {"category": "Web", "label": "HTML Document", "mime": "text/html; charset=utf-8"},
    ".htm": {"category": "Web", "label": "HTML Document", "mime": "text/html; charset=utf-8"},
    ".json": {"category": "Data", "label": "JSON Document", "mime": "application/json; charset=utf-8"},
    ".srt": {"category": "Subtitle", "label": "SRT Subtitles", "mime": "text/plain; charset=utf-8"},
}

LEGACY_OFFICE_MAP = {
    ".doc": ".docx",
    ".xls": ".xlsx",
    ".ppt": ".pptx",
}
