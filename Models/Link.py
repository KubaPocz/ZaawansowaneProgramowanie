from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional

from Database import Base


class Link(Base):
    __tablename__ = "links"

    movieId: Mapped[Optional[int]] = mapped_column(ForeignKey("movies.movieId", ondelete="CASCADE"), primary_key=True)
    imdbId: Mapped[Optional[str]] = mapped_column(String)  # string, żeby nie gubić zer wiodących
    tmdbId: Mapped[Optional[int]] = mapped_column(Integer)

    movie = relationship("Movie", back_populates="link")

    def __init__(self, movieId, imdbId, tmdbId):
        self.movieId = movieId
        self.imdbId = imdbId
        self.tmdbId = tmdbId

    def __repr__(self):
        return f"Link(movie={self.movieId}, imdb={self.imdbId}, tmdb={self.tmdbId})"