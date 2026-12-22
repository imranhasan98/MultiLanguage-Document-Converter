# LinguaFlow — Universal Document Translator

A completely fresh project, not copied from the previous converter's UI or source code. Only the general document file-type requirement is retained.

## Features
- New responsive web interface
- Search/filter language by name or code; 70+ language options
- Automatic source-language detection via translation service
- Upload and translate PDF, DOCX, XLSX/XLSM, PPTX, TXT, CSV, HTML
- Output keeps the same file extension and gets a translated filename
- Excel formulas are skipped; workbook/sheet structure and formatting are retained as far as libraries allow

## Run locally (Windows)
1. Install Python 3.10 or later.
2. Extract this ZIP to a folder.
3. Open PowerShell in that folder and run:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   py app.py
   ```
4. Open http://127.0.0.1:5000

## Supported formats and limitations
- PDF: text-based PDFs only. This version translates extracted page text and creates a clean translated PDF; it does not preserve the original page artwork/layout. Scanned/image-only PDFs need OCR, not included yet.
- DOCX: paragraphs, tables, headers and footers. Complex text styling can shift because translated text lengths vary.
- XLSX/XLSM: cell text; formulas are left unchanged. Charts, macros, and embedded objects are not translated; macros may not survive openpyxl editing perfectly.
- PPTX: text in shapes and tables; design is retained approximately, but overflow may occur.
- TXT, HTML and CSV: text translation; CSV cell values processed individually.
- Legacy .doc/.xls and images are not supported in this build.

## Translation engine
Uses Deep Translator's Google Translate wrapper and requires internet access. Translation is performed by a third-party online service. Do not upload confidential files unless your organization's privacy policy permits it.

## API
`POST /api/translate` with multipart fields `file` and `target` (language code).
`GET /api/languages` returns supported language names and codes.
