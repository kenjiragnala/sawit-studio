import os, uuid, subprocess, threading, re
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.getenv("OUTPUT_DIR", str(ROOT / "output"))).resolve()
UPLOADS = Path(os.getenv("UPLOAD_DIR", str(ROOT / "uploads"))).resolve()
OUT.mkdir(parents=True, exist_ok=True)
UPLOADS.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="SAWIT Studio", version="0.3.2-render")
jobs = {}
lock = threading.Lock()
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

class StoryRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=1500)
    genre: str = "Petualangan"
    scenes: int = Field(default=5, ge=3, le=10)

class RenderRequest(BaseModel):
    prompt: str = Field(default="Dua sahabat bertemu di kebun sawit", max_length=1000)
    seconds: int = Field(default=12, ge=5, le=30)
    fps: int = Field(default=24, ge=12, le=30)
    width: int = Field(default=720, ge=360, le=1280)
    height: int = Field(default=1280, ge=360, le=1920)

def make_story(req):
    # Offline fallback: works without API keys or paid services.
    prompt = req.prompt.strip()
    beats = [
        ("Pembuka", f"Perkenalkan dunia cerita: {prompt}. Tampilkan lokasi, suasana, dan tokoh utama."),
        ("Pemicu", "Sebuah kejadian tak terduga mengubah keadaan. Tokoh utama menyadari ada tujuan yang harus dicapai."),
        ("Perjalanan", "Tokoh utama mencoba menyelesaikan masalah. Muncul tantangan dan pilihan yang tidak mudah."),
        ("Klimaks", "Konflik mencapai puncak. Tokoh utama mengambil keputusan penting dan menghadapi akibatnya."),
        ("Penutup", "Masalah menemukan penyelesaian. Akhiri dengan emosi yang kuat dan gambaran visual yang mudah diingat.")
    ]
    scenes = []
    for i in range(req.scenes):
        title, body = beats[i % len(beats)]
        scenes.append({"scene": i+1, "title": title, "description": body,
                       "visual": f"{prompt}. {body}",
                       "camera": ["wide shot", "medium shot", "tracking shot", "close-up", "wide ending"][i % 5],
                       "lighting": ["pagi lembut", "cahaya kontras", "golden hour", "dramatis", "hangat"][i % 5]})
    return {"title": prompt[:80], "genre": req.genre, "logline": f"Sebuah kisah {req.genre.lower()} tentang: {prompt}",
            "story": "\\n\\n".join(f"{i+1}. {s['title']} — {s['description']}" for i,s in enumerate(scenes)),
            "scenes": scenes, "engine": "offline-template"}

def run_render(job_id, req):
    script = Path(__file__).with_name("film.py")
    output = OUT / f"{job_id}.mp4"
    cmd = ["blender", "-b", "-t", "1", "-noaudio", "--python", str(script), "--",
           "--title", req.prompt[:100], "--seconds", str(req.seconds),
           "--fps", str(req.fps), "--width", str(req.width),
           "--height", str(req.height), "--output", str(output)]
    with lock: jobs[job_id] = {"status":"rendering", "progress_note":"Blender sedang merender scene 3D."}
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        if p.returncode != 0 or not output.exists():
            with lock: jobs[job_id] = {"status":"failed", "error":(p.stderr or p.stdout)[-4000:]}
        else:
            with lock: jobs[job_id] = {"status":"done", "file":output.name, "url":f"/files/{output.name}"}
    except Exception as e:
        with lock: jobs[job_id] = {"status":"failed", "error":str(e)}

def run_video_scene(job_id, source, title):
    script = Path(__file__).with_name("video_scene.py")
    blend = OUT / f"{job_id}.blend"
    cmd = ["blender", "-b", "-t", "1", "--python", str(script), "--", "--video", str(source),
           "--title", title[:100], "--output", str(blend)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if p.returncode != 0 or not blend.exists():
            with lock: jobs[job_id] = {"status":"failed", "error":(p.stderr or p.stdout)[-4000:]}
        else:
            with lock: jobs[job_id] = {"status":"done", "file":blend.name, "url":f"/files/{blend.name}",
                                       "note":"Scene berisi video sebagai video plate pada bidang 3D. Material, kamera, dan lampu dapat diedit; geometri 3D objek dalam video belum direkonstruksi."}
    except Exception as e:
        with lock: jobs[job_id] = {"status":"failed", "error":str(e)}

@app.get("/", response_class=HTMLResponse)
def home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")

@app.get("/health")
def health():
    try:
        blender = subprocess.run(["blender", "--version"], capture_output=True, text=True, timeout=10)
        available = blender.returncode == 0
        version = blender.stdout.splitlines()[0] if available and blender.stdout else None
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        available, version = False, None
    return {"app":"SAWIT Studio", "version":"0.3.2-render", "api":"ok",
            "blender_available": available, "blender_version": version}

@app.post("/story")
def story(req: StoryRequest):
    return make_story(req)

@app.post("/render", status_code=202)
def render(req: RenderRequest):
    job_id = uuid.uuid4().hex[:12]
    with lock: jobs[job_id] = {"status":"queued"}
    threading.Thread(target=run_render, args=(job_id,req), daemon=True).start()
    return {"job_id":job_id, "status_url":f"/jobs/{job_id}"}

@app.post("/upload")
async def upload_video(video: UploadFile = File(...)):
    allowed = {".mp4", ".mov", ".mkv", ".webm"}
    suffix = Path(video.filename or "").suffix.lower()
    if suffix not in allowed: raise HTTPException(400, "Format video harus MP4, MOV, MKV, atau WEBM.")
    limit = int(os.getenv("MAX_UPLOAD_MB", "200")) * 1024 * 1024
    name = f"{uuid.uuid4().hex}{suffix}"
    dest = UPLOADS / name
    size = 0
    try:
        with dest.open("wb") as f:
            while chunk := await video.read(1024 * 1024):
                size += len(chunk)
                if size > limit: raise HTTPException(413, f"Ukuran maksimum {limit//(1024*1024)} MB.")
                f.write(chunk)
    except Exception:
        dest.unlink(missing_ok=True)
        raise
    return {"upload_id":name, "filename":video.filename, "size":size}

@app.post("/video2blend", status_code=202)
def video_to_blend(upload_id: str, title: str = "Video ke Blender"):
    if not re.fullmatch(r"[a-f0-9]{32}\.(mp4|mov|mkv|webm)", upload_id):
        raise HTTPException(400, "ID upload tidak valid.")
    source = (UPLOADS / upload_id).resolve()
    if source.parent != UPLOADS or not source.is_file(): raise HTTPException(404, "Video tidak ditemukan.")
    job_id = uuid.uuid4().hex[:12]
    with lock: jobs[job_id] = {"status":"queued"}
    threading.Thread(target=run_video_scene, args=(job_id,source,title), daemon=True).start()
    return {"job_id":job_id, "status_url":f"/jobs/{job_id}"}

@app.get("/jobs/{job_id}")
def status(job_id: str):
    with lock: data = jobs.get(job_id)
    if data is None: raise HTTPException(404,"Job tidak ditemukan")
    return data

@app.get("/files/{filename}")
def file(filename: str):
    path = (OUT / Path(filename).name).resolve()
    if path.parent != OUT or not path.is_file(): raise HTTPException(404,"File tidak ditemukan")
    media = "video/mp4" if path.suffix == ".mp4" else "application/octet-stream"
    return FileResponse(path, media_type=media, filename=path.name)
