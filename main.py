from typing import Optional

from fastapi import Depends, FastAPI, Query
from sqlalchemy.orm import Session

import Repository as repo
from Database import get_session, init_db

app = FastAPI()


@app.on_event("startup")
def on_startup():
    init_db()  # tworzy tabele, jeśli ich nie ma


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/links")
def load_links(
    limit: Optional[int] = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    return [
        {"movieId": l.movieId, "imdbId": l.imdbId, "tmdbId": l.tmdbId}
        for l in repo.list_links(session, limit, offset)
    ]


@app.get("/movies")
def load_movies(
    limit: Optional[int] = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    return [
        {"id": m.id, "title": m.title, "genres": m.genres.split("|") if m.genres else []}
        for m in repo.list_movies(session, limit, offset)
    ]


@app.get("/ratings")
def load_ratings(
    limit: Optional[int] = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    return [
        {"userId": r.userId, "movieId": r.movieId, "rating": r.rating, "timestamp": r.timestamp}
        for r in repo.list_ratings(session, limit, offset)
    ]


@app.get("/tags")
def load_tags(
    limit: Optional[int] = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    return [
        {"userId": t.userId, "movieId": t.movieId, "tag": t.tag, "timestamp": t.timestamp}
        for t in repo.list_tags(session, limit, offset)
    ]