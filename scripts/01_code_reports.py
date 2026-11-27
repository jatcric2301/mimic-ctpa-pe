"""Apply the coding rules to every report and save a patient-level coded file.

Usage: python scripts/01_code_reports.py path/to/registry.(numbers|xlsx|csv) [--out private/coded.parquet]

The output contains MIMIC-derived patient-level data: keep it in private/ (git-ignored).
"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from ctpa_audit import io, rv, cac, variables

ap = argparse.ArgumentParser()
ap.add_argument("registry")
ap.add_argument("--out", default="private/coded.parquet")
a = ap.parse_args()

df = io.load_registry(a.registry)
df = variables.add_covariates(df)
df = variables.add_mortality(df)
rv_codes = pd.DataFrame([rv.code_report(t) for t in df.text])
cac_codes = pd.DataFrame([cac.code_report_both(t) for t in df.text])  # cac_* primary, cac_broad_* sensitivity
cac_codes["cac_has_impression"] = df.text.str.contains("IMPRESSION", case=False).values
# management-term hits anywhere in reports documenting CAC, with context, for manual reading (contains report text)
hits = [{"note_id": n, "snippet": s} for n, t, rep, any_ in zip(df.note_id, df.text, cac_codes.cac_reported, cac_codes.cac_risk_keyword_anywhere)
        if rep and any_ for s in cac.risk_hits(t)]
out = pd.concat([df.drop(columns=["text"]), rv_codes, cac_codes], axis=1)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
out.to_parquet(a.out, index=False)
pd.DataFrame(hits, columns=["note_id", "snippet"]).to_csv(Path(a.out).parent / "cac_management_hits_to_read.csv", index=False)
print(f"Coded {len(out)} reports -> {a.out}")
