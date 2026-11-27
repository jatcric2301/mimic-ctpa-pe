"""RV strain / RV-LV ratio documentation analysis. Writes aggregate tables to outputs/rv/.

Usage: python scripts/02_analysis_rv.py [--coded private/coded.parquet] [--age anchor_age|age_at_ctpa]
--age sets the age covariate for the documentation models (manuscript: anchor_age).
The mortality model always uses age_at_ctpa.
"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from ctpa_audit.stats import prop, fmt_prop, logit_or

ap = argparse.ArgumentParser()
ap.add_argument("--coded", default="private/coded.parquet")
ap.add_argument("--age", default="anchor_age", choices=["anchor_age", "age_at_ctpa"])
a = ap.parse_args()
df = pd.read_parquet(a.coded)
out = Path("outputs/rv"); out.mkdir(parents=True, exist_ok=True)
N = len(df)

# Table 1 cohort
t1 = pd.DataFrame([
    ["Age (anchor), median (IQR)", f"{df.anchor_age.median():.0f} ({df.anchor_age.quantile(.25):.0f}–{df.anchor_age.quantile(.75):.0f})"],
    ["Age at CTPA, median (IQR)", f"{df.age_at_ctpa.median():.0f} ({df.age_at_ctpa.quantile(.25):.0f}–{df.age_at_ctpa.quantile(.75):.0f})"],
    ["Women", fmt_prop(df.female.sum(), N)],
    ["Isolated subsegmental PE", fmt_prop(df.subsegmental.sum(), N)],
    ["CTPA during an ED stay", fmt_prop(df.ed_linked.sum(), N)],
    ["Structured organ-system heading", fmt_prop(df.structured_heading.sum(), N)],
], columns=["characteristic", "value"])
t1.to_csv(out / "table1_cohort.csv", index=False)

# Table 2 overall statement
rows = []
for lvl in ["absent", "hedged", "present", "none"]:
    d = df[df.rv_statement == lvl]
    rows.append({"statement": lvl, "n (%, 95% CI)": fmt_prop(len(d), N),
                 "names any CT sign": fmt_prop(d.any_ct_sign.sum(), len(d)),
                 "in impression": fmt_prop(d.rv_statement_in_impression.sum(), len(d)) if lvl != "none" else "—"})
pd.DataFrame(rows).to_csv(out / "table2_statement.csv", index=False)

# Table 3 ratio categories and signs
rows = [{"item": f"ratio: {c}", "n (%, 95% CI)": fmt_prop((df.ratio_category == c).sum(), N)}
        for c in ["exact", "threshold", "named_no_number", "diameters_only", "qualitative_only"]]
rows.insert(2, {"item": "any numerical ratio (subtotal)", "n (%, 95% CI)": fmt_prop(df.ratio_numerical.sum(), N)})
for c, lab in [("sign_septum", "septum"), ("sign_rv_size", "RV size"), ("sign_ivc_reflux", "IVC reflux"), ("any_ct_sign", "any coded CT sign")]:
    rows.append({"item": lab, "n (%, 95% CI)": fmt_prop(df[c].sum(), N)})
rows += [{"item": "no explicit overall statement", "n (%, 95% CI)": fmt_prop(df.no_statement.sum(), N)},
         {"item": "neither statement nor any sign", "n (%, 95% CI)": fmt_prop(df.neither_statement_nor_sign.sum(), N)}]
pd.DataFrame(rows).to_csv(out / "table3_ratio_signs.csv", index=False)
pd.crosstab(df.ratio_category, df.rv_statement).to_csv(out / "ratio_by_statement.csv")

# Table 4 documentation models
covs = ["structured_heading", "subsegmental", "ed_linked", "female", a.age]
d = df.assign(no_statement=df.no_statement.astype(int), neither=df.neither_statement_nor_sign.astype(int))
res = []
for y in ["no_statement", "neither"]:
    r = logit_or(f"{y} ~ " + " + ".join(covs), d, covs); r.insert(0, "outcome", y); res.append(r)
crude = {g: d.groupby(g).no_statement.mean().mul(100).round(1).to_dict() for g in ["structured_heading", "subsegmental", "ed_linked"]}
pd.concat(res).to_csv(out / "table4_documentation_models.csv", index=False)
pd.DataFrame(crude).to_csv(out / "table4_crude_no_statement_pct.csv")

# Sensitivity: echo-only hedges
pd.DataFrame({"main": df.rv_statement.value_counts(), "echo_sensitivity": df.rv_statement_echo_sensitivity.value_counts()}).to_csv(out / "sensitivity_echo.csv")

# Exploratory 30-day mortality
m = df[~df.death_before_ctpa].assign(asserted=lambda x: (x.rv_statement == "present").astype(int))
pd.DataFrame([{"statement": l, **prop(m[m.rv_statement == l].death_30d.sum(), (m.rv_statement == l).sum())}
              for l in ["present", "hedged", "absent", "none"]]).to_csv(out / "mortality_30d_by_statement.csv", index=False)
main = logit_or("death_30d ~ asserted + age_at_ctpa + female + cancer + cancer_missing", m, ["asserted"]).assign(model="missing-indicator")
cc = logit_or("death_30d ~ asserted + age_at_ctpa + female + cancer", m[m.cancer_missing == 0], ["asserted"]).assign(model="complete-case")
pd.concat([main, cc]).to_csv(out / "mortality_30d_model.csv", index=False)
print(f"RV analysis written to {out}/ (n={N}; mortality n={len(m)}, deaths={int(m.death_30d.sum())})")
