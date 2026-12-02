from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


class Link(Base):
    __tablename__ = "links"

    movieId: Mapped[int] = mapped_column(ForeignKey("movies.movieId", ondelete="CASCADE"), primary_key=True)
    imdbId: Mapped[str | None] = mapped_column(String)  # string, żeby nie gubić zer wiodących
    tmdbId: Mapped[int | None] = mapped_column(Integer)

    movie = relationship("Movie", back_populates="link")

    def __init__(self, movieId, imdbId, tmdbId):
        self.movieId = movieId
        self.imdbId = imdbId
        self.tmdbId = tmdbId
