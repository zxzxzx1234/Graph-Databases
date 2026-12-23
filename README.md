# Graph-Databases

University project for the course "Baze de date, de la NoSQL la Vector DBs" (BDNV), topic T6 - Graph Databases. We model the MovieLens dataset as a graph in Neo4j, query it with Cypher (traversals, shortest paths, pattern matching) and compare readability and performance with an equivalent relational model in PostgreSQL. A Python API and a web interface show the traversals and the recommendations.

## How to run

```powershell
Copy-Item .env.example .env
docker compose up -d --wait
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src/db.py
python src/sysinfo.py
python src/download_data.py
python src/prepare_data.py --seed 42
python src/load_neo4j.py --size S
python src/load_pg.py --size S
python src/check_parity.py --size S
```

The passwords in `.env` should be changed before the first start of the containers.

## Dataset

Work in progress.

## Architecture

Work in progress.

## Data model

Work in progress.

## Queries

Work in progress.

## Results

Work in progress.

## References

Work in progress.
