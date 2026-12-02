from Database import session_scope
import Repository as repo


def header(text):
    print(f"\n=== {text} ===")


with session_scope() as s:
    m = repo.get_movie(s, 1)

    header("Film")
    print(f"{m.title}  [id={m.id}]")
    print(f"Gatunki: {', '.join(m.genres.split('|'))}")
    print(f"IMDb: https://www.imdb.com/title/tt{m.link.imdbId}/")

    header("Statystyki")
    print(f"Średnia ocena: {repo.average_rating(s, 1):.2f}  ({len(m.ratings)} ocen)")
    print(f"Tagi: {', '.join(sorted(set(repo.tags_for_movie(s, 1))))}")

    header("Wyszukiwanie: 'toy story'")
    for movie in repo.search_movies_by_title(s, "toy story"):
        print(f"  {movie.id:>6}  {movie.title}")

    header("Top 5 (min. 50 ocen)")
    print(f"  {'#':<3}{'Tytuł':<50}{'Śr.':>6}{'Ocen':>7}")
    for i, row in enumerate(repo.top_rated(s, min_votes=50, limit=5), start=1):
        title = row.title if len(row.title) <= 47 else row.title[:44] + "..."
        print(f"  {i:<3}{title:<50}{row.avg:>6.2f}{row.votes:>7}")

    header("Przykładowe oceny")
    for r in m.ratings[:3]:
        print(f"  user {r.userId:>4} -> {r.rating}")