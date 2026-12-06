"""
Graph tool: query the Neo4j medical knowledge graph.
Returns every relationship of the matching node(s), each in its true direction,
with node types and screening-test thresholds, as JSON.
"""
import json
import os

from dotenv import load_dotenv
from langchain_core.tools import tool
from neo4j import GraphDatabase

load_dotenv()
URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")

# Only connect if the settings exist, so a missing .env cannot crash the app at startup
driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD)) if URI and USER and PASSWORD else None

CYPHER = """
MATCH (n)-[r]-(m)
WHERE toLower(n.name) CONTAINS toLower($entity)
RETURN DISTINCT
       startNode(r).name       AS source,
       labels(startNode(r))[0] AS source_type,
       type(r)                 AS relationship,
       endNode(r).name         AS target,
       labels(endNode(r))[0]   AS target_type,
       endNode(r).threshold    AS target_threshold
ORDER BY relationship, source, target
LIMIT 40
"""


@tool
def query_medical_graph(entity: str) -> str:
    """Look up facts in the diabetes medical knowledge graph (Neo4j).

    The graph links Conditions (Type 2 Diabetes, Prediabetes, Type 1 Diabetes,
    Gestational Diabetes), RiskFactors (high BMI, hypertension, heart disease,
    age 35 or older, smoking history, physical inactivity, family history),
    Symptoms, and ScreeningTests (HbA1c, fasting plasma glucose, OGTT, random
    plasma glucose, islet autoantibody) with their diagnostic thresholds.
    Relationship types: INCREASES_RISK_OF, CAN_PROGRESS_TO, INCREASES_FUTURE_RISK_OF,
    HAS_SYMPTOM, DIAGNOSED_BY.
    Pass ONE entity name or part of one, for example "Prediabetes", "Hypertension" or "HbA1c".
    Returns every relationship of the matching node(s) as source -> relationship -> target.
    Only state facts that appear in the returned relations.
    """
    if driver is None:
        return json.dumps({"status": "error",
                           "message": "Neo4j is not configured: set NEO4J_URI, NEO4J_USERNAME and NEO4J_PASSWORD in .env"})
    if not entity or not entity.strip():
        return json.dumps({"status": "error", "message": "entity must not be empty"})
    try:
        with driver.session() as session:
            records = session.run(CYPHER, entity=entity.strip()).data()
        # drop empty fields (only screening tests have a threshold)
        relations = [{k: v for k, v in rec.items() if v is not None} for rec in records]
        if not relations:
            return json.dumps({"status": "success", "entity": entity, "relations": [],
                               "note": f"No graph relationships found for '{entity}'. Try a shorter or different name."})
        return json.dumps({"status": "success", "entity": entity,
                           "count": len(relations), "relations": relations})
    except Exception as e:
        return json.dumps({"status": "error",
                           "message": f"graph query failed (is the Aura instance running?): {e}"})