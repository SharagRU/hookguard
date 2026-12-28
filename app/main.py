import threading, time
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from .database import init_db
from .config import WORKER_ENABLED, WORKER_POLL_SECONDS
from .services.delivery_service import process_due
from .api import webhooks, deliveries, replay, fixtures
from .services import mock_receiver

app = FastAPI(title="HookGuard", version="1.0.0",
              description="Webhook ingestion, delivery, retry, DLQ and replay sandbox")
app.include_router(webhooks.router)
app.include_router(deliveries.router)
app.include_router(replay.router)
app.include_router(fixtures.router)
app.include_router(mock_receiver.router)

@app.on_event("startup")
def startup():
    init_db()
    if WORKER_ENABLED:
        def loop():
            while True:
                try: process_due()
                except Exception: pass
                time.sleep(WORKER_POLL_SECONDS)
        threading.Thread(target=loop, daemon=True, name="hookguard-worker").start()

@app.get("/health")
def health():
    return {"status":"ok","service":"hookguard"}

@app.get("/")
def index():
    return FileResponse(Path(__file__).resolve().parent.parent / "frontend" / "index.html")

app.mount("/static", StaticFiles(directory=str(Path(__file__).resolve().parent.parent / "frontend")), name="static")
