import io, os, re, csv, json
from flask import Flask, render_template, request, send_file, jsonify
from werkzeug.utils import secure_filename
from deep_translator import GoogleTranslator
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
import fitz

app=Flask(__name__)
app.config["MAX_CONTENT_LENGTH"]=40*1024*1024
ALLOWED={".pdf",".docx",".xlsx",".xlsm",".pptx",".txt",".csv",".html",".htm"}
LANGUAGES=[
("Afrikaans","af"),("Albanian","sq"),("Arabic","ar"),("Armenian","hy"),("Azerbaijani","az"),
("Basque","eu"),("Bengali / Bangla","bn"),("Bosnian","bs"),("Bulgarian","bg"),("Catalan","ca"),
("Chinese (Simplified)","zh-CN"),("Chinese (Traditional)","zh-TW"),("Croatian","hr"),("Czech","cs"),
("Danish","da"),("Dutch","nl"),("English","en"),("Estonian","et"),("Filipino","tl"),("Finnish","fi"),
("French","fr"),("Galician","gl"),("Georgian","ka"),("German","de"),("Greek","el"),("Gujarati","gu"),
("Haitian Creole","ht"),("Hebrew","iw"),("Hindi","hi"),("Hungarian","hu"),("Icelandic","is"),
("Indonesian","id"),("Irish","ga"),("Italian","it"),("Japanese","ja"),("Kannada","kn"),("Kazakh","kk"),
("Khmer","km"),("Korean","ko"),("Lao","lo"),("Latvian","lv"),("Lithuanian","lt"),("Macedonian","mk"),
("Malay","ms"),("Malayalam","ml"),("Maltese","mt"),("Marathi","mr"),("Mongolian","mn"),("Myanmar","my"),
("Nepali","ne"),("Norwegian","no"),("Pashto","ps"),("Persian","fa"),("Polish","pl"),("Portuguese","pt"),
("Punjabi","pa"),("Romanian","ro"),("Russian","ru"),("Serbian","sr"),("Sinhala","si"),("Slovak","sk"),
("Slovenian","sl"),("Somali","so"),("Spanish","es"),("Swahili","sw"),("Swedish","sv"),("Tamil","ta"),
("Telugu","te"),("Thai","th"),("Turkish","tr"),("Ukrainian","uk"),("Urdu","ur"),("Uzbek","uz"),
("Vietnamese","vi"),("Welsh","cy"),("Yiddish","yi"),("Zulu","zu")]
def translate(text,target):
    if not text or not str(text).strip(): return text
    text=str(text)
    # Split large text into sentence-ish chunks within service limits.
    pieces=re.split(r'(?<=[.!?。！？])\s+',text)
    out=[]
    for piece in pieces:
        if not piece.strip(): out.append(piece); continue
        try: out.append(GoogleTranslator(source="auto",target=target).translate(piece) or piece)
        except Exception: out.append(piece)
    return "".join(out)
def process_docx(data,target):
    doc=Document(io.BytesIO(data))
    def ptrans(p):
        for r in p.runs:
            if r.text.strip(): r.text=translate(r.text,target)
    for p in doc.paragraphs:ptrans(p)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:ptrans(p)
    for s in doc.sections:
        for p in list(s.header.paragraphs)+list(s.footer.paragraphs):ptrans(p)
    out=io.BytesIO();doc.save(out);return out.getvalue()
def process_excel(data,target):
    wb=load_workbook(io.BytesIO(data))
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value,str) and c.value.strip() and not c.value.startswith("="):
                    c.value=translate(c.value,target)
    out=io.BytesIO();wb.save(out);return out.getvalue()
def process_pptx(data,target):
    prs=Presentation(io.BytesIO(data))
    for slide in prs.slides:
        for sh in slide.shapes:
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if r.text.strip():r.text=translate(r.text,target)
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                if r.text.strip():r.text=translate(r.text,target)
    out=io.BytesIO();prs.save(out);return out.getvalue()
def process_pdf(data,target):
    src=fitz.open(stream=data,filetype="pdf"); out=fitz.open()
    # Extract and translate page content into a clean, readable translated PDF.
    # This avoids pretending that arbitrary original layouts can be perfectly retained.
    for page in src:
        text=page.get_text("text")
        translated=translate(text,target)
        new=out.new_page(width=page.rect.width,height=page.rect.height)
        margin=42; box=fitz.Rect(margin,margin,page.rect.width-margin,page.rect.height-margin)
        new.insert_textbox(box,translated,fontsize=10,fontname="helv",lineheight=1.25)
    result=out.tobytes();src.close();out.close();return result
@app.get("/")
def home():return render_template("index.html",languages=LANGUAGES)
@app.post("/api/translate")
def api_translate():
    f=request.files.get("file");target=request.form.get("target","").strip()
    if not f:return jsonify(error="Please upload a document."),400
    name=secure_filename(f.filename);ext=os.path.splitext(name)[1].lower()
    if ext not in ALLOWED:return jsonify(error="Unsupported file type."),415
    if not target:return jsonify(error="Choose a target language."),400
    data=f.read()
    try:
        if ext==".docx":result=process_docx(data,target)
        elif ext in (".xlsx",".xlsm"):result=process_excel(data,target)
        elif ext==".pptx":result=process_pptx(data,target)
        elif ext==".pdf":result=process_pdf(data,target)
        elif ext in (".txt",".html",".htm"):result=translate(data.decode("utf-8-sig"),target).encode("utf-8")
        elif ext==".csv":
            text=data.decode("utf-8-sig"); rows=list(csv.reader(io.StringIO(text)))
            translated=[[translate(v,target) if v.strip() else v for v in row] for row in rows]
            buf=io.StringIO();csv.writer(buf).writerows(translated);result=buf.getvalue().encode("utf-8-sig")
        else:return jsonify(error="Unsupported format"),415
        outname=os.path.splitext(name)[0]+"_"+target+ext
        mimetype="application/octet-stream"
        return send_file(io.BytesIO(result),as_attachment=True,download_name=outname,mimetype=mimetype)
    except Exception as e:return jsonify(error="Translation failed: "+str(e)[:300]),500
@app.get("/api/languages")
def languages():return jsonify([{"name":n,"code":c} for n,c in LANGUAGES])
if __name__=="__main__":app.run(host="127.0.0.1",port=5000,debug=True)
