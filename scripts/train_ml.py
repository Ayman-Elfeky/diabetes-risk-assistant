import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# 1- Load & Clean Data
df = pd.read_csv("data/diabetes_prediction_dataset.csv")
print(f"Raw Shape: {df.shape}")
df = df.drop_duplicates()
df = df[(df["bmi"] >= 10) & (df["bmi"] <= 70) & (df["age"] >= 1)]
print(f"Cleaned shape: {df.shape}")

X = df.drop(columns=["diabetes"])
y = df["diabetes"]

# 2. Preprocessing + Classifier Pipeline
num_cols = ["age", "hypertension", "heart_disease", "bmi", "HbA1c_level", "blood_glucose_level"]
cat_cols = ["gender", "smoking_history"]

preprocessor = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols)
    ]
)

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("classifier", RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42, n_jobs=1))
    ]
)

# 3. Stratified Split, Train & Evaluate
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
pipeline.fit(X_train, y_train)
print(classification_report(y_test, pipeline.predict(X_test)))

# 4. Save Artifact
joblib.dump(pipeline, "artifacts/diabetes_model.joblib")
print("Saved artifacts/diabetes_model.joblib")