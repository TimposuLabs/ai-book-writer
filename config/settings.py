"""
Konfigurasi global - AI Book Writer (Generic)
"""
import os
import re
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
# API KEYS
# ─────────────────────────────────────────────
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
BRAVE_API_KEY      = os.getenv("BRAVE_API_KEY", "")  # Brave Search API

_raw_ids = os.getenv("TELEGRAM_ALLOWED_USER_IDS", "")
TELEGRAM_ALLOWED_USER_IDS: list[int] = (
    [int(x.strip()) for x in _raw_ids.split(",") if x.strip().isdigit()]
    if _raw_ids and _raw_ids != "*"
    else []
)

# ─────────────────────────────────────────────
# MODEL SELECTION
# ─────────────────────────────────────────────
MODEL_OUTLINE   = "deepseek/deepseek-chat"
MODEL_RESEARCH  = "deepseek/deepseek-chat"
MODEL_WRITER    = "deepseek/deepseek-chat"
MODEL_EDITOR    = "deepseek/deepseek-chat"
MODEL_FORMATTER = "google/gemini-2.0-flash-001"

# ─────────────────────────────────────────────
# OPENROUTER
# ─────────────────────────────────────────────
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_HEADERS  = {
    "HTTP-Referer": "https://github.com/your-project",
    "X-Title": "AI Book Writer",
}

# ─────────────────────────────────────────────
# PATHS
# ─────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent.parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# ─────────────────────────────────────────────
# GENERATION
# Disesuaikan untuk buku hingga 12 bab
# ─────────────────────────────────────────────
MAX_TOKENS_OUTLINE   = 6000   # 12 bab × ~500 token/bab
MAX_TOKENS_REVISI    = 6000   # Revisi outline 12 bab
MAX_TOKENS_RESEARCH  = 4000   # Materi per bab lebih detail
MAX_TOKENS_WRITER    = 6000   # Konten per bab minimal 1500 kata
MAX_TOKENS_EDITOR    = 6000   # Edit konten panjang per bab
MAX_TOKENS_FORMATTER = 1000   # Formatter tidak butuh banyak token
TEMPERATURE          = 0.7

# ─────────────────────────────────────────────
# CHAPTER SETTINGS
# ─────────────────────────────────────────────
DEFAULT_CHAPTERS     = 7      # Jumlah bab default jika judul tidak menyebut angka
MAX_CHAPTERS         = 20     # Batas maksimal bab yang diizinkan
CHAPTER_SLEEP_SEC    = 2      # Jeda antar request per bab (hindari rate limit)

# ─────────────────────────────────────────────
# HELPER
# ─────────────────────────────────────────────
def slug(title: str) -> str:
    """Ubah judul menjadi nama folder/file yang aman."""
    s = title.lower()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[\s_]+', '-', s)
    return s.strip('-') or "buku"