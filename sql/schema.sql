DROP VIEW IF EXISTS liked;
DROP TABLE IF EXISTS tags, ratings, movie_genres, genres, movies, users;

CREATE TABLE users (
  user_id INTEGER PRIMARY KEY
);

CREATE TABLE movies (
  movie_id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  year SMALLINT,
  imdb_id TEXT,
  tmdb_id TEXT
);

CREATE TABLE genres (
  genre_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name TEXT NOT NULL UNIQUE
);

CREATE TABLE movie_genres (
  movie_id INTEGER NOT NULL REFERENCES movies,
  genre_id INTEGER NOT NULL REFERENCES genres,
  PRIMARY KEY (movie_id, genre_id)
);

CREATE TABLE ratings (
  user_id INTEGER NOT NULL REFERENCES users,
  movie_id INTEGER NOT NULL REFERENCES movies,
  rating REAL NOT NULL,
  ts BIGINT NOT NULL,
  split TEXT NOT NULL CHECK (split IN ('train', 'test')),
  PRIMARY KEY (user_id, movie_id)
);

CREATE TABLE tags (
  user_id INTEGER NOT NULL REFERENCES users,
  movie_id INTEGER NOT NULL REFERENCES movies,
  tag TEXT NOT NULL,
  ts BIGINT NOT NULL,
  PRIMARY KEY (user_id, movie_id, tag)
);

CREATE VIEW liked AS
SELECT user_id, movie_id, split
FROM ratings
WHERE rating >= 4.0;
