"""Draw the blinded enriched review sample for the CAC study and build the reviewer form and key.

Usage:
  python scripts/06_build_enriched_review.py path/to/registry.numbers --exclude private/validation/sample_note_ids.csv \
      [--exclude more_ids.txt ...] [--seed 20261127] [--outdir private/enriched]

--exclude accepts .txt (one note_id per line), .csv or .xlsx (any column whose name contains 'note_id').
The published sample (126 reports) excluded the 200 reports of the two random validation samples.
Strata use the final CAC rules (primary = explicit calcification; broad = adds non-calcification wording).
Outputs contain MIMIC report text: keep them in private/ and share only with credentialed users.
  FORM_blinded.xlsx  instructions + reports with dropdown questions (send to the reviewer)
  KEY.xlsx           automated codes and stratum per review_id (do not send)
"""
import argparse, sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Alignment, Font, PatternFill
from ctpa_audit import io, cac

ap = argparse.ArgumentParser()
ap.add_argument("registry"); ap.add_argument("--exclude", action="append", default=[])
ap.add_argument("--seed", type=int, default=20261127); ap.add_argument("--outdir", default="private/enriched")
a = ap.parse_args()

df = io.load_registry(a.registry)
excl = set()
for f in a.exclude:
    f = Path(f)
    if f.suffix == ".txt":
        excl |= set(f.read_text().split())
    else:
        sheets = pd.read_excel(f, sheet_name=None).values() if f.suffix in (".xlsx", ".xls") else [pd.read_csv(f)]
        for sh in sheets:
            for col in sh.columns:
                if "note_id" in str(col):
                    excl |= set(sh[col].dropna().astype(str))
ok = ~df.note_id.astype(str).isin(excl)
print("excluded earlier-sample reports:", int((~ok).sum()))

s = pd.DataFrame([cac.code_report(t, broad=False) for t in df.text])
b = pd.DataFrame([cac.code_report(t, broad=True) for t in df.text])
hard = df.text.str.replace(r"\s*\n\s*", " ", regex=True).str.contains(r"coronar|CABG|\bLAD\b|\bRCA\b|circumflex|stent", case=False)
P = (s.status == "present") & ok
strata = {
    "A_broad_only_noncalc_wording": (b.status == "present") & (s.status != "present") & ok,
    "B_uncertain": (s.status == "uncertain") & ok,
    "C_explicit_absent": (s.status == "explicitly_absent") & ok,
    "D1_present_std_grade": P & s.grade_std,
    "D2_present_nonstd_only": P & s.nonstd & ~s.grade_std,
    "D3_present_extent_only": P & s.extent & ~s.nonstd & ~s.grade_std,
    "D4_present_no_descriptor": P & ~s.extent & ~s.nonstd & ~s.grade_std,
    "F_unmentioned_hard_negative": (s.status == "none") & (b.status == "none") & hard & ok,
}
take = {"A_broad_only_noncalc_wording": 999, "B_uncertain": 999, "C_explicit_absent": 15, "D1_present_std_grade": 20,
        "D2_present_nonstd_only": 15, "D3_present_extent_only": 10, "D4_present_no_descriptor": 15, "F_unmentioned_hard_negative": 20}
rng = np.random.default_rng(a.seed); rows = []
for k, m in strata.items():
    idx = list(df.index[m]); n = min(take[k], len(idx))
    rows += [(int(i), k) for i in rng.choice(idx, n, replace=False)]
chosen = {i for i, _ in rows}
pool = [i for i in df.index[P & s.in_impression] if i not in chosen]
rows += [(int(i), "E_present_in_impression") for i in rng.choice(pool, min(15, len(pool)), replace=False)]
key = pd.DataFrame(rows, columns=["row", "stratum"]).sample(frac=1, random_state=7).reset_index(drop=True)
key["review_id"] = [f"R{n+1:03d}" for n in range(len(key))]
key["note_id"] = df.note_id.values[key.row]
for c in ["status", "grade_std", "nonstd", "extent", "descriptor", "in_impression", "risk_adjacent", "risk_keyword_anywhere"]:
    key["auto_" + c] = s[c].values[key.row]
key["auto_broad_status"] = b.status.values[key.row]
out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
key.drop(columns="row").to_excel(out / "KEY.xlsx", index=False)
print(key.stratum.value_counts().to_string(), "\nTotal", len(key))

wb = Workbook(); ins = wb.active; ins.title = "Instructions"
for r, t in enumerate([
    "Blinded review of CTPA reports - CAC documentation (enriched sample)",
    "Read the full report. Do not consult the automated codes. Record what the REPORT says. Credentialed PhysioNet users only; do not upload to online services.",
    "Q1 Explicit calcification: does the report state that coronary arteries are calcified (calcification/calcified/calcific/calcium in a coronary artery)?  present / absent (explicitly stated none) / uncertain (hedged) / not mentioned",
    "Q2 Non-calcification coronary wording: coronary atherosclerosis, plaque or coronary artery disease WITHOUT calcification wording?  yes / no",
    "Q3 Standard severity grade for coronary calcification (none / mild / moderate / severe; minimal = mild).  mild / moderate / severe / none given",
    "Q4 Other severity wording not on that scale (e.g. extensive, dense, heavy, marked, significant).  yes / no",
    "Q5 Extent or distribution descriptor (e.g. diffuse, scattered, focal, three-vessel, multivessel, named vessel only).  yes / no",
    "Q6 Coronary calcification or coronary disease mentioned in the IMPRESSION?  yes / no / no impression section",
    "Q7 Management or risk wording linked to the coronary finding ANYWHERE in the report (cardiovascular risk, risk-factor modification, statin, calcium scoring, cardiology referral, clinical correlation)?  yes / no; paste the words in Q7_text.",
    "Comments: note anything borderline."], 1):
    ins.cell(r, 1, t).alignment = Alignment(wrap_text=True, vertical="top")
ins.column_dimensions["A"].width = 140; ins["A1"].font = Font(bold=True, size=13)
ws = wb.create_sheet("Review")
ws.append(["review_id", "report_text", "Q1_explicit_calcification", "Q2_noncalc_coronary_wording", "Q3_standard_grade",
           "Q4_other_severity_wording", "Q5_extent_descriptor", "Q6_in_impression", "Q7_management_wording", "Q7_text", "comments"])
for _, r in key.iterrows():
    ws.append([r.review_id, df.text.values[r.row]] + [None] * 9)
for col, o in {"C": "present,absent,uncertain,not mentioned", "D": "yes,no", "E": "mild,moderate,severe,none given", "F": "yes,no",
               "G": "yes,no", "H": "yes,no,no impression section", "I": "yes,no"}.items():
    dv = DataValidation(type="list", formula1=f'"{o}"', allow_blank=True); ws.add_data_validation(dv); dv.add(f"{col}2:{col}{len(key)+1}")
for c, w in dict(A=10, B=110, C=18, D=16, E=16, F=14, G=14, H=16, I=16, J=40, K=30).items():
    ws.column_dimensions[c].width = w
for cell in ws[1]:
    cell.font = Font(bold=True); cell.fill = PatternFill("solid", fgColor="DDE7F3"); cell.alignment = Alignment(wrap_text=True)
for row in ws.iter_rows(min_row=2):
    row[1].alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "C2"
wb.save(out / "FORM_blinded.xlsx")
print(f"Form and key written to {out}/")
