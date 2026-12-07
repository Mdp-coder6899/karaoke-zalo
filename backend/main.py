import asyncio
import json
import shutil
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import quote

import yt_dlp
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import (
    AUDIO_BITRATE,
    CACHE_DAYS,
    DOWNLOAD_DIR,
    FAMILY_PIN,
    MAX_CONCURRENT_JOBS,
    MAX_DURATION_SECONDS,
    STATIC_DIR,
    YTDLP_PROXY,
    resolve_ffmpeg_location,
)
from converter import (
    ConverterError,
    convert_youtube_to_mp3,
    extract_youtube_url,
    fetch_video_info,
    parse_video_id,
)
from database import (
    cleanup_old_songs,
    delete_song,
    get_cached_song,
    init_db,
    list_recent_songs,
    save_song,
)

# Quan ly trang thai job trong bo nho
jobs: dict[str, dict[str, Any]] = {}
job_semaphore = asyncio.Semaphore(MAX_CONCURRENT_JOBS)


async def _periodic_cleanup() -> None:
    while True:
        try:
            cleanup_old_songs(CACHE_DAYS)
            # Don dep cac job cu hon 2 gio trong RAM
            cutoff = time.time() - 7200
            stale = [
                jid
                for jid, j in list(jobs.items())
                if j.get("updated_at", 0) < cutoff
                and j.get("status") in ("done", "error")
            ]
            for jid in stale:
                jobs.pop(jid, None)
        except Exception:
            pass
        await asyncio.sleep(6 * 3600)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    cleanup_old_songs(CACHE_DAYS)
    task = asyncio.create_task(_periodic_cleanup())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(
    title="Karaoke YouTube to MP3 - Zalo Gia Dinh",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_pin(
    x_family_pin: str | None = Header(default=None),
    pin: str | None = Query(default=None),
) -> None:
    if not FAMILY_PIN:
        return
    provided = (x_family_pin or pin or "").strip()
    if provided != FAMILY_PIN:
        raise HTTPException(status_code=401, detail="Mã PIN gia đình không đúng.")


class InfoRequest(BaseModel):
    url: str


class ConvertRequest(BaseModel):
    url: str
    bitrate: int | None = None


class PinVerifyRequest(BaseModel):
    pin: str


def _serialize_song(song: dict[str, Any]) -> dict[str, Any]:
    return {
        "video_id": song["video_id"],
        "title": song["title"],
        "channel": song.get("channel", ""),
        "duration": song.get("duration", 0),
        "thumbnail_url": song.get("thumbnail_url", ""),
        "file_name": song["file_name"],
        "file_size": song.get("file_size", 0),
        "bitrate": song.get("bitrate", AUDIO_BITRATE),
        "download_url": f"/api/download/{song['video_id']}",
        "stream_url": f"/api/download/{song['video_id']}?inline=1",
        "created_at": song.get("created_at"),
    }


@app.get("/api/health")
async def health():
    ffmpeg_loc = resolve_ffmpeg_location()
    return {
        "status": "ok",
        "ffmpeg_ready": bool(ffmpeg_loc),
        "ffmpeg_location": ffmpeg_loc,
        "yt_dlp_version": yt_dlp.version.__version__,
        "js_runtime_ready": bool(shutil.which("deno") or shutil.which("node")),
        "proxy_enabled": bool(YTDLP_PROXY),
        "pin_required": bool(FAMILY_PIN),
        "default_bitrate": AUDIO_BITRATE,
        "max_duration_seconds": MAX_DURATION_SECONDS,
    }


@app.get("/api/auth/status")
async def auth_status():
    return {"pin_required": bool(FAMILY_PIN)}


@app.post("/api/auth/verify")
async def auth_verify(req: PinVerifyRequest):
    if not FAMILY_PIN or req.pin.strip() == FAMILY_PIN:
        return {"ok": True}
    raise HTTPException(status_code=401, detail="Mã PIN không đúng, vui lòng thử lại.")


@app.post("/api/info", dependencies=[Depends(verify_pin)])
async def get_info(req: InfoRequest):
    try:
        clean_url = extract_youtube_url(req.url)
        vid = parse_video_id(clean_url)
        if vid:
            cached = get_cached_song(vid)
            if cached:
                return {
                    "cached": True,
                    "song": _serialize_song(cached),
                    "info": {
                        "video_id": cached["video_id"],
                        "title": cached["title"],
                        "channel": cached["channel"],
                        "duration": cached["duration"],
                        "thumbnail_url": cached["thumbnail_url"],
                    },
                }
        info = await asyncio.to_thread(fetch_video_info, clean_url)
        cached = get_cached_song(info["video_id"]) if info.get("video_id") else None
        return {
            "cached": bool(cached),
            "song": _serialize_song(cached) if cached else None,
            "info": info,
        }
    except ConverterError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


async def _run_convert_job(job_id: str, url: str, bitrate: int) -> None:
    def on_progress(stage: str, progress: int, message: str) -> None:
        if job_id in jobs:
            jobs[job_id].update(
                {
                    "status": stage,
                    "progress": progress,
                    "message": message,
                    "updated_at": time.time(),
                }
            )

    try:
        async with job_semaphore:
            on_progress("fetching", 5, "Đang lấy thông tin từ YouTube...")
            result = await asyncio.to_thread(
                convert_youtube_to_mp3, url, bitrate, on_progress
            )
            saved = save_song(
                video_id=result["video_id"],
                title=result["title"],
                channel=result["channel"],
                duration=result["duration"],
                thumbnail_url=result["thumbnail_url"],
                file_name=result["file_name"],
                file_size=result["file_size"],
                bitrate=result["bitrate"],
            )
            jobs[job_id].update(
                {
                    "status": "done",
                    "progress": 100,
                    "message": "Hoàn tất! Sẵn sàng gửi lên Zalo.",
                    "song": _serialize_song(saved),
                    "file_path": saved["file_path"],
                    "updated_at": time.time(),
                }
            )
    except ConverterError as exc:
        jobs[job_id].update(
            {
                "status": "error",
                "progress": 0,
                "message": str(exc),
                "error": str(exc),
                "updated_at": time.time(),
            }
        )
    except Exception as exc:
        jobs[job_id].update(
            {
                "status": "error",
                "progress": 0,
                "message": f"Có lỗi xảy ra: {exc}",
                "error": str(exc),
                "updated_at": time.time(),
            }
        )


@app.post("/api/convert", dependencies=[Depends(verify_pin)])
async def start_convert(req: ConvertRequest):
    try:
        clean_url = extract_youtube_url(req.url)
    except ConverterError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    target_bitrate = req.bitrate if req.bitrate in (128, 192, 320) else AUDIO_BITRATE

    # Kiem tra cache truoc de tra ket qua ngay lap tuc
    vid = parse_video_id(clean_url)
    if vid:
        cached = get_cached_song(vid)
        if cached and cached.get("bitrate") == target_bitrate:
            job_id = str(uuid.uuid4())
            job_data = {
                "job_id": job_id,
                "status": "done",
                "progress": 100,
                "message": "Bài hát đã có sẵn trong bộ nhớ đệm!",
                "cached": True,
                "song": _serialize_song(cached),
                "file_path": cached["file_path"],
                "updated_at": time.time(),
            }
            jobs[job_id] = job_data
            return job_data

    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "progress": 2,
        "message": "Đang xếp hàng xử lý...",
        "cached": False,
        "song": None,
        "updated_at": time.time(),
    }
    asyncio.create_task(_run_convert_job(job_id, clean_url, target_bitrate))
    return jobs[job_id]


@app.get("/api/jobs/{job_id}", dependencies=[Depends(verify_pin)])
async def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình xử lý.")
    return job


@app.get("/api/jobs/{job_id}/events", dependencies=[Depends(verify_pin)])
async def stream_job_events(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình xử lý.")

    async def event_generator():
        last_payload = ""
        while True:
            job = jobs.get(job_id)
            if not job:
                break
            payload = json.dumps(job, ensure_ascii=False)
            if payload != last_payload:
                yield f"data: {payload}\n\n"
                last_payload = payload
            if job.get("status") in ("done", "error"):
                break
            await asyncio.sleep(0.4)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/songs", dependencies=[Depends(verify_pin)])
async def get_recent_songs(limit: int = Query(default=30, ge=1, le=100)):
    songs = list_recent_songs(limit=limit)
    return {"songs": [_serialize_song(s) for s in songs]}


@app.delete("/api/songs/{video_id}", dependencies=[Depends(verify_pin)])
async def remove_song(video_id: str):
    ok = delete_song(video_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài hát.")
    return {"deleted": True, "video_id": video_id}


@app.get("/api/download/{video_id}", dependencies=[Depends(verify_pin)])
async def download_song(
    video_id: str,
    inline: int = Query(default=0),
):
    song = get_cached_song(video_id)
    if not song:
        raise HTTPException(status_code=404, detail="File MP3 không tồn tại hoặc đã bị xóa.")
    file_path = DOWNLOAD_DIR / song["file_name"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file MP3 trên đĩa.")

    disposition_type = "inline" if inline == 1 else "attachment"
    utf8_name = quote(song["file_name"])
    ascii_fallback = f"karaoke_{video_id}.mp3"

    return FileResponse(
        path=file_path,
        media_type="audio/mpeg",
        headers={
            "Content-Disposition": (
                f'{disposition_type}; filename="{ascii_fallback}"; '
                f"filename*=UTF-8''{utf8_name}"
            )
        },
    )


# Phuc vu file tinh & giao dien Web PWA
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _serve_index() -> HTMLResponse:
    index_file = STATIC_DIR / "index.html"
    return HTMLResponse(content=index_file.read_text(encoding="utf-8"))


@app.get("/manifest.json")
async def serve_manifest():
    return FileResponse(
        STATIC_DIR / "manifest.json", media_type="application/manifest+json"
    )


@app.get("/sw.js")
async def serve_sw():
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")


@app.get("/share")
async def share_target_page():
    return _serve_index()


@app.get("/")
async def home_page():
    return _serve_index()
