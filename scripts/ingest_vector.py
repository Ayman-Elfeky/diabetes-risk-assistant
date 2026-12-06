"""
Build the ChromaDB vector store from data/guidelines.txt.

The file is made of sections: a title line, then the section text, then a blank line.
Each section is split into chunks of up to 800 characters. Every chunk starts with its
section title and stores it as metadata, so the agent can say where a fact came from.
Re-running this script rebuilds the store from scratch (no duplicate chunks).
"""
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from agent.llm_config import embeddings

PERSIST_DIR = "artifacts/chroma_db"
COLLECTION = "diabetes_guides"
SOURCE = "data/guidelines.txt (summary of ADA and CDC guidance)"

with open("data/guidelines.txt", encoding="utf-8") as f:
    sections = [s.strip() for s in f.read().split("\n\n") if s.strip()]

splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
docs = []
for section in sections:
    title, _, body = section.partition("\n")          # first line = section title
    for i, chunk in enumerate(splitter.split_text(body)):
        docs.append(Document(
            page_content=f"{title}\n{chunk}",          # title inside the text too
            metadata={"section": title, "part": i + 1, "source": SOURCE},
        ))

# Start from an empty collection so re-running never creates duplicates
Chroma(collection_name=COLLECTION, embedding_function=embeddings,
       persist_directory=PERSIST_DIR).delete_collection()

Chroma.from_documents(docs, embeddings, collection_name=COLLECTION,
                      persist_directory=PERSIST_DIR)

print(f"Indexed {len(docs)} chunks from {len(sections)} sections into {PERSIST_DIR}")
for d in docs:
    print(f"  - {d.metadata['section']} (part {d.metadata['part']}, {len(d.page_content)} chars)")
