"""Przechowywanie statusów zadań w SQLite (współdzielone przez API i workery)."""
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.config import DB_PATH

STATUS_QUEUED = "queued"
STATUS_PROCESSING = "processing"
STATUS_DONE = "done"
STATUS_FAILED = "failed"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _connect(db_path: Path = None) -> Iterator[sqlite3.Connection]:
    """Otwiera połączenie, zatwierdza zmiany i zawsze je zamyka.
    Samo `with sqlite3.connect(...)` tylko zatwierdza transakcję i zostawia plik bazy otwarty."""
    connection = sqlite3.connect(db_path or DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_db(db_path: Path = None) -> None:
    with _connect(db_path) as connection:
        # WAL pozwala workerom pisać równolegle z odczytami API
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                source_type TEXT NOT NULL,
                source TEXT NOT NULL,
                status TEXT NOT NULL,
                people_count INTEGER,
                output_path TEXT,
                error TEXT,
                worker TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)


def create_task(source_type: str, source: str) -> str:
    task_id = str(uuid.uuid4())
    now = _now()
    with _connect() as connection:
        connection.execute(
            "INSERT INTO tasks (id, source_type, source, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (task_id, source_type, source, STATUS_QUEUED, now, now),
        )
    return task_id


def mark_processing(task_id: str, worker: str) -> None:
    with _connect() as connection:
        connection.execute(
            "UPDATE tasks SET status = ?, worker = ?, updated_at = ? WHERE id = ?",
            (STATUS_PROCESSING, worker, _now(), task_id),
        )


def mark_done(task_id: str, people_count: int, output_path: str) -> None:
    with _connect() as connection:
        connection.execute(
            "UPDATE tasks SET status = ?, people_count = ?, output_path = ?, updated_at = ? WHERE id = ?",
            (STATUS_DONE, people_count, output_path, _now(), task_id),
        )


def mark_failed(task_id: str, error: str) -> None:
    with _connect() as connection:
        connection.execute(
            "UPDATE tasks SET status = ?, error = ?, updated_at = ? WHERE id = ?",
            (STATUS_FAILED, error, _now(), task_id),
        )


def get_task(task_id: str) -> dict | None:
    with _connect() as connection:
        row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return dict(row) if row else None


def count_by_status() -> dict:
    with _connect() as connection:
        rows = connection.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status").fetchall()
    return {row["status"]: row["n"] for row in rows}
