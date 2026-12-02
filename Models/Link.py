class Link:
    def __init__(self, movieId, imdbId, tmdbId):
        self.movieId = movieId
        self.imdbId = imdbId
        self.tmdbId = tmdbId

    def __repr__(self):
        return f"Link(movie={self.movieId}, imdb={self.imdbId}, tmdb={self.tmdbId})"
