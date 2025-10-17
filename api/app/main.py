from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import text
from .db import engine

app = FastAPI(title="IoT API")

# CORS middleware to allow browser requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/healthz")
def healthz():
    with engine.connect() as c:
        c.execute(text("select 1"))
    return {"ok": True}

class ReadingIn(BaseModel):
    device_id: str
    ts: str
    temperature: float
    humidity: float
    status: str | None = None
    raw: dict | None = None

@app.get("/api/readings")
def list_readings(device_id: str | None = None, limit: int = 50):
    q = "select device_id, ts, temperature, humidity, status from readings"
    if device_id:
        q += " where device_id=:did"
    q += " order by ts desc limit :lim"
    with engine.connect() as c:
        rows = c.execute(text(q), {"did": device_id, "lim": limit}).mappings().all()
    return rows

@app.post("/api/readings")
def add_reading(r: ReadingIn):
    import json
    with engine.begin() as c:
        c.execute(text("""
            insert into devices (device_id, name)
            values (:did, :did) on conflict (device_id) do nothing
        """), {"did": r.device_id})
        c.execute(text("""
            insert into readings (device_id, ts, temperature, humidity, status, raw)
            values (:did, :ts, :t, :h, :s, cast(:raw as jsonb))
        """), {"did": r.device_id, "ts": r.ts, "t": r.temperature, "h": r.humidity,
               "s": r.status, "raw": json.dumps(r.raw or {})})
    return {"stored": True}