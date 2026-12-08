from pathlib import Path
import pandas as pd

FEATURES=["goal","experience","equipment","activity","duration"]
TARGET="category"
def load_dataset(path=None):
    path=Path(path or Path(__file__).resolve().parents[2]/"datasets"/"exercise_dataset.csv")
    df=pd.read_csv(path)
    missing=set(FEATURES+[TARGET])-set(df.columns)
    if missing: raise ValueError(f"Dataset missing columns: {sorted(missing)}")
    for col in FEATURES+[TARGET]: df[col]=df[col].fillna("unknown").astype(str).str.strip().str.lower()
    return df
