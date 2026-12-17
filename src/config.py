import os

# load .env locally (GitHub Actions injects real secrets instead)
_env = os.path.join(os.path.dirname(__file__), "..", ".env")
if os.path.exists(_env):
    for line in open(_env, encoding="utf-8"):
        line = line.strip()
        if line and "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

BOT_TOKEN = os.environ.get("TELEGRAM_KPSC_BOT_TOKEN", "")
CHANNEL_ID = os.environ.get("CHANNEL_ID") or "@spardha_sandesha"
CHANNEL_USERNAME = (os.environ.get("CHANNEL_USERNAME") or "spardha_sandesha").lstrip("@")
CHANNEL_NAME = os.environ.get("CHANNEL_NAME") or "Spardha Sandesha 🎯📩"
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY_KPSC", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.8-flash"
SMTP_USER = os.environ.get("SMTP_USER", "")      # gmail address used to send
SMTP_PASS = os.environ.get("SMTP_PASS", "")      # gmail app password
MAIL_TO = os.environ.get("MAIL_TO", "")          # where drafts are delivered
DRY_RUN = os.environ.get("DRY_RUN", "") == "1"

# Question-bank API — bot pulls admin-signed-off PYQs from here.
# e.g. https://neet-kcet-api.vercel.app (no /api suffix needed here)
QB_API_URL = os.environ.get("QB_API_URL", "").rstrip("/")
# comma-separated exam names to draw from; empty = all banks
QB_EXAMS = [e.strip() for e in os.environ.get("QB_EXAMS", "").split(",") if e.strip()]

STATE_DIR = os.path.join(os.path.dirname(__file__), "..", "state")
INDEX_PATH = os.path.join(STATE_DIR, "index.json")
SEEN_PATH = os.path.join(STATE_DIR, "seen.json")
QIDS_PATH = os.path.join(STATE_DIR, "qids.json")
BROADCAST_PATH = os.path.join(STATE_DIR, "broadcast.json")
TMP_DIR = os.path.join(STATE_DIR, "tmp")

# Broadcast to Instagram Reels + YouTube — see src/broadcast.py
IG_ACCESS_TOKEN = os.environ.get("IG_ACCESS_TOKEN", "")
IG_BUSINESS_ACCOUNT_ID = os.environ.get("IG_BUSINESS_ACCOUNT_ID", "")
YT_CLIENT_ID = os.environ.get("YT_CLIENT_ID", "")
YT_CLIENT_SECRET = os.environ.get("YT_CLIENT_SECRET", "")
YT_REFRESH_TOKEN = os.environ.get("YT_REFRESH_TOKEN", "")
CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME", "")
CLOUDINARY_API_KEY = os.environ.get("CLOUDINARY_API_KEY", "")
CLOUDINARY_API_SECRET = os.environ.get("CLOUDINARY_API_SECRET", "")
