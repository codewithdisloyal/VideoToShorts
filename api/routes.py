"""
api/routes.py
FastAPI routes for the VideoToShorts AI pipeline.
Uses WebSockets to stream real-time progress back to the frontend.
"""

import asyncio
import json
import traceback
import uuid
from pathlib import Path

import shutil
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.responses import FileResponse

from config import OUTPUT_DIR, UPLOAD_DIR
from core  import (
    download_video,
    detect_key_moments,
    crop_to_vertical,
    transcribe_with_groq,
    render_short,
)

router = APIRouter()

# ── In-memory job store (replace with Redis/DB for production) ────────────────
jobs: dict[str, dict] = {}


def _make_sender(ws: WebSocket, loop: asyncio.AbstractEventLoop):
    """
    Returns a thread-safe progress_callback that sends JSON over WebSocket.
    Heavy processing runs in a thread pool (run_in_executor), so we need
    `asyncio.run_coroutine_threadsafe` to send from a non-async thread.
    """
    def callback(stage: str, pct: int, message: str):
        payload = json.dumps({"stage": stage, "pct": pct, "message": message})
        fut = asyncio.run_coroutine_threadsafe(ws.send_text(payload), loop)
        try:
            fut.result(timeout=5)
        except Exception:
            pass
    return callback


@router.websocket("/ws/process")
async def ws_process(websocket: WebSocket):
    """
    WebSocket endpoint.
    Client sends: { "url": "https://youtube.com/watch?v=..." }
    Server streams progress and final result.
    """
    await websocket.accept()
    loop = asyncio.get_event_loop()

    try:
        raw = await websocket.receive_text()
        data = json.loads(raw)
        url  = data.get("url", "").strip()

        # Check if the client sent an existing job_id (Local Upload flow)
        job_id = data.get("job_id")
        video_path_str = data.get("video_path")
        title = data.get("title", "Video")

        if not job_id and not url:
            await websocket.send_text(json.dumps({"stage": "error", "message": "No URL or File provided."}))
            await websocket.close()
            return

        if not job_id:
            # YouTube URL Flow
            job_id = str(uuid.uuid4())[:8]
            jobs[job_id] = {"status": "running", "shorts": []}
            send = _make_sender(websocket, loop)

            # ── STEP 1: Download ──────────────────────────────────────────────────
            await websocket.send_text(json.dumps({
                "stage": "downloading", "pct": 0, "message": "Starting download..."
            }))

            dl_result = await asyncio.get_event_loop().run_in_executor(
                None, lambda: download_video(url, progress_callback=send)
            )
            video_path = dl_result["video_path"]
            title      = dl_result["title"]

            await websocket.send_text(json.dumps({
                "stage": "downloading", "pct": 100,
                "message": f"Downloaded: {title}",
                "title": title,
            }))
        else:
            # Local File Flow (Already Uploaded)
            video_path = Path(video_path_str)
            jobs[job_id] = {"status": "running", "shorts": []}
            send = _make_sender(websocket, loop)
            
            await websocket.send_text(json.dumps({
                "stage": "downloading", "pct": 100,
                "message": f"File ready: {title}",
                "title": title,
            }))

        # ── STEP 2: Detect Key Moments ────────────────────────────────────────
        await websocket.send_text(json.dumps({
            "stage": "detecting", "pct": 0, "message": "Analyzing audio energy..."
        }))

        moments = await asyncio.get_event_loop().run_in_executor(
            None, lambda: detect_key_moments(video_path, progress_callback=send)
        )

        await websocket.send_text(json.dumps({
            "stage": "detecting", "pct": 100,
            "message": f"Detected {len(moments)} key moments",
            "moments": moments,
        }))

        # ── STEP 3: Process each moment ───────────────────────────────────────
        short_files = []
        for i, moment in enumerate(moments):
            short_label = f"Short {i+1}/{len(moments)}"
            start = moment["start"]
            end   = moment["end"]

            cropped_path = OUTPUT_DIR / f"{job_id}_clip{i}_cropped.mp4"
            final_path   = OUTPUT_DIR / f"{job_id}_short{i+1}.mp4"

            # 3a. Smart Crop (OpenCV)
            await websocket.send_text(json.dumps({
                "stage": "cropping", "pct": 0,
                "message": f"[{short_label}] Smart face-tracking crop..."
            }))
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda s=start, e=end, cp=cropped_path: crop_to_vertical(
                    video_path, s, e, cp, progress_callback=send
                )
            )

            # 3b. Transcription (Groq Whisper)
            await websocket.send_text(json.dumps({
                "stage": "transcribing", "pct": 0,
                "message": f"[{short_label}] Groq Whisper transcription..."
            }))
            words = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda s=start, e=end: transcribe_with_groq(
                    video_path, s, e, progress_callback=send
                )
            )

            # 3c. Final Render (MoviePy)
            await websocket.send_text(json.dumps({
                "stage": "rendering", "pct": 0,
                "message": f"[{short_label}] Rendering final short..."
            }))
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda cp=cropped_path, w=words, fp=final_path: render_short(
                    cp, w, fp, progress_callback=send
                )
            )

            # Clean up temp cropped file
            cropped_path.unlink(missing_ok=True)

            short_files.append({
                "index"    : i + 1,
                "filename" : final_path.name,
                "download" : f"/api/download/{final_path.name}",
                "start"    : start,
                "end"      : end,
            })

            await websocket.send_text(json.dumps({
                "stage"   : "short_ready",
                "pct"     : 100,
                "message" : f"{short_label} is ready!",
                "short"   : short_files[-1],
            }))

        # ── Done ──────────────────────────────────────────────────────────────
        jobs[job_id]["status"] = "done"
        jobs[job_id]["shorts"] = short_files

        await websocket.send_text(json.dumps({
            "stage"  : "done",
            "pct"    : 100,
            "message": f"All {len(short_files)} shorts ready! 🎉",
            "shorts" : short_files,
        }))

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        err = traceback.format_exc()
        print(f"[ERROR] {err}")
        try:
            await websocket.send_text(json.dumps({
                "stage"  : "error",
                "message": f"Processing failed: {str(exc)}",
            }))
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.post("/api/upload")
async def upload_file_endpoint(file: UploadFile = File(...)):
    """Handle local video uploads before AI processing."""
    job_id = str(uuid.uuid4())[:8]
    job_dir = UPLOAD_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    
    # Secure filename
    safe_name = file.filename.replace(" ", "_")
    file_path = job_dir / safe_name
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return {
        "job_id": job_id,
        "video_path": str(file_path),
        "title": file.filename
    }


@router.get("/api/download/{filename}")
async def download_file(filename: str):
    """Serve the final rendered short for download."""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="video/mp4",
    )


@router.get("/api/jobs/{job_id}")
async def get_job(job_id: str):
    """Get the status of a processing job."""
    if job_id not in jobs:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs[job_id]
