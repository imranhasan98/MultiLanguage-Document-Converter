from __future__ import annotations

import re
from collections import Counter
from typing import Optional

from langdetect import DetectorFactory, detect_langs
from .languages import get_language

DetectorFactory.seed = 0

# Strong Unicode script ranges for instant, accurate detection of non-Latin scripts
SCRIPT_RANGES: list[tuple[str, str, int, int]] = [
    ("bn", "bengali", 0x0980, 0x09FF),
    ("hi", "devanagari", 0x0900, 0x097F),
    ("ta", "tamil", 0x0B80, 0x0BFF),
    ("te", "telugu", 0x0C00, 0x0C7F),
    ("kn", "kannada", 0x0C80, 0x0CFF),
    ("ml", "malayalam", 0x0D00, 0x0D7F),
    ("gu", "gujarati", 0x0A80, 0x0AFF),
    ("pa", "gurmukhi", 0x0A00, 0x0A7F),
    ("or", "oriya", 0x0B00, 0x0B7F),
    ("si", "sinhala", 0x0D80, 0x0DFF),
    ("th", "thai", 0x0E00, 0x0E7F),
    ("lo", "lao", 0x0E80, 0x0EFF),
    ("my", "myanmar", 0x1000, 0x109F),
    ("km", "khmer", 0x1780, 0x17FF),
    ("ka", "georgian", 0x10A0, 0x10FF),
    ("hy", "armenian", 0x0530, 0x058F),
    ("am", "ethiopic", 0x1200, 0x137F),
    ("he", "hebrew", 0x0590, 0x05FF),
    ("el", "greek", 0x0370, 0x03FF),
    ("ko", "hangul", 0xAC00, 0xD7AF),
]


def _clean_sample(text: str, max_chars: int = 4000) -> str:
    if not text:
        return ""
    # Strip URLs, emails, excess digits/punctuation
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", text)
    cleaned = re.sub(r"\S+@\S+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_chars]


def _detect_by_script(sample: str) -> Optional[tuple[str, float]]:
    counts: Counter[str] = Counter()
    alpha_total = 0

    has_hiragana_katakana = 0
    has_cjk = 0
    has_arabic = 0
    has_cyrillic = 0

    for ch in sample:
        cp = ord(ch)
        if ch.isalpha():
            alpha_total += 1
        if 0x3040 <= cp <= 0x30FF:
            has_hiragana_katakana += 1
        elif 0x4E00 <= cp <= 0x9FFF:
            has_cjk += 1
        elif 0x0600 <= cp <= 0x06FF or 0x0750 <= cp <= 0x077F or 0xFB50 <= cp <= 0xFDFF:
            has_arabic += 1
        elif 0x0400 <= cp <= 0x04FF:
            has_cyrillic += 1
        else:
            for code, _script, start, end in SCRIPT_RANGES:
                if start <= cp <= end:
                    counts[code] += 1
                    break

    if alpha_total < 4:
        return None

    # Japanese strongly indicated by kana even mixed with kanji
    if has_hiragana_katakana >= 3 and (has_hiragana_katakana + has_cjk) / max(1, alpha_total) > 0.25:
        return ("ja", min(0.99, 0.78 + has_hiragana_katakana / max(1, alpha_total)))

    if has_cjk >= 4 and has_cjk / max(1, alpha_total) > 0.4:
        # Simplified vs Traditional heuristic (let langdetect refine if possible)
        return ("zh-CN", 0.90)

    if counts:
        top_code, top_count = counts.most_common(1)[0]
        ratio = top_count / max(1, alpha_total)
        if ratio >= 0.45:
            # Special note: Bengali vs Assamese share script; check Assamese unique chars ৰ (0x09F0) / ৱ (0x09F1)
            if top_code == "bn" and ("\u09f0" in sample or "\u09f1" in sample):
                return ("as", min(0.97, ratio))
            # Hindi vs Marathi vs Nepali all use Devanagari; let langdetect run when ratio is high
            if top_code in ("hi",):
                return None
            return (top_code, min(0.99, max(0.75, ratio)))

    # Let langdetect differentiate Arabic/Persian/Urdu & Russian/Ukrainian/Bulgarian/Serbian
    if has_arabic >= 4 and has_arabic / max(1, alpha_total) > 0.5:
        # Quick disambiguation for Urdu/Persian unique letters
        if any(c in sample for c in ("ٹ", "ڈ", "ڑ", "ں", "ے", "ھ")):
            return ("ur", 0.93)
        if any(c in sample for c in ("پ", "چ", "ژ", "گ")) and not any(c in sample for c in ("ة",)):
            return ("fa", 0.85)
        return None

    if has_cyrillic >= 4 and has_cyrillic / max(1, alpha_total) > 0.5:
        return None

    return None


def detect_language(text: str) -> dict:
    sample = _clean_sample(text)
    if not sample or len(re.sub(r"[^A-Za-z\u00C0-\uFFFF]", "", sample)) < 3:
        return {
            "code": "auto",
            "name": "Auto-detect",
            "native": "Auto-detect",
            "confidence": 0.0,
            "method": "insufficient_text",
            "alternatives": [],
        }

    # Try script heuristic first for unambiguous scripts (Bengali, Tamil, Japanese, etc.)
    script_hit = _detect_by_script(sample)
    alternatives: list[dict] = []

    if script_hit and script_hit[0] not in ("zh-CN",):
        code, conf = script_hit
        lang = get_language(code)
        if lang:
            return {
                "code": lang.code,
                "name": lang.name,
                "native": lang.native,
                "confidence": round(conf, 3),
                "method": "script_analysis",
                "alternatives": [],
            }

    # Run langdetect for statistical detection
    try:
        candidates = detect_langs(sample)
        if candidates:
            for c in candidates[:3]:
                raw_code = c.lang
                if raw_code == "zh-cn":
                    raw_code = "zh-CN"
                elif raw_code == "zh-tw":
                    raw_code = "zh-TW"
                lang = get_language(raw_code)
                if lang:
                    alternatives.append({
                        "code": lang.code,
                        "name": lang.name,
                        "native": lang.native,
                        "confidence": round(float(c.prob), 3),
                    })
            if alternatives:
                best = alternatives[0]
                return {
                    "code": best["code"],
                    "name": best["name"],
                    "native": best["native"],
                    "confidence": best["confidence"],
                    "method": "langdetect",
                    "alternatives": alternatives[1:],
                }
    except Exception:
        pass

    # Fallback to script hit if langdetect failed (e.g. CJK short snippet)
    if script_hit:
        code, conf = script_hit
        lang = get_language(code)
        if lang:
            return {
                "code": lang.code,
                "name": lang.name,
                "native": lang.native,
                "confidence": round(conf, 3),
                "method": "script_fallback",
                "alternatives": [],
            }

    return {
        "code": "auto",
        "name": "Auto-detect",
        "native": "Auto-detect",
        "confidence": 0.0,
        "method": "unknown",
        "alternatives": [],
    }
