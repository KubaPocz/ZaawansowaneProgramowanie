from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from typing import Iterator

# Ścieżka do pliku bazy ze zmiennej środowiskowej (testy: DATABASE_PATH=:memory: lub inny plik)
DATABASE_PATH = os.getenv("DATABASE_PATH", "movies.db")

# Nazwy tabel i kolumn takie same jak wcześniej, więc istniejący movies.db nadal pasuje.
SCHEMA = """
CREATE TABLE IF NOT EXISTS movies (
    movieId INTEGER PRIMARY KEY,
    title   TEXT NOT NULL,
    genres  TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS links (
    movieId INTEGER PRIMARY KEY REFERENCES movies(movieId) ON DELETE CASCADE,
    imdbId  TEXT,
    tmdbId  INTEGER
);

CREATE TABLE IF NOT EXISTS ratings (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    userId    INTEGER NOT NULL,
    movieId   INTEGER NOT NULL REFERENCES movies(movieId) ON DELETE CASCADE,
    rating    REAL NOT NULL,
    timestamp INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_ratings_userId ON ratings(userId);
CREATE INDEX IF NOT EXISTS ix_ratings_movieId ON ratings(movieId);
CREATE INDEX IF NOT EXISTS ix_ratings_user_movie ON ratings(userId, movieId);

CREATE TABLE IF NOT EXISTS tags (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    userId    INTEGER NOT NULL,
    movieId   INTEGER NOT NULL REFERENCES movies(movieId) ON DELETE CASCADE,
    tag       TEXT NOT NULL,
    timestamp INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_tags_userId ON tags(userId);
CREATE INDEX IF NOT EXISTS ix_tags_movieId ON tags(movieId);
"""


def connect(path=None) -> sqlite3.Connection:
    # check_same_thread=False: FastAPI obsługuje żądanie w puli wątków
    conn = sqlite3.connect(path or DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # dostęp do kolumn po nazwie: row["title"]
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite domyślnie nie pilnuje kluczy obcych
    return conn


@contextmanager
def db_connection(path=None) -> Iterator[sqlite3.Connection]:
    """with db_connection() as conn: ...  (commit na końcu, rollback przy błędzie)"""
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_connection() -> Iterator[sqlite3.Connection]:
    """Dependency do FastAPI: Depends(get_connection)."""
    with db_connection() as conn:
        yield conn


def init_db(path=None) -> None:
    """Tworzy tabele, jeśli ich nie ma."""
    with db_connection(path) as conn:
        conn.executescript(SCHEMA)
