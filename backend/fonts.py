from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from .languages import get_script

# System font directories across Windows, Linux, and macOS
FONT_DIRS = [
    Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
    Path.home() / "AppData/Local/Microsoft/Windows/Fonts",
    Path("/usr/share/fonts"),
    Path("/usr/local/share/fonts"),
    Path("/Library/Fonts"),
    Path("/System/Library/Fonts"),
]

# Preferred font filenames ordered by script coverage & aesthetic quality
SCRIPT_FONT_CANDIDATES: dict[str, list[str]] = {
    "bengali": ["Nirmala.ttf", "NotoSansBengali-Regular.ttf", "Vrinda.ttf", "Kalpurush.ttf", "FreeSans.ttf"],
    "devanagari": ["Nirmala.ttf", "NotoSansDevanagari-Regular.ttf", "Mangal.ttf", "Aparajita.ttf", "FreeSans.ttf"],
    "tamil": ["Nirmala.ttf", "NotoSansTamil-Regular.ttf", "Latha.ttf", "FreeSans.ttf"],
    "telugu": ["Nirmala.ttf", "NotoSansTelugu-Regular.ttf", "Gautami.ttf", "FreeSans.ttf"],
    "kannada": ["Nirmala.ttf", "NotoSansKannada-Regular.ttf", "Tunga.ttf", "FreeSans.ttf"],
    "malayalam": ["Nirmala.ttf", "NotoSansMalayalam-Regular.ttf", "Kartika.ttf", "FreeSans.ttf"],
    "gujarati": ["Nirmala.ttf", "NotoSansGujarati-Regular.ttf", "Shruti.ttf", "FreeSans.ttf"],
    "gurmukhi": ["Nirmala.ttf", "NotoSansGurmukhi-Regular.ttf", "Raavi.ttf", "FreeSans.ttf"],
    "oriya": ["Nirmala.ttf", "NotoSansOriya-Regular.ttf", "Kalinga.ttf", "FreeSans.ttf"],
    "sinhala": ["Nirmala.ttf", "iskpota.ttf", "NotoSansSinhala-Regular.ttf", "FreeSans.ttf"],
    "arabic": ["arial.ttf", "tahoma.ttf", "segoeui.ttf", "NotoNaskhArabic-Regular.ttf", "FreeSans.ttf"],
    "hebrew": ["arial.ttf", "tahoma.ttf", "segoeui.ttf", "NotoSansHebrew-Regular.ttf", "FreeSans.ttf"],
    "thai": ["LeelawUI.ttf", "leelawad.ttf", "tahoma.ttf", "NotoSansThai-Regular.ttf"],
    "lao": ["LeelawUI.ttf", "DokChampa.ttf", "NotoSansLao-Regular.ttf"],
    "khmer": ["LeelawUI.ttf", "DaunPenh.ttf", "NotoSansKhmer-Regular.ttf"],
    "myanmar": ["mmrtext.ttf", "NotoSansMyanmar-Regular.ttf"],
    "ethiopic": ["ebrima.ttf", "nyala.ttf", "NotoSansEthiopic-Regular.ttf"],
    "georgian": ["sylfaen.ttf", "segoeui.ttf", "NotoSansGeorgian-Regular.ttf"],
    "armenian": ["sylfaen.ttf", "segoeui.ttf", "NotoSansArmenian-Regular.ttf"],
    "cjk_sc": ["msyh.ttc", "simsun.ttc", "NotoSansCJKsc-Regular.otf", "NotoSansSC-Regular.ttf"],
    "cjk_tc": ["msjh.ttc", "mingliu.ttc", "NotoSansCJKtc-Regular.otf", "NotoSansTC-Regular.ttf"],
    "japanese": ["meiryo.ttc", "YuGothR.ttc", "msgothic.ttc", "NotoSansCJKjp-Regular.otf"],
    "hangul": ["malgun.ttf", "batang.ttc", "NotoSansCJKkr-Regular.otf"],
    "cyrillic": ["segoeui.ttf", "arial.ttf", "calibri.ttf", "DejaVuSans.ttf", "FreeSans.ttf"],
    "greek": ["segoeui.ttf", "arial.ttf", "calibri.ttf", "DejaVuSans.ttf", "FreeSans.ttf"],
    "latin": ["segoeui.ttf", "arial.ttf", "calibri.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"],
}

BOLD_VARIANT_MAP: dict[str, list[str]] = {
    "Nirmala.ttf": ["NirmalaB.ttf"],
    "arial.ttf": ["arialbd.ttf"],
    "segoeui.ttf": ["segoeuib.ttf"],
    "calibri.ttf": ["calibrib.ttf"],
    "tahoma.ttf": ["tahomabd.ttf"],
    "malgun.ttf": ["malgunbd.ttf"],
    "LeelawUI.ttf": ["LeelUIsl.ttf"],
}

# Preferred font family names for DOCX/XLSX/PPTX XML
OFFICE_FONT_FAMILIES: dict[str, str] = {
    "bengali": "Nirmala UI",
    "devanagari": "Nirmala UI",
    "tamil": "Nirmala UI",
    "telugu": "Nirmala UI",
    "kannada": "Nirmala UI",
    "malayalam": "Nirmala UI",
    "gujarati": "Nirmala UI",
    "gurmukhi": "Nirmala UI",
    "oriya": "Nirmala UI",
    "sinhala": "Nirmala UI",
    "arabic": "Segoe UI",
    "hebrew": "Arial",
    "thai": "Leelawadee UI",
    "lao": "Leelawadee UI",
    "khmer": "Leelawadee UI",
    "myanmar": "Myanmar Text",
    "ethiopic": "Ebrima",
    "cjk_sc": "Microsoft YaHei",
    "cjk_tc": "Microsoft JhengHei",
    "japanese": "Meiryo",
    "hangul": "Malgun Gothic",
}

_FONT_INDEX_CACHE: Optional[dict[str, Path]] = None


def _build_font_index() -> dict[str, Path]:
    global _FONT_INDEX_CACHE
    if _FONT_INDEX_CACHE is not None:
        return _FONT_INDEX_CACHE

    index: dict[str, Path] = {}
    for base in FONT_DIRS:
        if not base.exists():
            continue
        try:
            for root, _dirs, files in os.walk(base):
                for fname in files:
                    low = fname.lower()
                    if low.endswith((".ttf", ".otf", ".ttc")) and low not in index:
                        index[low] = Path(root) / fname
        except Exception:
            continue
    _FONT_INDEX_CACHE = index
    return index


def resolve_pdf_font(target_code: str, bold: bool = False) -> Optional[Path]:
    """Return the best installed Unicode font file path for rendering `target_code` in PDF."""
    index = _build_font_index()
    script = get_script(target_code)
    candidates = SCRIPT_FONT_CANDIDATES.get(script, []) + SCRIPT_FONT_CANDIDATES["latin"]

    for name in candidates:
        low = name.lower()
        if bold and name in BOLD_VARIANT_MAP:
            for bname in BOLD_VARIANT_MAP[name]:
                if bname.lower() in index:
                    return index[bname.lower()]
        if low in index:
            return index[low]
    return None


def get_office_font_family(target_code: str) -> Optional[str]:
    """Return an Office-friendly font family name only when a non-Latin script benefits from it."""
    script = get_script(target_code)
    return OFFICE_FONT_FAMILIES.get(script)


def font_status_summary() -> dict:
    bengali = resolve_pdf_font("bn")
    arabic = resolve_pdf_font("ar")
    cjk = resolve_pdf_font("zh-CN")
    latin = resolve_pdf_font("en")
    return {
        "latin": latin.name if latin else "builtin-helv",
        "bengali": bengali.name if bengali else None,
        "arabic": arabic.name if arabic else None,
        "cjk": cjk.name if cjk else None,
    }
