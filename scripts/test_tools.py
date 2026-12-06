"""Run each tool on its own (no agent, no LLM) to prove it works independently."""
import json

from tools.ml_tool import predict_diabetes_risk


def show(title, result):
    print(f"\n=== {title} ===")
    print(json.dumps(json.loads(result), indent=2))


show("ML: middle-aged, prediabetic HbA1c, several risk factors",
     predict_diabetes_risk.invoke({"age": 52, "bmi": 31.4, "hba1c": 6.1, "gender": "Male",
                                   "hypertension": True, "smoking_history": "former"}))
show("ML: healthy young adult (defaults used for the optional values)",
     predict_diabetes_risk.invoke({"age": 25, "bmi": 22.0, "hba1c": 5.1, "gender": "Female"}))
show("ML: HbA1c in diabetes range",
     predict_diabetes_risk.invoke({"age": 60, "bmi": 29.0, "hba1c": 7.4, "gender": "Female"}))
show("ML: invalid input (BMI 500, age 15) -> must return an error, not crash",
     predict_diabetes_risk.invoke({"age": 15, "bmi": 500, "hba1c": 5.5, "gender": "Male"}))