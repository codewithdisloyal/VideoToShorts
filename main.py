"""
main.py  — ShortsAI FastAPI Application Entry Point
"""

# ── Tell MoviePy / imageio_ffmpeg to use our bundled ffmpeg ──────────────────
import os
from pathlib import Path

_BIN_DIR = Path(__file__).parent / "bin"
os.environ["IMAGEIO_FFMPEG_EXE"] = str(_BIN_DIR / "ffmpeg.exe")
# ─────────────────────────────────────────────────────────────────────────────

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router as api_router

app = FastAPI(
    title="ShortsAI",
    description="AI-powered YouTube to Shorts converter using Groq Whisper, OpenCV, librosa, and MoviePy",
    version="1.0.0",
)

# Allow frontend to connect (useful during development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Include all API + WebSocket routes
app.include_router(api_router)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
