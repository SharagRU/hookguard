import json, time, uuid
from datetime import datetime, timezone
from fastapi import APIRouter
from ..config import WEBHOOK_SECRET, MAX_ATTEMPTS
from ..core.security import signature_for
from ..database import transaction
from ..core.redaction import redact_headers
from ..core.security import signature_for
from ..core.idempotency import make_event_key
from ..services.mock_receiver import set_mode
from ..schemas.api import MockModeRequest

router = APIRouter()

def insert_fixture(payload, key, target, headers=None):
    body = json.dumps(payload).encode()
    event_id, delivery_id = str(uuid.uuid4()), str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    with transaction() as conn:
        old = conn.execute("SELECT id FROM events WHERE event_key=?", (key,)).fetchone()
        if old:
            return {"duplicate": True, "event_id": old["id"]}
        conn.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)",
            (event_id,key,payload.get("type","fixture"),body.decode(),
             json.dumps(redact_headers(headers or {})),1,now))
        conn.execute("""INSERT INTO deliveries
            (id,event_id,target_url,status,attempts,max_attempts,next_attempt_at,created_at,updated_at)
            VALUES (?,?,?,'queued',0,?,NULL,?,?)""",
            (delivery_id,event_id,target,MAX_ATTEMPTS,now,now))
    return {"duplicate": False, "event_id": event_id, "delivery_id": delivery_id}

@router.post("/api/fixtures/{name}")
def run_fixture(name: str, request: dict | None = None):
    base = (request or {}).get("base_url", "http://127.0.0.1:8000").rstrip("/")
    if name == "duplicate-burst":
        results = [insert_fixture({"type":"order.created","order_id":"demo-100"},
                                  "fixture-duplicate-burst", base+"/mock/receive") for _ in range(5)]
        return {"fixture": name, "deliveries_created": sum(not x["duplicate"] for x in results),
                "duplicate_requests": 4, "results": results}
    if name == "expired-signature":
        body = json.dumps({"type":"fixture.expired_signature"}).encode()
        ts = str(int(time.time()) - 3600)
        return {"fixture": name, "expected": "400 timestamp_outside_tolerance", "body": body.decode(),
                "headers": {"x-hookguard-timestamp": ts, "x-hookguard-signature": signature_for(body, ts, WEBHOOK_SECRET)}}
    if name == "slow-504":
        set_mode(MockModeRequest(mode="504"))
        result = insert_fixture({"type":"invoice.created","invoice_id":"demo-504"},
                                "fixture-slow-504-"+str(uuid.uuid4()), base+"/mock/receive")
        return {"fixture": name, **result, "mock_mode": "504"}
    if name == "malformed-json":
        body = b'{"type": "invoice.created",'
        ts = str(int(time.time()))
        return {"fixture": name, "expected": "400 malformed_payload", "body": body.decode(),
                "headers": {"x-hookguard-timestamp": ts, "x-hookguard-signature": signature_for(body, ts, WEBHOOK_SECRET)}}
    return {"error": "Unknown fixture", "available": ["duplicate-burst","expired-signature","slow-504","malformed-json"]}
