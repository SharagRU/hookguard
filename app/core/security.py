import hashlib, hmac, time

def signature_for(body: bytes, timestamp: str, secret: str) -> str:
    message = timestamp.encode() + b"." + body
    return "sha256=" + hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()

def verify_signature(body: bytes, timestamp: str, signature: str, secret: str,
                     tolerance_seconds: int = 300, now: float | None = None) -> tuple[bool, str]:
    try:
        ts = int(timestamp)
    except (TypeError, ValueError):
        return False, "missing_or_invalid_timestamp"
    current = time.time() if now is None else now
    if abs(current - ts) > tolerance_seconds:
        return False, "timestamp_outside_tolerance"
    expected = signature_for(body, timestamp, secret)
    if not hmac.compare_digest(expected, signature or ""):
        return False, "signature_mismatch"
    return True, "verified"
