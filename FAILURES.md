# FAILURES.md — edge cases and rule fixes

This file records concrete edge cases represented by the implementation and the current limitations. It is not a claim of production incident history.

| Edge case | Failure mode | Rule / fix |
|---|---|---|
| Missing timestamp | Signature cannot be safely freshness-checked | Reject with HTTP 400 `missing_or_invalid_timestamp` |
| Timestamp outside drift window | Old signed request may be replayed | Reject with HTTP 400 `timestamp_outside_tolerance` |
| Wrong HMAC | Untrusted request could enter the queue | Constant-time comparison; reject HTTP 401 `signature_mismatch` |
| Valid HMAC, malformed JSON | JSON parser fails after signature validation | Reject HTTP 400 `malformed_payload`; no event row |
| JSON array/string instead of object | Downstream expects an event object | Require object root and non-empty string `type` |
| Duplicate event key | Repeated provider delivery could enqueue repeated work | Unique DB constraint and lookup; return duplicate response |
| Duplicate burst | Concurrent duplicate inserts can race | SQLite `BEGIN IMMEDIATE` serializes writes and unique key is final guard |
| Sensitive headers | Credentials could leak into database | Redact authorization/cookie/API-key/token/secret-like headers before storage |
| Upstream 429 | Immediate repeated requests worsen throttling | Classify as `rate_limited`; retry with exponential backoff and jitter |
| Upstream 5xx / 504 | Transient upstream outage | Classify as `upstream_5xx`; retry until cap |
| Request timeout | No HTTP status exists | Classify as `timeout`; persist latency and sanitized error |
| Attempt cap reached | Infinite retry loop | Transition to `dead_letter` after `max_attempts` |
| Manual replay | Operator action could be untraceable | Record actor, reason and previous/new state in audit log |
| Worker crash after remote success | Remote side effect may have happened while local state is stale | Explicit at-least-once semantics; downstream must deduplicate |
| Fixture called repeatedly | Demo data can be created repeatedly | Duplicate Burst uses a stable fixture key; other fixture events use unique keys |
| Mock timeout | Long wait can slow local demo | Client timeout is 2 seconds; mock sleep is 5 seconds |

## Known limitations to address next

- Add strict URL allowlisting and DNS rebinding-resistant SSRF protection before public deployment.
- Add authentication and authorization to replay and settings endpoints.
- Add event and audit retention/archival jobs.
- Move worker scheduling to a durable queue or Postgres-backed lease model for multi-instance deployments.
- Add structured metrics, tracing and payload-size limits.
- Add an optional LLM summarizer that receives redacted, bounded diagnostic text only.
- Add a dedicated integration test for full retry-to-DLQ progression using an injectable clock and transport.
