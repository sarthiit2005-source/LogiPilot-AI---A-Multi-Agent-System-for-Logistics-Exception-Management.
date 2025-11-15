import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATA = Path(os.getenv("LOGIRESOLVE_DATA", ROOT / "runtime"))
DATA.mkdir(parents=True, exist_ok=True)
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
SPECIALIST_URL = "http://127.0.0.1:8011/"
# All timestamps in the synthetic dispatch desk are India local time.
DESK_TIME = "2026-01-08T12:00"

