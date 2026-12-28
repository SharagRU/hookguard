import hashlib
def make_event_key(explicit_key: str | None, body: bytes) -> str:
    if explicit_key and explicit_key.strip():
        return explicit_key.strip()[:200]
    return hashlib.sha256(body).hexdigest()
