"""
core/tracker.py
Uses OpenCV to detect faces, track subjects, and auto-crop a horizontal
16:9 video clip into a vertical 9:16 short.
"""

import subprocess
import cv2
import numpy as np
from pathlib import Path
from config import OUTPUT_WIDTH, OUTPUT_HEIGHT, UPLOAD_DIR, FFMPEG_BIN


# Haar cascade for fast face detection
FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)


def _get_crop_center(frame: np.ndarray, prev_cx: int | None) -> int:
    """
    Detect face center X in the frame.
    Falls back to the previous center or frame center if no face found.
    """
    gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))

    if len(faces) > 0:
        # Pick largest face
        largest = max(faces, key=lambda f: f[2] * f[3])
        x, y, w, h = largest
        return int(x + w // 2)

    # No face detected — stay on previous center
    return prev_cx if prev_cx is not None else frame.shape[1] // 2


def crop_to_vertical(
    video_path: Path,
    start_sec: float,
    end_sec: float,
    output_path: Path,
    progress_callback=None,
) -> Path:
    """
    Crop a segment [start_sec, end_sec] from video_path into a 9:16 vertical
    MP4 using face tracking. Smooths the crop window with a moving average.

    Returns the output_path.
    """
    if progress_callback:
        progress_callback("cropping", 5, "Opening video for smart crop...")

    cap = cv2.VideoCapture(str(video_path))
    fps    = cap.get(cv2.CAP_PROP_FPS) or 30.0
    fw     = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    fh     = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # Target crop width to maintain 9:16 from full height
    crop_w = int(fh * OUTPUT_WIDTH / OUTPUT_HEIGHT)
    crop_w = min(crop_w, fw)   # can't exceed frame width

    start_frame = int(start_sec * fps)
    end_frame   = int(end_sec   * fps)
    total_frames = end_frame - start_frame

    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

    # Temp raw output before FFmpeg scaling
    raw_out = output_path.with_suffix(".raw.mp4")
    fourcc  = cv2.VideoWriter_fourcc(*"mp4v")
    writer  = cv2.VideoWriter(str(raw_out), fourcc, fps, (crop_w, fh))

    cx_history = []
    prev_cx    = fw // 2
    frame_idx  = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret or frame_idx >= total_frames:
            break

        # Only detect face every 5 frames to save CPU
        if frame_idx % 5 == 0:
            cx = _get_crop_center(frame, prev_cx)
        else:
            cx = prev_cx

        # Smooth with moving average (last 30 frames)
        cx_history.append(cx)
        if len(cx_history) > 30:
            cx_history.pop(0)
        smooth_cx = int(np.mean(cx_history))
        prev_cx   = smooth_cx

        # Clamp so crop box stays within frame
        x1 = max(0, smooth_cx - crop_w // 2)
        x1 = min(x1, fw - crop_w)
        x2 = x1 + crop_w

        cropped = frame[:, x1:x2]
        writer.write(cropped)

        if progress_callback and frame_idx % max(1, total_frames // 20) == 0:
            pct = int(frame_idx / total_frames * 100)
            progress_callback("cropping", pct, f"Smart cropping... {pct}%")

        frame_idx += 1

    cap.release()
    writer.release()

    if progress_callback:
        progress_callback("cropping", 90, "Scaling to 1080x1920...")

    # Scale to exactly 1080x1920 using FFmpeg
    cmd = [
        FFMPEG_BIN, "-y",
        "-i", str(raw_out),
        "-vf", f"scale={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:force_original_aspect_ratio=decrease,"
               f"pad={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:(ow-iw)/2:(oh-ih)/2:black",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "28",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    raw_out.unlink(missing_ok=True)

    if progress_callback:
        progress_callback("cropping", 100, "Crop complete!")

    return output_path
