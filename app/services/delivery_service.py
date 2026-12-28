import json, time, uuid
from datetime import datetime, timezone
import httpx
from ..database import transaction
from ..config import MAX_ATTEMPTS, BASE_BACKOFF_SECONDS, MAX_BACKOFF_SECONDS
from ..core.retry import backoff_delay
from ..core.triage import classify_failure
from ..core.redaction import safe_snippet

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def deliver_one(delivery_id: str):
    with transaction() as conn:
        row = conn.execute("""SELECT d.*, e.payload FROM deliveries d
            JOIN events e ON e.id=d.event_id WHERE d.id=?""", (delivery_id,)).fetchone()
        if not row or row["status"] not in ("queued", "retry_wait"):
            return
        if row["next_attempt_at"] and row["next_attempt_at"] > time.time():
            return
        attempt_no = row["attempts"] + 1
        conn.execute("UPDATE deliveries SET status='delivering', attempts=?, updated_at=? WHERE id=?",
                     (attempt_no, now_iso(), delivery_id))
        target, payload = row["target_url"], row["payload"]

    start = time.perf_counter()
    status_code, error, snippet = None, None, ""
    try:
        with httpx.Client(timeout=2.0, follow_redirects=False) as client:
            response = client.post(target, content=payload,
                headers={"content-type": "application/json", "x-hookguard-delivery": delivery_id})
            status_code = response.status_code
            snippet = safe_snippet(response.text)
            if not 200 <= status_code < 300:
                error = f"HTTP {status_code}"
    except httpx.TimeoutException:
        error = "Request timeout"
    except Exception as exc:
        error = f"Network error: {type(exc).__name__}"

    latency = (time.perf_counter() - start) * 1000
    category = classify_failure(status_code, error)
    with transaction() as conn:
        current = conn.execute("SELECT * FROM deliveries WHERE id=?", (delivery_id,)).fetchone()
        if not current:
            return
        if error is None:
            new_status, next_at = "delivered", None
        elif attempt_no >= current["max_attempts"]:
            new_status, next_at = "dead_letter", None
        else:
            new_status = "retry_wait"
            next_at = time.time() + backoff_delay(attempt_no, BASE_BACKOFF_SECONDS, MAX_BACKOFF_SECONDS)
        conn.execute("""INSERT INTO delivery_attempts
            (id,delivery_id,attempt_number,status_code,latency_ms,error_category,error_snippet,attempted_at)
            VALUES (?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()), delivery_id, attempt_no, status_code, latency, category if error else None,
             safe_snippet(error or snippet), now_iso()))
        conn.execute("""UPDATE deliveries SET status=?, next_attempt_at=?, last_status_code=?,
            latency_ms=?, last_error=?, updated_at=? WHERE id=?""",
            (new_status, next_at, status_code, latency, safe_snippet(error or "") if error else None,
             now_iso(), delivery_id))

def process_due(limit=20):
    with transaction() as conn:
        rows = conn.execute("""SELECT id FROM deliveries
            WHERE status IN ('queued','retry_wait')
            AND (next_attempt_at IS NULL OR next_attempt_at<=?)
            ORDER BY created_at LIMIT ?""", (time.time(), limit)).fetchall()
    for row in rows:
        deliver_one(row["id"])
