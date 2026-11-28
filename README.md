# 🩺 Diabetes Risk Assessment Assistant

A multi-tool AI assistant built with **LangGraph** that evaluates diabetes risk and answers clinical guideline questions by orchestrating three specialized tools:

1. **Scikit-Learn Random Forest Classifier** — Predicts diabetes risk probability from tabular patient metrics (`age`, `bmi`, `HbA1c_level`, `blood_glucose_level`, `hypertension`, `heart_disease`, `smoking_history`, `gender`).
2. **ChromaDB Vector RAG** — Retrieves relevant diagnostic thresholds and lifestyle prevention guidelines from ADA and CDC documentation using local Ollama embeddings (`nomic-embed-text`).
3. **Neo4j Knowledge Graph (Graph RAG)** — Queries structured medical relationships (`HAS_SYMPTOM`, `DIAGNOSED_BY`, `INCREASES_RISK_OF`, `CAN_PROGRESS_TO`) across conditions, symptoms, risk factors, and screening tests in Neo4j AuraDB.

> **Disclaimer:** This system is an academic AI prototype built for educational decision-support demonstration only and does not provide medical diagnosis.

---

## 🏗️ System Architecture

```text
User Query (Streamlit UI - app.py)
       │
       ▼
┌─────────────────────────────────────────┐
│        LangGraph ReAct Agent Loop       │
│  (Gemini 3.5 Flash Lite / Local Qwen3:4b)    │
└──────┬─────────────┬─────────────┬──────┘
       │             │             │
       ▼             ▼             ▼
┌─────────────┐ ┌──────────┐ ┌───────────┐
│  ML Tool    │ │ Vector   │ │ Graph     │
│ RandomForest│ │ ChromaDB │ │ Neo4j DB  │
└─────────────┘ └──────────┘ └───────────┘
```

---

## 📂 Project Structure

```text
diabetes_agent/
├── agent/
│   ├── graph_agent.py          # LangGraph state machine, routing & max-iteration cap
│   └── llm_config.py           # LLM (Gemini / Ollama) and embedding configuration
├── artifacts/
│   ├── chroma_db/              # Persisted ChromaDB vector index
│   ├── diabetes_model.joblib   # Trained Random Forest classification pipeline
│   └── seed_neo4j.cypher       # Idempotent Cypher script for Neo4j AuraDB
├── data/
│   ├── diabetes_prediction_dataset.csv
│   └── guidelines.txt          # Curated ADA & CDC clinical guidelines
├── docs/
│   └── test_logs.md            # Downloaded agent execution trace logs
├── scripts/
│   ├── train_ml.py             # Trains and evaluates the Random Forest model
│   ├── ingest_vector.py        # Chunks and embeds guidelines into ChromaDB
│   ├── seed_graph.py           # Populates Neo4j AuraDB from seed_neo4j.cypher
│   └── generate_architecture.py # Regenerates docs/architecture.png
├── tools/
│   ├── ml_tool.py              # LangChain tool wrapper for tabular ML inference
│   ├── vector_tool.py          # LangChain tool wrapper for ChromaDB similarity search
│   └── graph_tool.py           # LangChain tool wrapper for Neo4j Cypher queries
├── app.py                      # Streamlit chat UI with live trace inspector
├── .env.example                # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation and Execution Instructions

### 1. Prerequisites
* **Python 3.10+** (tested on Python 3.13)
* **Ollama** installed locally with `nomic-embed-text` pulled
* **Google AI Studio API Key** (for `gemini-3.5-flash-lite` reasoning, or local Ollama `qwen3:4b`)
* **Neo4j AuraDB** instance (URI, username, and password)

---

### 2. Clone & Set Up Virtual Environment
```powershell
git clone https://github.com/<your-username>/diabetes-risk-assistant.git
cd diabetes-risk-assistant

# Create and activate virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
python -m pip install -r requirements.txt
```

---

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:
```powershell
Copy-Item .env.example .env
```

Edit `.env`:
```env
USE_LOCAL_LLM=false
GOOGLE_API_KEY=your_google_ai_studio_api_key
NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_aura_password
```

Ensure Ollama is running and the embedding model is available:
```powershell
ollama pull nomic-embed-text
```

---

### 4. Prepare Artifacts (Optional — Pre-built Artifacts Included)
If you want to rebuild the ML model, vector store, or graph database from scratch:
```powershell
# 1. Train the Random Forest classifier (saves artifacts/diabetes_model.joblib)
python -m scripts.train_ml

# 2. Chunk and embed ADA/CDC guidelines into ChromaDB (saves artifacts/chroma_db/)
python -m scripts.ingest_vector

# 3. Seed the medical knowledge graph into Neo4j AuraDB
python -m scripts.seed_graph
```

---

### 5. Run the Application
Launch the Streamlit interface:
```powershell
python -m streamlit run app.py
```

Open `http://localhost:8501` in your browser. You can use the sidebar demo presets or type custom prompts in the chat bar, and inspect per-iteration JSON execution traces.

### 6. Generate the Architecture Diagram
The committed diagram is `docs/architecture.png`. To regenerate it:
```powershell
python scripts/generate_architecture.py
```

### 7. Generate `docs/test_logs.md` (Deliverable #5)
1. Run `python -m streamlit run app.py`.
2. Click all four sidebar scenario buttons (`1` through `4`) so each tool path executes and logs its trace.
3. Click **Download Trace Logs (.md)** in the sidebar. The trace log is downloaded after the four scenarios run; save that downloaded file as `docs/test_logs.md`.
