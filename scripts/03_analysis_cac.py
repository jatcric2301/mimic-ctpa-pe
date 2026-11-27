"""Coronary artery calcification (CAC) documentation analysis. Writes aggregate tables to outputs/cac/.

Usage: python scripts/03_analysis_cac.py [--coded private/coded.parquet] [--age age_at_ctpa|anchor_age]

Primary definition: explicit calcification wording (cac_*). Sensitivity analysis: broad definition (cac_broad_*).
Denominators: documentation uses all reports; description (grade, impression, management) uses reports
documenting CAC. No images are available, so nothing here estimates omission of visible CAC.
Management-term hits anywhere in the report are written with context to private/cac_management_hits_to_read.csv
by 01_code_reports.py for manual reading; the manuscript counts only hits that refer to the coronary finding.
"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from ctpa_audit.stats import prop, fmt_prop, logit_or

ap = argparse.ArgumentParser()
ap.add_argument("--coded", default="private/coded.parquet")
ap.add_argument("--age", default="age_at_ctpa", choices=["age_at_ctpa", "anchor_age"])
a = ap.parse_args()
df = pd.read_parquet(a.coded)
out = Path("outputs/cac"); out.mkdir(parents=True, exist_ok=True)
N = len(df)

# Table 1: cohort
t1 = [("Age at CTPA, median (IQR)", f"{df.age_at_ctpa.median():.0f} ({df.age_at_ctpa.quantile(.25):.0f}–{df.age_at_ctpa.quantile(.75):.0f})")]
for lab, col in [("Women", "female"), ("Isolated subsegmental PE", "subsegmental"), ("CTPA during an ED stay", "ed_linked"),
                 ("Structured template report", "structured_heading"), ("Non-contrast series", "noncontrast_series")]:
    t1.append((lab, f"{int(df[col].sum())} ({100*df[col].mean():.1f})"))
pd.DataFrame(t1, columns=["characteristic", "value"]).to_csv(out / "table1_cohort.csv", index=False)

# Table 2: status and description, primary and broad
rows = []
for lab, p in [("primary", "cac_"), ("broad", "cac_broad_")]:
    for s in ["present", "uncertain", "explicitly_absent", "none"]:
        rows.append({"definition": lab, "measure": f"status: {s}", "value": fmt_prop((df[p + "status"] == s).sum(), N)})
    rep = df[df[p + "reported"]]; k = len(rep)
    for d in ["standard_grade", "other_severity_only", "extent_only", "none"]:
        rows.append({"definition": lab, "measure": f"descriptor: {d}", "value": fmt_prop((rep[p + "descriptor"] == d).sum(), k)})
    for c in ["extent", "graded_old_wordlist", "in_impression", "in_impression_calc", "risk_adjacent", "risk_keyword_anywhere"]:
        rows.append({"definition": lab, "measure": c, "value": fmt_prop(rep[p + c].sum(), k)})
    rows.append({"definition": lab, "measure": "no impression section", "value": int((~rep.cac_has_impression).sum())})
    for g, n in rep[p + "grade_word"].value_counts().items():
        rows.append({"definition": lab, "measure": f"standard grade word: {g}", "value": int(n)})
    rows.append({"definition": lab, "measure": "documented, age >=50", "value": fmt_prop(df[p + "reported"][df.age_at_ctpa >= 50].sum(), (df.age_at_ctpa >= 50).sum())})
    rows.append({"definition": lab, "measure": "documented, age >=80", "value": fmt_prop(df[p + "reported"][df.age_at_ctpa >= 80].sum(), (df.age_at_ctpa >= 80).sum())})
pd.DataFrame(rows).to_csv(out / "table2_cac_documentation.csv", index=False)

# Documentation by age band and sex (Figure 2 data)
df["age_band"] = pd.cut(df.age_at_ctpa, [0, 40, 50, 60, 70, 80, 200], right=False, labels=["<40", "40-49", "50-59", "60-69", "70-79", "80+"])
by = df.groupby(["age_band", "female"], observed=True).cac_reported.agg(["sum", "count"]).reset_index()
by["sex"] = by.female.map({1: "Women", 0: "Men"}); by.drop(columns="female").to_csv(out / "documentation_by_age_sex.csv", index=False)

# Table 3: documentation models
covs = ["age10", "female", "subsegmental", "ed_linked", "structured_heading", "noncontrast_series"]
res = []
for lab, p in [("primary", "cac_"), ("broad", "cac_broad_")]:
    d = df.assign(age10=df[a.age] / 10, y=df[p + "reported"].astype(int))
    res.append(logit_or("y ~ " + " + ".join(covs), d, covs).assign(definition=lab))
    for v in covs[1:]:
        res.append(pd.DataFrame([{"term": v, "definition": lab, "crude_pct_1": 100 * d.y[d[v] == 1].mean(), "crude_pct_0": 100 * d.y[d[v] == 0].mean()}]))
pd.concat(res).to_csv(out / "table3_documentation_model.csv", index=False)

print(f"CAC analysis written to {out}/ (n={N}; documented={int(df.cac_reported.sum())}; broad={int(df.cac_broad_reported.sum())})")
