import pandas as pd

df = pd.read_csv("data/diabetes_prediction_dataset.csv")

print("Shape (rows, columns):", df.shape)
print("\nFirst 5 rows:\n", df.head())
print("\nMissing values per column:\n", df.isna().sum())
print("\nDuplicate rows:", df.duplicated().sum())
print("\nTarget balance (share of 0 and 1):\n", df["diabetes"].value_counts(normalize=True).round(3))
print("\nNumeric summary:\n", df.describe().round(2))
for col in ["gender", "smoking_history"]:
    print(f"\n{col} values:\n", df[col].value_counts())
print("\nDiabetes rate by HbA1c level:\n", df.groupby("HbA1c_level")["diabetes"].mean().round(2))
print("\nDiabetes rate by age group:\n", df.groupby("age")["diabetes"].mean().round(2))
print("Diabetes count:", df["diabetes"].value_counts())