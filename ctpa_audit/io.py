"""Load the study registry (one CTPA report per patient) from .numbers, .xlsx, .csv or .parquet."""
from pathlib import Path
import pandas as pd

REQUIRED = ["note_id", "subject_id", "text", "charttime", "Type_of_PE", "ed_link_status",
            "gender", "anchor_age", "anchor_year", "dod", "index_dx_cancer"]
OPTIONAL = ["cac_registry_status", "anchor_year_group"]


def load_registry(path):
    path = Path(path)
    suf = path.suffix.lower()
    if suf == ".numbers":
        import numbers_parser  # pip install numbers-parser
        table = numbers_parser.Document(str(path)).sheets[0].tables[0]
        rows = table.rows(values_only=True)
        df = pd.DataFrame(rows[1:], columns=rows[0])
    elif suf in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    elif suf == ".csv":
        df = pd.read_csv(path)
    elif suf == ".parquet":
        df = pd.read_parquet(path)
    else:
        raise ValueError(f"Unsupported file type: {suf}")
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Registry is missing required columns: {missing}")
    if df.subject_id.duplicated().any():
        raise ValueError("Registry must contain one report per patient (duplicate subject_id found).")
    return df.reset_index(drop=True)
