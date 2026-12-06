"""
Compare the HbA1c rule, several ML models, and a hybrid on the same test set.
Read-only experiment: it does not save any model.
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

NUM_COLS = ["age", "bmi", "hba1c", "hypertension", "heart_disease"]
CAT_COLS = ["gender", "smoking_history"]

df = pd.read_csv("data/nhanes_diabetes.csv")
X, y = df[NUM_COLS + CAT_COLS], df["diabetes_status"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42      # same split as train_ml.py
)


def make_model(num_cols, classifier):
    pre = ColumnTransformer([
        ("num", "passthrough", num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_COLS),
    ])
    return Pipeline([("preprocessor", pre), ("classifier", classifier)])


def score(name, pred):
    rec = recall_score(y_test, pred, average=None)
    return {"contender": name,
            "accuracy": accuracy_score(y_test, pred),
            "macro_f1": f1_score(y_test, pred, average="macro"),
            "recall_non": rec[0], "recall_pre": rec[1], "recall_diabetic": rec[2]}


def rf(**extra):
    return RandomForestClassifier(n_estimators=300, min_samples_leaf=5,
                                  random_state=42, n_jobs=-1, **extra)


rule = pd.cut(X_test["hba1c"], [0, 5.7, 6.5, 100], right=False, labels=[0, 1, 2]).astype(int)
results = [score("1. HbA1c-only rule", rule)]

contenders = {
    "2. RF balanced (current)": (NUM_COLS, rf(class_weight="balanced")),
    "3. RF no class weight": (NUM_COLS, rf()),
    "4. Gradient boosting": (NUM_COLS, HistGradientBoostingClassifier(
        class_weight="balanced", random_state=42)),
    "5. RF without HbA1c": ([c for c in NUM_COLS if c != "hba1c"], rf(class_weight="balanced")),
}
for name, (num_cols, clf) in contenders.items():
    model = make_model(num_cols, clf).fit(X_train, y_train)
    pred = model.predict(X_test)
    results.append(score(name, pred))
    if name.startswith("2."):
        best_rf_pred = pred

hybrid = np.maximum(rule.to_numpy(), best_rf_pred)    # never go below the rule's class
results.append(score("6. Hybrid: max(rule, RF)", hybrid))

table = pd.DataFrame(results).set_index("contender").round(3)
print(table.to_string())