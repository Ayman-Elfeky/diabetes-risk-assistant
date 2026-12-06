"""
Vector tool: semantic search over the diabetes guidelines stored in ChromaDB.
Returns the 3 most relevant passages with their section titles, as JSON.
"""
import json

from langchain_chroma import Chroma
from langchain_core.tools import tool

from agent.llm_config import embeddings

vectorstore = Chroma(
    collection_name="diabetes_guides",
    embedding_function=embeddings,           # must be the same model used in ingestion
    persist_directory="artifacts/chroma_db",
)


@tool
def search_diabetes_guidelines(query: str) -> str:
    """Search diabetes health-education guidelines (summary of ADA and CDC guidance) by meaning.

    Covers: diabetes types, diagnostic thresholds (HbA1c, fasting glucose, OGTT, random
    glucose), risk factors, screening age and frequency, prevention, weight loss,
    exercise, nutrition, smoking, next steps after a result, and limits of HbA1c.
    Use a short, specific query, for example "HbA1c threshold for prediabetes" or
    "recommended weekly exercise".
    Returns the 3 most relevant passages with their section titles.
    Only state facts that appear in the returned passages.
    """
    if not query or not query.strip():
        return json.dumps({"status": "error", "message": "query must not be empty"})
    try:
        docs = vectorstore.similarity_search(query, k=3)
        if not docs:
            return json.dumps({"status": "error",
                               "message": "guideline database is empty; run python -m scripts.ingest_vector"})
        return json.dumps({
            "status": "success",
            "query": query,
            "passages": [
                {"rank": i + 1, "section": d.metadata.get("section", "unknown"), "text": d.page_content}
                for i, d in enumerate(docs)
            ],
        })
    except Exception as e:
        return json.dumps({"status": "error",
                           "message": f"guideline search failed (is Ollama running?): {e}"})
