import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .database import init_db
from .config import WORKER_ENABLED, WORKER_POLL_SECONDS
from .services.delivery_service import process_due
from .api import webhooks, deliveries, replay, fixtures, scheduler
from .services import mock_receiver

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    stop_event = threading.Event()
    worker = None

    if WORKER_ENABLED:
        def loop():
            while not stop_event.is_set():
                try:
                    process_due()
                except Exception:
                    # Keep local demo worker alive if one delivery fails unexpectedly.
                    pass
                stop_event.wait(WORKER_POLL_SECONDS)

        worker = threading.Thread(target=loop, daemon=True, name="hookguard-worker")
        worker.start()

    yield

    stop_event.set()
    if worker:
        worker.join(timeout=2)

app = FastAPI(
    title="HookGuard",
    version="1.1.0",
    description="Webhook ingestion, delivery, retry, DLQ and replay sandbox",
    lifespan=lifespan,
)
app.include_router(webhooks.router)
app.include_router(deliveries.router)
app.include_router(replay.router)
app.include_router(fixtures.router)
app.include_router(mock_receiver.router)
app.include_router(scheduler.router)

@app.get("/health")
def health():
    from .config import DATABASE_URL
    return {
        "status": "ok",
        "service": "hookguard",
        "database": "postgres" if DATABASE_URL else "sqlite",
    }

@app.get("/")
def index():
    return FileResponse(
        Path(__file__).resolve().parent.parent / "frontend" / "index.html"
    )

app.mount(
    "/static",
    StaticFiles(directory=str(Path(__file__).resolve().parent.parent / "frontend")),
    name="static",
)
