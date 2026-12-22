from __future__ import annotations

import csv
import io
import json
import re
from typing import Any, Callable, Optional

from bs4 import BeautifulSoup, Comment, NavigableString

from ..translator import should_translate, translator_service


def _decode_text(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except Exception:
            continue
    return data.decode("utf-8", errors="replace")


def inspect_text_file(data: bytes, ext: str) -> dict:
    text = _decode_text(data)
    if ext in (".html", ".htm"):
        soup = BeautifulSoup(text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        visible = re.sub(r"\s+", " ", soup.get_text(" ")).strip()
        return {"lines": text.count("\n") + 1, "words": len(visible.split()), "sample_text": visible[:3500]}
    if ext in (".csv", ".tsv"):
        delim = "\t" if ext == ".tsv" else ","
        rows = list(csv.reader(io.StringIO(text), delimiter=delim))
        sample = " ".join(c for r in rows[:30] for c in r if c.strip())
        return {"rows": len(rows), "columns": max((len(r) for r in rows), default=0), "words": len(sample.split()), "sample_text": sample[:3500]}
    if ext == ".json":
        try:
            obj = json.loads(text)
            strings: list[str] = []

            def _walk(v: Any):
                if isinstance(v, str) and v.strip():
                    strings.append(v)
                elif isinstance(v, list):
                    for x in v:
                        _walk(x)
                elif isinstance(v, dict):
                    for x in v.values():
                        _walk(x)

            _walk(obj)
            joined = " ".join(strings)
            return {"strings": len(strings), "words": len(joined.split()), "sample_text": joined[:3500]}
        except Exception:
            pass
    return {"lines": text.count("\n") + 1, "words": len(text.split()), "sample_text": text[:3500]}


def translate_txt(
    data: bytes,
    target: str,
    source: str = "auto",
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    text = _decode_text(data)
    lines = text.splitlines(keepends=False)
    trans_indices = [i for i, line in enumerate(lines) if should_translate(line)]
    to_translate = [lines[i] for i in trans_indices]

    def _prog(done: int, total: int) -> None:
        if on_progress and total > 0:
            on_progress(f"Translating text lines ({done}/{total})…", 12 + int(80 * done / total))

    translated, stats = translator_service.translate_many(
        to_translate, target=target, source=source, on_progress=_prog
    )
    for idx, val in zip(trans_indices, translated):
        lines[idx] = val
    stats["warnings"] = []
    return "\n".join(lines).encode("utf-8"), stats


def translate_markdown(
    data: bytes,
    target: str,
    source: str = "auto",
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    text = _decode_text(data)
    lines = text.splitlines(keepends=False)

    in_code_block = False
    code_token_map: list[tuple[int, str, list[str]]] = []
    items_idx: list[int] = []
    items_txt: list[str] = []

    inline_code_re = re.compile(r"(`[^`]+`)")

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_code_block = not in_code_block
            continue
        if in_code_block or not should_translate(line):
            continue
        # Protect inline code spans
        codes: list[str] = []

        def _mask(match):
            codes.append(match.group(0))
            return f"[[LF_CODE_{len(codes) - 1}]]"

        masked = inline_code_re.sub(_mask, line)
        # Preserve leading markdown prefix (#, -, *, > , numbered list)
        m = re.match(r"^(\s*(?:#{1,6}\s+|[-*+]\s+|\d+\.\s+|>\s+))(.*)$", masked)
        if m:
            prefix, body = m.group(1), m.group(2)
            if should_translate(body):
                code_token_map.append((i, prefix, codes))
                items_idx.append(i)
                items_txt.append(body)
        else:
            code_token_map.append((i, "", codes))
            items_idx.append(i)
            items_txt.append(masked)

    def _prog(done: int, total: int) -> None:
        if on_progress and total > 0:
            on_progress(f"Translating Markdown ({done}/{total})…", 12 + int(80 * done / total))

    translated, stats = translator_service.translate_many(
        items_txt, target=target, source=source, on_progress=_prog
    )
    for (line_idx, prefix, codes), new_body in zip(code_token_map, translated):
        for c_idx, code_val in enumerate(codes):
            new_body = new_body.replace(f"[[LF_CODE_{c_idx}]]", code_val)
        lines[line_idx] = prefix + new_body

    stats["warnings"] = []
    return "\n".join(lines).encode("utf-8"), stats


def translate_csv(
    data: bytes,
    target: str,
    source: str = "auto",
    delimiter: str = ",",
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    text = _decode_text(data)
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    coords: list[tuple[int, int]] = []
    texts: list[str] = []
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            if should_translate(val):
                coords.append((r_idx, c_idx))
                texts.append(val)

    def _prog(done: int, total: int) -> None:
        if on_progress and total > 0:
            on_progress(f"Translating spreadsheet rows ({done}/{total})…", 12 + int(80 * done / total))

    translated, stats = translator_service.translate_many(
        texts, target=target, source=source, on_progress=_prog
    )
    for (r_idx, c_idx), val in zip(coords, translated):
        rows[r_idx][c_idx] = val

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=delimiter)
    writer.writerows(rows)
    stats["warnings"] = []
    return buf.getvalue().encode("utf-8-sig"), stats


def translate_html(
    data: bytes,
    target: str,
    source: str = "auto",
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    html = _decode_text(data)
    soup = BeautifulSoup(html, "html.parser")
    skip_parents = {"script", "style", "code", "pre", "noscript", "svg"}

    text_nodes: list[NavigableString] = []
    attr_targets: list[tuple[Any, str]] = []
    texts: list[str] = []

    for node in soup.find_all(string=True):
        if isinstance(node, Comment):
            continue
        parent = node.parent
        if parent and parent.name in skip_parents:
            continue
        raw = str(node)
        if should_translate(raw):
            text_nodes.append(node)
            texts.append(raw)

    for tag in soup.find_all(True):
        for attr in ("alt", "title", "placeholder", "aria-label"):
            val = tag.get(attr)
            if isinstance(val, str) and should_translate(val):
                attr_targets.append((tag, attr))
                texts.append(val)

    def _prog(done: int, total: int) -> None:
        if on_progress and total > 0:
            on_progress(f"Translating HTML elements ({done}/{total})…", 12 + int(80 * done / total))

    translated, stats = translator_service.translate_many(
        texts, target=target, source=source, on_progress=_prog
    )

    n_nodes = len(text_nodes)
    for i, node in enumerate(text_nodes):
        node.replace_with(NavigableString(translated[i]))
    for j, (tag, attr) in enumerate(attr_targets):
        tag[attr] = translated[n_nodes + j]

    if soup.html:
        soup.html["lang"] = target

    stats["warnings"] = []
    return str(soup).encode("utf-8"), stats


def translate_json(
    data: bytes,
    target: str,
    source: str = "auto",
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    raw = _decode_text(data)
    obj = json.loads(raw)

    slots: list[tuple[Any, Any]] = []
    texts: list[str] = []

    def _collect(container: Any):
        if isinstance(container, dict):
            for k, v in container.items():
                if isinstance(v, str) and should_translate(v):
                    slots.append((container, k))
                    texts.append(v)
                elif isinstance(v, (dict, list)):
                    _collect(v)
        elif isinstance(container, list):
            for idx, v in enumerate(container):
                if isinstance(v, str) and should_translate(v):
                    slots.append((container, idx))
                    texts.append(v)
                elif isinstance(v, (dict, list)):
                    _collect(v)

    _collect(obj)

    def _prog(done: int, total: int) -> None:
        if on_progress and total > 0:
            on_progress(f"Translating JSON values ({done}/{total})…", 12 + int(80 * done / total))

    translated, stats = translator_service.translate_many(
        texts, target=target, source=source, on_progress=_prog
    )
    for (container, key_or_idx), val in zip(slots, translated):
        container[key_or_idx] = val

    stats["warnings"] = []
    return json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8"), stats


def translate_srt(
    data: bytes,
    target: str,
    source: str = "auto",
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> tuple[bytes, dict]:
    text = _decode_text(data)
    lines = text.splitlines(keepends=False)
    time_re = re.compile(r"^\d{2}:\d{2}:\d{2}[,.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,.]\d{3}")
    indices: list[int] = []
    texts: list[str] = []

    for i, line in enumerate(lines):
        s = line.strip()
        if not s or s.isdigit() or time_re.match(s):
            continue
        if should_translate(line):
            indices.append(i)
            texts.append(line)

    def _prog(done: int, total: int) -> None:
        if on_progress and total > 0:
            on_progress(f"Translating subtitles ({done}/{total})…", 12 + int(80 * done / total))

    translated, stats = translator_service.translate_many(
        texts, target=target, source=source, on_progress=_prog
    )
    for idx, val in zip(indices, translated):
        lines[idx] = val

    stats["warnings"] = []
    return "\n".join(lines).encode("utf-8"), stats
