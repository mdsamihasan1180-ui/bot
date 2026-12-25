"""Settings: secrets from environment (.env), everything else from config.json."""
import json
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv
    load_dotenv(BASE / ".env")
except ImportError:
    pass

_cfg = json.loads((BASE / "config.json").read_text(encoding="utf-8"))

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATA_DIR = Path(os.getenv("DATA_DIR") or BASE / "database")
BACKUP_DIR = Path(os.getenv("BACKUP_DIR") or BASE / "backups")
LOG_DIR = Path(os.getenv("LOG_DIR") or BASE / "logs")
DB_PATH = DATA_DIR / "liveprobot.db"

AD_PROVIDER = os.getenv("AD_PROVIDER", "none").lower()      # none | adsgram | direct
AD_SDK_URL = os.getenv("AD_SDK_URL", "https://sad.adsgram.ai/js/sad.min.js")
AD_BLOCK_ID = os.getenv("AD_BLOCK_ID", "")
AD_API_URL = os.getenv("AD_API_URL", "")
AD_API_KEY = os.getenv("AD_API_KEY", "")
AD_REQUIRED = os.getenv("AD_REQUIRED", "false").lower() == "true"
MINIAPP_URL = os.getenv("MINIAPP_URL", "").rstrip("/")
WEB_HOST = os.getenv("WEB_HOST", "127.0.0.1")
WEB_PORT = int(os.getenv("WEB_PORT") or os.getenv("PORT") or 8080)

PER_PAGE = _cfg["items_per_page"]
RECENT_LIMIT = _cfg["recent_limit"]
MAX_FAVORITES = _cfg["max_favorites"]
MAX_ITEMS = _cfg["max_saved_items"]
MAX_UPLOAD = _cfg["max_upload_bytes"]
RATE_REQUESTS = _cfg["rate_limit"]["requests"]
RATE_SECONDS = _cfg["rate_limit"]["seconds"]
BACKUP_HOURS = _cfg["backup"]["every_hours"]
BACKUP_KEEP = _cfg["backup"]["keep"]
AD_EVERY = max(1, _cfg["ads"]["every_n_opens"])
AD_MIN_INTERVAL = _cfg["ads"]["min_interval_seconds"]
AD_COUNTDOWN = _cfg["ads"]["countdown_seconds"]


def ads_enabled() -> bool:
    if not MINIAPP_URL.startswith("https://"):
        return False
    if AD_PROVIDER == "adsgram":
        return bool(AD_BLOCK_ID and AD_SDK_URL.startswith("https://"))
    if AD_PROVIDER == "direct":
        return bool(AD_API_URL.startswith("https://") and AD_API_KEY)
    return False
