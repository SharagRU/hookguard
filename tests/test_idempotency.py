from app.core.idempotency import make_event_key
def test_explicit_key_wins():
    assert make_event_key("evt-1",b"a")=="evt-1"
def test_body_hash_fallback_is_deterministic():
    assert make_event_key(None,b"a")==make_event_key(None,b"a")
    assert make_event_key(None,b"a")!=make_event_key(None,b"b")
