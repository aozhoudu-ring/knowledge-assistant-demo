from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Enterprise R&D Knowledge Assistant Demo", version="0.0.1")
from fastapi import HTTPException, Query
from .db import fetch_all, fetch_one
from .metrics_sql import METRICS

@app.get("/db/healthz")
def db_healthz():
    row = fetch_one("SELECT 1 AS ok", {})
    return {"ok": bool(row and row.get("ok") == 1)}

@app.get("/metrics")
def metrics(
    metric_key: str = Query(...),
    days: int = Query(7, ge=1, le=90),
):
    if metric_key not in METRICS:
        raise HTTPException(status_code=400, detail=f"unknown metric_key: {metric_key}")
    rows = fetch_all(METRICS[metric_key], {"days": days})
    return {"metric_key": metric_key, "params": {"days": days}, "data": rows}


@app.get("/healthz")
def healthz():
    return {"ok": True, "ts": datetime.now(timezone.utc).isoformat()}

# mount 放最后，避免吞掉 /healthz
app.mount("/", StaticFiles(directory="static", html=True), name="static")
