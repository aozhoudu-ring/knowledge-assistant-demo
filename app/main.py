from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Enterprise R&D Knowledge Assistant Demo", version="0.0.1")

@app.get("/healthz")
def healthz():
    return {"ok": True, "ts": datetime.now(timezone.utc).isoformat()}

# mount 放最后，避免吞掉 /healthz
app.mount("/", StaticFiles(directory="static", html=True), name="static")
