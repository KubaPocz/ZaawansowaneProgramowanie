from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from Database import Base


class Movie(Base):
    __tablename__ = "movies"

    # atrybuty jak w starej klasie (id, title, genres); kolumna jak w CSV (movieId)
    id: Mapped[int] = mapped_column("movieId", Integer, primary_key=True, autoincrement=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    genres: Mapped[str] = mapped_column(String, nullable=False, default="")

    link = relationship("Link", back_populates="movie", uselist=False, cascade="all, delete-orphan")
    ratings = relationship("Rating", back_populates="movie", cascade="all, delete-orphan")
    tags = relationship("Tag", back_populates="movie", cascade="all, delete-orphan")

    # zachowuje stare wywołanie pozycyjne: Movie(id, title, genres)
    def __init__(self, id, title, genres):
        self.id = id
        self.title = title
        self.genres = genres

    def __repr__(self):
        return f"Movie(id={self.id}, title={self.title!r})"
