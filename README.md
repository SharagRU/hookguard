# HookGuard

Webhook ingestion, HMAC verification, idempotency, delivery retries, dead-letter triage and audited replay in a lightweight local sandbox.

## Run locally (Windows PowerShell)

```powershell
cd path\to\hookguard
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000**. API docs: `/docs`. Health: `/health`.

If PowerShell blocks activation, run the venv Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

## Send a signed event

Signature format is `sha256=` plus HMAC-SHA256 over the bytes:
`timestamp + "." + raw_request_body`.

```powershell
$body = '{"type":"order.created","order_id":"ord-123"}'
$ts = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds().ToString()
$secret = "dev-secret-change-me"
$message = "$ts.$body"
$hmac = [System.Security.Cryptography.HMACSHA256]::new([Text.Encoding]::UTF8.GetBytes($secret))
$hash = [Convert]::ToHexString($hmac.ComputeHash([Text.Encoding]::UTF8.GetBytes($message))).ToLower()
$sig = "sha256=$hash"
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/webhooks -Method Post `
  -ContentType "application/json" -Headers @{
    "X-HookGuard-Timestamp"=$ts
    "X-HookGuard-Signature"=$sig
    "Idempotency-Key"="ord-123"
  } -Body $body
```

## Demo fixtures

The dashboard has four one-click fixtures:
- **Duplicate Burst** inserts the same idempotency key five times; only one event/delivery is created.
- **Expired Signature** returns the expired timestamp used to verify the 400 rejection. It does not silently bypass ingress validation.
- **Slow 504** configures the mock receiver to return 504 and queues an event. The worker retries, then moves it to DLQ after the configured cap.
- **Malformed JSON** returns a malformed body fixture for a direct signed-ingress test. It does not insert invalid JSON into the database.

Mock receiver mode can be changed with `POST /api/mock/mode` and one of `success`, `429`, `500`, `504`, `timeout`.

## API

- `POST /api/webhooks` — signed ingress. Headers: `X-HookGuard-Timestamp`, `X-HookGuard-Signature`, optional `Idempotency-Key` / `X-Event-ID`, optional `X-HookGuard-Target`.
- `GET /api/overview`
- `GET /api/deliveries?status=dead_letter`
- `GET /api/deliveries/{id}`
- `POST /api/deliveries/{id}/replay` — JSON `{ "reason": "...", "actor": "..." }`
- `POST /api/fixtures/{duplicate-burst|expired-signature|slow-504|malformed-json}`
- `GET/POST /api/mock/mode`
- `GET /health`

## Configuration

Copy `.env.example` to `.env`. Environment variables are read by the process; this starter does not automatically load dotenv files, so export variables in the shell or use a process manager that loads `.env`.

| Variable | Default | Meaning |
|---|---|---|
| `HOOKGUARD_SECRET` | `dev-secret-change-me` | HMAC secret |
| `HOOKGUARD_TIMESTAMP_TOLERANCE` | `300` | Allowed clock drift, seconds |
| `HOOKGUARD_MAX_ATTEMPTS` | `4` | Total delivery attempts |
| `HOOKGUARD_BASE_BACKOFF` | `2` | Initial retry delay |
| `HOOKGUARD_MAX_BACKOFF` | `60` | Backoff cap |
| `HOOKGUARD_WORKER_ENABLED` | `true` | Enable local worker |
| `HOOKGUARD_DB` | `hookguard.db` | SQLite file |

## Tests

```powershell
python -m pytest -q
```

## Security notes

- HMAC is checked against the raw request body before JSON parsing.
- Timestamp tolerance limits replay of stale signed requests; it does not prevent replay inside the tolerance window. Event idempotency provides the second control.
- Authorization, cookies, API keys, token-like and secret-like headers are redacted before persistence.
- Do not expose this demo publicly with the default secret.
- `X-HookGuard-Target` is intentionally available for local experiments. This portfolio sandbox defaults to allowing private targets; before public deployment, implement an explicit destination allowlist or strict SSRF protections and set `HOOKGUARD_ALLOW_PRIVATE_TARGETS=false` (the variable is reserved in this starter; it is not yet enforced).
- The UI is a local operations console, not an authenticated multi-user admin system.

## Honest non-goals and trade-offs

1. **Single-node worker assumption:** a single in-process worker thread polls SQLite. This is suitable for a local demo, not horizontal scale. Multiple app instances can race without a distributed queue/lease strategy.
2. **At-least-once semantics:** a process crash after downstream success but before local acknowledgement can cause a repeated delivery. Exactly-once side effects cannot be guaranteed across independent systems; downstream idempotency is required.
3. **Retention limits:** no automatic event/attempt/audit pruning is included. SQLite grows until an operator removes or archives data. Add a retention policy before production.
4. **No tenant isolation/authentication:** the demo is single-operator and must not be exposed as a public service.
5. **LLM summaries are optional and not enabled:** deterministic triage is the source of truth. An LLM can later summarize already-redacted diagnostics but must never decide retry safety or alter state.
6. **SQLite limitations:** WAL improves local concurrency, but Postgres plus a dedicated queue is a better production path.
7. **Target validation:** the target URL is a demo feature. Public deployment needs DNS/IP validation, redirect restrictions, egress controls and an allowlist to mitigate SSRF.
8. **Mock 504 is immediate:** it simulates an upstream gateway failure, not a true slow network. The `timeout` mode sleeps long enough to trigger the short client timeout.

## Architecture

See `FAILURES.md` for edge cases and fixes. Core modules separate security, idempotency, retry policy, triage and delivery orchestration.
