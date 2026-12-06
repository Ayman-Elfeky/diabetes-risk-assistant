"""
Train the diabetes risk classifier on NHANES 2021-2023 (3 classes).
Input:  data/nhanes_diabetes.csv  (made by scripts/prepare_nhanes.py)
Output: artifacts/diabetes_model.joblib
"""
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

CLASS_NAMES = ["non-diabetic", "prediabetic", "diabetic"]   # label 0, 1, 2
NUM_COLS = ["age", "bmi", "hba1c", "hypertension", "heart_disease"]
CAT_COLS = ["gender", "smoking_history"]

# 1. Load data, separate inputs (X) from the label (y)
df = pd.read_csv("data/nhanes_diabetes.csv")
X = df[NUM_COLS + CAT_COLS]
y = df["diabetes_status"]
print("Rows:", len(df))

# 2. Hold back 20% for testing, keeping the class mix the same in both parts
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# 3. Preprocessing: numbers pass through unchanged, categories become 0/1 columns
preprocessor = ColumnTransformer([
    ("num", "passthrough", NUM_COLS),
    ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
])

# 4. Pipeline = preprocessing + Random Forest, saved together as one object
model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", RandomForestClassifier(
        n_estimators=300,          # number of trees that vote
        min_samples_leaf=5,        # each leaf needs 5+ people (less overfitting)
        class_weight="balanced",   # mistakes on the rarer class cost more
        random_state=42,
        n_jobs=-1,                 # use all CPU cores
    )),
])
model.fit(X_train, y_train)

# 5. Evaluate on the 20% the model never saw
pred = model.predict(X_test)
print("\nModel accuracy:", round(accuracy_score(y_test, pred), 3))
print(classification_report(y_test, pred, target_names=CLASS_NAMES))

print("Confusion matrix (rows = true class, columns = predicted class):")
print(pd.DataFrame(confusion_matrix(y_test, pred),
                   index=[f"true {c}" for c in CLASS_NAMES],
                   columns=[f"pred {c}" for c in CLASS_NAMES]))

# 6. Baseline: the ADA HbA1c thresholds alone, with no machine learning
rule = pd.cut(X_test["hba1c"], [0, 5.7, 6.5, 100], right=False, labels=[0, 1, 2]).astype(int)
print("\nHbA1c-only rule accuracy:", round(accuracy_score(y_test, rule), 3))

# 7. Which inputs the forest relied on most
names = model.named_steps["preprocessor"].get_feature_names_out()
importance = pd.Series(model.named_steps["classifier"].feature_importances_, index=names)
print("\nFeature importance:\n", importance.sort_values(ascending=False).round(3))

# 8. Save the whole pipeline
joblib.dump(model, "artifacts/diabetes_model.joblib")
print("\nSaved artifacts/diabetes_model.joblib")