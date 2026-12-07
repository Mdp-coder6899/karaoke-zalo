import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse

import yt_dlp

from config import (
    AUDIO_BITRATE,
    DOWNLOAD_DIR,
    MAX_DURATION_SECONDS,
    resolve_ffmpeg_location,
)

YOUTUBE_URL_REGEX = re.compile(
    r"(https?://(?:www\.|m\.|music\.)?(?:youtube\.com|youtu\.be)/[^\s\"'<>]+)",
    re.IGNORECASE,
)
VIDEO_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{11}$")

ProgressCallback = Callable[[str, int, str], None]


class ConverterError(Exception):
    """Loi co thong diep than thien hien thi cho nguoi dung."""


def extract_youtube_url(raw_text: str) -> str:
    """Trich xuat link YouTube hop le tu chuoi nguoi dung dan vao."""
    text = (raw_text or "").strip()
    if not text:
        raise ConverterError("Vui lòng dán đường dẫn YouTube.")

    match = YOUTUBE_URL_REGEX.search(text)
    if match:
        return match.group(1).rstrip(".,);!?")

    # Neu nguoi dung dan thieu https://
    if "youtube.com/" in text or "youtu.be/" in text:
        candidate = "https://" + text.lstrip("/")
        match = YOUTUBE_URL_REGEX.search(candidate)
        if match:
            return match.group(1).rstrip(".,);!?")

    raise ConverterError(
        "Không tìm thấy link YouTube hợp lệ. Hãy sao chép link từ ứng dụng YouTube và thử lại."
    )


def parse_video_id(url: str) -> str | None:
    """Lay video_id (11 ky tu) tu link YouTube neu co the."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    path_parts = [p for p in parsed.path.split("/") if p]

    vid: str | None = None
    if host == "youtu.be" and path_parts:
        vid = path_parts[0]
    elif "youtube.com" in host:
        if parsed.path == "/watch":
            vid = parse_qs(parsed.query).get("v", [None])[0]
        elif len(path_parts) >= 2 and path_parts[0] in ("shorts", "embed", "live", "v"):
            vid = path_parts[1]

    if vid and VIDEO_ID_REGEX.match(vid):
        return vid
    return None


def sanitize_filename(title: str, video_id: str) -> str:
    """Tao ten file MP3 sach, giu tieng Viet co dau, an toan cho Windows va Zalo."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", title or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if not cleaned:
        cleaned = f"Karaoke_{video_id}"
    if len(cleaned) > 90:
        cleaned = cleaned[:90].rstrip(" .")
    return cleaned


def _pick_unique_mp3_name(title: str, video_id: str) -> str:
    base = sanitize_filename(title, video_id)
    candidate = f"{base}.mp3"
    target = DOWNLOAD_DIR / candidate
    if not target.exists():
        return candidate
    return f"{base} [{video_id}].mp3"


def _base_ydl_opts() -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 20,
        "retries": 3,
    }
    ffmpeg_loc = resolve_ffmpeg_location()
    if ffmpeg_loc:
        opts["ffmpeg_location"] = ffmpeg_loc
    return opts


def fetch_video_info(raw_url: str) -> dict[str, Any]:
    """Lay thong tin nhanh cua video YouTube (tieu de, kenh, thoi luong, anh bia)."""
    url = extract_youtube_url(raw_url)
    opts = _base_ydl_opts()
    opts["skip_download"] = True

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        raise ConverterError(
            f"Không thể đọc thông tin video YouTube. Video có thể bị riêng tư hoặc bị chặn. ({exc})"
        ) from exc
    except Exception as exc:
        raise ConverterError(f"Lỗi khi kết nối YouTube: {exc}") from exc

    if not info:
        raise ConverterError("Không lấy được thông tin video từ YouTube.")

    if info.get("is_live"):
        raise ConverterError("Không hỗ trợ chuyển đổi video đang phát trực tiếp (Livestream).")

    duration = int(info.get("duration") or 0)
    if duration > MAX_DURATION_SECONDS:
        max_min = MAX_DURATION_SECONDS // 60
        raise ConverterError(
            f"Video quá dài ({duration // 60} phút). Giới hạn tối đa hiện tại là {max_min} phút."
        )

    return {
        "video_id": str(info.get("id") or parse_video_id(url) or ""),
        "title": str(info.get("title") or "Karaoke YouTube"),
        "channel": str(info.get("uploader") or info.get("channel") or ""),
        "duration": duration,
        "thumbnail_url": str(info.get("thumbnail") or ""),
        "webpage_url": str(info.get("webpage_url") or url),
    }


def _run_ydl_download(
    url: str,
    temp_dir: Path,
    bitrate: int,
    embed_thumbnail: bool,
    on_progress: ProgressCallback | None,
) -> tuple[dict[str, Any], Path]:
    ffmpeg_loc = resolve_ffmpeg_location()
    if not ffmpeg_loc:
        raise ConverterError(
            "Không tìm thấy FFmpeg trên máy. Hãy cài static-ffmpeg hoặc cài FFmpeg vào hệ thống."
        )

    def progress_hook(d: dict[str, Any]) -> None:
        if not on_progress:
            return
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes") or 0
            if total > 0:
                raw_pct = min(100, int((downloaded / total) * 100))
                mapped_pct = 10 + int(raw_pct * 0.65)
                on_progress("downloading", mapped_pct, f"Đang tải âm thanh ({raw_pct}%)...")
            else:
                on_progress("downloading", 35, "Đang tải âm thanh từ YouTube...")
        elif status == "finished":
            on_progress("converting", 78, "Đã tải xong, đang chuyển sang MP3...")

    def postprocessor_hook(d: dict[str, Any]) -> None:
        if not on_progress:
            return
        status = d.get("status")
        pp = d.get("postprocessor", "")
        if status == "started":
            if "ExtractAudio" in pp:
                on_progress("converting", 82, "Đang chuyển đổi sang MP3 (giữ âm lượng gốc)...")
            elif "EmbedThumbnail" in pp or "Metadata" in pp:
                on_progress("converting", 92, "Đang gắn tên bài và ảnh bìa...")

    postprocessors: list[dict[str, Any]] = [
        {
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": str(bitrate),
        },
        {
            "key": "FFmpegMetadata",
            "add_metadata": True,
        },
    ]
    if embed_thumbnail:
        postprocessors.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})

    opts = _base_ydl_opts()
    opts.update(
        {
            "format": "bestaudio/best",
            "outtmpl": str(temp_dir / "%(id)s.%(ext)s"),
            "writethumbnail": embed_thumbnail,
            "postprocessors": postprocessors,
            "progress_hooks": [progress_hook],
            "postprocessor_hooks": [postprocessor_hook],
        }
    )

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)

    if not info:
        raise ConverterError("Không tải được âm thanh từ YouTube.")

    mp3_files = list(temp_dir.glob("*.mp3"))
    if not mp3_files:
        raise ConverterError("Quá trình chuyển đổi không tạo ra file MP3.")

    return info, mp3_files[0]


def convert_youtube_to_mp3(
    raw_url: str,
    bitrate: int | None = None,
    on_progress: ProgressCallback | None = None,
) -> dict[str, Any]:
    """Tai audio YouTube va chuyen sang MP3 192kbps giu am luong goc + gan anh bia."""
    url = extract_youtube_url(raw_url)
    target_bitrate = bitrate if bitrate in (128, 192, 320) else AUDIO_BITRATE

    if on_progress:
        on_progress("fetching", 5, "Đang kiểm tra thông tin bài hát...")

    meta = fetch_video_info(url)
    video_id = meta["video_id"]

    temp_dir = Path(tempfile.mkdtemp(prefix="karaoke_dl_"))
    try:
        try:
            info, mp3_temp_path = _run_ydl_download(
                url=meta["webpage_url"],
                temp_dir=temp_dir,
                bitrate=target_bitrate,
                embed_thumbnail=True,
                on_progress=on_progress,
            )
        except Exception:
            # Thu lai khong nhung anh bia neu buoc convert anh bia gap su co
            for leftover in temp_dir.glob("*"):
                try:
                    leftover.unlink()
                except OSError:
                    pass
            info, mp3_temp_path = _run_ydl_download(
                url=meta["webpage_url"],
                temp_dir=temp_dir,
                bitrate=target_bitrate,
                embed_thumbnail=False,
                on_progress=on_progress,
            )

        title = str(info.get("title") or meta["title"])
        final_name = _pick_unique_mp3_name(title, video_id)
        final_path = DOWNLOAD_DIR / final_name
        shutil.move(str(mp3_temp_path), str(final_path))
        file_size = final_path.stat().st_size

        if on_progress:
            on_progress("done", 100, "Hoàn tất! Sẵn sàng gửi lên Zalo.")

        return {
            "video_id": video_id,
            "title": title,
            "channel": str(info.get("uploader") or info.get("channel") or meta["channel"]),
            "duration": int(info.get("duration") or meta["duration"]),
            "thumbnail_url": str(info.get("thumbnail") or meta["thumbnail_url"]),
            "file_name": final_name,
            "file_path": str(final_path),
            "file_size": file_size,
            "bitrate": target_bitrate,
        }
    except ConverterError:
        raise
    except Exception as exc:
        raise ConverterError(f"Chuyển đổi thất bại: {exc}") from exc
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
