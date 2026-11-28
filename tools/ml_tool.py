import json
import joblib
import pandas as pd
from langchain_core.tools import tool

model = joblib.load("artifacts/diabetes_model.joblib")

@tool
def predict_diabetes_risk(
    age: float,
    bmi: float,
    hba1c_level: float,
    blood_glucose_level: float,
    hypertension: int = 0,
    heart_disease: int = 0,
    gender: str = "Female",
    smoking_history: str = "No Info",
) -> str:
    """Predicts diabetes risk category and probability from clinical and demographic features"""
    try:
        if not (1 <= age <= 120 and 10 <= bmi <= 70 and 3.0 <= hba1c_level <= 15.0 and 40 <= blood_glucose_level <= 500):
            return json.dumps({
                "status": "error",
                "message": "One or more clinical values are outside physiological ranges."
            })
        row = pd.DataFrame([{
            "gender": gender,
            "age": age,
            "hypertension": hypertension,
            "heart_disease": heart_disease,
            "smoking_history": smoking_history,
            "bmi": bmi,
            "HbA1c_level": hba1c_level,
            "blood_glucose_level": blood_glucose_level,
        }])
        prob = float(model.predict_proba(row)[0][1])
        category = "High Risk" if prob >= 0.6 else ("Moderate Risk" if prob >= 0.3 else "Low Risk")
        return json.dumps({
            "status": "success",
            "risk_category": category,
            "diabetes_probability": round(prob, 4)
        })
    except Exception as e:
        return json.dumps({
            "status": "error", 
            "msg": str(e)
        })