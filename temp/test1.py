from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase
import os

# Load .env from project root (parent of temp/)
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

uri = os.getenv("NEO4J_URI")
username = os.getenv("NEO4J_USERNAME")
password = os.getenv("NEO4J_PASSWORD")
database = os.getenv("NEO4J_DATABASE", "neo4j")

if not uri:
    raise SystemExit(
        "NEO4J_URI is empty. Check that .env exists at the project root "
        "and contains NEO4J_URI=neo4j://127.0.0.1:7687 (or bolt://...)."
    )

driver = GraphDatabase.driver(uri, auth=(username, password))

with driver.session(database=database) as session:
    result = session.run("RETURN 'connected' AS message")
    print(result.single()["message"])

driver.close()
