import json, uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Request, HTTPException
from ..config import WEBHOOK_SECRET, TIMESTAMP_TOLERANCE_SECONDS, MAX_ATTEMPTS
from ..database import transaction
from ..core.security import verify_signature
from ..core.redaction import redact_headers
from ..core.idempotency import make_event_key
from ..schemas.api import IngestResponse

router = APIRouter()

@router.post("/api/webhooks")
async def ingest(request: Request):
    body = await request.body()
    timestamp = request.headers.get("x-hookguard-timestamp", "")
    signature = request.headers.get("x-hookguard-signature", "")
    valid, reason = verify_signature(body, timestamp, signature, WEBHOOK_SECRET,
                                     TIMESTAMP_TOLERANCE_SECONDS)
    if not valid:
        code = 400 if reason in ("missing_or_invalid_timestamp", "timestamp_outside_tolerance") else 401
        raise HTTPException(code, detail={"reason": reason})
    try:
        payload = json.loads(body)
        if not isinstance(payload, dict):
            raise ValueError("JSON root must be an object")
        event_type = payload.get("type")
        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("type must be a non-empty string")
    except Exception as exc:
        raise HTTPException(400, detail={"reason": "malformed_payload", "message": str(exc)[:160]})
    event_key = make_event_key(request.headers.get("idempotency-key") or request.headers.get("x-event-id"), body)
    event_id, delivery_id = str(uuid.uuid4()), str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    target = request.headers.get("x-hookguard-target", str(request.base_url).rstrip("/") + "/mock/receive")
    with transaction() as conn:
        existing = conn.execute("SELECT id FROM events WHERE event_key=?", (event_key,)).fetchone()
        if existing:
            prior = conn.execute("SELECT id FROM deliveries WHERE event_id=? ORDER BY created_at LIMIT 1",
                                 (existing["id"],)).fetchone()
            return IngestResponse(event_id=existing["id"], delivery_id=prior["id"] if prior else None,
                                  duplicate=True, status="duplicate")
        conn.execute("""INSERT INTO events VALUES (?,?,?,?,?,?,?)""",
            (event_id, event_key, event_type, json.dumps(payload, separators=(",", ":")),
             json.dumps(redact_headers(dict(request.headers))), 1, now))
        conn.execute("""INSERT INTO deliveries
            (id,event_id,target_url,status,attempts,max_attempts,next_attempt_at,created_at,updated_at)
            VALUES (?,?,?,'queued',0,?,NULL,?,?)""",
            (delivery_id, event_id, target, MAX_ATTEMPTS, now, now))
    return IngestResponse(event_id=event_id, delivery_id=delivery_id, duplicate=False, status="queued")
