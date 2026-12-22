from __future__ import annotations

import io
import re
from copy import copy
from typing import Callable, Optional

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from ..fonts import get_office_font_family
from ..languages import is_rtl
from ..translator import should_translate, translator_service


def _safe_sheet_title(title: str, existing: set[str]) -> str:
    # Excel forbids : \ / ? * [ ] and enforces 31-char max
    cleaned = re.sub(r"[:\\/?*\[\]]", " ", title).strip() or "Sheet"
    cleaned = cleaned[:31].rstrip()
    candidate = cleaned
    counter = 1
    while candidate in existing:
        suffix = f" ({counter})"
        candidate = cleaned[: 31 - len(suffix)] + suffix
        counter += 1
    existing.add(candidate)
    return candidate


def inspect_xlsx(data: bytes, is_xlsm: bool = False) -> dict:
    wb = load_workbook(io.BytesIO(data), data_only=False, keep_vba=is_xlsm)
    sample_parts: list[str] = []
    text_cells = 0
    formula_cells = 0
    words = 0

    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            for val in row:
                if isinstance(val, str):
                    s = val.strip()
                    if not s:
                        continue
                    if s.startswith("="):
                        formula_cells += 1
                    else:
                        text_cells += 1
                        words += len(s.split())
                        if len(" ".join(sample_parts)) < 3500:
                            sample_parts.append(s)

    return {
        "sheets": len(wb.worksheets),
        "text_cells": text_cells,
        "formulas_preserved": formula_cells,
        "words": words,
        "sample_text": " ".join(sample_parts)[:3500],
    }


def translate_xlsx(
    data: bytes,
    target: str,
    source: str = "auto",
    is_xlsm: bool = False,
    translate_sheet_names: bool = False,
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    if on_progress:
        on_progress("Loading Excel workbook & preserving formulas…", 8)

    wb = load_workbook(io.BytesIO(data), keep_vba=is_xlsm)

    cells_to_translate = []
    texts: list[str] = []

    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                if isinstance(val, str) and not val.startswith("=") and should_translate(val):
                    cells_to_translate.append(cell)
                    texts.append(val)

    sheet_title_indices: list[tuple[int, object]] = []
    if translate_sheet_names:
        for ws in wb.worksheets:
            if should_translate(ws.title):
                sheet_title_indices.append((len(texts), ws))
                texts.append(ws.title)

    def _tr_progress(done: int, total: int) -> None:
        if on_progress and total > 0:
            pct = 12 + int(76 * (done / total))
            on_progress(f"Translating Excel cells ({done}/{total})…", pct)

    translated, stats = translator_service.translate_many(
        texts, target=target, source=source, on_progress=_tr_progress
    )

    if on_progress:
        on_progress("Applying styles, alignments & column widths…", 92)

    font_family = get_office_font_family(target)
    rtl = is_rtl(target)

    # Track max text length per (sheet, col_idx) for gentle auto-widening
    col_widths_needed: dict[tuple[str, int], int] = {}

    for idx, cell in enumerate(cells_to_translate):
        new_text = translated[idx]
        cell.value = new_text

        if font_family and cell.font is not None:
            new_font = copy(cell.font)
            new_font.name = font_family
            cell.font = new_font

        if rtl and cell.alignment is not None:
            new_align = copy(cell.alignment)
            new_align.readingOrder = 2  # RTL
            cell.alignment = new_align

        if cell.column is not None and isinstance(new_text, str):
            first_line_len = max((len(line) for line in new_text.splitlines()), default=0)
            key = (cell.parent.title, cell.column)
            if first_line_len > col_widths_needed.get(key, 0):
                col_widths_needed[key] = first_line_len

    # Gently widen columns if translated text grew, capped at 60 to preserve print layout
    for ws in wb.worksheets:
        for col_idx in range(1, ws.max_column + 1):
            needed = col_widths_needed.get((ws.title, col_idx), 0)
            if needed <= 0:
                continue
            col_letter = get_column_letter(col_idx)
            dim = ws.column_dimensions[col_letter]
            current = dim.width or 10
            suggested = min(60, max(current, needed * 1.15 + 2))
            if suggested > current:
                dim.width = round(suggested, 1)

    if translate_sheet_names and sheet_title_indices:
        used_names: set[str] = set()
        for idx, ws in sheet_title_indices:
            ws.title = _safe_sheet_title(translated[idx], used_names)

    out = io.BytesIO()
    wb.save(out)
    warnings: list[str] = []
    if is_xlsm:
        warnings.append("Macros were preserved where supported, please verify macro behavior in Excel.")
    if stats["failed_segments"] > 0:
        warnings.append(f"{stats['failed_segments']} cell(s) kept original text due to translator error.")
    stats["warnings"] = warnings
    return out.getvalue(), stats
