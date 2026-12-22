import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DATA = Path(os.getenv("SAMS_DATA_DIR") or ROOT / "data").resolve()
ZONE = ZoneInfo("Asia/Ho_Chi_Minh")

def today():
    return datetime.now(ZONE).date()

def now():
    return datetime.now(ZONE).replace(tzinfo=None)

def setting(name, default=""):
    return os.getenv(name, default)
