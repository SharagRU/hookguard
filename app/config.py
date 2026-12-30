import os

DATABASE_URL = os.getenv("DATABASE_URL") or None
DATABASE_PATH = os.getenv("HOOKGUARD_DB", "hookguard.db")
WEBHOOK_SECRET = os.getenv("HOOKGUARD_SECRET", "dev-secret-change-me")
TIMESTAMP_TOLERANCE_SECONDS = int(os.getenv("HOOKGUARD_TIMESTAMP_TOLERANCE", "300"))
MAX_ATTEMPTS = int(os.getenv("HOOKGUARD_MAX_ATTEMPTS", "4"))
BASE_BACKOFF_SECONDS = float(os.getenv("HOOKGUARD_BASE_BACKOFF", "2"))
MAX_BACKOFF_SECONDS = float(os.getenv("HOOKGUARD_MAX_BACKOFF", "60"))
WORKER_POLL_SECONDS = float(os.getenv("HOOKGUARD_WORKER_POLL", "0.5"))

# Vercel Functions are request-scoped; an in-process polling thread will not
# reliably survive between invocations. Retries are advanced by Vercel Cron.
WORKER_ENABLED = (
    os.getenv("HOOKGUARD_WORKER_ENABLED", "true").lower() == "true"
    and not os.getenv("VERCEL")
)
ALLOW_PRIVATE_TARGETS = os.getenv("HOOKGUARD_ALLOW_PRIVATE_TARGETS", "false").lower() == "true"
CRON_SECRET = os.getenv("CRON_SECRET", "")
