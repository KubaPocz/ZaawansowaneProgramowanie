from sqlalchemy import Float, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from Database import Base


class Rating(Base):
    __tablename__ = "ratings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # klucz techniczny
    userId: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    movieId: Mapped[int] = mapped_column(ForeignKey("movies.movieId", ondelete="CASCADE"), nullable=False, index=True)
    rating: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[int] = mapped_column(Integer, nullable=False)

    movie = relationship("Movie", back_populates="ratings")

    __table_args__ = (Index("ix_ratings_user_movie", "userId", "movieId"),)

    def __init__(self, userId, movieId, rating, timestamp):
        self.userId = userId
        self.movieId = movieId
        self.rating = rating
        self.timestamp = timestamp

    def __repr__(self):
        return f"Rating(user={self.userId}, movie={self.movieId}, rating={self.rating})"