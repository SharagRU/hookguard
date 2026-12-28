import time
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import signature_for
def test_ingest_and_duplicate(monkeypatch):
    monkeypatch.setattr("app.api.webhooks.WEBHOOK_SECRET","dev-secret-change-me")
    client=TestClient(app)
    body=b'{"type":"order.created","id":1}'
    ts=str(int(time.time())); sig=signature_for(body,ts,"dev-secret-change-me")
    headers={"x-hookguard-timestamp":ts,"x-hookguard-signature":sig,"idempotency-key":"test-unique"}
    first=client.post("/api/webhooks",content=body,headers=headers)
    second=client.post("/api/webhooks",content=body,headers=headers)
    assert first.status_code==200 and first.json()["duplicate"] is False
    assert second.status_code==200 and second.json()["duplicate"] is True
def test_expired_signature_is_400():
    client=TestClient(app); body=b'{"type":"test"}'; ts=str(int(time.time())-10000)
    sig=signature_for(body,ts,"dev-secret-change-me")
    r=client.post("/api/webhooks",content=body,headers={"x-hookguard-timestamp":ts,"x-hookguard-signature":sig})
    assert r.status_code==400
