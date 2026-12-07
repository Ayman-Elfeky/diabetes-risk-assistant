# 🩺 Diabetes Risk Assessment Assistant

A multi-tool AI agent built with **LangGraph** that estimates diabetes risk and answers questions about diabetes by deciding, step by step, which of three independent tools to use:

1. **Machine Learning tool (Random Forest)** — Predicts a risk class (**non-diabetic / prediabetic / diabetic**) from `age`, `bmi`, `hba1c`, `gender`, `hypertension`, `heart_disease` and `smoking_history`. Trained on real **CDC NHANES 2021–2023** data (5,675 adults).
2. **ChromaDB Vector RAG** — Retrieves relevant passages from ADA and CDC guideline text, embedded locally with Ollama (`nomic-embed-text`).
3. **Neo4j Knowledge Graph (Graph RAG)** — Queries medical relationships (`INCREASES_RISK_OF`, `HAS_SYMPTOM`, `DIAGNOSED_BY`, `CAN_PROGRESS_TO`, `INCREASES_FUTURE_RISK_OF`) between conditions, risk factors, symptoms and screening tests in Neo4j AuraDB.

Every tool returns structured JSON, and the agent labels each fact in its answer with the tool it came from: **[Risk model]**, **[Guidelines]** or **[Knowledge graph]**.

> **Disclaimer:** This system is an academic AI prototype built for educational demonstration only and does not provide medical diagnosis.

---

## 🏗️ System Architecture

Full diagram: [`docs/architecture.pdf`](docs/architecture.pdf)

```text
User question (Streamlit UI - app.py)
        │
        ▼
┌──────────────────── LangGraph loop (agent/graph_agent.py) ────────────────────┐
│                                                                               │
│   ┌──────────────┐    tool calls     ┌──────────────┐                         │
│   │  agent node  │ ────────────────▶ │  tools node  │ ── calls tools,         │
│   │ (Gemini LLM) │ ◀──── results ─── │ (logs I/O)   │    gets JSON back       │
│   └──────┬───────┘                   └──────────────┘                         │
│          │ no tool calls, or limit of 5 iterations reached                    │
│          ▼                                                                    │
│     Final answer                                                              │
│                                                                               │
│   State: messages · tool_results · iteration_count                            │
└───────────────────────────────────────────────────────────────────────────────┘
        tools node calls ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│     ML tool      │ │   Vector tool    │ │    Graph tool    │
│  Random Forest   │ │     ChromaDB     │ │    Neo4j Aura    │
└──────────────────┘ └──────────────────┘ └──────────────────┘
```

### How the agent loop works
* **agent node** — Gemini reads the question and all previous results, then decides: call one or more tools, ask the user for missing information, or give the final answer.
* **should_continue** (conditional edge) — goes to the **tools node** if the LLM asked for tools; otherwise ends.
* **tools node** — runs the requested tools, logs each input and output, adds the results to the State, and returns to the agent node.
* **Iteration limit** — at most **5 iterations**. Iteration 5 is always a forced final answer (tools disabled) that summarizes what was found and lists what is still unresolved.
* **Early stop** — the agent stops as soon as it has enough (for example, a greeting needs no tools).
* **Errors** — tools never crash the agent; they return `{"status": "error", ...}` and the agent reports the problem or tries another tool.
* **No invented values** — required inputs (age, BMI, HbA1c, gender) are asked for when missing, never guessed.

---

## 📂 Project Structure

```text
diabetes-risk-assistant/
├── agent/
│   ├── graph_agent.py          # LangGraph State, agent/tools nodes, routing, 5-iteration limit, logging
│   └── llm_config.py           # LLM (Gemini or local Ollama) and embedding configuration
├── artifacts/
│   ├── chroma_db/              # Saved ChromaDB vector index (9 guideline chunks)
│   ├── diabetes_model.joblib   # Trained Random Forest pipeline
│   └── seed_neo4j.cypher       # Cypher setup script for the knowledge graph (21 nodes, 35 relationships)
├── data/
│   ├── nhanes_diabetes.csv     # Prepared NHANES dataset used for training
│   ├── guidelines.txt          # ADA & CDC guideline text (8 sections) for ChromaDB
│   └── diabetes_prediction_dataset.csv  # Original synthetic dataset (no longer used)
├── docs/
│   ├── architecture.pdf        # Architecture diagram (LangGraph workflow and tool connections)
│   └── raw_traces.md           # Raw agent traces downloaded from the app
├── logs/
│   ├── agent_log.txt           # Automatic log of every agent run (written by the agent)
│   └── tool_tests_output.txt   # Output of the independent tool tests
├── scripts/
│   ├── prepare_nhanes.py       # Downloads and merges NHANES files, builds the 3-class label
│   ├── train_ml.py             # Trains and evaluates the Random Forest, saves the model
│   ├── ingest_vector.py        # Splits guidelines into chunks and embeds them into ChromaDB
│   ├── seed_graph.py           # Loads seed_neo4j.cypher into Neo4j AuraDB
│   ├── test_tools.py           # Tests the three tools independently (13 tests)
│   ├── explore_data.py         # Analysis used when checking the original dataset
│   ├── check_markers.py        # Analysis of HbA1c / glucose vs. labels
│   └── compare_models.py       # Compares the model with the HbA1c rule and other models
├── tools/
│   ├── ml_tool.py              # predict_diabetes_risk
│   ├── vector_tool.py          # search_diabetes_guidelines
│   └── graph_tool.py           # query_medical_graph
├── app.py                      # Streamlit chat UI with presets and live iteration trace
├── .env.example                # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 📊 Data and Knowledge Sources

### Machine Learning data — CDC NHANES 2021–2023
* Eight NHANES files (demographics, HbA1c, fasting glucose, BMI, blood pressure, medical conditions, smoking, diabetes questionnaire) merged on the participant ID `SEQN`.
* Adults aged 20+ with an HbA1c result → **5,675 people**.
* Label (ADA criteria):
  * **Diabetic** — told by a doctor they have diabetes, or HbA1c ≥ 6.5%, or fasting glucose ≥ 126 mg/dL.
  * **Prediabetic** — told they have prediabetes, or HbA1c 5.7–6.4%, or fasting glucose 100–125 mg/dL.
  * **Non-diabetic** — everyone else.
* Model: Random Forest (300 trees, `min_samples_leaf=5`, `class_weight="balanced"`), stratified 80/20 split.
* Test results: accuracy **0.74**; recall non-diabetic 0.87, prediabetic 0.59, diabetic 0.78.

### Guidelines — `data/guidelines.txt`
ADA and CDC guideline text in 8 sections (diagnostic criteria, risk factors and screening, prevention, understanding results, and more), split into **9 chunks** for ChromaDB.

### Knowledge graph — `artifacts/seed_neo4j.cypher`
A hand-built knowledge base following the ADA diagnostic criteria: 4 conditions, 7 risk factors, 5 symptoms and 5 screening tests (with thresholds), connected by 35 relationships. It is not learned from NHANES; its HbA1c and glucose thresholds are the same cutoffs used to label the NHANES data.

---

## ⚙️ Installation and Execution Instructions

### 1. Prerequisites
* **Python 3.13** (Miniconda recommended)
* **Ollama** installed and running, with `nomic-embed-text` pulled
* **Google AI Studio API key** for Gemini (`gemini-3.5-flash-lite`)
* **Neo4j AuraDB Free** instance (URI, username and password)

---

### 2. Clone & Set Up the Environment
```powershell
git clone -b enhancement https://github.com/Ayman-Elfeky/diabetes-risk-assistant.git
cd diabetes-risk-assistant

# Create and activate a conda environment
conda create -n diabetes python=3.13 -y
conda activate diabetes

# Install dependencies
python -m pip install -r requirements.txt
```

> The saved model must be loaded with the same scikit-learn version it was trained with (1.9.1).

---

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:
```powershell
Copy-Item .env.example .env
```

Edit `.env`:
```env
USE_LOCAL_LLM=false
GEMINI_API_KEY=your_google_ai_studio_api_key
NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_aura_password
```

> `.env` is in `.gitignore` and must never be committed.

Make sure Ollama is running and the embedding model is available:
```powershell
ollama pull nomic-embed-text
```

---

### 4. Set Up the Knowledge Graph (Required Once per Neo4j Instance)
The graph lives in your own AuraDB instance, so it has to be loaded once:
```powershell
python -m scripts.seed_graph
```
Expected output: `Seeded Neo4j: 21 nodes, 35 relationships`.

> AuraDB Free pauses after a few days without use. If the graph tool reports a connection error, open the Aura console and resume the instance.

---

### 5. Rebuild the Other Artifacts (Optional — Pre-built Artifacts Included)
The trained model and the ChromaDB index are already in `artifacts/`. To rebuild them from scratch:
```powershell
# 1. Download NHANES and build data/nhanes_diabetes.csv
python -m scripts.prepare_nhanes

# 2. Train the Random Forest (saves artifacts/diabetes_model.joblib)
python -m scripts.train_ml

# 3. Embed the guidelines into ChromaDB (saves artifacts/chroma_db/, needs Ollama)
python -m scripts.ingest_vector
```

---

### 6. Test the Tools Independently
```powershell
python -m scripts.test_tools
```
Runs 13 tests (4 ML, 4 vector, 5 graph), including invalid inputs and error cases. The saved output is in `logs/tool_tests_output.txt`.

---

### 7. Run the Application
```powershell
python -m streamlit run app.py
```

Open `http://localhost:8501` in your browser. Use the sidebar presets or type your own question. Each answer shows which tools were used (failed tools are shown in red), and the expandable trace shows every iteration with its tool inputs and outputs.

---

## 🧪 Test Logs (Deliverable #5)
* **`logs/agent_log.txt`** — written automatically on every run: the question, each iteration number, the action (`call_tools`, `respond`, `forced_final_answer`), every tool input and output, and the agent's response.
* **`logs/tool_tests_output.txt`** — output of the independent tool tests.

---

## ⚠️ Known Limitations
* The model is for adults aged 20 or older.
* NHANES includes people already treated for diabetes, whose HbA1c is lowered by medication, so the model can overestimate risk for borderline cases. The ADA category from the HbA1c value is always reported alongside the model result.
* HbA1c is by far the strongest feature (importance ≈ 0.67).
* Model accuracy was not the goal of the project; the focus is the agent and its tools.
