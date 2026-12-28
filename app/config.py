import os

DATABASE_PATH = os.getenv("HOOKGUARD_DB", "hookguard.db")
WEBHOOK_SECRET = os.getenv("HOOKGUARD_SECRET", "dev-secret-change-me")
TIMESTAMP_TOLERANCE_SECONDS = int(os.getenv("HOOKGUARD_TIMESTAMP_TOLERANCE", "300"))
MAX_ATTEMPTS = int(os.getenv("HOOKGUARD_MAX_ATTEMPTS", "4"))
BASE_BACKOFF_SECONDS = float(os.getenv("HOOKGUARD_BASE_BACKOFF", "2"))
MAX_BACKOFF_SECONDS = float(os.getenv("HOOKGUARD_MAX_BACKOFF", "60"))
WORKER_POLL_SECONDS = float(os.getenv("HOOKGUARD_WORKER_POLL", "0.5"))
WORKER_ENABLED = os.getenv("HOOKGUARD_WORKER_ENABLED", "true").lower() == "true"
ALLOW_PRIVATE_TARGETS = os.getenv("HOOKGUARD_ALLOW_PRIVATE_TARGETS", "true").lower() == "true"
