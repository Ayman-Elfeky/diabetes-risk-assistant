import json
from langchain_chroma import Chroma
from langchain_core.tools import tool
from agent.llm_config import embeddings

vectorstore = Chroma(
    persist_directory="artifacts/chroma_db",
    embedding_function=embeddings,
    collection_name="diabetes_guides"
)

@tool
def search_diabetes_guidelines(query: str) -> str:
    """Searches medical education documents for diabetes prevention, diet, exercise, and diagnostic thresholds."""
    try:
        docs = vectorstore.similarity_search(query, k=3)
        passages = [d.page_content for d in docs]
        return json.dumps({"status": "success", "passages": passages})
    except Exception as e:
        return json.dumps({
            "status": "error",
            "message": str(e)
        })