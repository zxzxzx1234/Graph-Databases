import argparse, csv, sys, time
from tabulate import tabulate
from config import ROOT, RESULTS
from db import get_neo
from prepare_data import LIKE_MIN, OUT, SIZES

NODES = {"User": "users", "Movie": "movies", "Genre": "genres", "Tag": "tags"}
RELS = {
    "RATED": "ratings",
    "LIKED": "liked",
    "IN_GENRE": "movie_genres",
    "TAGGED": "tagged_pairs",
    "HAS_TAG": "movie_tags",
}


def run_file(ses, name, **params):
    text = (ROOT / "cypher" / name).read_text(encoding="utf-8")
    for q in filter(None, map(str.strip, text.split(";"))):
        t0 = time.perf_counter()
        ses.run(q, **params).consume()
        print(f"  {time.perf_counter() - t0:7.1f} s  {step_name(q)}", flush=True)


def step_name(q):
    line = next(s for s in reversed(q.splitlines()) if "MERGE" in s or "CREATE" in s)
    return line.strip()[:80]


def wipe(ses):
    ses.run("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 5000 ROWS").consume()


def expected(size):
    with open(RESULTS / "dataset_stats.csv", encoding="utf-8") as f:
        return next(r for r in csv.DictReader(f) if r["size"] == size)


def check_counts(ses, size):
    stats, rows = expected(size), []
    for name, col in {**NODES, **RELS}.items():
        q = f"MATCH (n:{name}) RETURN count(n)" if name in NODES else f"MATCH ()-[r:{name}]->() RETURN count(r)"
        n, want = ses.run(q).single()[0], int(stats[col])
        rows.append([name, n, want, "OK" if n == want else "MISMATCH"])
    print(tabulate(rows, headers=["label / type", "neo4j", "dataset", "check"]))
    return all(r[3] == "OK" for r in rows)


def save_time(system, size, seconds):
    path = RESULTS / "load_times.csv"
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["system", "size", "seconds"])
        w.writerow([system, size, round(seconds, 2)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", choices=list(SIZES), default="S")
    size = ap.parse_args().size
    if not (OUT / size / "ratings.csv").exists():
        sys.exit("Processed data not found, run src/prepare_data.py first")

    with get_neo() as drv, drv.session() as ses:
        print("Wiping the database")
        wipe(ses)
        print(f"Loading size {size}")
        t0 = time.perf_counter()
        run_file(ses, "schema.cypher")
        run_file(ses, "load.cypher", size=size, like_min=LIKE_MIN)
        ses.run("CALL db.awaitIndexes()").consume()
        seconds = time.perf_counter() - t0
        print(f"Loaded in {seconds:.1f} s")
        if not check_counts(ses, size):
            sys.exit("Counts do not match results/dataset_stats.csv")
    save_time("neo4j", size, seconds)


if __name__ == "__main__":
    main()
