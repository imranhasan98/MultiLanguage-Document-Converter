from __future__ import annotations

import re
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Optional

import requests
from deep_translator import GoogleTranslator

from .config import (
    TRANSLATION_CACHE_SIZE,
    TRANSLATION_CHUNK_CHARS,
    TRANSLATION_RETRIES,
    TRANSLATION_WORKERS,
)
from .languages import to_google_code

# Delimiter unlikely to be altered or removed by neural MT models
BATCH_SEP = "\n<<<LF9182>>>\n"
BATCH_SEP_RE = re.compile(r"\s*<<<\s*LF9182\s*>>>\s*")

# Skip strings that are purely numbers, punctuation, symbols, URLs, or emails
_SKIP_RE = re.compile(
    r"^[\s\d\.,:;!?@#\$%\^&\*\(\)\-\+=\[\]\{\}\|\\\/<>\"'`~_•·–—…€£¥₹৳©®™°§¶]+$"
)
_URL_ONLY_RE = re.compile(r"^(https?://\S+|www\.\S+|\S+@\S+\.\S+)$", re.IGNORECASE)

GTX_URL = "https://translate.googleapis.com/translate_a/single"
GTX_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
}


def should_translate(text: Optional[str]) -> bool:
    if not text:
        return False
    stripped = text.strip()
    if not stripped:
        return False
    if _SKIP_RE.match(stripped):
        return False
    if _URL_ONLY_RE.match(stripped):
        return False
    return True


def _split_long_text(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    parts = re.split(r"(?<=[.!?।。！？\n])\s+", text)
    chunks: list[str] = []
    current = ""
    for part in parts:
        if not part:
            continue
        if len(part) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            words = part.split(" ")
            buf = ""
            for w in words:
                candidate = f"{buf} {w}".strip() if buf else w
                if len(candidate) > max_chars:
                    if buf:
                        chunks.append(buf)
                    while len(w) > max_chars:
                        chunks.append(w[:max_chars])
                        w = w[max_chars:]
                    buf = w
                else:
                    buf = candidate
            if buf:
                chunks.append(buf)
        elif len(current) + len(part) + 1 <= max_chars:
            current = f"{current} {part}".strip() if current else part
        else:
            if current:
                chunks.append(current)
            current = part
    if current:
        chunks.append(current)
    return chunks or [text]


class TranslationService:
    """Thread-safe, batched, cached multi-engine translator with strict timeouts and retries.

    Engine priority:
      1) Google Translate GTX JSON API (fast, POST-safe, low rate-limit, strict timeout)
      2) deep-translator GoogleTranslator wrapper
      3) MyMemoryTranslator fallback (when source language is known or English)
    """

    def __init__(self, cache_size: int = TRANSLATION_CACHE_SIZE) -> None:
        self._cache: OrderedDict[tuple[str, str, str], str] = OrderedDict()
        self._cache_size = cache_size
        self._lock = threading.Lock()
        self._thread_local = threading.local()

    def _get_session(self) -> requests.Session:
        sess = getattr(self._thread_local, "session", None)
        if sess is None:
            sess = requests.Session()
            sess.headers.update(GTX_HEADERS)
            self._thread_local.session = sess
        return sess

    def _get_deep_translator(self, source: str, target: str) -> GoogleTranslator:
        g_src = to_google_code(source)
        g_tgt = to_google_code(target)
        key = (g_src, g_tgt)
        cache = getattr(self._thread_local, "translators", None)
        if cache is None:
            cache = {}
            self._thread_local.translators = cache
        if key not in cache:
            cache[key] = GoogleTranslator(source=g_src, target=g_tgt)
        return cache[key]

    def _cache_get(self, key: tuple[str, str, str]) -> Optional[str]:
        with self._lock:
            val = self._cache.get(key)
            if val is not None:
                self._cache.move_to_end(key)
            return val

    def _cache_set(self, key: tuple[str, str, str], value: str) -> None:
        with self._lock:
            self._cache[key] = value
            self._cache.move_to_end(key)
            while len(self._cache) > self._cache_size:
                self._cache.popitem(last=False)

    def _translate_gtx(self, text: str, source: str, target: str) -> str:
        g_src = to_google_code(source)
        g_tgt = to_google_code(target)
        sess = self._get_session()
        resp = sess.post(
            GTX_URL,
            params={"client": "gtx", "sl": g_src, "tl": g_tgt, "dt": "t"},
            data={"q": text},
            timeout=(6, 15),
        )
        if resp.status_code == 429:
            raise RuntimeError("Rate limited (HTTP 429) by translation endpoint.")
        resp.raise_for_status()
        payload = resp.json()
        if not payload or not isinstance(payload, list) or not payload[0]:
            raise RuntimeError("Unexpected empty response from translation endpoint.")
        parts = [seg[0] for seg in payload[0] if isinstance(seg, list) and seg and seg[0]]
        result = "".join(parts)
        if not result:
            raise RuntimeError("Empty translated text returned.")
        return result

    def _translate_mymemory(self, text: str, source: str, target: str) -> str:
        if len(text) > 480:
            raise RuntimeError("Text exceeds MyMemory single-request limit.")
        src = to_google_code(source)
        if src == "auto":
            src = "en"
        tgt = to_google_code(target)
        sess = self._get_session()
        resp = sess.get(
            "https://api.mymemory.translated.net/get",
            params={"q": text, "langpair": f"{src}|{tgt}"},
            timeout=(6, 12),
        )
        resp.raise_for_status()
        data = resp.json()
        translated = (data.get("responseData") or {}).get("translatedText")
        if not translated or "MYMEMORY WARNING" in translated.upper():
            raise RuntimeError("MyMemory fallback unavailable.")
        return translated

    def _translate_raw(self, text: str, source: str, target: str) -> str:
        last_err: Optional[Exception] = None

        # 1) Primary: GTX JSON endpoint with backoff retries
        for attempt in range(TRANSLATION_RETRIES):
            try:
                return self._translate_gtx(text, source, target)
            except Exception as exc:
                last_err = exc
                time.sleep(0.45 * (2 ** attempt))

        # 2) Secondary: deep-translator GoogleTranslator wrapper
        try:
            res = self._get_deep_translator(source, target).translate(text)
            if res:
                return res
        except Exception as exc:
            last_err = exc

        # 3) Tertiary: MyMemory fallback for short segments
        try:
            return self._translate_mymemory(text, source, target)
        except Exception:
            pass

        if last_err:
            raise last_err
        return text

    def translate_one(self, text: str, target: str, source: str = "auto") -> str:
        if not should_translate(text):
            return text
        if source != "auto" and to_google_code(source) == to_google_code(target):
            return text

        leading = text[: len(text) - len(text.lstrip())]
        trailing = text[len(text.rstrip()) :]
        core = text.strip()

        cache_key = (to_google_code(source), to_google_code(target), core)
        cached = self._cache_get(cache_key)
        if cached is not None:
            return leading + cached + trailing

        chunks = _split_long_text(core, TRANSLATION_CHUNK_CHARS)
        translated_parts: list[str] = []
        for chunk in chunks:
            translated_parts.append(self._translate_raw(chunk, source, target))
        result = " ".join(translated_parts) if len(translated_parts) > 1 else translated_parts[0]
        self._cache_set(cache_key, result)
        return leading + result + trailing

    def translate_many(
        self,
        texts: list[str],
        target: str,
        source: str = "auto",
        on_progress: Optional[Callable[[int, int], None]] = None,
    ) -> tuple[list[str], dict]:
        stats = {
            "total_segments": len(texts),
            "unique_segments": 0,
            "cached_segments": 0,
            "translated_segments": 0,
            "failed_segments": 0,
        }
        if not texts:
            return [], stats

        g_src = to_google_code(source)
        g_tgt = to_google_code(target)
        if source != "auto" and g_src == g_tgt:
            return list(texts), stats

        results: list[str] = list(texts)
        unique_to_translate: list[str] = []
        seen: dict[str, list[int]] = {}
        core_map: dict[int, tuple[str, str, str]] = {}

        for idx, original in enumerate(texts):
            if not should_translate(original):
                continue
            leading = original[: len(original) - len(original.lstrip())]
            trailing = original[len(original.rstrip()) :]
            core = original.strip()
            core_map[idx] = (leading, core, trailing)

            cache_key = (g_src, g_tgt, core)
            cached = self._cache_get(cache_key)
            if cached is not None:
                results[idx] = leading + cached + trailing
                stats["cached_segments"] += 1
                continue

            if core not in seen:
                seen[core] = [idx]
                unique_to_translate.append(core)
            else:
                seen[core].append(idx)

        stats["unique_segments"] = len(unique_to_translate)
        total_work = len(unique_to_translate)
        if total_work == 0:
            if on_progress:
                on_progress(1, 1)
            return results, stats

        batches: list[list[str]] = []
        oversized: list[str] = []
        current_batch: list[str] = []
        current_len = 0

        for item in unique_to_translate:
            if len(item) > TRANSLATION_CHUNK_CHARS or "<<<LF9182>>>" in item:
                oversized.append(item)
                continue
            add_len = len(item) + (len(BATCH_SEP) if current_batch else 0)
            if current_batch and (current_len + add_len > TRANSLATION_CHUNK_CHARS or len(current_batch) >= 35):
                batches.append(current_batch)
                current_batch = [item]
                current_len = len(item)
            else:
                current_batch.append(item)
                current_len += add_len
        if current_batch:
            batches.append(current_batch)

        completed_items = 0
        progress_lock = threading.Lock()
        translated_map: dict[str, str] = {}

        def _report(count: int) -> None:
            nonlocal completed_items
            with progress_lock:
                completed_items += count
                if on_progress:
                    on_progress(min(completed_items, total_work), total_work)

        def _process_batch(batch: list[str]) -> dict[str, str]:
            out: dict[str, str] = {}
            if len(batch) == 1:
                src_text = batch[0]
                try:
                    out[src_text] = self.translate_one(src_text, target, source)
                except Exception:
                    out[src_text] = src_text
                    with progress_lock:
                        stats["failed_segments"] += 1
                _report(1)
                return out

            joined = BATCH_SEP.join(batch)
            try:
                translated_joined = self._translate_raw(joined, source, target)
                pieces = BATCH_SEP_RE.split(translated_joined)
                if len(pieces) == len(batch):
                    for orig, trans in zip(batch, pieces):
                        clean_trans = trans.strip() or orig
                        out[orig] = clean_trans
                        self._cache_set((g_src, g_tgt, orig), clean_trans)
                    _report(len(batch))
                    return out
            except Exception:
                pass

            for orig in batch:
                try:
                    out[orig] = self.translate_one(orig, target, source)
                except Exception:
                    out[orig] = orig
                    with progress_lock:
                        stats["failed_segments"] += 1
                _report(1)
            return out

        work_items = batches + [[item] for item in oversized]
        workers = min(TRANSLATION_WORKERS, max(1, len(work_items)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(_process_batch, b) for b in work_items]
            for fut in as_completed(futures):
                translated_map.update(fut.result())

        for core, idxs in seen.items():
            translated_core = translated_map.get(core, core)
            stats["translated_segments"] += 1
            for idx in idxs:
                leading, _c, trailing = core_map[idx]
                results[idx] = leading + translated_core + trailing

        return results, stats


translator_service = TranslationService()
