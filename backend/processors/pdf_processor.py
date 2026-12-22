from __future__ import annotations

import html
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import pymupdf as fitz  # PyMuPDF

from ..fonts import resolve_pdf_font
from ..languages import get_script, is_rtl
from ..translator import should_translate, translator_service

# Scripts that require HarfBuzz complex-script shaping (conjuncts, matras, RTL ligatures)
COMPLEX_SCRIPTS = {
    "bengali", "devanagari", "tamil", "telugu", "kannada", "malayalam",
    "gujarati", "gurmukhi", "oriya", "sinhala", "arabic", "hebrew",
    "thai", "lao", "khmer", "myanmar",
}


@dataclass
class _PdfTextBlock:
    page_index: int
    rect: fitz.Rect
    text: str
    fontsize: float
    color: tuple[float, float, float]
    bold: bool
    align: str  # "left" | "right" | "center"
    bg_color: tuple[float, float, float]


def _int_color_to_rgb(color_int: int) -> tuple[float, float, float]:
    r = ((color_int >> 16) & 255) / 255.0
    g = ((color_int >> 8) & 255) / 255.0
    b = (color_int & 255) / 255.0
    return (r, g, b)


def _rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    r = max(0, min(255, int(round(rgb[0] * 255))))
    g = max(0, min(255, int(round(rgb[1] * 255))))
    b = max(0, min(255, int(round(rgb[2] * 255))))
    return f"#{r:02x}{g:02x}{b:02x}"


def _sample_bg_color(pixmap: fitz.Pixmap, rect: fitz.Rect, scale: float) -> tuple[float, float, float]:
    """Sample background color around the perimeter of a text block so redaction blends seamlessly."""
    try:
        w, h = pixmap.width, pixmap.height
        x0 = max(0, min(w - 1, int(rect.x0 * scale)))
        y0 = max(0, min(h - 1, int(rect.y0 * scale)))
        x1 = max(0, min(w - 1, int(rect.x1 * scale)))
        y1 = max(0, min(h - 1, int(rect.y1 * scale)))

        points = [
            (max(0, x0 - 2), max(0, y0 - 2)),
            (min(w - 1, x1 + 2), max(0, y0 - 2)),
            (max(0, x0 - 2), min(h - 1, y1 + 2)),
            (min(w - 1, x1 + 2), min(h - 1, y1 + 2)),
            (x0, y0),
            (x1, y0),
        ]
        samples = []
        n = pixmap.n
        for px, py in points:
            pixel = pixmap.pixel(px, py)
            if n >= 3:
                samples.append((pixel[0], pixel[1], pixel[2]))
        if not samples:
            return (1.0, 1.0, 1.0)
        samples.sort(key=lambda c: c[0] + c[1] + c[2], reverse=True)
        chosen = samples[min(1, len(samples) - 1)]
        return (chosen[0] / 255.0, chosen[1] / 255.0, chosen[2] / 255.0)
    except Exception:
        return (1.0, 1.0, 1.0)


def _split_line_spans_by_gap(spans: list[dict]) -> list[list[dict]]:
    """Split a line's spans into separate column cells whenever a wide horizontal gap appears.

    This prevents neighboring table cells (e.g. 'Product Name' | 'Total Revenue') from merging
    into a single block and getting redacted across the table divider line.
    """
    valid = [sp for sp in spans if sp.get("text", "").strip()]
    if not valid:
        return []
    valid.sort(key=lambda sp: sp["bbox"][0])

    groups: list[list[dict]] = [[valid[0]]]
    for sp in valid[1:]:
        prev = groups[-1][-1]
        prev_x1 = prev["bbox"][2]
        cur_x0 = sp["bbox"][0]
        ref_size = max(float(prev.get("size", 10.0)), float(sp.get("size", 10.0)))
        gap = cur_x0 - prev_x1
        # A gap > 1.8x font size typically marks a table cell / column boundary
        if gap > ref_size * 1.8:
            groups.append([sp])
        else:
            groups[-1].append(sp)
    return groups


def _spans_to_block(
    page: fitz.Page,
    page_idx: int,
    span_group: list[dict],
    pixmap: Optional[fitz.Pixmap],
    scale: float,
    column_limit_x1: Optional[float] = None,
) -> Optional[_PdfTextBlock]:
    text = " ".join(sp.get("text", "").strip() for sp in span_group if sp.get("text", "").strip()).strip()
    if not should_translate(text):
        return None

    x0 = min(sp["bbox"][0] for sp in span_group)
    y0 = min(sp["bbox"][1] for sp in span_group)
    x1 = max(sp["bbox"][2] for sp in span_group)
    y1 = max(sp["bbox"][3] for sp in span_group)
    rect = fitz.Rect(x0, y0, x1, y1) & page.rect
    if rect.is_empty or rect.width < 2 or rect.height < 2:
        return None

    sizes: list[float] = []
    colors: list[tuple[float, float, float]] = []
    bold_chars = 0
    total_chars = 0
    for sp in span_group:
        t = sp.get("text", "").strip()
        if not t:
            continue
        c = len(t)
        total_chars += c
        sizes.append(float(sp.get("size", 10.0)))
        colors.append(_int_color_to_rgb(int(sp.get("color", 0))))
        fname = (sp.get("font") or "").lower()
        flags = int(sp.get("flags", 0))
        if (flags & 16) or "bold" in fname or "black" in fname or "heavy" in fname:
            bold_chars += c

    avg_size = sum(sizes) / len(sizes) if sizes else 10.0
    dom_color = colors[0] if colors else (0.0, 0.0, 0.0)
    is_bold = total_chars > 0 and (bold_chars / total_chars) >= 0.6
    bg = _sample_bg_color(pixmap, rect, scale) if pixmap is not None else (1.0, 1.0, 1.0)

    return _PdfTextBlock(
        page_index=page_idx,
        rect=rect,
        text=text,
        fontsize=max(5.5, min(48.0, avg_size)),
        color=dom_color,
        bold=is_bold,
        align="left",
        bg_color=bg,
    )


def _extract_page_blocks(page: fitz.Page, page_idx: int, sample_bg: bool = True) -> list[_PdfTextBlock]:
    blocks: list[_PdfTextBlock] = []
    data = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)

    pixmap = None
    scale = 0.5
    if sample_bg:
        try:
            pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        except Exception:
            pixmap = None

    for b in data.get("blocks", []):
        if b.get("type") != 0:
            continue
        lines = b.get("lines", [])
        if not lines:
            continue

        # Detect both intra-line column gaps AND separate lines sharing the same baseline (table cells!)
        has_multi_col = any(len(_split_line_spans_by_gap(ln.get("spans", []))) > 1 for ln in lines)
        if not has_multi_col and len(lines) > 1:
            line_boxes = [ln.get("bbox", (0, 0, 0, 0)) for ln in lines]
            for i in range(len(line_boxes)):
                for j in range(i + 1, len(line_boxes)):
                    a, c = line_boxes[i], line_boxes[j]
                    same_row = abs(a[1] - c[1]) < max(8.0, (a[3] - a[1]) * 0.6)
                    horiz_gap = max(c[0] - a[2], a[0] - c[2])
                    if same_row and horiz_gap > max(12.0, (a[3] - a[1]) * 1.2):
                        has_multi_col = True
                        break
                if has_multi_col:
                    break

        if has_multi_col:
            for ln in lines:
                for grp in _split_line_spans_by_gap(ln.get("spans", [])):
                    blk = _spans_to_block(page, page_idx, grp, pixmap, scale)
                    if blk:
                        blocks.append(blk)
        else:
            all_spans = [sp for ln in lines for sp in ln.get("spans", []) if sp.get("text", "").strip()]
            if all_spans:
                blk = _spans_to_block(page, page_idx, all_spans, pixmap, scale)
                if blk:
                    blocks.append(blk)

    return blocks


def _contrast_color(
    text_color: tuple[float, float, float],
    bg_color: tuple[float, float, float],
) -> tuple[float, float, float]:
    def _lum(c):
        return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

    if abs(_lum(text_color) - _lum(bg_color)) < 0.2:
        return (0.08, 0.1, 0.14) if _lum(bg_color) > 0.5 else (1.0, 1.0, 1.0)
    return text_color


def _make_archive_for_font(font_path: Optional[Path]) -> tuple[Optional[fitz.Archive], Optional[str]]:
    if not font_path or not font_path.exists():
        return None, None
    return fitz.Archive(str(font_path.parent)), font_path.name


def _insert_shaped_html(
    page: fitz.Page,
    rect: fitz.Rect,
    text: str,
    start_fontsize: float,
    color: tuple[float, float, float],
    bold: bool,
    font_file: Optional[Path],
    archive: Optional[fitz.Archive],
    rtl: bool,
    right_limit: Optional[float] = None,
) -> bool:
    """Render text via MuPDF's HarfBuzz-backed HTML engine for perfect Bengali/Indic/Arabic shaping."""
    max_x1 = right_limit if right_limit is not None else page.rect.x1 - 8
    # Allow slight horizontal breathing room for translated text without crossing into the next column
    target_x1 = min(max_x1, max(rect.x1 + 18, rect.x0 + rect.width * 1.18))
    target_y1 = min(page.rect.y1 - 4, rect.y1 + max(8.0, start_fontsize * 0.6))
    box = fitz.Rect(rect.x0, max(0, rect.y0 - 2.0), max(rect.x0 + 24, target_x1), target_y1)
    if box.width < 10 or box.height < 8:
        return False

    font_face_css = ""
    family_css = "sans-serif"
    if font_file and archive is not None:
        safe_name = font_file.name
        font_face_css = f"@font-face {{ font-family: 'LFCustom'; src: url('{safe_name}'); }}"
        family_css = "'LFCustom', sans-serif"

    direction = "rtl" if rtl else "ltr"
    align = "right" if rtl else "left"
    weight = "700" if bold else "400"
    hex_color = _rgb_to_hex(color)
    escaped_text = html.escape(text).replace("\n", "<br/>")

    css = (
        f"{font_face_css}"
        f"body {{ margin: 0; padding: 0; font-family: {family_css}; "
        f"font-size: {start_fontsize:.1f}pt; font-weight: {weight}; "
        f"color: {hex_color}; line-height: 1.25; "
        f"direction: {direction}; text-align: {align}; }}"
    )
    html_snippet = f"<div>{escaped_text}</div>"

    try:
        spare_height, scale_used = page.insert_htmlbox(
            box,
            html_snippet,
            css=css,
            archive=archive,
            scale_low=0.5,
        )
        return scale_used > 0 or spare_height >= 0
    except Exception:
        return False


def _insert_fitted_textbox(
    page: fitz.Page,
    rect: fitz.Rect,
    text: str,
    start_fontsize: float,
    color: tuple[float, float, float],
    fontname: str,
    fontfile: Optional[str],
    align: int,
    lineheight: float = 1.2,
    right_limit: Optional[float] = None,
) -> None:
    max_x1 = right_limit if right_limit is not None else page.rect.x1 - 6
    padded = fitz.Rect(
        rect.x0,
        max(0, rect.y0 - 0.5),
        min(max_x1, rect.x1 + 8),
        min(page.rect.y1 - 2, rect.y1 + 4),
    )
    if padded.width < 10 or padded.height < 6:
        return

    kwargs = {
        "fontsize": start_fontsize,
        "color": color,
        "align": align,
        "lineheight": lineheight,
        "fontname": fontname,
    }
    if fontfile:
        kwargs["fontfile"] = fontfile

    min_size = max(4.5, start_fontsize * 0.52)
    fs = start_fontsize
    while fs >= min_size:
        kwargs["fontsize"] = fs
        rc = page.insert_textbox(padded, text, **kwargs)
        if rc >= 0:
            return
        fs -= 0.6

    expanded = fitz.Rect(
        padded.x0,
        padded.y0,
        min(max_x1, padded.x1 + 8),
        min(page.rect.y1 - 4, padded.y1 + 14),
    )
    kwargs["fontsize"] = min_size
    page.insert_textbox(expanded, text, **kwargs)


def inspect_pdf(data: bytes) -> dict:
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        sample_parts: list[str] = []
        total_images = 0
        total_chars = 0
        for i, page in enumerate(doc):
            total_images += len(page.get_images(full=False))
            t = page.get_text("text").strip()
            total_chars += len(t)
            if i < 5 and len(" ".join(sample_parts)) < 3500 and t:
                sample_parts.append(t)
        joined = " ".join(sample_parts)
        return {
            "pages": len(doc),
            "images": total_images,
            "words": len(joined.split()),
            "is_scanned": total_chars < 20 and total_images > 0,
            "sample_text": joined[:3500],
        }
    finally:
        doc.close()


def translate_pdf(
    data: bytes,
    target: str,
    source: str = "auto",
    preserve_layout: bool = True,
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    if on_progress:
        on_progress("Analyzing PDF layout, tables & images…", 6)

    doc = fitz.open(stream=data, filetype="pdf")
    warnings: list[str] = []

    script = get_script(target)
    use_harfbuzz = script in COMPLEX_SCRIPTS
    rtl = is_rtl(target)

    reg_font_path = resolve_pdf_font(target, bold=False)
    bold_font_path = resolve_pdf_font(target, bold=True) or reg_font_path
    reg_font_file = str(reg_font_path) if reg_font_path else None
    bold_font_file = str(bold_font_path) if bold_font_path else reg_font_file
    reg_archive, _ = _make_archive_for_font(reg_font_path)
    bold_archive, _ = _make_archive_for_font(bold_font_path)
    align_int = fitz.TEXT_ALIGN_RIGHT if rtl else fitz.TEXT_ALIGN_LEFT

    if not reg_font_file:
        warnings.append(
            "No system Unicode font found for the selected script. Falling back to default PDF font."
        )

    if not preserve_layout:
        page_texts = [page.get_text("text").strip() for page in doc]
        non_empty_indices = [i for i, t in enumerate(page_texts) if should_translate(t)]
        to_translate = [page_texts[i] for i in non_empty_indices]

        def _tr_prog(done: int, total: int) -> None:
            if on_progress and total > 0:
                on_progress(f"Translating PDF pages ({done}/{total})…", 12 + int(76 * done / total))

        translated, stats = translator_service.translate_many(
            to_translate, target=target, source=source, on_progress=_tr_prog
        )
        translated_by_page = dict(zip(non_empty_indices, translated))

        out_doc = fitz.open()
        margin = 44
        for i, page in enumerate(doc):
            new_page = out_doc.new_page(width=page.rect.width, height=page.rect.height)
            box = fitz.Rect(margin, margin, page.rect.width - margin, page.rect.height - margin)
            text = translated_by_page.get(i, page_texts[i])
            if text:
                if use_harfbuzz:
                    ok = _insert_shaped_html(
                        new_page, box, text, 10.5, (0.08, 0.1, 0.14), False, reg_font_path, reg_archive, rtl
                    )
                    if ok:
                        continue
                new_page.insert_textbox(
                    box,
                    text,
                    fontsize=10.5,
                    fontname="lf_reg" if reg_font_file else "helv",
                    fontfile=reg_font_file,
                    align=align_int,
                    lineheight=1.35,
                )
        result_bytes = out_doc.tobytes(deflate=True, garbage=3)
        out_doc.close()
        doc.close()
        stats["warnings"] = warnings
        return result_bytes, stats

    # In-place layout-preserving mode: keeps images, vector graphics, table dividers & backgrounds!
    all_blocks: list[_PdfTextBlock] = []
    total_images = 0
    for idx, page in enumerate(doc):
        total_images += len(page.get_images(full=False))
        all_blocks.extend(_extract_page_blocks(page, idx, sample_bg=True))
        if on_progress and len(doc) > 0:
            pct = 6 + int(10 * ((idx + 1) / len(doc)))
            on_progress(f"Inspecting PDF page {idx + 1}/{len(doc)}…", pct)

    if not all_blocks:
        if total_images > 0:
            warnings.append(
                "No selectable text found. This appears to be a scanned/image-only PDF (OCR is required)."
            )
        else:
            warnings.append("No translatable text was found in this PDF.")
        out_bytes = doc.tobytes(deflate=True)
        doc.close()
        return out_bytes, {
            "total_segments": 0,
            "unique_segments": 0,
            "cached_segments": 0,
            "translated_segments": 0,
            "failed_segments": 0,
            "warnings": warnings,
        }

    texts = [b.text for b in all_blocks]

    def _tr_progress(done: int, total: int) -> None:
        if on_progress and total > 0:
            pct = 16 + int(68 * (done / total))
            on_progress(f"Translating PDF text blocks ({done}/{total})…", pct)

    translated, stats = translator_service.translate_many(
        texts, target=target, source=source, on_progress=_tr_progress
    )

    if on_progress:
        on_progress("Re-rendering text with Unicode shaping & preserving layout…", 88)

    blocks_by_page: dict[int, list[tuple[_PdfTextBlock, str]]] = {}
    for blk, new_text in zip(all_blocks, translated):
        blocks_by_page.setdefault(blk.page_index, []).append((blk, new_text))

    for page_idx, items in blocks_by_page.items():
        page = doc[page_idx]
        # 1) Redact ONLY original text regions — preserve all images and vector table lines!
        for blk, _ in items:
            redact_rect = (
                fitz.Rect(blk.rect.x0 - 0.3, blk.rect.y0 - 0.3, blk.rect.x1 + 0.3, blk.rect.y1 + 0.3)
                & page.rect
            )
            page.add_redact_annot(redact_rect, fill=blk.bg_color)
        page.apply_redactions(
            images=fitz.PDF_REDACT_IMAGE_NONE,
            graphics=fitz.PDF_REDACT_LINE_ART_NONE,
        )

        # 2) Compute per-block right boundary so expanded text never overlaps a sibling cell on the same row
        all_rects = [b.rect for b, _ in items]
        for blk, new_text in items:
            right_limit = page.rect.x1 - 8
            for other in all_rects:
                if other is blk.rect:
                    continue
                # Same horizontal band and strictly to the right
                if other.x0 > blk.rect.x1 and not (other.y1 < blk.rect.y0 or other.y0 > blk.rect.y1):
                    right_limit = min(right_limit, other.x0 - 6)

            color = _contrast_color(blk.color, blk.bg_color)
            if use_harfbuzz:
                f_path = bold_font_path if blk.bold else reg_font_path
                f_arch = bold_archive if blk.bold else reg_archive
                ok = _insert_shaped_html(
                    page=page,
                    rect=blk.rect,
                    text=new_text,
                    start_fontsize=blk.fontsize,
                    color=color,
                    bold=blk.bold,
                    font_file=f_path,
                    archive=f_arch,
                    rtl=rtl,
                    right_limit=right_limit,
                )
                if ok:
                    continue

            use_font_file = bold_font_file if blk.bold else reg_font_file
            use_font_name = "lf_bold" if (blk.bold and bold_font_file) else ("lf_reg" if reg_font_file else "helv")
            _insert_fitted_textbox(
                page=page,
                rect=blk.rect,
                text=new_text,
                start_fontsize=blk.fontsize,
                color=color,
                fontname=use_font_name,
                fontfile=use_font_file,
                align=align_int,
                right_limit=right_limit,
            )

    if on_progress:
        on_progress("Optimizing & saving PDF…", 96)

    try:
        doc.subset_fonts()
    except Exception:
        pass

    result_bytes = doc.tobytes(deflate=True, garbage=4)
    doc.close()

    if stats["failed_segments"] > 0:
        warnings.append(f"{stats['failed_segments']} block(s) kept original text due to translator error.")
    stats["warnings"] = warnings
    return result_bytes, stats
