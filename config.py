import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
UPLOAD_DIR  = BASE_DIR / "uploads"
OUTPUT_DIR  = BASE_DIR / "uploads" / "output"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# ── Bundled FFmpeg (no system PATH needed) ────────────────────────────────────
FFMPEG_BIN  = str(BASE_DIR / "bin" / "ffmpeg.exe")
FFPROBE_BIN = str(BASE_DIR / "bin" / "ffprobe.exe")

# ── Groq API ──────────────────────────────────────────────────────────────────
GROQ_API_KEY        = os.getenv("GROQ_API_KEY", "")
GROQ_WHISPER_MODEL  = "whisper-large-v3-turbo"   # fastest Groq Whisper model

# ── Short Generation Settings ─────────────────────────────────────────────────
MAX_SHORT_DURATION  = int(os.getenv("MAX_SHORT_DURATION", 90))
MIN_SHORT_DURATION  = int(os.getenv("MIN_SHORT_DURATION", 15))
TOP_K_MOMENTS       = int(os.getenv("TOP_K_MOMENTS", 3))

# ── Video Output ──────────────────────────────────────────────────────────────
OUTPUT_WIDTH        = 720
OUTPUT_HEIGHT       = 1280
OUTPUT_FPS          = 24

# ── Caption Styling ───────────────────────────────────────────────────────────
CAPTION_FONT        = "C:/Windows/Fonts/arialbd.ttf"
CAPTION_FONTSIZE    = 72
CAPTION_COLOR       = "white"
CAPTION_STROKE_COLOR = "black"
CAPTION_STROKE_WIDTH = 3
