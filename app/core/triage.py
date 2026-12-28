def classify_failure(status_code=None, error=None, malformed=False):
    err = (error or "").lower()
    if malformed:
        return "malformed_payload"
    if "signature" in err or "timestamp" in err:
        return "invalid_signature"
    if "timeout" in err or "timed out" in err:
        return "timeout"
    if status_code == 429:
        return "rate_limited"
    if status_code is not None and 500 <= status_code <= 599:
        return "upstream_5xx"
    if status_code is not None and 400 <= status_code <= 499:
        return "upstream_4xx"
    if err:
        return "network_error"
    return "unknown"
