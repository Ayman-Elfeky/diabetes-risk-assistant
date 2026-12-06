import pandas as pd

df = pd.read_csv("data/diabetes_prediction_dataset.csv")

# 1) Diabetes rate and number of rows for every glucose value
g = df.groupby("blood_glucose_level")["diabetes"].agg(rate="mean", rows="size").round(2)
print("Diabetes rate by blood glucose:\n", g.to_string())

# 2) Group both markers into clinical ranges
df["hba1c_range"] = pd.cut(df["HbA1c_level"], [0, 5.7, 6.5, 100], right=False,
                           labels=["normal <5.7", "prediabetes 5.7-6.4", "diabetes >=6.5"])
df["glucose_range"] = pd.cut(df["blood_glucose_level"], [0, 126, 200, 1000], right=False,
                             labels=["<126", "126-199", ">=200"])

print("\nDiabetes rate for each HbA1c range x glucose range:")
print(df.pivot_table(index="hba1c_range", columns="glucose_range", values="diabetes",
                     aggfunc="mean", observed=False).round(2))
print("\nNumber of rows in each cell:")
print(pd.crosstab(df["hba1c_range"], df["glucose_range"]))

# 3) Cases that contradict the clinical rules
both_normal = (df["HbA1c_level"] < 5.7) & (df["blood_glucose_level"] < 126)
print("\nLabeled diabetic but both markers normal:", int((both_normal & (df["diabetes"] == 1)).sum()))
print("Labeled NOT diabetic but HbA1c >= 6.5:", int(((df["HbA1c_level"] >= 6.5) & (df["diabetes"] == 0)).sum()))
print("Labeled NOT diabetic but glucose >= 200:", int(((df["blood_glucose_level"] >= 200) & (df["diabetes"] == 0)).sum()))