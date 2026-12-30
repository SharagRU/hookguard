# Vercel Python Function entrypoint. The rewrite in vercel.json sends all
# application paths to this ASGI app.
from app.main import app
