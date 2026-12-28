from fastapi import APIRouter, HTTPException
from ..database import connect
router = APIRouter()

@router.get("/api/overview")
def overview():
    with connect() as c:
        counts = {r["status"]: r["n"] for r in c.execute(
            "SELECT status,COUNT(*) n FROM deliveries GROUP BY status").fetchall()}
        total = c.execute("SELECT COUNT(*) n FROM events").fetchone()["n"]
        attempts = c.execute("SELECT COUNT(*) n FROM delivery_attempts").fetchone()["n"]
    return {"events": total, "attempts": attempts, "counts": counts}

@router.get("/api/deliveries")
def list_deliveries(status: str | None = None):
    with connect() as c:
        if status:
            rows = c.execute("""SELECT d.*,e.event_type,e.event_key FROM deliveries d
                JOIN events e ON e.id=d.event_id WHERE d.status=? ORDER BY d.created_at DESC LIMIT 200""",
                (status,)).fetchall()
        else:
            rows = c.execute("""SELECT d.*,e.event_type,e.event_key FROM deliveries d
                JOIN events e ON e.id=d.event_id ORDER BY d.created_at DESC LIMIT 200""").fetchall()
    return [dict(r) for r in rows]

@router.get("/api/deliveries/{delivery_id}")
def detail(delivery_id: str):
    with connect() as c:
        d = c.execute("""SELECT d.*,e.event_type,e.event_key,e.payload FROM deliveries d
            JOIN events e ON e.id=d.event_id WHERE d.id=?""", (delivery_id,)).fetchone()
        if not d: raise HTTPException(404, "Delivery not found")
        attempts = c.execute("SELECT * FROM delivery_attempts WHERE delivery_id=? ORDER BY attempt_number",
                             (delivery_id,)).fetchall()
        audit = c.execute("SELECT * FROM audit_logs WHERE delivery_id=? ORDER BY created_at DESC",
                          (delivery_id,)).fetchall()
    return {"delivery": dict(d), "attempts": [dict(x) for x in attempts], "audit": [dict(x) for x in audit]}
