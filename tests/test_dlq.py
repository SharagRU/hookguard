import uuid
from datetime import datetime, timezone
from app.database import transaction, connect
from app.services.delivery_service import now_iso
def test_dlq_state_can_be_recorded():
    eid,did=str(uuid.uuid4()),str(uuid.uuid4())
    with transaction() as c:
        c.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)",(eid,"k1","test",'{}','{}',1,now_iso()))
        c.execute("""INSERT INTO deliveries (id,event_id,target_url,status,attempts,max_attempts,created_at,updated_at)
                     VALUES (?,?,?,'dead_letter',4,4,?,?)""",(did,eid,"http://example.test",now_iso(),now_iso()))
    with connect() as c:
        row=c.execute("SELECT status FROM deliveries WHERE id=?",(did,)).fetchone()
    assert row["status"]=="dead_letter"

def test_failed_final_attempt_transitions_to_dlq(monkeypatch):
    import app.services.delivery_service as service
    import json
    class Response:
        status_code = 504
        text = "gateway timeout"
    class Client:
        def __init__(self, *args, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def post(self, *args, **kwargs): return Response()
    monkeypatch.setattr(service.httpx, "Client", Client)
    eid,did=str(uuid.uuid4()),str(uuid.uuid4())
    with transaction() as c:
        c.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)",(eid,"k-final","test",json.dumps({"type":"test"}),"{}",1,now_iso()))
        c.execute("""INSERT INTO deliveries (id,event_id,target_url,status,attempts,max_attempts,created_at,updated_at)
                     VALUES (?,?,?,'queued',0,1,?,?)""",(did,eid,"http://mock.invalid",now_iso(),now_iso()))
    service.deliver_one(did)
    with connect() as c:
        row=c.execute("SELECT status,attempts,last_status_code FROM deliveries WHERE id=?",(did,)).fetchone()
        attempt=c.execute("SELECT error_category FROM delivery_attempts WHERE delivery_id=?",(did,)).fetchone()
    assert row["status"] == "dead_letter"
    assert row["attempts"] == 1 and row["last_status_code"] == 504
    assert attempt["error_category"] == "upstream_5xx"
