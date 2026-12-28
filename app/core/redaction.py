SENSITIVE_HEADERS = {"authorization", "cookie", "set-cookie", "x-api-key", "proxy-authorization"}
def redact_headers(headers: dict) -> dict:
    result = {}
    for key, value in headers.items():
        lk = key.lower()
        if lk in SENSITIVE_HEADERS or "token" in lk or "secret" in lk or "key" in lk:
            result[key] = "[REDACTED]"
        else:
            result[key] = str(value)[:1000]
    return result

def safe_snippet(value: str, limit: int = 300) -> str:
    text = str(value or "")
    for marker in ("Bearer ", "bearer ", "token=", "api_key="):
        if marker in text:
            text = text.split(marker, 1)[0] + marker + "[REDACTED]"
    return text[:limit]
