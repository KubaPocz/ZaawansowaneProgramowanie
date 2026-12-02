class Rating:
    def __init__(self, userId, movieId, rating, timestamp):
        self.userId = userId
        self.movieId = movieId
        self.rating = rating
        self.timestamp = timestamp

    def __repr__(self):
        return f"Rating(user={self.userId}, movie={self.movieId}, rating={self.rating})"
