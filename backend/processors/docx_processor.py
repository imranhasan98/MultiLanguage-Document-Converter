from __future__ import annotations

import io
from typing import Callable, Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

from ..fonts import get_office_font_family
from ..languages import is_rtl
from ..translator import should_translate, translator_service


def _iter_table_paragraphs(table, visited_tcs: set):
    """Yield paragraphs in a table (including nested tables) without duplicating merged cells."""
    for row in table.rows:
        for cell in row.cells:
            tc = cell._tc
            if tc in visited_tcs:
                continue
            visited_tcs.add(tc)
            for p in cell.paragraphs:
                yield p
            for nested in cell.tables:
                yield from _iter_table_paragraphs(nested, visited_tcs)


def _iter_textbox_paragraphs(root_element):
    """Yield raw XML paragraph elements (<w:p>) inside Word text boxes (<w:txbxContent>)."""
    seen = set()
    for txbx in root_element.iter(qn("w:txbxContent")):
        for p in txbx.iter(qn("w:p")):
            if p not in seen:
                seen.add(p)
                yield p


def _get_xml_paragraph_text(p_el) -> str:
    return "".join(t.text or "" for t in p_el.iter(qn("w:t")))


def _set_xml_paragraph_text(p_el, new_text: str, font_family: Optional[str] = None) -> None:
    t_elems = list(p_el.iter(qn("w:t")))
    if not t_elems:
        return
    t_elems[0].text = new_text
    t_elems[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in t_elems[1:]:
        t.text = ""
    if font_family:
        for r in p_el.iter(qn("w:r")):
            rPr = r.find(qn("w:rPr"))
            if rPr is not None:
                rFonts = rPr.find(qn("w:rFonts"))
                if rFonts is not None:
                    rFonts.set(qn("w:ascii"), font_family)
                    rFonts.set(qn("w:hAnsi"), font_family)
                    rFonts.set(qn("w:cs"), font_family)
                    rFonts.set(qn("w:eastAsia"), font_family)


def _apply_font_to_run(run, font_family: Optional[str]) -> None:
    if not font_family:
        return
    try:
        run.font.name = font_family
        rPr = run._r.get_or_add_rPr()
        rFonts = rPr.get_or_add_rFonts()
        rFonts.set(qn("w:ascii"), font_family)
        rFonts.set(qn("w:hAnsi"), font_family)
        rFonts.set(qn("w:cs"), font_family)
        rFonts.set(qn("w:eastAsia"), font_family)
    except Exception:
        pass


def _replace_paragraph_preserving_style(
    paragraph,
    new_text: str,
    font_family: Optional[str] = None,
    rtl: bool = False,
) -> None:
    """Replace paragraph text as a whole (preserving full sentence context) while keeping dominant styling."""
    runs = [r for r in paragraph.runs if r.text is not None]
    if not runs:
        paragraph.text = new_text
        if font_family and paragraph.runs:
            _apply_font_to_run(paragraph.runs[0], font_family)
        return

    # Skip runs containing embedded images/drawings — never destroy them!
    def _has_media(run) -> bool:
        return (
            run._r.find(qn("w:drawing")) is not None
            or run._r.find(qn("w:pict")) is not None
            or run._r.find(qn("w:object")) is not None
        )

    text_runs = [r for r in runs if not _has_media(r)]
    if not text_runs:
        return

    # Choose the first run with visible text to hold the translated sentence (preserves its styling)
    anchor = next((r for r in text_runs if r.text.strip()), text_runs[0])
    anchor.text = new_text
    _apply_font_to_run(anchor, font_family)
    for r in text_runs:
        if r is not anchor:
            r.text = ""

    if rtl:
        try:
            pPr = paragraph._p.get_or_add_pPr()
            if pPr.find(qn("w:bidi")) is None:
                from docx.oxml import OxmlElement

                bidi = OxmlElement("w:bidi")
                pPr.append(bidi)
            if paragraph.alignment in (None, WD_ALIGN_PARAGRAPH.LEFT):
                paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        except Exception:
            pass


def _collect_docx_paragraphs(doc: Document):
    paragraphs = []
    visited_tcs: set = set()
    visited_p_xml: set = set()

    def _add(p):
        if p._p not in visited_p_xml:
            visited_p_xml.add(p._p)
            paragraphs.append(p)

    for p in doc.paragraphs:
        _add(p)
    for t in doc.tables:
        for p in _iter_table_paragraphs(t, visited_tcs):
            _add(p)
    for s in doc.sections:
        for part in (
            s.header,
            s.footer,
            s.first_page_header,
            s.first_page_footer,
            s.even_page_header,
            s.even_page_footer,
        ):
            if part is None:
                continue
            try:
                if part.is_linked_to_previous:
                    continue
            except Exception:
                pass
            for p in part.paragraphs:
                _add(p)
            for t in part.tables:
                for p in _iter_table_paragraphs(t, visited_tcs):
                    _add(p)

    # Also capture text inside shapes / text boxes that python-docx misses
    raw_txbx_paragraphs = [
        p_el for p_el in _iter_textbox_paragraphs(doc.element.body) if p_el not in visited_p_xml
    ]
    return paragraphs, raw_txbx_paragraphs


def inspect_docx(data: bytes) -> dict:
    doc = Document(io.BytesIO(data))
    paragraphs, raw_txbx = _collect_docx_paragraphs(doc)
    all_texts = [p.text.strip() for p in paragraphs if p.text.strip()]
    all_texts.extend(_get_xml_paragraph_text(el).strip() for el in raw_txbx)
    non_empty = [t for t in all_texts if t]
    joined = " ".join(non_empty)
    words = len(joined.split())
    image_count = sum(
        1 for rel in doc.part.rels.values() if "image" in (rel.reltype or "")
    )
    return {
        "units_label": "tables & sections",
        "paragraphs": len(non_empty),
        "tables": len(doc.tables),
        "images": image_count,
        "words": words,
        "sample_text": joined[:3500],
    }


def translate_docx(
    data: bytes,
    target: str,
    source: str = "auto",
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    if on_progress:
        on_progress("Reading Word document structure…", 8)

    doc = Document(io.BytesIO(data))
    paragraphs, raw_txbx = _collect_docx_paragraphs(doc)

    # Preserve inline hyperlinks / fields carefully by translating paragraphs with meaningful text
    para_items = [(p, p.text) for p in paragraphs if should_translate(p.text)]
    txbx_items = []
    for el in raw_txbx:
        txt = _get_xml_paragraph_text(el)
        if should_translate(txt):
            txbx_items.append((el, txt))

    all_texts = [txt for _, txt in para_items] + [txt for _, txt in txbx_items]

    def _tr_progress(done: int, total: int) -> None:
        if on_progress and total > 0:
            pct = 12 + int(76 * (done / total))
            on_progress(f"Translating Word content ({done}/{total})…", pct)

    translated, stats = translator_service.translate_many(
        all_texts, target=target, source=source, on_progress=_tr_progress
    )

    if on_progress:
        on_progress("Rebuilding formatting, tables & fonts…", 92)

    font_family = get_office_font_family(target)
    rtl = is_rtl(target)

    p_count = len(para_items)
    for idx, (p, _orig) in enumerate(para_items):
        _replace_paragraph_preserving_style(p, translated[idx], font_family=font_family, rtl=rtl)

    for j, (el, _orig) in enumerate(txbx_items):
        _set_xml_paragraph_text(el, translated[p_count + j], font_family=font_family)

    out = io.BytesIO()
    doc.save(out)
    warnings: list[str] = []
    if stats["failed_segments"] > 0:
        warnings.append(f"{stats['failed_segments']} segment(s) kept original text due to translator error.")
    stats["warnings"] = warnings
    return out.getvalue(), stats
