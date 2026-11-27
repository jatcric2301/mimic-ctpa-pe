"""Agreement between the blinded enriched review and the automated CAC codes.

Usage: python scripts/07_enriched_agreement.py private/enriched/FORM_completed.xlsx private/enriched/KEY.xlsx
The completed form may use the sheet name 'Review' or 'Manual Review'. Writes aggregate results to
outputs/enriched/agreement.csv and confusion matrices.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from ctpa_audit.stats import prop, kappa, kappa_boot_ci

form = pd.read_excel(sys.argv[1], sheet_name=None)
r = form.get("Review", form.get("Manual Review"))
k = pd.read_excel(sys.argv[2])
m = r.merge(k, on="review_id")
m = m[m.Q1_explicit_calcification.notna()].reset_index(drop=True)
low = lambda s: s.astype(str).str.strip().str.lower()
yes = lambda s: low(s).eq("yes").values
man = low(m.Q1_explicit_calcification).map({"present": "present", "absent": "explicitly_absent", "uncertain": "uncertain", "not mentioned": "none"}).values
aut = m.auto_status.values
out = Path("outputs/enriched"); out.mkdir(parents=True, exist_ok=True)
rows = []


def add(var, x, y, with_kappa=True):
    x, y = np.asarray(x), np.asarray(y); agree = int((x == y).sum()); p = prop(agree, len(x))
    row = {"variable": var, "n": len(x), "agree": agree, "pct": round(p["pct"], 1), "ci": f"{p['ci_low']:.1f}–{p['ci_high']:.1f}"}
    if with_kappa:
        lo, hi = kappa_boot_ci(x, y); row.update(kappa=round(kappa(x, y), 2), kappa_ci=f"{lo:.2f}–{hi:.2f}")
    rows.append(row)


def rate(var, k_, n_):
    p = prop(k_, n_); rows.append({"variable": var, "n": n_, "agree": k_, "pct": round(p["pct"], 1), "ci": f"{p['ci_low']:.1f}–{p['ci_high']:.1f}"})


add("CAC status (4 levels)", man, aut)
mp, ap_ = man == "present", aut == "present"
add("CAC documented (yes/no)", mp, ap_)
rate("sensitivity", int((mp & ap_).sum()), int(mp.sum())); rate("specificity", int((~mp & ~ap_).sum()), int((~mp).sum()))
rate("PPV", int((mp & ap_).sum()), int(ap_.sum())); rate("NPV", int((~mp & ~ap_).sum()), int((~ap_).sum()))
both = mp & ap_
std_m = low(m.Q3_standard_grade).isin(["mild", "moderate", "severe"]).values
add("standard grade vs other (both positive)", std_m[both], m.auto_grade_std.astype(bool).values[both])
cat = lambda s, n, e: np.where(s, "standard_grade", np.where(n, "other_severity_only", np.where(e, "extent_only", "none")))
cm = cat(std_m, yes(m.Q4_other_severity_wording), yes(m.Q5_extent_descriptor))
add("descriptor, 4 categories (both positive)", cm[both], m.auto_descriptor.values[both])
add("in impression (both positive)", yes(m.Q6_in_impression)[both], m.auto_in_impression.astype(bool).values[both])
rate("no management wording on manual review (all reports)", int((~yes(m.Q7_management_wording)).sum()), len(m))
A = m.stratum.str.startswith("A_").values
rate("stratum A: manual Q2 = yes (non-calcification coronary wording)", int(yes(m.Q2_noncalc_coronary_wording)[A].sum()), int(A.sum()))
rate("stratum A: manual Q1 not 'present'", int((man[A] != "present").sum()), int(A.sum()))
res = pd.DataFrame(rows); res.to_csv(out / "agreement.csv", index=False)
pd.crosstab(pd.Series(man, name="manual"), pd.Series(aut, name="automated"), margins=True).to_csv(out / "confusion_status.csv")
pd.crosstab(pd.Series(cm[both], name="manual"), pd.Series(m.auto_descriptor.values[both], name="automated"), margins=True).to_csv(out / "confusion_descriptor.csv")
print(res.to_string(index=False))
