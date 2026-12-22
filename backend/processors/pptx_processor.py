from __future__ import annotations

import io
from typing import Callable, Optional

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

from ..fonts import get_office_font_family
from ..languages import is_rtl
from ..translator import should_translate, translator_service


def _iter_shapes(shapes):
    """Recursively yield all shapes including inside grouped shapes."""
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            try:
                yield from _iter_shapes(shape.shapes)
            except Exception:
                continue
        else:
            yield shape


def _replace_pptx_paragraph(
    paragraph,
    new_text: str,
    font_family: Optional[str] = None,
    rtl: bool = False,
    shrink_ratio: float = 1.0,
) -> None:
    runs = list(paragraph.runs)
    if not runs:
        paragraph.text = new_text
        return

    anchor = next((r for r in runs if r.text and r.text.strip()), runs[0])
    anchor.text = new_text

    if font_family:
        try:
            anchor.font.name = font_family
            rPr = anchor._r.get_or_add_rPr()
            for tag in ("a:latin", "a:cs", "a:ea"):
                el = rPr.find(qn(tag))
                if el is not None:
                    el.set("typeface", font_family)
        except Exception:
            pass

    if shrink_ratio < 0.99 and anchor.font.size:
        try:
            from pptx.util import Pt

            new_pt = max(7.0, round(anchor.font.size.pt * shrink_ratio, 1))
            anchor.font.size = Pt(new_pt)
        except Exception:
            pass

    for r in runs:
        if r is not anchor:
            r.text = ""

    if rtl:
        try:
            pPr = paragraph._p.get_or_add_pPr()
            pPr.set("rtl", "1")
        except Exception:
            pass


def _collect_pptx_paragraphs(prs: Presentation):
    items = []  # (paragraph, orig_text)
    for slide in prs.slides:
        for shape in _iter_shapes(slide.shapes):
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    if should_translate(p.text):
                        items.append((p, p.text))
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        for p in cell.text_frame.paragraphs:
                            if should_translate(p.text):
                                items.append((p, p.text))
            if shape.has_chart:
                try:
                    chart = shape.chart
                    if chart.has_title and chart.chart_title.has_text_frame:
                        for p in chart.chart_title.text_frame.paragraphs:
                            if should_translate(p.text):
                                items.append((p, p.text))
                except Exception:
                    pass
        if slide.has_notes_slide:
            try:
                notes_tf = slide.notes_slide.notes_text_frame
                if notes_tf is not None:
                    for p in notes_tf.paragraphs:
                        if should_translate(p.text):
                            items.append((p, p.text))
            except Exception:
                pass
    return items


def inspect_pptx(data: bytes) -> dict:
    prs = Presentation(io.BytesIO(data))
    items = _collect_pptx_paragraphs(prs)
    joined = " ".join(txt.strip() for _, txt in items if txt.strip())
    images = 0
    tables = 0
    for slide in prs.slides:
        for sh in _iter_shapes(slide.shapes):
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                images += 1
            elif sh.has_table:
                tables += 1
    return {
        "slides": len(prs.slides),
        "tables": tables,
        "images": images,
        "words": len(joined.split()),
        "sample_text": joined[:3500],
    }


def translate_pptx(
    data: bytes,
    target: str,
    source: str = "auto",
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    if on_progress:
        on_progress("Reading PowerPoint slides & shapes…", 8)

    prs = Presentation(io.BytesIO(data))
    items = _collect_pptx_paragraphs(prs)
    texts = [txt for _, txt in items]

    def _tr_progress(done: int, total: int) -> None:
        if on_progress and total > 0:
            pct = 12 + int(76 * (done / total))
            on_progress(f"Translating slides ({done}/{total})…", pct)

    translated, stats = translator_service.translate_many(
        texts, target=target, source=source, on_progress=_tr_progress
    )

    if on_progress:
        on_progress("Restoring slide layouts, colors & font sizing…", 92)

    font_family = get_office_font_family(target)
    rtl = is_rtl(target)

    for (p, orig), new_text in zip(items, translated):
        orig_len = max(1, len(orig.strip()))
        new_len = len(new_text.strip())
        # Slightly shrink text when translation expands significantly to avoid overflowing slide boxes
        shrink = 1.0
        if new_len > orig_len * 1.45 and orig_len >= 12:
            shrink = max(0.76, (orig_len * 1.25) / new_len)
        _replace_pptx_paragraph(p, new_text, font_family=font_family, rtl=rtl, shrink_ratio=shrink)

    out = io.BytesIO()
    prs.save(out)
    warnings: list[str] = []
    if stats["failed_segments"] > 0:
        warnings.append(f"{stats['failed_segments']} text block(s) kept original text due to translator error.")
    stats["warnings"] = warnings
    return out.getvalue(), stats
