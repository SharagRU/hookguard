import uuid, os
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from ..database import transaction
from ..schemas.api import ReplayRequest
from ..services.delivery_service import deliver_one

router = APIRouter()

@router.post("/api/deliveries/{delivery_id}/replay")
def replay(delivery_id: str, body: ReplayRequest):
    now = datetime.now(timezone.utc).isoformat()
    with transaction() as conn:
        row = conn.execute(
            "SELECT status FROM deliveries WHERE id=?", (delivery_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Delivery not found")
        if row["status"] not in ("dead_letter", "delivered", "retry_wait"):
            raise HTTPException(
                409, f"Replay not allowed from state: {row['status']}"
            )

        previous = row["status"]
        conn.execute(
            """UPDATE deliveries SET status='queued', attempts=0,
            next_attempt_at=NULL, last_error=NULL, last_status_code=NULL,
            updated_at=? WHERE id=?""",
            (now, delivery_id),
        )
        conn.execute(
            "INSERT INTO audit_logs VALUES (?,?,?,?,?,?,?,?)",
            (
                str(uuid.uuid4()), delivery_id, "manual_replay", body.actor,
                body.reason, previous, "queued", now,
            ),
        )

    if os.getenv("VERCEL"):
        deliver_one(delivery_id)

    return {
        "delivery_id": delivery_id,
        "previous_state": previous,
        "new_state": "queued",
        "audit_recorded": True,
    }
