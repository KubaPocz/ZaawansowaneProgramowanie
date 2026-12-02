import sqlite3
from typing import Optional

from fastapi import Depends, FastAPI, Query

import Repository as repo
from Database import get_connection, init_db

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
    conn: sqlite3.Connection = Depends(get_connection),
):
    return [link.__dict__ for link in repo.list_links(conn, limit, offset)]


@app.get("/movies")
def load_movies(
    limit: Optional[int] = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    conn: sqlite3.Connection = Depends(get_connection),
):
    return [movie.__dict__ for movie in repo.list_movies(conn, limit, offset)]


@app.get("/ratings")
def load_ratings(
    limit: Optional[int] = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    conn: sqlite3.Connection = Depends(get_connection),
):
    return [rating.__dict__ for rating in repo.list_ratings(conn, limit, offset)]


@app.get("/tags")
def load_tags(
    limit: Optional[int] = Query(None, ge=1),
    offset: int = Query(0, ge=0),
    conn: sqlite3.Connection = Depends(get_connection),
):
    return [tag.__dict__ for tag in repo.list_tags(conn, limit, offset)]
