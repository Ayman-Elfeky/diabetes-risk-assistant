"""
Load the medical knowledge graph (artifacts/seed_neo4j.cypher) into Neo4j,
then count nodes and relationships to verify. Safe to re-run: the file uses MERGE.
"""
import os

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()
driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD")),
)

with open("artifacts/seed_neo4j.cypher", encoding="utf-8") as f:
    cypher_script = f.read()

with driver.session() as session:
    session.run(cypher_script).consume()          # consume() makes any error show up here
    nodes = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]
    rels = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]

driver.close()
print(f"Seeded Neo4j: {nodes} nodes, {rels} relationships (expected 21 and 35)")