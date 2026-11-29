import os, time, threading
from datetime import datetime
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from openai import OpenAI

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./addvane.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
if DATABASE_URL.startswith("postgresql://") and "sslmode=" not in DATABASE_URL:
    DATABASE_URL += ("&" if "?" in DATABASE_URL else "?") + "sslmode=require"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
Session = sessionmaker(bind=engine)
Base = declarative_base()

class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    task = Column(Text, nullable=False)
    status = Column(String(30), default="queued")
    current_agent = Column(String(80), default="")
    result = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)

AGENTS = [
    ("NOVA", "Riset pasar dan ide produk", "Analisis kebutuhan pasar, tren, kompetitor, dan peluang produk digital."),
    ("PIXEL", "Produksi kreatif", "Buat konsep desain, struktur template Canva, arahan visual, dan aset konten."),
    ("ARTHUR", "Operasional dan kendali mutu", "Periksa kelengkapan, konsistensi, kualitas, dan susun rekomendasi perbaikan."),
    ("ATLAS", "Pemasaran dan pertumbuhan", "Buat strategi pemasaran, SEO, copywriting, dan kalender konten."),
    ("VICTOR", "Penjualan dan pendapatan", "Susun penawaran, strategi harga, funnel, dan optimasi konversi."),
    ("ELLA", "Layanan pelanggan", "Buat jawaban pelanggan, FAQ, penanganan keluhan, dan strategi retensi."),
]

app = FastAPI(title="ADDVANE Autonomous Starter")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
worker_started = False

class JobIn(BaseModel):
    task: str

def require_admin(token):
    expected = os.getenv("ADMIN_TOKEN", "")
    if not expected or token != expected:
        raise HTTPException(status_code=401, detail="Unauthorized: configure ADMIN_TOKEN")

def run_worker():
    while True:
        db = Session()
        try:
            job = db.query(Job).filter(Job.status == "queued").order_by(Job.id).first()
            if job:
                job.status = "processing"
                db.commit()
                try:
                    api_key = os.getenv("OPENAI_API_KEY")
                    if not api_key:
                        raise RuntimeError("OPENAI_API_KEY belum dikonfigurasi di environment server.")
                    client = OpenAI(api_key=api_key)
                    outputs = []
                    for name, role, instruction in AGENTS:
                        job.current_agent = name
                        db.commit()
                        prompt = (
                            f"Kamu adalah {name}, {role} di perusahaan produk digital ADDVANE. "
                            f"Tugas khusus: {instruction}\n\n"
                            f"Tugas utama: {job.task}\n"
                            "Berikan hasil praktis, terstruktur, dalam Bahasa Indonesia. "
                            "Jangan mengaku telah melakukan tindakan eksternal."
                        )
                        response = client.responses.create(
                            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
                            input=prompt
                        )
                        outputs.append(f"## {name} — {role}\n{response.output_text}")
                        job.result = "\n\n".join(outputs)
                        db.commit()
                    job.status = "completed"
                    job.current_agent = ""
                    db.commit()
                except Exception as e:
                    job.status = "failed"
                    job.result = (job.result or "") + f"\n\nKesalahan: {str(e)}"
                    db.commit()
        finally:
            db.close()
        time.sleep(20)

@app.on_event("startup")
def start_worker():
    global worker_started
    if not worker_started:
        threading.Thread(target=run_worker, daemon=True).start()
        worker_started = True

@app.get("/health")
def health():
    return {"ok": True, "service": "ADDVANE", "agents": len(AGENTS)}

@app.get("/agents")
def agents():
    return [{"name": n, "role": r, "mission": m} for n, r, m in AGENTS]

@app.post("/jobs")
def create_job(payload: JobIn, x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    if not payload.task.strip():
        raise HTTPException(status_code=400, detail="Task cannot be empty")
    db = Session()
    job = Job(task=payload.task.strip())
    db.add(job); db.commit(); db.refresh(job)
    result = {"id": job.id, "status": job.status}
    db.close()
    return result

@app.get("/jobs")
def list_jobs(x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    db = Session()
    rows = db.query(Job).order_by(Job.id.desc()).limit(50).all()
    result = [{"id": x.id, "task": x.task, "status": x.status, "current_agent": x.current_agent,
               "created_at": x.created_at.isoformat() if x.created_at else None} for x in rows]
    db.close()
    return result

@app.get("/jobs/{job_id}")
def get_job(job_id: int, x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    db = Session()
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        db.close()
        raise HTTPException(status_code=404, detail="Job not found")
    result = {"id": job.id, "task": job.task, "status": job.status, "current_agent": job.current_agent, "result": job.result}
    db.close()
    return result
