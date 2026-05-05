"""
core/transcriber.py
Uses Groq's ultra-fast Whisper API to transcribe audio and generate
word-level timed captions.
"""

import subprocess
import tempfile
from pathlib import Path
from groq import Groq
from config import GROQ_API_KEY, GROQ_WHISPER_MODEL, FFMPEG_BIN


def _extract_audio_mp3(video_path: Path, start: float, end: float) -> Path:
    """Slice + extract a short audio clip as MP3 for the Groq API."""
    tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
    tmp.close()
    duration = end - start
    cmd = [
        FFMPEG_BIN, "-y",
        "-ss", str(start),
        "-t",  str(duration),
        "-i",  str(video_path),
        "-ac", "1",
        "-ar", "16000",
        "-vn",
        "-b:a", "64k",
        tmp.name,
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return Path(tmp.name)


def transcribe_with_groq(
    video_path: Path,
    start_sec: float,
    end_sec: float,
    progress_callback=None,
) -> list[dict]:
    """
    Transcribe audio from [start_sec, end_sec] using Groq Whisper.

    Returns a list of word-level segments:
        [
            {"word": str, "start": float, "end": float},
            ...
        ]
    """
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is not set in .env file!")

    if progress_callback:
        progress_callback("transcribing", 10, "Extracting audio clip for Groq...")

    audio_path = _extract_audio_mp3(video_path, start_sec, end_sec)

    if progress_callback:
        progress_callback("transcribing", 30, "Sending to Groq Whisper API...")

    client = Groq(api_key=GROQ_API_KEY)

    with open(audio_path, "rb") as audio_file:
        response = client.audio.transcriptions.create(
            model=GROQ_WHISPER_MODEL,
            file=audio_file,
            response_format="verbose_json",
            timestamp_granularities=["word"],
            language="en",
        )

    if progress_callback:
        progress_callback("transcribing", 80, "Processing transcript segments...")

    words = []
    # Groq might return objects or raw dicts depending on the SDK version
    res_words = getattr(response, "words", None)
    if res_words is None and isinstance(response, dict):
        res_words = response.get("words")
        
    res_segments = getattr(response, "segments", None)
    if res_segments is None and isinstance(response, dict):
        res_segments = response.get("segments")

    if res_words:
        for w in res_words:
            word_text = w.get("word", "") if isinstance(w, dict) else w.word
            start_val = w.get("start", 0) if isinstance(w, dict) else w.start
            end_val   = w.get("end", 0)   if isinstance(w, dict) else w.end
            
            words.append({
                "word" : word_text.strip(),
                "start": round(float(start_val), 3),
                "end"  : round(float(end_val),   3),
            })
    elif res_segments:
        # Fall back to segment-level if word level not available
        for seg in res_segments:
            text_val  = seg.get("text", "") if isinstance(seg, dict) else seg.text
            start_val = seg.get("start", 0) if isinstance(seg, dict) else seg.start
            end_val   = seg.get("end", 0)   if isinstance(seg, dict) else seg.end
            
            words.append({
                "word" : text_val.strip(),
                "start": round(float(start_val), 3),
                "end"  : round(float(end_val),   3),
            })

    audio_path.unlink(missing_ok=True)

    if progress_callback:
        progress_callback("transcribing", 100, f"Transcribed {len(words)} words!")

    return words
