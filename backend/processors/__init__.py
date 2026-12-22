from __future__ import annotations

from typing import Callable, Optional

from .docx_processor import inspect_docx, translate_docx
from .pdf_processor import inspect_pdf, translate_pdf
from .pptx_processor import inspect_pptx, translate_pptx
from .text_processor import (
    inspect_text_file,
    translate_csv,
    translate_html,
    translate_json,
    translate_markdown,
    translate_srt,
    translate_txt,
)
from .xlsx_processor import inspect_xlsx, translate_xlsx


def inspect_document(data: bytes, ext: str) -> dict:
    ext = ext.lower()
    if ext == ".pdf":
        return inspect_pdf(data)
    if ext == ".docx":
        return inspect_docx(data)
    if ext in (".xlsx", ".xlsm"):
        return inspect_xlsx(data, is_xlsm=(ext == ".xlsm"))
    if ext == ".pptx":
        return inspect_pptx(data)
    return inspect_text_file(data, ext)


def translate_document(
    data: bytes,
    ext: str,
    target: str,
    source: str = "auto",
    preserve_layout: bool = True,
    translate_sheet_names: bool = False,
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    ext = ext.lower()
    if ext == ".pdf":
        return translate_pdf(
            data, target=target, source=source, preserve_layout=preserve_layout, on_progress=on_progress
        )
    if ext == ".docx":
        return translate_docx(data, target=target, source=source, on_progress=on_progress)
    if ext in (".xlsx", ".xlsm"):
        return translate_xlsx(
            data,
            target=target,
            source=source,
            is_xlsm=(ext == ".xlsm"),
            translate_sheet_names=translate_sheet_names,
            on_progress=on_progress,
        )
    if ext == ".pptx":
        return translate_pptx(data, target=target, source=source, on_progress=on_progress)
    if ext == ".txt":
        return translate_txt(data, target=target, source=source, on_progress=on_progress)
    if ext == ".md":
        return translate_markdown(data, target=target, source=source, on_progress=on_progress)
    if ext == ".csv":
        return translate_csv(data, target=target, source=source, delimiter=",", on_progress=on_progress)
    if ext == ".tsv":
        return translate_csv(data, target=target, source=source, delimiter="\t", on_progress=on_progress)
    if ext in (".html", ".htm"):
        return translate_html(data, target=target, source=source, on_progress=on_progress)
    if ext == ".json":
        return translate_json(data, target=target, source=source, on_progress=on_progress)
    if ext == ".srt":
        return translate_srt(data, target=target, source=source, on_progress=on_progress)
    raise ValueError(f"Unsupported file format: {ext}")
