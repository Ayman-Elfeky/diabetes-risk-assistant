from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from agent.llm_config import embeddings

with open("data/guidelines.txt", "r", encoding="utf-8") as f:
    raw_text = f.read()

splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=50)
chunks = splitter.create_documents([raw_text])

vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    persist_directory="artifacts/chroma_db",
    collection_name="diabetes_guides"
)
print(f"Indexed {len(chunks)} chunks into artifacts/chroma_db")