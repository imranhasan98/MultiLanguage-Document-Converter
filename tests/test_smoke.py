"""Automated smoke & layout-preservation verification tests for LinguaFlow v2."""
from __future__ import annotations

import io
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pymupdf as fitz
from docx import Document
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook
from pptx import Presentation
from pptx.util import Inches

from backend.main import app


def make_sample_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    # Draw a colored header banner and table gridlines to verify layout preservation
    page.draw_rect(fitz.Rect(40, 40, 555, 95), color=(0.2, 0.3, 0.8), fill=(0.2, 0.3, 0.8))
    page.insert_text((60, 75), "Annual Sales Report 2026", fontsize=20, color=(1, 1, 1))
    page.insert_text((45, 130), "Hello world. This document verifies layout preservation.", fontsize=12, color=(0.1, 0.1, 0.1))
    # Table rectangle
    page.draw_rect(fitz.Rect(45, 160, 540, 220), color=(0.3, 0.3, 0.3), width=1)
    page.draw_line((280, 160), (280, 220), color=(0.3, 0.3, 0.3), width=1)
    page.insert_text((55, 195), "Product Name", fontsize=11, color=(0, 0, 0))
    page.insert_text((290, 195), "Total Revenue: $12,500", fontsize=11, color=(0, 0, 0))
    out = doc.tobytes()
    doc.close()
    return out


def make_sample_docx() -> bytes:
    doc = Document()
    doc.add_heading("Project Overview", level=1)
    doc.add_paragraph("Welcome to LinguaFlow document translation studio.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Department"
    table.cell(0, 1).text = "Status"
    table.cell(1, 0).text = "Engineering"
    table.cell(1, 1).text = "Completed"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_sample_xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Sales"
    ws["A1"] = "Item"
    ws["B1"] = "Quantity"
    ws["C1"] = "Total"
    ws["A2"] = "Laptop Computer"
    ws["B2"] = 5
    ws["C2"] = "=B2*100"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_sample_pptx() -> bytes:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    tb = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(6), Inches(1.5))
    tb.text_frame.text = "Quarterly Business Review"
    tbl = slide.shapes.add_table(2, 2, Inches(1), Inches(3), Inches(5), Inches(1.2)).table
    tbl.cell(0, 0).text = "Metric"
    tbl.cell(0, 1).text = "Growth"
    tbl.cell(1, 0).text = "Users"
    tbl.cell(1, 1).text = "45%"
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def wait_for_job(client: TestClient, job_id: str, timeout: float = 45.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = client.get(f"/api/jobs/{job_id}")
        assert r.status_code == 200, r.text
        data = r.json()
        if data["status"] in ("completed", "failed"):
            return data
        time.sleep(0.3)
    raise TimeoutError(f"Job {job_id} did not finish within {timeout}s")


def main() -> None:
    client = TestClient(app)

    # 1. Health & UI
    r = client.get("/api/health")
    assert r.status_code == 200, r.text
    health = r.json()
    print("Health:", health)
    assert health["status"] == "ok"

    r_ui = client.get("/")
    assert r_ui.status_code == 200 and "LinguaFlow" in r_ui.text

    # 2. Searchable languages
    r_lang = client.get("/api/languages?q=bangla")
    assert r_lang.status_code == 200
    langs = r_lang.json()["languages"]
    assert any(l["code"] == "bn" for l in langs), f"Expected Bengali for 'bangla', got {langs}"

    # 3. Language detection (Bengali + English)
    r_det_bn = client.post("/api/detect-text", json={"text": "আমার সোনার বাংলা, আমি তোমায় ভালোবাসি।"})
    assert r_det_bn.status_code == 200
    assert r_det_bn.json()["detected"]["code"] == "bn", r_det_bn.json()

    r_det_en = client.post("/api/detect-text", json={"text": "This is a modern document translation system."})
    assert r_det_en.status_code == 200
    assert r_det_en.json()["detected"]["code"] == "en", r_det_en.json()

    # 4. Inspect & translate multiple formats to Bengali (bn) and verify output structure!
    cases = [
        ("sample.txt", b"Hello world!\nGood morning everyone.", "text/plain"),
        ("sample.json", json.dumps({"title": "Welcome Home", "count": 42, "ok": True}).encode("utf-8"), "application/json"),
        ("sample.html", b"<!doctype html><html><body><h1>Hello Friend</h1><p class='note'>Welcome back.</p></body></html>", "text/html"),
        ("sample.csv", "Name,Description\nBook,A good story\n".encode("utf-8"), "text/csv"),
        ("sample.srt", "1\n00:00:01,000 --> 00:00:03,000\nHello everyone!\n".encode("utf-8"), "text/plain"),
        ("sample.docx", make_sample_docx(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ("sample.xlsx", make_sample_xlsx(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        ("sample.pptx", make_sample_pptx(), "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
        ("sample.pdf", make_sample_pdf(), "application/pdf"),
    ]

    for fname, content, mime in cases:
        ri = client.post("/api/inspect", files={"file": (fname, content, mime)})
        assert ri.status_code == 200, f"inspect {fname} failed: {ri.text}"
        info = ri.json()
        print(f"Inspected {fname}: detected={info['detected']['code']} ({info['detected']['confidence']})")

        rt = client.post(
            "/api/translate",
            data={"file_id": info["file_id"], "target": "bn", "source": "auto", "preserve_layout": "true"},
        )
        assert rt.status_code == 202, f"translate {fname} failed: {rt.text}"
        job = wait_for_job(client, rt.json()["job_id"])
        assert job["status"] == "completed", f"job {fname} failed: {job}"

        rd = client.get(job["download_url"])
        assert rd.status_code == 200
        out_bytes = rd.content
        assert len(out_bytes) > 0
        print(f"  -> Downloaded {job['output_name']} ({len(out_bytes)} bytes, stats={job['stats']})")

        # Format-specific preservation assertions
        if fname.endswith(".xlsx"):
            wb = load_workbook(io.BytesIO(out_bytes))
            ws = wb.active
            assert ws["C2"].value == "=B2*100", f"Formula broken: {ws['C2'].value}"
            assert ws["B2"].value == 5
        elif fname.endswith(".json"):
            obj = json.loads(out_bytes.decode("utf-8"))
            assert obj["count"] == 42 and obj["ok"] is True
            assert "title" in obj
        elif fname.endswith(".html"):
            html = out_bytes.decode("utf-8")
            assert "class=\"note\"" in html or "class='note'" in html
            assert 'lang="bn"' in html
        elif fname.endswith(".srt"):
            srt = out_bytes.decode("utf-8")
            assert "00:00:01,000 --> 00:00:03,000" in srt
        elif fname.endswith(".docx"):
            d = Document(io.BytesIO(out_bytes))
            assert len(d.tables) == 1
        elif fname.endswith(".pptx"):
            p = Presentation(io.BytesIO(out_bytes))
            assert len(p.slides) == 1
        elif fname.endswith(".pdf"):
            pdf = fitz.open(stream=out_bytes, filetype="pdf")
            assert len(pdf) == 1
            drawings = pdf[0].get_drawings()
            assert len(drawings) >= 2, "Expected PDF header/table vector drawings to be preserved!"
            pdf.close()

    print("\nALL SMOKE TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
