from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from Database import Base


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # klucz techniczny
    userId: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    movieId: Mapped[int] = mapped_column(ForeignKey("movies.movieId", ondelete="CASCADE"), nullable=False, index=True)
    tag: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[int] = mapped_column(Integer, nullable=False)

    movie = relationship("Movie", back_populates="tags")

    def __init__(self, userId, movieId, tag, timestamp):
        self.userId = userId
        self.movieId = movieId
        self.tag = tag
        self.timestamp = timestamp

    def __repr__(self):
        return f"Tag(user={self.userId}, movie={self.movieId}, tag={self.tag!r})"