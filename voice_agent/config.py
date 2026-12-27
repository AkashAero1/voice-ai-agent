"""Settings, read once from the .env file."""

import os
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

LLM_MODE = os.getenv("LLM_MODE", "gemini")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
LLM_FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "")
LLM_REQUESTS_PER_MINUTE = float(os.getenv("LLM_REQUESTS_PER_MINUTE", "10"))

POSTGRES_URL = os.getenv("POSTGRES_URL", "postgresql://voice:voice_local@localhost:5440/voice_agent")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27040")

# LangSmith needs a key. Without one, switch tracing off instead of printing errors.
if not os.getenv("LANGSMITH_API_KEY"):
    os.environ["LANGSMITH_TRACING"] = "false"

SLOTS = {
    "09-11": "9 to 11 AM",
    "11-13": "11 AM to 1 PM",
    "14-16": "2 to 4 PM",
    "16-18": "4 to 6 PM",
}
SLOTS_HINDI = {
    "09-11": "सुबह 9 से 11 बजे",
    "11-13": "सुबह 11 से दोपहर 1 बजे",
    "14-16": "दोपहर 2 से 4 बजे",
    "16-18": "शाम 4 से 6 बजे",
}

MAX_MENU_ATTEMPTS = 2   # how often the "press 1, 2 or 3" menu is played


def tomorrow() -> date:
    return datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)
