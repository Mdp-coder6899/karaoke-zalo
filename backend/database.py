import sqlite3
import time
from pathlib import Path
from typing import Any

from config import DB_PATH, DOWNLOAD_DIR


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS songs (
                video_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                channel TEXT DEFAULT '',
                duration INTEGER DEFAULT 0,
                thumbnail_url TEXT DEFAULT '',
                file_name TEXT NOT NULL,
                file_size INTEGER DEFAULT 0,
                bitrate INTEGER DEFAULT 192,
                created_at REAL NOT NULL,
                last_accessed_at REAL NOT NULL
            )
            """
        )
        conn.commit()


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    d = dict(row)
    d["file_path"] = str(DOWNLOAD_DIR / d["file_name"])
    return d


def get_cached_song(video_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM songs WHERE video_id = ?", (video_id,)
        ).fetchone()
        if not row:
            return None
        file_path = DOWNLOAD_DIR / row["file_name"]
        if not file_path.exists():
            conn.execute("DELETE FROM songs WHERE video_id = ?", (video_id,))
            conn.commit()
            return None
        now = time.time()
        conn.execute(
            "UPDATE songs SET last_accessed_at = ? WHERE video_id = ?",
            (now, video_id),
        )
        conn.commit()
        return _row_to_dict(row)


def save_song(
    video_id: str,
    title: str,
    channel: str,
    duration: int,
    thumbnail_url: str,
    file_name: str,
    file_size: int,
    bitrate: int,
) -> dict[str, Any]:
    now = time.time()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO songs (
                video_id, title, channel, duration, thumbnail_url,
                file_name, file_size, bitrate, created_at, last_accessed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(video_id) DO UPDATE SET
                title = excluded.title,
                channel = excluded.channel,
                duration = excluded.duration,
                thumbnail_url = excluded.thumbnail_url,
                file_name = excluded.file_name,
                file_size = excluded.file_size,
                bitrate = excluded.bitrate,
                last_accessed_at = excluded.last_accessed_at
            """,
            (
                video_id,
                title,
                channel,
                duration,
                thumbnail_url,
                file_name,
                file_size,
                bitrate,
                now,
                now,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM songs WHERE video_id = ?", (video_id,)
        ).fetchone()
        return _row_to_dict(row)  # type: ignore[return-value]


def list_recent_songs(limit: int = 30) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM songs ORDER BY last_accessed_at DESC LIMIT ?", (limit,)
        ).fetchall()
    result: list[dict[str, Any]] = []
    missing_ids: list[str] = []
    for row in rows:
        file_path = DOWNLOAD_DIR / row["file_name"]
        if file_path.exists():
            result.append(_row_to_dict(row))  # type: ignore[arg-type]
        else:
            missing_ids.append(row["video_id"])
    if missing_ids:
        with _connect() as conn:
            conn.executemany(
                "DELETE FROM songs WHERE video_id = ?",
                [(vid,) for vid in missing_ids],
            )
            conn.commit()
    return result


def delete_song(video_id: str) -> bool:
    with _connect() as conn:
        row = conn.execute(
            "SELECT file_name FROM songs WHERE video_id = ?", (video_id,)
        ).fetchone()
        if not row:
            return False
        file_path = DOWNLOAD_DIR / row["file_name"]
        if file_path.exists():
            try:
                file_path.unlink()
            except OSError:
                pass
        conn.execute("DELETE FROM songs WHERE video_id = ?", (video_id,))
        conn.commit()
        return True


def cleanup_old_songs(cache_days: int) -> int:
    if cache_days <= 0:
        return 0
    cutoff = time.time() - (cache_days * 86400)
    removed = 0
    with _connect() as conn:
        rows = conn.execute(
            "SELECT video_id, file_name FROM songs WHERE last_accessed_at < ?",
            (cutoff,),
        ).fetchall()
        for row in rows:
            file_path: Path = DOWNLOAD_DIR / row["file_name"]
            if file_path.exists():
                try:
                    file_path.unlink()
                except OSError:
                    pass
            conn.execute("DELETE FROM songs WHERE video_id = ?", (row["video_id"],))
            removed += 1
        conn.commit()
    return removed
