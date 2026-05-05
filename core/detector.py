"""
core/detector.py
Uses librosa to analyze audio energy and detect the most engaging
(high-energy) moments in a video, suitable for short clips.
"""

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import librosa

from config import MAX_SHORT_DURATION, MIN_SHORT_DURATION, TOP_K_MOMENTS, FFMPEG_BIN


def _extract_audio_wav(video_path: Path) -> Path:
    """Extract audio from video to a temporary WAV file using ffmpeg."""
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    cmd = [
        FFMPEG_BIN, "-y",
        "-i", str(video_path),
        "-ac", "1",
        "-ar", "22050",
        "-vn",
        tmp.name,
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return Path(tmp.name)


def detect_key_moments(video_path: Path, progress_callback=None) -> list[dict]:
    """
    Detect the top-K most energetic moments in the video.

    Returns a list of dicts:
        [
            {"start": float, "end": float, "energy_score": float},
            ...
        ]
    """
    if progress_callback:
        progress_callback("detecting", 10, "Extracting audio track...")

    wav_path = _extract_audio_wav(video_path)

    if progress_callback:
        progress_callback("detecting", 30, "Analyzing audio energy with librosa...")

    y, sr = librosa.load(str(wav_path), sr=22050, mono=True)

    # ── RMS energy ────────────────────────────────────────────────────────────
    frame_length = 2048
    hop_length   = 512
    rms = librosa.feature.rms(y=y, frame_length=frame_length, hop_length=hop_length)[0]

    # ── Onset strength (sudden sound bursts = high engagement) ────────────────
    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop_length)

    # Combined score
    energy_score = (rms / (rms.max() + 1e-6)) + (onset_env / (onset_env.max() + 1e-6))

    # Convert frames to seconds
    times = librosa.frames_to_time(
        np.arange(len(energy_score)), sr=sr, hop_length=hop_length
    )
    total_duration = float(len(y) / sr)

    if progress_callback:
        progress_callback("detecting", 60, "Identifying top moments...")

    # ── Sliding window to find best segments ─────────────────────────────────
    window_sec  = min(MAX_SHORT_DURATION, total_duration * 0.4)
    window_sec  = max(window_sec, MIN_SHORT_DURATION)
    window_frames = int(window_sec * sr / hop_length)

    best_moments = []
    used_ranges  = []

    # Compute windowed sums
    cumsum = np.cumsum(energy_score)
    cumsum = np.insert(cumsum, 0, 0)
    window_scores = cumsum[window_frames:] - cumsum[:-window_frames]

    # Greedy top-K non-overlapping selection
    sorted_starts = np.argsort(window_scores)[::-1]
    for idx in sorted_starts:
        if len(best_moments) >= TOP_K_MOMENTS:
            break
        start_t = float(times[idx])
        end_t   = min(start_t + window_sec, total_duration)

        # Skip if overlaps with an already selected moment
        overlap = any(
            not (end_t <= s or start_t >= e) for s, e in used_ranges
        )
        if overlap:
            continue

        score = float(window_scores[idx])
        best_moments.append({"start": round(start_t, 2), "end": round(end_t, 2), "energy_score": round(score, 4)})
        used_ranges.append((start_t, end_t))

    # Sort chronologically
    best_moments.sort(key=lambda x: x["start"])

    if progress_callback:
        progress_callback("detecting", 100, f"Found {len(best_moments)} key moments!")

    # Clean up temp WAV
    wav_path.unlink(missing_ok=True)

    return best_moments
