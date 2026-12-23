LOAD CSV WITH HEADERS FROM 'file:///' + $size + '/users.csv' AS row
CALL (row) {
  MERGE (:User {id: toInteger(row.user_id)})
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///' + $size + '/movies.csv' AS row
CALL (row) {
  MERGE (m:Movie {id: toInteger(row.movie_id)})
  SET m.title = row.title,
      m.year = toInteger(row.year),
      m.imdbId = row.imdb_id,
      m.tmdbId = row.tmdb_id
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///' + $size + '/genres.csv' AS row
CALL (row) {
  MERGE (:Genre {name: row.genre})
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///' + $size + '/tags.csv' AS row
WITH DISTINCT row.tag AS tag
CALL (tag) {
  MERGE (:Tag {name: tag})
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///' + $size + '/movie_genres.csv' AS row
CALL (row) {
  MATCH (m:Movie {id: toInteger(row.movie_id)})
  MATCH (g:Genre {name: row.genre})
  MERGE (m)-[:IN_GENRE]->(g)
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///' + $size + '/ratings.csv' AS row
CALL (row) {
  MATCH (u:User {id: toInteger(row.user_id)})
  MATCH (m:Movie {id: toInteger(row.movie_id)})
  MERGE (u)-[r:RATED]->(m)
  SET r.rating = toFloat(row.rating),
      r.ts = toInteger(row.ts),
      r.split = row.split
} IN TRANSACTIONS OF 1000 ROWS;

MATCH (u:User)
CALL (u) {
  MATCH (u)-[r:RATED WHERE r.rating >= $like_min]->(m:Movie)
  MERGE (u)-[l:LIKED]->(m)
  SET l.split = r.split
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///' + $size + '/tags.csv' AS row
WITH row.user_id AS user_id, row.movie_id AS movie_id, min(toInteger(row.ts)) AS ts
CALL (user_id, movie_id, ts) {
  MATCH (u:User {id: toInteger(user_id)})
  MATCH (m:Movie {id: toInteger(movie_id)})
  MERGE (u)-[r:TAGGED]->(m)
  SET r.ts = ts
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///' + $size + '/tags.csv' AS row
WITH row.movie_id AS movie_id, row.tag AS tag, count(*) AS n
CALL (movie_id, tag, n) {
  MATCH (m:Movie {id: toInteger(movie_id)})
  MATCH (t:Tag {name: tag})
  MERGE (m)-[r:HAS_TAG]->(t)
  SET r.count = n
} IN TRANSACTIONS OF 1000 ROWS;
