"""
Build a clean diabetes dataset from NHANES August 2021 - August 2023 (US CDC).

1. Download the NHANES files we need (once; cached in data/nhanes_raw/).
2. Merge them on SEQN, the participant ID shared by all files.
3. Decode NHANES answer codes into clean features.
4. Create a 3-class label: 0 = non-diabetic, 1 = prediabetic, 2 = diabetic.
5. Save data/nhanes_diabetes.csv
"""
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
import pandas as pd

BASE_URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/"
RAW_DIR = Path("data/nhanes_raw")
OUT_FILE = Path("data/nhanes_diabetes.csv")

# NHANES file -> the columns we need from it
FILES = {
    "DEMO_L": ["RIAGENDR", "RIDAGEYR"],                      # sex, age
    "GHB_L": ["LBXGH"],                                      # HbA1c (%)
    "GLU_L": ["LBXGLU"],                                     # fasting glucose (subsample only)
    "BMX_L": ["BMXBMI"],                                     # BMI
    "BPQ_L": ["BPQ020"],                                     # ever told high blood pressure
    "MCQ_L": ["MCQ160B", "MCQ160C", "MCQ160D", "MCQ160E"],   # heart conditions
    "SMQ_L": ["SMQ020", "SMQ040"],                           # smoking
    "DIQ_L": ["DIQ010", "DIQ160"],                           # told diabetes / prediabetes
}


def load(name, columns):
    """Download one NHANES file if needed, then return SEQN + the wanted columns."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{name}.xpt"
    if not path.exists():
        print(f"Downloading {name} ...")
        urlretrieve(BASE_URL + f"{name}.xpt", path)
    df = pd.read_sas(path, format="xport")
    df.columns = df.columns.str.upper()          # NHANES mixes upper/lower case names
    return df[["SEQN"] + columns]


def yes_no(series):
    """NHANES codes 1 = Yes, 2 = No. Refused (7) / Don't know (9) become missing."""
    return series.map({1: 1, 2: 0})


# ---- 1-2. Download and merge -------------------------------------------------
df = load("DEMO_L", FILES["DEMO_L"])
for name, cols in FILES.items():
    if name != "DEMO_L":
        df = df.merge(load(name, cols), on="SEQN", how="left")
print("All participants:", len(df))

df = df[(df["RIDAGEYR"] >= 20) & df["LBXGH"].notna()]
print("Adults 20+ with an HbA1c result:", len(df))

# ---- 3. Decode features ------------------------------------------------------
out = pd.DataFrame(index=df.index)
out["SEQN"] = df["SEQN"].astype(int)
out["gender"] = df["RIAGENDR"].map({1: "Male", 2: "Female"})
out["age"] = df["RIDAGEYR"]
out["bmi"] = df["BMXBMI"]
out["hba1c"] = df["LBXGH"]
out["hypertension"] = yes_no(df["BPQ020"])

heart = df[["MCQ160B", "MCQ160C", "MCQ160D", "MCQ160E"]].apply(yes_no)
out["heart_disease"] = np.nan
out.loc[heart.eq(0).any(axis=1), "heart_disease"] = 0
out.loc[heart.eq(1).any(axis=1), "heart_disease"] = 1     # any "yes" wins

ever, now = df["SMQ020"], df["SMQ040"]
smoking = pd.Series(pd.NA, index=df.index, dtype="object")
smoking[ever == 2] = "never"
smoking[(ever == 1) & now.isin([1, 2])] = "current"
smoking[(ever == 1) & (now == 3)] = "former"
out["smoking_history"] = smoking

# ---- 4. Three-class label ----------------------------------------------------
a1c, fpg = df["LBXGH"], df["LBXGLU"]                 # fpg is missing for most people
told_diabetes = df["DIQ010"] == 1
told_pre = (df["DIQ160"] == 1) | (df["DIQ010"] == 3)   # 3 = "borderline"

is_diabetic = told_diabetes | (a1c >= 6.5) | (fpg >= 126)
is_pre = ~is_diabetic & (told_pre | ((a1c >= 5.7) & (a1c < 6.5)) | ((fpg >= 100) & (fpg < 126)))
out["diabetes_status"] = np.select([is_diabetic, is_pre], [2, 1], default=0)

# ---- Remove rows with missing features, fix types ----------------------------
before = len(out)
out = out.dropna()
print(f"Dropped {before - len(out)} rows with missing values")
out = out.astype({"age": int, "hypertension": int, "heart_disease": int})

# ---- 5. Summary and save -----------------------------------------------------
names = {0: "non-diabetic", 1: "prediabetic", 2: "diabetic"}
status = out["diabetes_status"].map(names)
print("\nFinal rows:", len(out))
print("\nClass counts:\n", status.value_counts())
print("\nClass share (%):\n", (status.value_counts(normalize=True) * 100).round(1))
diabetic = out["diabetes_status"] == 2
print("\nDiabetic but HbA1c < 6.5 (diagnosed, likely treated):",
      int((diabetic & (out["hba1c"] < 6.5)).sum()))
print("\nFirst rows:\n", out.head())

out.to_csv(OUT_FILE, index=False)
print(f"\nSaved {OUT_FILE}")