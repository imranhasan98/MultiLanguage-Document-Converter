# LinguaFlow v2.0 — Universal Document Translator

A completely rebuilt, modern, **layout-preserving** multilingual document translator with a **FastAPI** backend, **REST API**, brand-new responsive **UI/UX**, and **one-click Windows setup**.

---

## প্রধান ফিচারসমূহ (Key Features)

- **আধুনিক UI/UX ডিজাইন**: Light/Dark theme, English/বাংলা UI toggle, Drag-and-Drop upload, Document Inspector, live progress bar, history drawer ও toast notifications।
- **একাধিক ডকুমেন্ট সাপোর্ট**: `PDF`, `DOCX`, `XLSX`, `XLSM`, `PPTX`, `HTML`, `HTM`, `CSV`, `TSV`, `JSON`, `MD`, `SRT`, `TXT` (LibreOffice ইনস্টল থাকলে legacy `.doc`, `.xls`, `.ppt` ও অটো কনভার্ট হয়)।
- **Searchable Language Input Box**: ইংরেজি নাম (`Bengali`, `French`), নিজস্ব ভাষা (`বাংলা`, `العربية`, `日本語`), alias (`Bangla`), অথবা ISO কোড (`bn`, `fr`, `ja`) লিখে ১০০+ ভাষা থেকে মুহূর্তেই সার্চ করুন।
- **Source Language অটো ডিটেকশন ও Select অপশন**: ডকুমেন্ট আপলোড করলেই স্বয়ংক্রিয়ভাবে ভাষা ও confidence শনাক্ত করে এবং চাইলে ম্যানুয়ালি override করার সুযোগ দেয়।
- **ফরম্যাট ও লেআউট অক্ষুণ্ণ রাখা**:
  - **PDF**: In-place redaction + text re-rendering — ছবি, টেবিল বর্ডার, ভেক্টর গ্রাফিক্স ও ব্যাকগ্রাউন্ড অক্ষুণ্ণ থাকে; Windows-এর `Nirmala.ttf` ব্যবহার করে বাংলা ও Indic ফন্ট সুন্দরভাবে রেন্ডার করে।
  - **DOCX**: প্যারাগ্রাফ, টেবিল (nested সহ), হেডার/ফুটার, টেক্সট বক্স, ছবি এবং স্টাইল অক্ষুণ্ণ রাখে।
  - **XLSX / XLSM**: সব ফর্মুলা (`=...`), স্টাইল, বর্ডার, merged cells, চার্ট, ছবি এবং macro (`keep_vba`) সংরক্ষণ করে; প্রয়োজনে শিট ট্যাব নামও অনুবাদ করা যায়।
  - **PPTX**: স্লাইড লেআউট, ব্যাকগ্রাউন্ড, ছবি, শেপ, গ্রুপড শেপ, টেবিল, চার্ট টাইটেল ও স্পিকার নোটস সংরক্ষণ করে।
  - **HTML / JSON / CSV / TSV / MD / SRT / TXT**: ট্যাগ, CSS/JS, JSON keys, Markdown code blocks ও SRT timestamps অক্ষুণ্ণ রেখে শুধুমাত্র মূল টেক্সট অনুবাদ করে।
- **একই ফাইল ফরম্যাটে Download**: অনুবাদ শেষে মূল এক্সটেনশনেই (যেমন `report.pdf` → `report_bn.pdf`) ডাউনলোড হয়।
- **সম্পূর্ণ নতুন Backend & API**: FastAPI + batched/cached concurrent translation engine + live job tracking + Swagger UI (`/docs`)।

---

## Windows-এ সহজ Setup (Easy Windows Setup)

### পদ্ধতি ১: Double-Click (সবচেয়ে সহজ)
1. প্রজেক্ট ফোল্ডারে **`setup.bat`** ফাইলে double-click করুন (প্রথমবার `.venv` তৈরি করে সব প্যাকেজ ইনস্টল করবে)।
2. এরপর **`run.bat`** ফাইলে double-click করুন — সার্ভার চালু হয়ে স্বয়ংক্রিয়ভাবে ব্রাউজারে `http://127.0.0.1:8000` খুলে যাবে।

### পদ্ধতি ২: PowerShell
```powershell
.\setup.ps1
.\run.ps1
```

### পদ্ধতি ৩: Manual
```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

> **নোট:** Python 3.10+ না থাকলে PowerShell-এ `winget install Python.Python.3.12` রান করে সহজেই ইনস্টল করতে পারেন।

---

## Project Structure

```text
LinguaFlow-Fresh-Document-Translator/
├── backend/
│   ├── main.py              # FastAPI app & REST API endpoints
│   ├── config.py            # Paths, limits & environment settings
│   ├── languages.py         # 100+ languages with native names & aliases
│   ├── detector.py          # Script analysis + langdetect auto-detection
│   ├── translator.py        # Batched, cached, concurrent translation engine
│   ├── fonts.py             # Unicode font resolver (Nirmala/Bengali, CJK, Arabic)
│   ├── jobs.py              # Background job queue, progress & auto-cleanup
│   ├── utils.py             # Safe Unicode filenames, MIME, LibreOffice hook
│   └── processors/          # PDF, DOCX, XLSX, PPTX, HTML, CSV, JSON, MD, SRT, TXT
├── frontend/
│   ├── index.html           # Modern SPA interface
│   ├── css/styles.css       # Light/dark design system
│   └── js/                  # api.js, language-picker.js, app.js
├── tests/
│   └── test_smoke.py        # End-to-end automated verification
├── setup.bat / run.bat      # Double-click Windows setup & launcher
├── setup.ps1 / run.ps1      # PowerShell setup & launcher
└── requirements.txt
```

---

## REST API Endpoints

Open **`http://127.0.0.1:8000/docs`** for full interactive Swagger documentation.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check, font detection & LibreOffice status |
| `GET` | `/api/languages?q=` | Search 100+ languages by name, native script, alias or code |
| `POST` | `/api/inspect` | Upload file → inspect metadata & auto-detect source language |
| `POST` | `/api/detect-language` | Detect language from raw text or uploaded file |
| `POST` | `/api/detect-text` | Detect language from JSON `{ "text": "..." }` |
| `POST` | `/api/translate-text` | Instant preview text translation |
| `POST` | `/api/translate` | Start background translation job (`file` or `file_id`, `target`, `source`) |
| `GET` | `/api/jobs` | List recent translation jobs |
| `GET` | `/api/jobs/{job_id}` | Poll live job progress & metadata |
| `DELETE` | `/api/jobs/{job_id}` | Delete a job and its output file |
| `GET` | `/api/download/{job_id}` | Download translated file in its original extension |

---

## Notes & Privacy

- Default translation uses Google Translate via `deep-translator` (requires internet access, no API key needed). Do not upload confidential documents unless permitted by your organization's policy.
- Scanned/image-only PDFs contain no selectable text and require OCR to translate.
