import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

load_dotenv(ROOT / ".env")

NEO4J_URI = os.environ["NEO4J_URI"]
NEO4J_USER = os.environ["NEO4J_USER"]
NEO4J_PASSWORD = os.environ["NEO4J_PASSWORD"]

PG = {
    "host": os.environ["PG_HOST"],
    "port": int(os.environ["PG_PORT"]),
    "user": os.environ["PG_USER"],
    "password": os.environ["PG_PASSWORD"],
    "dbname": os.environ["PG_DB"],
}
