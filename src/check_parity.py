import argparse, csv, sys
from tabulate import tabulate
from config import RESULTS
from db import get_neo, get_pg
from prepare_data import SIZES

COUNTS = {
    "users": ("MATCH (n:User) RETURN count(n)", "SELECT COUNT(*) FROM users"),
    "movies": ("MATCH (n:Movie) RETURN count(n)", "SELECT COUNT(*) FROM movies"),
    "genres": ("MATCH (n:Genre) RETURN count(n)", "SELECT COUNT(*) FROM genres"),
    "tags": ("MATCH (n:Tag) RETURN count(n)", "SELECT COUNT(DISTINCT tag) FROM tags"),
    "ratings": ("MATCH ()-[r:RATED]->() RETURN count(r)", "SELECT COUNT(*) FROM ratings"),
    "liked": ("MATCH ()-[r:LIKED]->() RETURN count(r)", "SELECT COUNT(*) FROM liked"),
    "movie genres": ("MATCH ()-[r:IN_GENRE]->() RETURN count(r)", "SELECT COUNT(*) FROM movie_genres"),
    "tag applications": ("MATCH ()-[r:HAS_TAG]->() RETURN sum(r.count)", "SELECT COUNT(*) FROM tags"),
}

GENRES = (
    """
    MATCH (g:Genre)<-[:IN_GENRE]-(:Movie)<-[r:RATED]-(:User)
    RETURN g.name AS genre, count(r) AS n
    ORDER BY genre
    """,
    """
    SELECT g.name, COUNT(*) AS n
    FROM genres AS g
    JOIN movie_genres AS mg USING (genre_id)
    JOIN ratings AS r USING (movie_id)
    GROUP BY g.name
    ORDER BY g.name
    """,
)

TOP_LIKED = (
    """
    MATCH (m:Movie)
    WITH m, COUNT { (m)<-[:LIKED]-() } AS n
    ORDER BY n DESC, m.id
    LIMIT 5
    RETURN m.title, n
    """,
    """
    SELECT m.title, t.n
    FROM (
      SELECT movie_id, COUNT(*) AS n
      FROM liked
      GROUP BY movie_id
      ORDER BY n DESC, movie_id
      LIMIT 5
    ) AS t
    JOIN movies AS m USING (movie_id)
    ORDER BY t.n DESC, t.movie_id
    """,
)

REACH = {
    2: (
        """
        MATCH (:Movie {id: $movie})<-[:LIKED]-(u:User)
        WITH DISTINCT u
        MATCH (u)-[:LIKED]->(m:Movie WHERE m.id <> $movie)
        RETURN count(DISTINCT m)
        """,
        """
        WITH u1 AS (SELECT DISTINCT user_id FROM liked WHERE movie_id = %(movie)s)
        SELECT COUNT(DISTINCT movie_id)
        FROM u1 JOIN liked USING (user_id)
        WHERE movie_id <> %(movie)s
        """,
    ),
    4: (
        """
        MATCH (:Movie {id: $movie})<-[:LIKED]-(u1:User)
        WITH DISTINCT u1
        MATCH (u1)-[:LIKED]->(m2:Movie)
        WITH DISTINCT m2
        MATCH (m2)<-[:LIKED]-(u3:User)
        WITH DISTINCT u3
        MATCH (u3)-[:LIKED]->(m4:Movie WHERE m4.id <> $movie)
        RETURN count(DISTINCT m4)
        """,
        """
        WITH u1 AS (SELECT DISTINCT user_id FROM liked WHERE movie_id = %(movie)s),
        m2 AS (SELECT DISTINCT movie_id FROM u1 JOIN liked USING (user_id)),
        u3 AS (SELECT DISTINCT user_id FROM m2 JOIN liked USING (movie_id))
        SELECT COUNT(DISTINCT movie_id)
        FROM u3 JOIN liked USING (user_id)
        WHERE movie_id <> %(movie)s
        """,
    ),
}

MEDIAN_MOVIE = """
    WITH likes AS (SELECT movie_id, COUNT(*) AS n FROM liked GROUP BY movie_id)
    SELECT MIN(movie_id)
    FROM likes
    WHERE n = (SELECT PERCENTILE_DISC(0.5) WITHIN GROUP (ORDER BY n) FROM likes)
"""


def run_both(ses, con, pair, **params):
    neo = [tuple(r.values()) for r in ses.run(pair[0], **params)]
    pg = con.execute(pair[1], params or None).fetchall()
    return neo, pg


def compare_lists(name, neo, pg):
    n = max(len(neo), len(pg))
    neo, pg = neo + [("missing", "")] * (n - len(neo)), pg + [("missing", "")] * (n - len(pg))
    return [[f"{name} {i + 1}", f"{a[0]}: {a[1]}", f"{b[0]}: {b[1]}", a == b] for i, (a, b) in enumerate(zip(neo, pg))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", choices=list(SIZES), default="S")
    ap.add_argument("--movie", type=int, help="start movie, default is one with a median number of likes")
    args = ap.parse_args()

    rows = []
    with get_neo() as drv, drv.session() as ses, get_pg() as con:
        loaded = con.execute(COUNTS["users"][1]).fetchone()[0]
        if loaded != SIZES[args.size]:
            sys.exit(f"PostgreSQL holds {loaded} users, size {args.size} needs {SIZES[args.size]}")
        for name, pair in COUNTS.items():
            neo, pg = run_both(ses, con, pair)
            rows.append([f"count {name}", neo[0][0], pg[0][0], neo == pg])
        rows += compare_lists("ratings per genre", *run_both(ses, con, GENRES))
        rows += compare_lists("most liked", *run_both(ses, con, TOP_LIKED))
        movie = args.movie or con.execute(MEDIAN_MOVIE).fetchone()[0]
        for hops, pair in REACH.items():
            neo, pg = run_both(ses, con, pair, movie=movie)
            rows.append([f"movies within {hops} hops of movie {movie}", neo[0][0], pg[0][0], neo == pg])

    rows = [[*r[:3], "OK" if r[3] else "MISMATCH"] for r in rows]
    head = ["check", "neo4j", "postgres", "result"]
    print(tabulate(rows, headers=head, disable_numparse=True))
    with open(RESULTS / f"parity_{args.size}.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([head, *rows])
    bad = sum(r[3] != "OK" for r in rows)
    print(f"\n{len(rows) - bad} of {len(rows)} checks OK")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
