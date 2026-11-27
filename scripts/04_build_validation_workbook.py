"""Draw a blinded validation sample and build reviewer and master workbooks.

Usage:
  python scripts/04_build_validation_workbook.py path/to/registry.numbers --n 100 --seed-rv 20261123 --seed-cac 20261124 \
      [--exclude private/development_note_ids.txt] [--outdir private/validation]

Produces:
  <outdir>/REVIEWER.xlsx  report text + blank dropdown columns (send to the reviewer; no key)
  <outdir>/MASTER.xlsx    same, plus a hidden Key sheet with the automated codes (run 05_validation_agreement.py on it)
  <outdir>/sample_note_ids.csv
All outputs contain MIMIC report text: keep them in private/ and share only with credentialed users.
"""
import argparse, sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from ctpa_audit import io, rv, cac

ap = argparse.ArgumentParser()
ap.add_argument("registry"); ap.add_argument("--n", type=int, default=100)
ap.add_argument("--seed-rv", type=int, default=20261123); ap.add_argument("--seed-cac", type=int, default=20261124)
ap.add_argument("--exclude", default=None); ap.add_argument("--outdir", default="private/validation")
a = ap.parse_args()

df = io.load_registry(a.registry)
excl = set(Path(a.exclude).read_text().split()) if a.exclude else set()
pool = df[~df.note_id.isin(excl)]
rv_s = pool.sample(a.n, random_state=a.seed_rv).reset_index(drop=True)
cac_s = pool[~pool.note_id.isin(rv_s.note_id)].sample(a.n, random_state=a.seed_cac).reset_index(drop=True)

RV_COLS = [("RV strain statement", ["Present", "Uncertain", "Absent", "Not mentioned"]), ("RV/LV ratio quoted", ["Yes", "No"]),
           ("Qualitative RV-LV size comparison", ["Yes", "No"]), ("RV size mentioned", ["Yes", "No"]),
           ("Interventricular septum mentioned", ["Yes", "No"]), ("IVC reflux mentioned", ["Yes", "No"])]
CAC_COLS = [("CAC status", ["Present", "Uncertain", "Explicitly absent", "Not mentioned"]), ("Severity grade given", ["Yes", "No", "N/A"]),
            ("CAC in impression", ["Yes", "No", "N/A"]), ("Risk/follow-up wording", ["Yes", "No", "N/A"])]
YN = lambda b: "Yes" if b else "No"
RVMAP = {"present": "Present", "hedged": "Uncertain", "absent": "Absent", "none": "Not mentioned"}


def rv_key(t):
    c = rv.code_report(t)
    return [RVMAP[c["rv_statement"]], YN(c["ratio_numerical"] or c["ratio_category"] == "named_no_number"),
            YN(c["ratio_category"] == "qualitative_only"), YN(c["sign_rv_size"]), YN(c["sign_septum"]), YN(c["sign_ivc_reflux"])]


def cac_key(t):
    """Automated answers under the final primary rules. 'Severity grade given' = any severity or extent wording,
    matching the reviewer instruction ("any grading word"); impression = any coronary wording in the impression."""
    c = cac.code_report(t)
    st = {"present": "Present", "uncertain": "Uncertain", "explicitly_absent": "Explicitly absent", "none": "Not mentioned"}[c["status"]]
    na = lambda v: YN(v) if c["reported"] else "N/A"
    return [st, na(c["descriptor"] != "none"), na(c["in_impression"]), na(c["risk_adjacent"])]


def build(path, with_key):
    wb = Workbook(); ws = wb.active; ws.title = "Instructions"
    ws["A1"] = "Code each report from its full text. Fill every yellow cell from the dropdown. See CODEBOOK.md for rules. Work alone and blind to any automated codes."
    ws["A2"] = "Contains MIMIC-IV-Note text: credentialed PhysioNet users only; do not upload to online services."
    hdr = PatternFill("solid", fgColor="1F3864"); yel = PatternFill("solid", fgColor="FFFF00")
    for name, s, cols, pre in [("RV reading", rv_s, RV_COLS, "RV"), ("CAC reading", cac_s, CAC_COLS, "CAC")]:
        w = wb.create_sheet(name)
        for j, h in enumerate(["ID", "Report text"] + [c for c, _ in cols] + ["Notes"], 1):
            c = w.cell(1, j, h); c.font = Font(bold=True, color="FFFFFF"); c.fill = hdr
        for i, r in s.iterrows():
            w.cell(i + 2, 1, f"{pre}-{i+1:03d}"); c = w.cell(i + 2, 2, r.text); c.alignment = Alignment(wrap_text=True, vertical="top")
            for j in range(3, 3 + len(cols)): w.cell(i + 2, j).fill = yel
        for j, (_, opts) in enumerate(cols, 3):
            dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True); w.add_data_validation(dv)
            col = w.cell(1, j).column_letter; dv.add(f"{col}2:{col}{len(s)+1}")
        w.column_dimensions["B"].width = 110
    if with_key:
        k = wb.create_sheet("Key")
        k.append(["RV ID", "note_id"] + [f"Auto: {c}" for c, _ in RV_COLS] + ["", "CAC ID", "note_id"] + [f"Auto: {c}" for c, _ in CAC_COLS])
        for i in range(len(rv_s)):
            k.append([f"RV-{i+1:03d}", rv_s.note_id[i]] + rv_key(rv_s.text[i]) + ["", f"CAC-{i+1:03d}", cac_s.note_id[i]] + cac_key(cac_s.text[i]))
        k.sheet_state = "hidden"
    wb.save(path)


out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
build(out / "REVIEWER.xlsx", False); build(out / "MASTER.xlsx", True)
pd.DataFrame({"study": ["RV"] * len(rv_s) + ["CAC"] * len(cac_s), "note_id": list(rv_s.note_id) + list(cac_s.note_id)}).to_csv(out / "sample_note_ids.csv", index=False)
print(f"Workbooks written to {out}/")
