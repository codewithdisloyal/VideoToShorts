"""
core/__init__.py
Expose core modules as a clean package.
"""
from .downloader  import download_video
from .detector    import detect_key_moments
from .tracker     import crop_to_vertical
from .transcriber import transcribe_with_groq
from .renderer    import render_short

__all__ = [
    "download_video",
    "detect_key_moments",
    "crop_to_vertical",
    "transcribe_with_groq",
    "render_short",
]
