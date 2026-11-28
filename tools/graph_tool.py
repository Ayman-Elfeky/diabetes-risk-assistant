import json
import os
from dotenv import load_dotenv
from langchain_core.tools import tool
from neo4j import GraphDatabase

load_dotenv()

# Replace neo4j+s:// with neo4j+ssc:// to accept the certificate chain on Windows
uri = os.getenv("NEO4J_URI").replace("neo4j+s://", "neo4j+ssc://")

driver = GraphDatabase.driver(
    uri,
    auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD")),
)

@tool
def query_medical_graph(entity: str) -> str:
    """Queries the medical knowledge graph for relationships between conditions, symptoms, risk factors, and screening tests."""
    cypher = """
    MATCH (n)-(r)-(m)
    WHERE toLower(n.name) CONTAINS toLower($entity)
    RETURN n.name AS source, type(r) AS relationship, m.name AS target
    LIMIT 15
    """
    
    try:
        with driver.session() as session:
            records = session.run(cypher, entity=entity).data()
        if not records:
            return json.dumps({
                "status": "success",
                "relations": [],
                "note": f"No graph relationships found for '{entity}'."
            })
        return json.dumps({
            "status": "success",
            "relations": records
        })
    except Exception as e:
        return json.dumps({
            "status": "error",
            "message": str(e)
        })
    