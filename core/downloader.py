"""
core/downloader.py
Downloads a YouTube video using yt-dlp and returns the local file path.
"""

import uuid
import yt_dlp
from pathlib import Path
from config import UPLOAD_DIR, FFMPEG_BIN


def download_video(url: str, progress_callback=None) -> dict:
    """
    Download a YouTube video at best quality.

    Returns:
        {
            "video_path": Path,
            "title": str,
            "duration": float,   # seconds
            "thumbnail": str,
        }
    """
    job_id  = str(uuid.uuid4())[:8]
    out_dir = UPLOAD_DIR / job_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_template = str(out_dir / "%(title)s.%(ext)s")

    info = {}

    def _progress_hook(d: dict):
        if d["status"] == "downloading" and progress_callback:
            downloaded = d.get("downloaded_bytes", 0)
            total      = d.get("total_bytes") or d.get("total_bytes_estimate", 1)
            pct = min(int(downloaded / total * 100), 99)
            progress_callback("downloading", pct, "Downloading video stream...")

    ydl_opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": out_template,
        "merge_output_format": "mp4",
        "progress_hooks": [_progress_hook],
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": FFMPEG_BIN,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        meta = ydl.extract_info(url, download=True)
        title     = meta.get("title", "video")
        duration  = float(meta.get("duration", 0))
        thumbnail = meta.get("thumbnail", "")

    # Find the downloaded file
    mp4_files = list(out_dir.glob("*.mp4"))
    if not mp4_files:
        raise FileNotFoundError("yt-dlp did not produce a .mp4 file.")

    video_path = mp4_files[0]

    if progress_callback:
        progress_callback("downloading", 100, "Download complete!")

    return {
        "video_path": video_path,
        "job_id"    : job_id,
        "title"     : title,
        "duration"  : duration,
        "thumbnail" : thumbnail,
    }
