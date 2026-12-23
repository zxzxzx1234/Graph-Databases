import argparse, sys
import numpy as np, pandas as pd
from config import ROOT, RESULTS

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
SIZES = {"S": 1000, "M": 10000, "L": 30000}
NO_GENRE = "(no genres listed)"
LIKE_MIN = 4.0


def find_raw():
    for name in ["ml-32m", "ml-25m"]:
        if (RAW / name / "ratings.csv").exists():
            return RAW / name
    sys.exit("Raw data not found, run src/download_data.py first")


def read_raw(path):
    ids = {"userId": "int32", "movieId": "int32", "timestamp": "int64"}
    names = {"userId": "user_id", "movieId": "movie_id", "timestamp": "ts"}
    ratings = pd.read_csv(path / "ratings.csv", dtype={**ids, "rating": "float32"}).rename(columns=names)
    tags = pd.read_csv(path / "tags.csv", dtype={**ids, "tag": str}, keep_default_na=False).rename(columns=names)
    movies = pd.read_csv(path / "movies.csv", dtype={"title": str, "genres": str}, keep_default_na=False)
    links = pd.read_csv(path / "links.csv", dtype={"imdbId": str, "tmdbId": str}, keep_default_na=False)
    movies = movies.merge(links, on="movieId", how="left").rename(
        columns={"movieId": "movie_id", "imdbId": "imdb_id", "tmdbId": "tmdb_id"}
    )
    return ratings, tags, movies


def clean_movies(movies):
    movies["title"] = movies["title"].str.strip()
    year = movies["title"].str.extract(r"\((\d{4})(?:[-–]\s*(?:\d{4})?)?\s*\)$")[0]
    movies["year"] = pd.to_numeric(year).astype("Int64")
    return movies


def clean_tags(tags):
    tags["tag"] = tags["tag"].str.strip().str.lower()
    tags = tags[tags["tag"] != ""].sort_values(["user_id", "movie_id", "tag", "ts"])
    return tags.drop_duplicates(["user_id", "movie_id", "tag"])


def add_split(ratings):
    ratings = ratings.sort_values(["user_id", "ts", "movie_id"], ignore_index=True)
    grp = ratings.groupby("user_id")["movie_id"]
    pos, total = grp.cumcount(), grp.transform("size")
    ratings["split"] = np.where(pos >= total - total // 5, "test", "train")
    return ratings


def save(df, folder, name):
    df.to_csv(folder / f"{name}.csv", index=False, lineterminator="\n", encoding="utf-8")


def write_size(size, users, ratings, tags, movies):
    folder = OUT / size
    folder.mkdir(parents=True, exist_ok=True)
    r = ratings[ratings["user_id"].isin(users)]
    t = tags[tags["user_id"].isin(users)]
    m = movies[movies["movie_id"].isin(np.union1d(r["movie_id"], t["movie_id"]))].sort_values("movie_id")
    mg = m[["movie_id", "genres"]].assign(genre=m["genres"].str.split("|")).explode("genre")
    mg = mg.loc[mg["genre"] != NO_GENRE, ["movie_id", "genre"]]
    genres = pd.DataFrame({"genre": sorted(mg["genre"].unique())})

    save(pd.DataFrame({"user_id": np.sort(users)}), folder, "users")
    save(m[["movie_id", "title", "year", "imdb_id", "tmdb_id"]], folder, "movies")
    save(genres, folder, "genres")
    save(mg, folder, "movie_genres")
    save(r[["user_id", "movie_id", "rating", "ts", "split"]], folder, "ratings")
    save(t[["user_id", "movie_id", "tag", "ts"]], folder, "tags")

    return {
        "size": size,
        "users": len(users),
        "movies": len(m),
        "genres": len(genres),
        "movie_genres": len(mg),
        "tags": t["tag"].nunique(),
        "movie_tags": len(t.drop_duplicates(["movie_id", "tag"])),
        "tag_applications": len(t),
        "tagged_pairs": len(t.drop_duplicates(["user_id", "movie_id"])),
        "ratings": len(r),
        "liked": int((r["rating"] >= LIKE_MIN).sum()),
        "avg_ratings_per_user": round(len(r) / len(users), 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    raw = find_raw()
    print(f"Reading {raw.name}")
    ratings, tags, movies = read_raw(raw)
    order = np.random.default_rng(args.seed).permutation(np.sort(ratings["user_id"].unique()))

    largest = order[: max(SIZES.values())]
    ratings = add_split(ratings[ratings["user_id"].isin(largest)])
    tags = clean_tags(tags[tags["user_id"].isin(largest)].copy())
    movies = clean_movies(movies)

    stats = []
    for size, n in SIZES.items():
        print(f"Writing {size}")
        stats.append(write_size(size, order[:n], ratings, tags, movies))
    stats = pd.DataFrame(stats)
    RESULTS.mkdir(exist_ok=True)
    stats.to_csv(RESULTS / "dataset_stats.csv", index=False, lineterminator="\n")
    print(stats.set_index("size").T.to_string())


if __name__ == "__main__":
    main()
