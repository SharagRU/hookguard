import secrets
from fastapi import APIRouter, Header, HTTPException
from ..config import CRON_SECRET
from ..services.delivery_service import process_due

router = APIRouter()

@router.get("/api/cron/process")
def process_scheduled_deliveries(authorization: str | None = Header(default=None)):
    """Advance a small batch of due deliveries from Vercel Cron."""
    expected = f"Bearer {CRON_SECRET}"
    if not CRON_SECRET or not secrets.compare_digest(authorization or "", expected):
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Keep this small for Hobby function execution limits.
    process_due(limit=3)
    return {"ok": True, "processed_batch": 3}
