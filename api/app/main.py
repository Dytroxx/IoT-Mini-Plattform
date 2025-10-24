from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import text
from .db import engine
from typing import Optional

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

class AnomalyResponse(BaseModel):
    id: str
    device_id: str
    ts: str
    anomaly_score: float
    features: dict
    severity: str  # "low", "medium", "high"
    sentiment_label: str  # "POSITIVE", "NEGATIVE", "NEUTRAL"
    sentiment_score: float

@app.get("/api/anomalies", response_model=list[AnomalyResponse])
def get_anomalies(
    limit: int = Query(50, ge=1, le=500),
    device_id: Optional[str] = None,
    severity: Optional[str] = None
):
    """
    Fetch anomalies with optional filtering.
    Query params:
    - limit: Max results (default 50)
    - device_id: Filter by specific device
    - severity: Filter by severity level (low/medium/high)
    """
    query = """
        SELECT 
            id::text,
            device_id,
            ts,
            anomaly_score,
            features,
            raw
        FROM anomalies
        WHERE 1=1
    """
    params = {"limit": limit}
    
    if device_id:
        query += " AND device_id = :device_id"
        params["device_id"] = device_id
    
    query += " ORDER BY ts DESC LIMIT :limit"
    
    with engine.connect() as c:
        rows = c.execute(text(query), params).mappings().all()
    
    # Add sentiment analysis (simple rule-based for demo)
    results = []
    for r in rows:
        score = float(r["anomaly_score"])
        
        # Determine severity based on anomaly score
        # Isolation Forest: -1 = anomaly, values closer to -1 are more anomalous
        if score < -0.6:
            severity_level = "high"
            sentiment = "NEGATIVE"
            sentiment_score = abs(score)
        elif score < -0.3:
            severity_level = "medium"
            sentiment = "NEUTRAL"
            sentiment_score = 0.5
        else:
            severity_level = "low"
            sentiment = "POSITIVE"
            sentiment_score = 1 - abs(score)
        
        results.append({
            "id": r["id"],
            "device_id": r["device_id"],
            "ts": r["ts"].isoformat(),
            "anomaly_score": score,
            "features": r["features"],
            "severity": severity_level,
            "sentiment_label": sentiment,
            "sentiment_score": min(sentiment_score, 1.0)
        })
    
    return results

@app.get("/api/anomalies/stats")
def get_anomaly_stats():
    """Get aggregated anomaly statistics"""
    query = text("""
        SELECT 
            COUNT(*) as total_anomalies,
            COUNT(DISTINCT device_id) as affected_devices,
            AVG(anomaly_score) as avg_score,
            MIN(ts) as first_detected,
            MAX(ts) as last_detected
        FROM anomalies
        WHERE ts > NOW() - INTERVAL '1 hour'
    """)
    
    with engine.connect() as c:
        row = c.execute(query).mappings().first()
    
    if not row or row["total_anomalies"] == 0:
        return {
            "total_anomalies": 0,
            "affected_devices": 0,
            "avg_score": 0,
            "first_detected": None,
            "last_detected": None
        }
    
    return {
        "total_anomalies": row["total_anomalies"],
        "affected_devices": row["affected_devices"],
        "avg_score": round(float(row["avg_score"]), 3),
        "first_detected": row["first_detected"].isoformat() if row["first_detected"] else None,
        "last_detected": row["last_detected"].isoformat() if row["last_detected"] else None
    }