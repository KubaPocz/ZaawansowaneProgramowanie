class Movie:
    def __init__(self, id, title, genres):
        self.id = id
        self.title = title
        self.genres = genres

    def __repr__(self):
        return f"Movie(id={self.id}, title={self.title!r})"
