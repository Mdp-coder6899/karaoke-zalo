import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
DOWNLOAD_DIR = BASE_DIR / "downloads"
STATIC_DIR = Path(__file__).resolve().parent / "static"

DATA_DIR.mkdir(parents=True, exist_ok=True)
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "karaoke.db"

FAMILY_PIN = os.getenv("FAMILY_PIN", "").strip()
PORT = int(os.getenv("PORT", "8000"))
AUDIO_BITRATE = int(os.getenv("AUDIO_BITRATE", "192"))
MAX_DURATION_SECONDS = int(os.getenv("MAX_DURATION_SECONDS", "1200"))
CACHE_DAYS = int(os.getenv("CACHE_DAYS", "7"))
MAX_CONCURRENT_JOBS = int(os.getenv("MAX_CONCURRENT_JOBS", "2"))
FFMPEG_LOCATION_ENV = os.getenv("FFMPEG_LOCATION", "").strip()

# (Tuy chon) Proxy cho yt-dlp, vd: http://user:pass@host:port - dung khi YouTube chan may chu cloud
YTDLP_PROXY = os.getenv("YTDLP_PROXY", "").strip()
# (Tuy chon) Kieu ket noi YouTube uu tien, cach nhau boi dau phay, vd: tv,web_safari
YTDLP_PLAYER_CLIENTS = [
    c.strip() for c in os.getenv("YTDLP_PLAYER_CLIENTS", "").split(",") if c.strip()
]


def resolve_ffmpeg_location() -> str | None:
    """Tim thu muc chua ffmpeg/ffprobe: uu tien bien moi truong -> PATH -> static_ffmpeg."""
    if FFMPEG_LOCATION_ENV and Path(FFMPEG_LOCATION_ENV).exists():
        return FFMPEG_LOCATION_ENV

    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return str(Path(sys_ffmpeg).parent)

    try:
        import static_ffmpeg

        static_ffmpeg.add_paths()
        bundled_ffmpeg = shutil.which("ffmpeg")
        if bundled_ffmpeg:
            return str(Path(bundled_ffmpeg).parent)
    except Exception:
        pass

    return None
