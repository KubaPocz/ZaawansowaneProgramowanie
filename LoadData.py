"""Jednorazowy import CSV do SQLite.

    python load_data.py --data-dir data
"""
import argparse
import csv
from itertools import islice
from pathlib import Path

from sqlalchemy import delete, insert

from Database import init_db, session_scope
from Models.Link import Link
from Models.Movie import Movie
from Models.Rating import Rating
from Models.Tag import Tag

BATCH = 10_000


def _read(path: Path):
    with path.open(newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def _bulk_insert(session, model, rows) -> int:
    it = iter(rows)
    total = 0
    while batch := list(islice(it, BATCH)):
        session.execute(insert(model), batch)
        total += len(batch)
    return total


def _opt_int(value):
    return int(value) if value else None


def load(data_dir: Path) -> None:
    init_db()
    with session_scope() as s:
        # idempotentnie: czyścimy od tabel zależnych
        for model in (Rating, Tag, Link, Movie):
            s.execute(delete(model))

        movies = [
            {"id": int(r["movieId"]), "title": r["title"], "genres": r["genres"]}
            for r in _read(data_dir / "movies.csv")
        ]
        ids = {m["id"] for m in movies}
        print("movies :", _bulk_insert(s, Movie, movies))

        links = (
            {"movieId": int(r["movieId"]), "imdbId": r["imdbId"] or None, "tmdbId": _opt_int(r["tmdbId"])}
            for r in _read(data_dir / "links.csv")
            if int(r["movieId"]) in ids
        )
        print("links  :", _bulk_insert(s, Link, links))

        ratings = (
            {
                "userId": int(r["userId"]),
                "movieId": int(r["movieId"]),
                "rating": float(r["rating"]),
                "timestamp": int(r["timestamp"]),
            }
            for r in _read(data_dir / "ratings.csv")
            if int(r["movieId"]) in ids
        )
        print("ratings:", _bulk_insert(s, Rating, ratings))

        tags = (
            {
                "userId": int(r["userId"]),
                "movieId": int(r["movieId"]),
                "tag": r["tag"],
                "timestamp": int(r["timestamp"]),
            }
            for r in _read(data_dir / "tags.csv")
            if int(r["movieId"]) in ids
        )
        print("tags   :", _bulk_insert(s, Tag, tags))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    load(parser.parse_args().data_dir)