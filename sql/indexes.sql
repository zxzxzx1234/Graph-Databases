CREATE INDEX movies_title ON movies (title);
CREATE INDEX movies_year ON movies (year);
CREATE INDEX movie_genres_genre ON movie_genres (genre_id, movie_id);
CREATE INDEX ratings_movie_user ON ratings (movie_id, user_id);
CREATE INDEX liked_user_movie ON ratings (user_id, movie_id) WHERE rating >= 4.0;
CREATE INDEX liked_movie_user ON ratings (movie_id, user_id) WHERE rating >= 4.0;
CREATE INDEX tags_movie_tag ON tags (movie_id, tag);
CREATE INDEX tags_tag_movie ON tags (tag, movie_id);
