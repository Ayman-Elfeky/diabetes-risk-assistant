import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

# Replace neo4j+s:// with neo4j+ssc:// to accept the certificate chain on Windows
uri = os.getenv("NEO4J_URI").replace("neo4j+s://", "neo4j+ssc://")

driver = GraphDatabase.driver(
    uri,
    auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD")),
)

with open("artifacts/seed_neo4j.cypher", "r", encoding="utf-8") as f:
    cypher_script = f.read()

with driver.session() as session:
    session.run(cypher_script)

driver.close()
print("Successfully seeded Neo4j AuraDB!")