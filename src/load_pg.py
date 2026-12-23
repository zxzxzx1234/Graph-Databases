import argparse, sys, time
from tabulate import tabulate
from config import ROOT
from db import get_pg
from load_neo4j import expected, save_time
from prepare_data import OUT, SIZES

COPIES = {
    "users": "users (user_id)",
    "movies": "movies (movie_id, title, year, imdb_id, tmdb_id)",
    "genres": "genres (name)",
    "movie_genres": "movie_genres_raw (movie_id, genre)",
    "ratings": "ratings (user_id, movie_id, rating, ts, split)",
    "tags": "tags (user_id, movie_id, tag, ts)",
}
COUNTS = {
    "users": "SELECT COUNT(*) FROM users",
    "movies": "SELECT COUNT(*) FROM movies",
    "genres": "SELECT COUNT(*) FROM genres",
    "movie_genres": "SELECT COUNT(*) FROM movie_genres",
    "ratings": "SELECT COUNT(*) FROM ratings",
    "liked": "SELECT COUNT(*) FROM liked",
    "tag_applications": "SELECT COUNT(*) FROM tags",
    "tags": "SELECT COUNT(DISTINCT tag) FROM tags",
    "tagged_pairs": "SELECT COUNT(*) FROM (SELECT DISTINCT user_id, movie_id FROM tags) AS p",
    "movie_tags": "SELECT COUNT(*) FROM (SELECT DISTINCT movie_id, tag FROM tags) AS p",
}


def timed(con, q, label):
    t0 = time.perf_counter()
    con.execute(q)
    print(f"  {time.perf_counter() - t0:7.1f} s  {label}", flush=True)


def run_file(con, name):
    text = (ROOT / "sql" / name).read_text(encoding="utf-8")
    for q in filter(None, map(str.strip, text.split(";"))):
        timed(con, q, q.splitlines()[0][:80])


def copy_data(con, size):
    con.execute("CREATE TEMP TABLE movie_genres_raw (movie_id INTEGER, genre TEXT)")
    for name, target in COPIES.items():
        q = f"COPY {target} FROM '/import/{size}/{name}.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')"
        timed(con, q, f"COPY {name}")
    q = """
        INSERT INTO movie_genres (movie_id, genre_id)
        SELECT r.movie_id, g.genre_id
        FROM movie_genres_raw AS r
        JOIN genres AS g ON g.name = r.genre
    """
    timed(con, q, "INSERT movie_genres")


def check_counts(con, size):
    stats, rows = expected(size), []
    for name, q in COUNTS.items():
        n, want = con.execute(q).fetchone()[0], int(stats[name])
        rows.append([name, n, want, "OK" if n == want else "MISMATCH"])
    print(tabulate(rows, headers=["table / count", "postgres", "dataset", "check"]))
    return all(r[3] == "OK" for r in rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", choices=list(SIZES), default="S")
    size = ap.parse_args().size
    if not (OUT / size / "ratings.csv").exists():
        sys.exit("Processed data not found, run src/prepare_data.py first")

    with get_pg() as con:
        con.autocommit = True
        print(f"Loading size {size}")
        t0 = time.perf_counter()
        run_file(con, "schema.sql")
        copy_data(con, size)
        run_file(con, "indexes.sql")
        timed(con, "VACUUM (ANALYZE)", "VACUUM ANALYZE")
        seconds = time.perf_counter() - t0
        print(f"Loaded in {seconds:.1f} s")
        if not check_counts(con, size):
            sys.exit("Counts do not match results/dataset_stats.csv")
    save_time("postgres", size, seconds)


if __name__ == "__main__":
    main()
