class Tag:
    def __init__(self, userId, movieId, tag, timestamp):
        self.userId = userId
        self.movieId = movieId
        self.tag = tag
        self.timestamp = timestamp

    def __repr__(self):
        return f"Tag(user={self.userId}, movie={self.movieId}, tag={self.tag!r})"
