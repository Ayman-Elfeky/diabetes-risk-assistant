"""Run each tool on its own (no agent, no LLM) to prove it works independently."""
import json

from tools.ml_tool import predict_diabetes_risk
from tools.vector_tool import search_diabetes_guidelines
from tools.graph_tool import query_medical_graph


def show(title, result):
    print(f"\n=== {title} ===")
    print(json.dumps(json.loads(result), indent=2))


# ---- ML tool ----
show("ML: middle-aged, prediabetic HbA1c, several risk factors",
     predict_diabetes_risk.invoke({"age": 52, "bmi": 31.4, "hba1c": 6.1, "gender": "Male",
                                   "hypertension": True, "smoking_history": "former"}))
show("ML: healthy young adult (defaults used for the optional values)",
     predict_diabetes_risk.invoke({"age": 25, "bmi": 22.0, "hba1c": 5.1, "gender": "Female"}))
show("ML: HbA1c in diabetes range",
     predict_diabetes_risk.invoke({"age": 60, "bmi": 29.0, "hba1c": 7.4, "gender": "Female"}))
show("ML: invalid input (BMI 500, age 15) -> must return an error, not crash",
     predict_diabetes_risk.invoke({"age": 15, "bmi": 500, "hba1c": 5.5, "gender": "Male"}))

# ---- Vector tool (ChromaDB) ----
show("Vector: HbA1c threshold for prediabetes",
     search_diabetes_guidelines.invoke({"query": "HbA1c threshold for prediabetes"}))
show("Vector: different words, same meaning",
     search_diabetes_guidelines.invoke({"query": "how often should I get my blood sugar tested?"}))
show("Vector: one high result - is it a diagnosis? (should find the new section)",
     search_diabetes_guidelines.invoke({"query": "my HbA1c was 6.7 once, do I definitely have diabetes?"}))
show("Vector: empty query -> must return an error",
     search_diabetes_guidelines.invoke({"query": "   "}))

# ---- Graph tool (Neo4j) ----
show("Graph: Prediabetes",
     query_medical_graph.invoke({"entity": "Prediabetes"}))
show("Graph: HbA1c (should include the threshold)",
     query_medical_graph.invoke({"entity": "HbA1c"}))
show("Graph: Hypertension (direction must read risk factor -> condition)",
     query_medical_graph.invoke({"entity": "Hypertension"}))
show("Graph: unknown entity -> success with an empty list, not an error",
     query_medical_graph.invoke({"entity": "Banana"}))
show("Graph: empty entity -> error",
     query_medical_graph.invoke({"entity": "  "}))
