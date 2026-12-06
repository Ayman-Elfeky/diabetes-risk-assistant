import os
from importlib import import_module
from dotenv import load_dotenv

load_dotenv()

USE_LOCAL_LLM = os.getenv("USE_LOCAL_LLM", "false").lower() == "true"

_ollama = import_module("langchain_ollama")
ChatOllama = _ollama.ChatOllama
OllamaEmbeddings = _ollama.OllamaEmbeddings

embeddings = OllamaEmbeddings(model="nomic-embed-text")

def get_llm():
    if USE_LOCAL_LLM:
        return ChatOllama(model="qwen3:4b", temperature=0, num_ctx=4096)
    ChatGoogleGenerativeAI = import_module("langchain_google_genai").ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        thinking_level="medium",   # Google recommends medium/high for multi-step tool calling
    )