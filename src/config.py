import os

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")    # e.g. @yourchannel or -100xxxxxxxxxx
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "").lstrip("@")
CHANNEL_NAME = os.environ.get("CHANNEL_NAME", "KPSC Monk")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
DRY_RUN = os.environ.get("DRY_RUN", "") == "1"

STATE_DIR = os.path.join(os.path.dirname(__file__), "..", "state")
INDEX_PATH = os.path.join(STATE_DIR, "index.json")
SEEN_PATH = os.path.join(STATE_DIR, "seen.json")
TMP_DIR = os.path.join(STATE_DIR, "tmp")
