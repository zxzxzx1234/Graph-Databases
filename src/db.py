import psycopg
from neo4j import GraphDatabase
from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, PG


def get_neo():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def get_pg():
    return psycopg.connect(**PG)


def neo_versions():
    q = "CALL dbms.components() YIELD name, versions, edition WHERE name = 'Neo4j Kernel' RETURN versions[0] AS version, edition"
    with get_neo() as drv:
        rows = drv.execute_query(q).records
        gds = drv.execute_query("CALL gds.version() YIELD gdsVersion RETURN gdsVersion").records
    return rows[0]["version"], rows[0]["edition"], gds[0]["gdsVersion"]


def pg_version():
    with get_pg() as con:
        return con.execute("SHOW server_version").fetchone()[0]


def check():
    version, edition, gds = neo_versions()
    print(f"Neo4j {version} ({edition}), GDS {gds}")
    print(f"PostgreSQL {pg_version()}")


if __name__ == "__main__":
    check()
