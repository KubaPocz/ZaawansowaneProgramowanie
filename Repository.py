"""Zapytania do bazy (czysty sqlite3) - zastępują czytanie z plików.
Każda funkcja dostaje połączenie (Depends(get_connection) albo db_connection())."""
from __future__ import annotations

import sqlite3

from Models.Link import Link
from Models.Movie import Movie
from Models.Rating import Rating
from Models.Tag import Tag


# --- wiersz z bazy -> obiekt modelu ---

def _movie(row) -> Movie:
    genres = row["genres"].split("|") if row["genres"] else []
    return Movie(row["movieId"], row["title"], genres)


def _link(row) -> Link:
    return Link(row["movieId"], row["imdbId"], row["tmdbId"])


def _rating(row) -> Rating:
    return Rating(row["userId"], row["movieId"], row["rating"], row["timestamp"])


def _tag(row) -> Tag:
    return Tag(row["userId"], row["movieId"], row["tag"], row["timestamp"])


def _limit(limit):
    return -1 if limit is None else limit  # w SQLite LIMIT -1 = bez limitu


def _like(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


# --- listy (cała tabela, opcjonalnie z limitem) ---

def list_movies(conn: sqlite3.Connection, limit: int | None = None, offset: int = 0) -> list[Movie]:
    rows = conn.execute("SELECT * FROM movies ORDER BY movieId LIMIT ? OFFSET ?", (_limit(limit), offset))
    return [_movie(r) for r in rows]


def list_links(conn: sqlite3.Connection, limit: int | None = None, offset: int = 0) -> list[Link]:
    rows = conn.execute("SELECT * FROM links ORDER BY movieId LIMIT ? OFFSET ?", (_limit(limit), offset))
    return [_link(r) for r in rows]


def list_ratings(conn: sqlite3.Connection, limit: int | None = None, offset: int = 0) -> list[Rating]:
    rows = conn.execute("SELECT * FROM ratings ORDER BY id LIMIT ? OFFSET ?", (_limit(limit), offset))
    return [_rating(r) for r in rows]


def list_tags(conn: sqlite3.Connection, limit: int | None = None, offset: int = 0) -> list[Tag]:
    rows = conn.execute("SELECT * FROM tags ORDER BY id LIMIT ? OFFSET ?", (_limit(limit), offset))
    return [_tag(r) for r in rows]


# --- pojedyncze rekordy i wyszukiwanie ---

def get_movie(conn: sqlite3.Connection, movie_id: int) -> Movie | None:
    row = conn.execute("SELECT * FROM movies WHERE movieId = ?", (movie_id,)).fetchone()
    return _movie(row) if row else None


def get_link(conn: sqlite3.Connection, movie_id: int) -> Link | None:
    row = conn.execute("SELECT * FROM links WHERE movieId = ?", (movie_id,)).fetchone()
    return _link(row) if row else None


def search_movies_by_title(conn: sqlite3.Connection, text: str, limit: int = 50) -> list[Movie]:
    rows = conn.execute(
        "SELECT * FROM movies WHERE title LIKE ? ESCAPE '\\' ORDER BY movieId LIMIT ?",
        (_like(text), limit),
    )
    return [_movie(r) for r in rows]


def movies_by_genre(conn: sqlite3.Connection, genre: str) -> list[Movie]:
    # dopasowanie całego gatunku (po separatorze |), nie fragmentu nazwy
    rows = conn.execute(
        "SELECT * FROM movies WHERE '|' || genres || '|' LIKE ? ESCAPE '\\' ORDER BY movieId",
        (_like("|" + genre + "|"),),
    )
    return [_movie(r) for r in rows]


# --- oceny i tagi ---

def ratings_for_movie(conn: sqlite3.Connection, movie_id: int) -> list[Rating]:
    rows = conn.execute("SELECT * FROM ratings WHERE movieId = ? ORDER BY id", (movie_id,))
    return [_rating(r) for r in rows]


def average_rating(conn: sqlite3.Connection, movie_id: int) -> float | None:
    return conn.execute("SELECT AVG(rating) FROM ratings WHERE movieId = ?", (movie_id,)).fetchone()[0]


def top_rated(conn: sqlite3.Connection, min_votes: int = 50, limit: int = 10) -> list[dict]:
    rows = conn.execute(
        """
        SELECT m.movieId AS id, m.title AS title, AVG(r.rating) AS avg, COUNT(*) AS votes
        FROM movies m
        JOIN ratings r ON r.movieId = m.movieId
        GROUP BY m.movieId
        HAVING COUNT(*) >= ?
        ORDER BY avg DESC
        LIMIT ?
        """,
        (min_votes, limit),
    )
    return [dict(r) for r in rows]


def tags_for_movie(conn: sqlite3.Connection, movie_id: int) -> list[str]:
    rows = conn.execute("SELECT tag FROM tags WHERE movieId = ? ORDER BY id", (movie_id,))
    return [r["tag"] for r in rows]
