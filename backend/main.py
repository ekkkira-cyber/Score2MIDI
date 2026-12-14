import os, uuid, shutil, subprocess, tempfile
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

DATA = Path(os.getenv("DATA_DIR", "/tmp/score2midi"))
DATA.mkdir(parents=True, exist_ok=True)
MAX_BYTES = 20 * 1024 * 1024
MAX_PAGES = 30

app = FastAPI(title="Score2MIDI API", version="0.1.0")
origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins != ["*"] else ["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.mount("/files", StaticFiles(directory=str(DATA)), name="files")

@app.get("/health")
def health():
    return {"status": "ok", "omr": "Audiveris", "version": "prototype"}

def run(cmd, cwd=None, timeout=900):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "乐谱识别超时。请尝试减少页数或使用更清晰的 PDF。")
    if p.returncode != 0:
        detail = (p.stderr or p.stdout or "转换程序执行失败")[-2500:]
        raise HTTPException(500, f"转换引擎错误：{detail}")
    return p

@app.post("/convert")
async def convert(file: UploadFile = File(...)):
    name = (file.filename or "").lower()
    if not name.endswith(".pdf") or file.content_type not in ("application/pdf", "application/octet-stream", None):
        raise HTTPException(400, "请上传 PDF 文件。")
    job_id = uuid.uuid4().hex
    job_dir = DATA / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = job_dir / "input.pdf"
    size = 0
    try:
        with pdf_path.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, "PDF 超过 20 MB 限制。")
                out.write(chunk)

        # Validate page count using pdfinfo (provided by poppler-utils).
        info = run(["pdfinfo", str(pdf_path)], timeout=30).stdout
        pages_line = next((x for x in info.splitlines() if x.lower().startswith("pages:")), None)
        pages = int(pages_line.split(":")[1].strip()) if pages_line else 0
        if pages < 1:
            raise HTTPException(400, "无法读取 PDF 页数，请检查文件是否损坏或加密。")
        if pages > MAX_PAGES:
            raise HTTPException(413, f"最多支持 {MAX_PAGES} 页，当前文件 {pages} 页。")

        # Audiveris batch export; exact CLI/output behavior must be verified against pinned image version.
        out_dir = job_dir / "omr"
        out_dir.mkdir()
        run(["/opt/audiveris/bin/Audiveris", "-batch", "-export", "-output", str(out_dir), str(pdf_path)], timeout=900)

        xmls = list(out_dir.rglob("*.mxl")) + list(out_dir.rglob("*.musicxml")) + list(out_dir.rglob("*.xml"))
        if not xmls:
            raise HTTPException(500, "Audiveris 未生成 MusicXML。请查看服务日志并确认识别引擎版本与参数。")
        musicxml = job_dir / "score.musicxml"
        source = xmls[0]
        if source.suffix.lower() == ".mxl":
            # MXL is a ZIP container; unpack its root MusicXML.
            import zipfile
            with zipfile.ZipFile(source) as z:
                candidates = [n for n in z.namelist() if n.lower().endswith((".xml", ".musicxml")) and "meta-inf" not in n.lower()]
                if not candidates:
                    raise HTTPException(500, "识别结果 MXL 内没有 MusicXML。")
                musicxml.write_bytes(z.read(candidates[0]))
        else:
            shutil.copyfile(source, musicxml)

        midi = job_dir / "score.mid"
        # music21 reads MusicXML and writes a standard MIDI file.
        try:
            from music21 import converter
            score = converter.parse(str(musicxml))
            score.write("midi", fp=str(midi))
        except Exception as exc:
            raise HTTPException(500, f"MusicXML 已生成，但 MIDI 转换失败：{str(exc)}")
        if not midi.exists() or midi.stat().st_size == 0:
            raise HTTPException(500, "MIDI 文件未成功生成。")

        return {
            "job_id": job_id,
            "midi_url": f"/files/{job_id}/score.mid",
            "musicxml_url": f"/files/{job_id}/score.musicxml",
            "warnings": ["请核对识别结果：OMR 可能遗漏或误判音符、节奏、连线和声部。"]
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(500, f"处理失败：{str(exc)}")
    finally:
        await file.close()
