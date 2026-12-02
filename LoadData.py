"""Jednorazowy import CSV do SQLite (czysty sqlite3).

    python LoadData.py --data-dir data
"""
import argparse
import csv
from itertools import islice
from pathlib import Path

from Database import db_connection, init_db

BATCH = 10_000


def _read(path: Path):
    with path.open(newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def _insert_many(conn, sql, rows) -> int:
    it = iter(rows)
    total = 0
    while True:
        batch = list(islice(it, BATCH))
        if not batch:
            return total
        conn.executemany(sql, batch)
        total += len(batch)


def _opt_int(value):
    return int(value) if value else None


def load(data_dir: Path) -> None:
    init_db()
    with db_connection() as conn:
        # idempotentnie: czyścimy od tabel zależnych (klucze obce są włączone)
        for table in ("ratings", "tags", "links", "movies"):
            conn.execute(f"DELETE FROM {table}")

        movies = [
            (int(r["movieId"]), r["title"], r["genres"])
            for r in _read(data_dir / "movies.csv")
        ]
        ids = {m[0] for m in movies}
        print("movies :", _insert_many(conn, "INSERT INTO movies (movieId, title, genres) VALUES (?, ?, ?)", movies))

        links = (
            (int(r["movieId"]), r["imdbId"] or None, _opt_int(r["tmdbId"]))
            for r in _read(data_dir / "links.csv")
            if int(r["movieId"]) in ids
        )
        print("links  :", _insert_many(conn, "INSERT INTO links (movieId, imdbId, tmdbId) VALUES (?, ?, ?)", links))

        ratings = (
            (int(r["userId"]), int(r["movieId"]), float(r["rating"]), int(r["timestamp"]))
            for r in _read(data_dir / "ratings.csv")
            if int(r["movieId"]) in ids
        )
        print("ratings:", _insert_many(
            conn, "INSERT INTO ratings (userId, movieId, rating, timestamp) VALUES (?, ?, ?, ?)", ratings))

        tags = (
            (int(r["userId"]), int(r["movieId"]), r["tag"], int(r["timestamp"]))
            for r in _read(data_dir / "tags.csv")
            if int(r["movieId"]) in ids
        )
        print("tags   :", _insert_many(
            conn, "INSERT INTO tags (userId, movieId, tag, timestamp) VALUES (?, ?, ?, ?)", tags))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    load(parser.parse_args().data_dir)
