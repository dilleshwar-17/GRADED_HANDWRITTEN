"""Configuration / environment for the handwritten answer sheet evaluation system.

Loads settings from environment variables with sensible defaults.
All model loading is optional — never crash on missing dependencies.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file if present - override=True ensures .env values take precedence over system env
load_dotenv(override=True)

# === Paths ===
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = BASE_DIR / "data" / "uploads"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
GROUND_TRUTH_DIR = BASE_DIR / "data" / "ground_truth"
STORAGE_DIR = BASE_DIR / "storage" / "originals"

# Ensure directories exist
for d in [UPLOADS_DIR, PROCESSED_DIR, GROUND_TRUTH_DIR, STORAGE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# === Tesseract ===
TESSERACT_CMD = os.getenv("TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
TESSDATA_DIRS = os.getenv(
    "TESSDATA_DIRS",
    str(BASE_DIR / "tessdata"),
).split(":")
TESSDATA_PREFIX = os.getenv(
    "TESSDATA_PREFIX",
    r"C:\Program Files\Tesseract-OCR\tessdata",
)

# === OpenAI Vision AI (via AI Gateway or direct OpenAI) ===
# Both credentials are supported simultaneously; calls fall back from one to
# the other (see app/llm.py). AI_GATEWAY_BASE_URL is optional.
AI_GATEWAY_API_KEY = os.getenv("AI_GATEWAY_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
AI_GATEWAY_BASE_URL = os.getenv("AI_GATEWAY_BASE_URL", "")
# Vercel AI Gateway keys ("vck_...") only work against the gateway endpoint,
# not api.openai.com. Default to the gateway URL for that key format; an
# explicit AI_GATEWAY_BASE_URL always wins.
if not AI_GATEWAY_BASE_URL and AI_GATEWAY_API_KEY.startswith("vck_"):
    AI_GATEWAY_BASE_URL = "https://ai-gateway.vercel.sh/v1"
VISION_MODEL = os.getenv("VISION_MODEL", "gpt-4o-mini")  # configurable
VISION_MAX_TOKENS = int(os.getenv("VISION_MAX_TOKENS", "1000"))
VISION_TEMPERATURE = float(os.getenv("VISION_TEMPERATURE", "0.0"))

# === Grading ===
DEFAULT_MAX_MARKS = int(os.getenv("DEFAULT_MAX_MARKS", "100"))
PASSING_SCORE_THRESHOLD = float(os.getenv("PASSING_SCORE_THRESHOLD", "40"))

# === Security ===
TEACHER_PASSWORD = os.getenv("TEACHER_PASSWORD", "teacher123")  # change in production
SESSION_TIMEOUT_MINUTES = int(os.getenv("SESSION_TIMEOUT_MINUTES", "60"))

# === Languages ===
# Indian language tessdata language codes for Tesseract
INDIAN_LANGUAGES = {
    "en": "English",
    "bn": "Bengali",
    "de": "Devanagari",
    "ta": "Tamil",
    "te": "Telugu",
    "ur": "Urdu",
    "pa": "Punjabi",
    "gu": "Gujarati",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
}

# Default languages (teacher can override per examination)
# Tamil (tam) added via tessdata; teacher can override per examination
DEFAULT_OCR_LANGUAGES = os.getenv(
    "DEFAULT_OCR_LANGUAGES", "eng,tam"
).split(",")

# === Session ===
SESSION_SECRET = os.getenv("SESSION_SECRET", "change-this-in-production")
