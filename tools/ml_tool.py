"""
ML tool: diabetes risk classifier (NHANES 2021-2023, 3 classes).
Returns the model's class, all class probabilities, and the ADA HbA1c category
as a clinical cross-check. All results are JSON strings.
"""
import json
from typing import Literal

import joblib
import pandas as pd
from langchain_core.tools import tool

CLASS_NAMES = ["non-diabetic", "prediabetic", "diabetic"]   # model labels 0, 1, 2
model = joblib.load("artifacts/diabetes_model.joblib")


def ada_hba1c_class(hba1c: float) -> int:
    """ADA thresholds: <5.7 normal (0), 5.7-6.4 prediabetes (1), >=6.5 diabetes (2)."""
    if hba1c >= 6.5:
        return 2
    if hba1c >= 5.7:
        return 1
    return 0


@tool
def predict_diabetes_risk(
    age: float,
    bmi: float,
    hba1c: float,
    gender: Literal["Male", "Female"],
    hypertension: bool = False,
    heart_disease: bool = False,
    smoking_history: Literal["never", "former", "current"] = "never",
) -> str:
    """Estimate diabetes risk class (non-diabetic / prediabetic / diabetic) for an adult.

    Required: age (years, 20 or older), bmi (kg/m2), hba1c (%), gender ("Male" or "Female").
    Optional: hypertension (ever told high blood pressure), heart_disease
    (heart failure, coronary disease, angina or heart attack),
    smoking_history ("never", "former" or "current").
    If a required value is missing, ask the user instead of guessing.
    """
    try:
        problems = []
        if age < 20:
            problems.append("age must be 20 or older (the model was trained on adults 20-80)")
        if not 10 <= bmi <= 80:
            problems.append("bmi must be between 10 and 80")
        if not 3.5 <= hba1c <= 15:
            problems.append("hba1c must be between 3.5 and 15 (%)")
        if problems:
            return json.dumps({"status": "error", "message": "; ".join(problems)})

        notes = []
        if age > 80:
            notes.append("age above 80 was treated as 80, as in the training data")
            age = 80

        inputs = {
            "age": age, "bmi": bmi, "hba1c": hba1c,
            "hypertension": int(hypertension), "heart_disease": int(heart_disease),
            "gender": gender, "smoking_history": smoking_history,
        }
        probs = model.predict_proba(pd.DataFrame([inputs]))[0]
        model_class = int(probs.argmax())
        ada_class = ada_hba1c_class(hba1c)

        if model_class > ada_class:
            comparison = "model raised the risk above the HbA1c-only category (due to other risk factors)"
        elif model_class == ada_class:
            comparison = "model agrees with the HbA1c-only category"
        else:
            comparison = "model is below the HbA1c-only category; the clinical HbA1c category takes priority"

        return json.dumps({
            "status": "success",
            "model_prediction": CLASS_NAMES[model_class],
            "probabilities": {name: round(float(p), 3) for name, p in zip(CLASS_NAMES, probs)},
            "ada_hba1c_category": CLASS_NAMES[ada_class],
            "model_vs_ada": comparison,
            "inputs_used": inputs,
            "notes": notes,
            "disclaimer": "Educational estimate from a model trained on US NHANES 2021-2023 adults; not a diagnosis.",
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})