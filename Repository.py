"""Zapytania do bazy - zastępują czytanie z plików.
Każda funkcja dostaje Session (Depends(get_session) albo session_scope())."""
from __future__ import annotations
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from Models.Movie import Movie
from Models.Rating import Rating
from Models.Tag import Tag
from Models.Link import Link  # dodaj obok pozostałych importów modeli


def list_movies(session: Session, limit: int | None = None, offset: int = 0) -> list[Movie]:
    stmt = select(Movie).order_by(Movie.id).limit(limit).offset(offset)
    return list(session.scalars(stmt))


def list_links(session: Session, limit: int | None = None, offset: int = 0) -> list[Link]:
    stmt = select(Link).order_by(Link.movieId).limit(limit).offset(offset)
    return list(session.scalars(stmt))


def list_ratings(session: Session, limit: int | None = None, offset: int = 0) -> list[Rating]:
    stmt = select(Rating).order_by(Rating.id).limit(limit).offset(offset)
    return list(session.scalars(stmt))


def list_tags(session: Session, limit: int | None = None, offset: int = 0) -> list[Tag]:
    stmt = select(Tag).order_by(Tag.id).limit(limit).offset(offset)
    return list(session.scalars(stmt))

def get_movie(session: Session, movie_id: int) -> Movie | None:
    return session.get(Movie, movie_id)


def search_movies_by_title(session: Session, text: str, limit: int = 50) -> list[Movie]:
    return list(session.scalars(select(Movie).where(Movie.title.ilike(f"%{text}%")).limit(limit)))


def movies_by_genre(session: Session, genre: str) -> list[Movie]:
    return list(session.scalars(select(Movie).where(Movie.genres.contains(genre))))


def ratings_for_movie(session: Session, movie_id: int) -> list[Rating]:
    return list(session.scalars(select(Rating).where(Rating.movieId == movie_id)))


def average_rating(session: Session, movie_id: int) -> float | None:
    return session.scalar(select(func.avg(Rating.rating)).where(Rating.movieId == movie_id))


def top_rated(session: Session, min_votes: int = 50, limit: int = 10):
    stmt = (
        select(Movie.id, Movie.title, func.avg(Rating.rating).label("avg"), func.count(Rating.id).label("votes"))
        .join(Rating, Rating.movieId == Movie.id)
        .group_by(Movie.id)
        .having(func.count(Rating.id) >= min_votes)
        .order_by(func.avg(Rating.rating).desc())
        .limit(limit)
    )
    return session.execute(stmt).all()


def tags_for_movie(session: Session, movie_id: int) -> list[str]:
    return list(session.scalars(select(Tag.tag).where(Tag.movieId == movie_id)))