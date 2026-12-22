from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional


@dataclass(frozen=True)
class LanguageInfo:
    code: str
    name: str
    native: str
    script: str = "latin"
    rtl: bool = False
    popular: bool = False
    aliases: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        d = asdict(self)
        d["aliases"] = list(self.aliases)
        return d


# Comprehensive list of Google Translate / deep-translator supported languages
LANGUAGES: list[LanguageInfo] = [
    LanguageInfo("bn", "Bengali", "বাংলা", script="bengali", popular=True, aliases=("bangla", "bengali", "bangladesh", "বাংলা")),
    LanguageInfo("en", "English", "English", script="latin", popular=True, aliases=("eng", "uk", "us", "inglish")),
    LanguageInfo("hi", "Hindi", "हिन्दी", script="devanagari", popular=True, aliases=("hin", "hindi", "india", "हिंदी")),
    LanguageInfo("ar", "Arabic", "العربية", script="arabic", rtl=True, popular=True, aliases=("arab", "arabic", "عربي")),
    LanguageInfo("es", "Spanish", "Español", script="latin", popular=True, aliases=("espanol", "castellano")),
    LanguageInfo("fr", "French", "Français", script="latin", popular=True, aliases=("francais",)),
    LanguageInfo("de", "German", "Deutsch", script="latin", popular=True, aliases=("deutsch", "german")),
    LanguageInfo("zh-CN", "Chinese (Simplified)", "简体中文", script="cjk_sc", popular=True, aliases=("chinese", "mandarin", "simplified chinese", "zh", "zh-hans", "cn")),
    LanguageInfo("zh-TW", "Chinese (Traditional)", "繁體中文", script="cjk_tc", popular=False, aliases=("traditional chinese", "zh-hant", "taiwan", "tw")),
    LanguageInfo("ja", "Japanese", "日本語", script="japanese", popular=True, aliases=("jp", "nihongo")),
    LanguageInfo("ko", "Korean", "한국어", script="hangul", popular=True, aliases=("kr", "hangul", "hangeul")),
    LanguageInfo("ru", "Russian", "Русский", script="cyrillic", popular=True, aliases=("rus",)),
    LanguageInfo("pt", "Portuguese", "Português", script="latin", popular=True, aliases=("portugues", "br", "pt-br")),
    LanguageInfo("ur", "Urdu", "اردو", script="arabic", rtl=True, popular=True, aliases=("pakistan",)),
    LanguageInfo("tr", "Turkish", "Türkçe", script="latin", popular=False, aliases=("turkce",)),
    LanguageInfo("it", "Italian", "Italiano", script="latin", popular=False, aliases=("italiano",)),
    LanguageInfo("nl", "Dutch", "Nederlands", script="latin", popular=False, aliases=("flemish", "nederlands")),
    LanguageInfo("id", "Indonesian", "Bahasa Indonesia", script="latin", popular=False, aliases=("bahasa", "indonesian")),
    LanguageInfo("ms", "Malay", "Bahasa Melayu", script="latin", popular=False, aliases=("melayu", "malaysian")),
    LanguageInfo("vi", "Vietnamese", "Tiếng Việt", script="latin", popular=False, aliases=("tieng viet",)),
    LanguageInfo("th", "Thai", "ไทย", script="thai", popular=False, aliases=("thai",)),
    LanguageInfo("fa", "Persian", "فارسی", script="arabic", rtl=True, popular=False, aliases=("farsi", "iranian")),
    LanguageInfo("ps", "Pashto", "پښتو", script="arabic", rtl=True, popular=False, aliases=("afghan",)),
    LanguageInfo("he", "Hebrew", "עברית", script="hebrew", rtl=True, popular=False, aliases=("iw", "ivrit")),
    LanguageInfo("ta", "Tamil", "தமிழ்", script="tamil", popular=False, aliases=("tamil",)),
    LanguageInfo("te", "Telugu", "తెలుగు", script="telugu", popular=False, aliases=("telugu",)),
    LanguageInfo("kn", "Kannada", "ಕನ್ನಡ", script="kannada", popular=False, aliases=("kannada",)),
    LanguageInfo("ml", "Malayalam", "മലയാളം", script="malayalam", popular=False, aliases=("malayalam",)),
    LanguageInfo("mr", "Marathi", "मराठी", script="devanagari", popular=False, aliases=("marathi",)),
    LanguageInfo("gu", "Gujarati", "ગુજરાતી", script="gujarati", popular=False, aliases=("gujarati",)),
    LanguageInfo("pa", "Punjabi", "ਪੰਜਾਬੀ", script="gurmukhi", popular=False, aliases=("panjabi",)),
    LanguageInfo("ne", "Nepali", "नेपाली", script="devanagari", popular=False, aliases=("nepalese",)),
    LanguageInfo("si", "Sinhala", "සිංහල", script="sinhala", popular=False, aliases=("sinhalese",)),
    LanguageInfo("as", "Assamese", "অসমীয়া", script="bengali", popular=False, aliases=("axomiya",)),
    LanguageInfo("or", "Odia", "ଓଡ଼ିଆ", script="oriya", popular=False, aliases=("oriya",)),
    LanguageInfo("sd", "Sindhi", "سنڌي", script="arabic", rtl=True, popular=False, aliases=()),
    LanguageInfo("my", "Myanmar (Burmese)", "မြန်မာ", script="myanmar", popular=False, aliases=("burmese",)),
    LanguageInfo("km", "Khmer", "ខ្មែរ", script="khmer", popular=False, aliases=("cambodian",)),
    LanguageInfo("lo", "Lao", "ລາວ", script="lao", popular=False, aliases=("laotian",)),
    LanguageInfo("tl", "Filipino (Tagalog)", "Filipino", script="latin", popular=False, aliases=("tagalog", "fil")),
    LanguageInfo("pl", "Polish", "Polski", script="latin", popular=False, aliases=("polski",)),
    LanguageInfo("uk", "Ukrainian", "Українська", script="cyrillic", popular=False, aliases=("ukr",)),
    LanguageInfo("cs", "Czech", "Čeština", script="latin", popular=False, aliases=("cestina",)),
    LanguageInfo("sk", "Slovak", "Slovenčina", script="latin", popular=False, aliases=("slovencina",)),
    LanguageInfo("hu", "Hungarian", "Magyar", script="latin", popular=False, aliases=("magyar",)),
    LanguageInfo("ro", "Romanian", "Română", script="latin", popular=False, aliases=("romana",)),
    LanguageInfo("bg", "Bulgarian", "Български", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("sr", "Serbian", "Српски", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("hr", "Croatian", "Hrvatski", script="latin", popular=False, aliases=()),
    LanguageInfo("bs", "Bosnian", "Bosanski", script="latin", popular=False, aliases=()),
    LanguageInfo("sl", "Slovenian", "Slovenščina", script="latin", popular=False, aliases=("slovene",)),
    LanguageInfo("mk", "Macedonian", "Македонски", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("sq", "Albanian", "Shqip", script="latin", popular=False, aliases=("shqip",)),
    LanguageInfo("el", "Greek", "Ελληνικά", script="greek", popular=False, aliases=("hellenic",)),
    LanguageInfo("sv", "Swedish", "Svenska", script="latin", popular=False, aliases=("svenska",)),
    LanguageInfo("no", "Norwegian", "Norsk", script="latin", popular=False, aliases=("nb", "norsk")),
    LanguageInfo("da", "Danish", "Dansk", script="latin", popular=False, aliases=("dansk",)),
    LanguageInfo("fi", "Finnish", "Suomi", script="latin", popular=False, aliases=("suomi",)),
    LanguageInfo("is", "Icelandic", "Íslenska", script="latin", popular=False, aliases=("islenska",)),
    LanguageInfo("et", "Estonian", "Eesti", script="latin", popular=False, aliases=()),
    LanguageInfo("lv", "Latvian", "Latviešu", script="latin", popular=False, aliases=()),
    LanguageInfo("lt", "Lithuanian", "Lietuvių", script="latin", popular=False, aliases=()),
    LanguageInfo("ga", "Irish", "Gaeilge", script="latin", popular=False, aliases=("gaeilge",)),
    LanguageInfo("cy", "Welsh", "Cymraeg", script="latin", popular=False, aliases=("cymraeg",)),
    LanguageInfo("gd", "Scots Gaelic", "Gàidhlig", script="latin", popular=False, aliases=("scottish gaelic",)),
    LanguageInfo("ca", "Catalan", "Català", script="latin", popular=False, aliases=("catala",)),
    LanguageInfo("eu", "Basque", "Euskara", script="latin", popular=False, aliases=("euskara",)),
    LanguageInfo("gl", "Galician", "Galego", script="latin", popular=False, aliases=("galego",)),
    LanguageInfo("mt", "Maltese", "Malti", script="latin", popular=False, aliases=()),
    LanguageInfo("af", "Afrikaans", "Afrikaans", script="latin", popular=False, aliases=()),
    LanguageInfo("sw", "Swahili", "Kiswahili", script="latin", popular=False, aliases=("kiswahili",)),
    LanguageInfo("zu", "Zulu", "isiZulu", script="latin", popular=False, aliases=()),
    LanguageInfo("xh", "Xhosa", "isiXhosa", script="latin", popular=False, aliases=()),
    LanguageInfo("am", "Amharic", "አማርኛ", script="ethiopic", popular=False, aliases=("ethiopia",)),
    LanguageInfo("so", "Somali", "Soomaali", script="latin", popular=False, aliases=()),
    LanguageInfo("ha", "Hausa", "Hausa", script="latin", popular=False, aliases=()),
    LanguageInfo("yo", "Yoruba", "Yorùbá", script="latin", popular=False, aliases=()),
    LanguageInfo("ig", "Igbo", "Igbo", script="latin", popular=False, aliases=()),
    LanguageInfo("az", "Azerbaijani", "Azərbaycan", script="latin", popular=False, aliases=("azeri",)),
    LanguageInfo("hy", "Armenian", "Հայերեն", script="armenian", popular=False, aliases=()),
    LanguageInfo("ka", "Georgian", "ქართული", script="georgian", popular=False, aliases=()),
    LanguageInfo("kk", "Kazakh", "Қазақ тілі", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("ky", "Kyrgyz", "Кыргызча", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("uz", "Uzbek", "Oʻzbek", script="latin", popular=False, aliases=()),
    LanguageInfo("tg", "Tajik", "Тоҷикӣ", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("tk", "Turkmen", "Türkmen", script="latin", popular=False, aliases=()),
    LanguageInfo("mn", "Mongolian", "Монгол", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("be", "Belarusian", "Беларуская", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("ku", "Kurdish (Kurmanji)", "Kurdî", script="latin", popular=False, aliases=("kurdish",)),
    LanguageInfo("ckb", "Kurdish (Sorani)", "کوردی", script="arabic", rtl=True, popular=False, aliases=("sorani",)),
    LanguageInfo("ug", "Uyghur", "ئۇيغۇرچە", script="arabic", rtl=True, popular=False, aliases=()),
    LanguageInfo("yi", "Yiddish", "ייִדיש", script="hebrew", rtl=True, popular=False, aliases=()),
    LanguageInfo("ht", "Haitian Creole", "Kreyòl ayisyen", script="latin", popular=False, aliases=("creole",)),
    LanguageInfo("la", "Latin", "Latina", script="latin", popular=False, aliases=()),
    LanguageInfo("eo", "Esperanto", "Esperanto", script="latin", popular=False, aliases=()),
    LanguageInfo("ceb", "Cebuano", "Cebuano", script="latin", popular=False, aliases=()),
    LanguageInfo("haw", "Hawaiian", "ʻŌlelo Hawaiʻi", script="latin", popular=False, aliases=()),
    LanguageInfo("sm", "Samoan", "Gagana Sāmoa", script="latin", popular=False, aliases=()),
    LanguageInfo("mg", "Malagasy", "Malagasy", script="latin", popular=False, aliases=()),
    LanguageInfo("jw", "Javanese", "Basa Jawa", script="latin", popular=False, aliases=("jv", "javanese")),
    LanguageInfo("su", "Sundanese", "Basa Sunda", script="latin", popular=False, aliases=()),
    LanguageInfo("tt", "Tatar", "Татар", script="cyrillic", popular=False, aliases=()),
    LanguageInfo("bho", "Bhojpuri", "भोजपुरी", script="devanagari", popular=False, aliases=()),
    LanguageInfo("mai", "Maithili", "मैथिली", script="devanagari", popular=False, aliases=()),
    LanguageInfo("sa", "Sanskrit", "संस्कृतम्", script="devanagari", popular=False, aliases=()),
]

BY_CODE: dict[str, LanguageInfo] = {lang.code.lower(): lang for lang in LANGUAGES}
BY_CODE["iw"] = BY_CODE["he"]
BY_CODE["zh"] = BY_CODE["zh-cn"]
BY_CODE["zh-hans"] = BY_CODE["zh-cn"]
BY_CODE["zh-hant"] = BY_CODE["zh-tw"]
BY_CODE["jv"] = BY_CODE["jw"]
BY_CODE["fil"] = BY_CODE["tl"]
BY_CODE["nb"] = BY_CODE["no"]
BY_CODE["in"] = BY_CODE["id"]

# deep-translator's GoogleTranslator expects "iw" for Hebrew in some versions, "zh-CN"/"zh-TW" exact casing
GOOGLE_CODE_MAP: dict[str, str] = {
    "he": "iw",
    "zh-cn": "zh-CN",
    "zh-tw": "zh-TW",
    "zh": "zh-CN",
    "jv": "jw",
    "fil": "tl",
    "nb": "no",
}


def get_language(code: Optional[str]) -> Optional[LanguageInfo]:
    if not code:
        return None
    norm = code.strip().lower()
    if norm == "auto":
        return None
    return BY_CODE.get(norm)


def normalize_target_code(code: str) -> str:
    lang = get_language(code)
    if lang:
        return lang.code
    return code.strip()


def to_google_code(code: Optional[str]) -> str:
    if not code or code.strip().lower() == "auto":
        return "auto"
    norm = code.strip().lower()
    return GOOGLE_CODE_MAP.get(norm, code.strip())


def is_rtl(code: Optional[str]) -> bool:
    lang = get_language(code)
    return bool(lang and lang.rtl)


def get_script(code: Optional[str]) -> str:
    lang = get_language(code)
    return lang.script if lang else "latin"


def search_languages(query: str = "", popular_only: bool = False) -> list[dict]:
    q = (query or "").strip().lower()
    items = LANGUAGES if not popular_only else [l for l in LANGUAGES if l.popular]
    if not q:
        return [l.to_dict() for l in items]

    scored: list[tuple[int, LanguageInfo]] = []
    for lang in items:
        code_l = lang.code.lower()
        name_l = lang.name.lower()
        native_l = lang.native.lower()
        aliases_l = [a.lower() for a in lang.aliases]

        score = 999
        if code_l == q:
            score = 0
        elif name_l == q or native_l == q:
            score = 1
        elif name_l.startswith(q) or native_l.startswith(q) or code_l.startswith(q):
            score = 2
        elif any(a == q for a in aliases_l):
            score = 3
        elif any(a.startswith(q) for a in aliases_l):
            score = 4
        elif q in name_l or q in native_l or q in code_l:
            score = 5
        elif any(q in a for a in aliases_l):
            score = 6

        if score < 999:
            scored.append((score, lang))

    scored.sort(key=lambda pair: (pair[0], not pair[1].popular, pair[1].name))
    return [lang.to_dict() for _, lang in scored]
