"""
core/renderer.py
Uses MoviePy to composite the cropped vertical video with:
  - Word-by-word dynamic caption overlays (inspired by CapCut style)
  - Subtle Ken-Burns zoom effect
  - Cinematic letterbox fade in/out
"""

import textwrap
from pathlib import Path

# MoviePy 2.x uses direct imports (no moviepy.editor)
from moviepy import VideoFileClip, CompositeVideoClip, TextClip
from moviepy.video.fx import FadeIn, FadeOut

from config import (
    CAPTION_FONT, CAPTION_FONTSIZE, CAPTION_COLOR,
    CAPTION_STROKE_COLOR, CAPTION_STROKE_WIDTH,
    OUTPUT_WIDTH, OUTPUT_HEIGHT, OUTPUT_FPS,
)


def _build_caption_clips(words: list[dict], video_duration: float) -> list:
    """
    Build TextClip objects for each word, positioned at bottom-center,
    styled like modern CapCut captions.
    Groups words into 3-word chunks for readability.
    """
    caption_clips = []

    # Group words into chunks of 3
    chunk_size = 3
    chunks = []
    for i in range(0, len(words), chunk_size):
        group = words[i : i + chunk_size]
        if not group:
            continue
        text  = " ".join(w["word"] for w in group)
        start = group[0]["start"]
        end   = group[-1]["end"]
        # Clamp to video duration
        start = max(0.0, min(start, video_duration - 0.1))
        end   = max(start + 0.1, min(end, video_duration))
        chunks.append((text, start, end))

    for text, start, end in chunks:
        if not text.strip():
            continue
        duration = end - start

        txt_clip = (
            TextClip(
                text=text,
                font_size=CAPTION_FONTSIZE,
                font=CAPTION_FONT,
                color=CAPTION_COLOR,
                stroke_color=CAPTION_STROKE_COLOR,
                stroke_width=CAPTION_STROKE_WIDTH,
                method="caption",
                size=(OUTPUT_WIDTH - 120, None),
                text_align="center",
            )
            .with_start(start)
            .with_duration(duration)
            .with_position(("center", OUTPUT_HEIGHT * 0.72))
        )
        caption_clips.append(txt_clip)

    return caption_clips


def _apply_zoom_effect(clip, zoom_ratio: float = 0.04):
    """
    Apply a subtle Ken-Burns (slow zoom-in) effect.
    zoom_ratio controls how much zoom is applied over the full duration.
    """
    import cv2
    duration = clip.duration

    def zoom_frame(get_frame, t):
        frame    = get_frame(t)
        progress = t / duration
        scale    = 1.0 + zoom_ratio * progress
        h, w     = frame.shape[:2]
        new_h    = int(h / scale)
        new_w    = int(w / scale)
        y1       = (h - new_h) // 2
        x1       = (w - new_w) // 2
        cropped  = frame[y1:y1+new_h, x1:x1+new_w]
        return cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)

    return clip.transform(zoom_frame)


def render_short(
    cropped_video_path: Path,
    words: list[dict],
    output_path: Path,
    progress_callback=None,
) -> Path:
    """
    Composite the cropped video with dynamic captions and effects,
    then export as the final short MP4.

    Returns output_path.
    """
    if progress_callback:
        progress_callback("rendering", 5, "Loading video clip...")

    clip = VideoFileClip(str(cropped_video_path))
    clip = clip.with_fps(OUTPUT_FPS)

    if progress_callback:
        progress_callback("rendering", 20, "Applying Ken-Burns zoom effect...")

    # Subtle zoom in effect
    # clip = _apply_zoom_effect(clip, zoom_ratio=0.03)

    # Fade in / Fade out (MoviePy 2.x uses effect classes)
    clip = clip.with_effects([FadeIn(0.5), FadeOut(0.5)])

    if progress_callback:
        progress_callback("rendering", 40, "Building dynamic captions...")

    # Build caption text clips
    caption_clips = _build_caption_clips(words, clip.duration)

    if progress_callback:
        progress_callback("rendering", 60, "Compositing layers...")

    final = CompositeVideoClip([clip] + caption_clips, size=(OUTPUT_WIDTH, OUTPUT_HEIGHT))

    if progress_callback:
        progress_callback("rendering", 75, "Exporting final MP4...")

    final.write_videofile(
        str(output_path),
        fps=OUTPUT_FPS,
        codec="libx264",
        audio_codec="aac",
        bitrate="3000k",
        threads=2,
        preset="ultrafast",
        logger=None,      # suppress MoviePy's verbose logs
    )

    if progress_callback:
        progress_callback("rendering", 100, "Short is ready! 🎉")

    return output_path
