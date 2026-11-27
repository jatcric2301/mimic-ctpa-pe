"""Agreement between a reviewer's coding and the automated codes.

Usage: python scripts/05_validation_agreement.py private/validation/MASTER.xlsx
(Paste the reviewer's answers into the MASTER reading sheets first; rows are in the same order.)
RV: compared with the Key sheet. CAC: automated codes are recomputed from the report text in the CAC reading
sheet with the current (final) rules in ctpa_audit/cac.py, so the result does not depend on when the Key was built.
Use the reviewer's original blinded answers; record any later rechecks separately.
Writes outputs/validation/agreement.csv and confusion matrices (aggregate counts only).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from openpyxl import load_workbook
from ctpa_audit.stats import prop, kappa, kappa_boot_ci
from ctpa_audit import cac

wb = load_workbook(sys.argv[1]); key = wb["Key"]
header = [c.value for c in key[1]]
out = Path("outputs/validation"); out.mkdir(parents=True, exist_ok=True)
rows = []
for sheet, first_key_col, ncols in [("RV reading", 3, 6)]:
    ws = wb[sheet]; n = ws.max_row - 1
    for j in range(ncols):
        var = ws.cell(1, 3 + j).value
        r = [ws.cell(i, 3 + j).value for i in range(2, n + 2)]
        k = [key.cell(i, first_key_col + j).value for i in range(2, n + 2)]
        pairs = [(x, y) for x, y in zip(r, k) if x is not None and x != "N/A" and y != "N/A"]
        if not pairs: continue
        x, y = zip(*pairs); agree = sum(p == q for p, q in pairs)
        kp = kappa(x, y); lo, hi = kappa_boot_ci(x, y)
        p = prop(agree, len(pairs))
        rows.append({"sheet": sheet, "variable": var, "n": len(pairs), "agreement_pct": round(p["pct"], 1),
                     "agree_ci": f"{p['ci_low']:.1f}–{p['ci_high']:.1f}", "kappa": round(kp, 2), "kappa_ci": f"{lo:.2f}–{hi:.2f}"})
        if j == 0:
            pd.crosstab(pd.Series(x, name="reviewer"), pd.Series(y, name="automated"), margins=True).to_csv(out / f"confusion_{sheet.split()[0]}.csv")

# CAC: recompute automated codes from report text with the final rules
ws = wb["CAC reading"]; n = ws.max_row - 1
txt = [ws.cell(i, 2).value for i in range(2, n + 2)]
rev = pd.DataFrame([[ws.cell(i, 3 + j).value for j in range(4)] for i in range(2, n + 2)],
                   columns=["status", "severity", "impression", "risk"])
codes = [cac.code_report(t) for t in txt]
ST = {"present": "Present", "uncertain": "Uncertain", "explicitly_absent": "Explicitly absent", "none": "Not mentioned"}
auto_st = [ST[c["status"]] for c in codes]
ok = rev.status.notna().values
x = list(rev.status[ok]); y = [a for a, m in zip(auto_st, ok) if m]
def add(var, x, y):
    agree = sum(p == q for p, q in zip(x, y)); p = prop(agree, len(x)); lo, hi = kappa_boot_ci(x, y)
    rows.append({"sheet": "CAC reading", "variable": var, "n": len(x), "agreement_pct": round(p["pct"], 1),
                 "agree_ci": f"{p['ci_low']:.1f}–{p['ci_high']:.1f}", "kappa": round(kappa(x, y), 2), "kappa_ci": f"{lo:.2f}–{hi:.2f}"})
add("CAC status (4 levels)", x, y)
xb = [v == "Present" for v in x]; yb = [v == "Present" for v in y]; add("CAC documented (yes/no)", xb, yb)
tp = sum(a and b for a, b in zip(xb, yb)); fn = sum(a and not b for a, b in zip(xb, yb)); fp = sum(b and not a for a, b in zip(xb, yb)); tn = len(xb) - tp - fn - fp
for name, k_, n_ in [("sensitivity", tp, tp + fn), ("specificity", tn, tn + fp), ("PPV", tp, tp + fp), ("NPV", tn, tn + fn)]:
    p = prop(k_, n_); rows.append({"sheet": "CAC reading", "variable": name, "n": n_, "agreement_pct": round(p["pct"], 1), "agree_ci": f"{p['ci_low']:.1f}–{p['ci_high']:.1f}"})
both = [i for i, m in enumerate(ok) if m and rev.status[i] == "Present" and codes[i]["reported"]]
YN = lambda b: "Yes" if b else "No"
for var, col, f in [("severity or extent wording (both positive)", "severity", lambda c: YN(c["descriptor"] != "none")),
                    ("in impression (both positive)", "impression", lambda c: YN(c["in_impression"])),
                    ("risk/follow-up wording (both positive)", "risk", lambda c: YN(c["risk_adjacent"]))]:
    add(var, [rev[col][i] for i in both], [f(codes[i]) for i in both])
pd.crosstab(pd.Series(x, name="reviewer"), pd.Series(y, name="automated"), margins=True).to_csv(out / "confusion_CAC.csv")
pd.DataFrame(rows).to_csv(out / "agreement.csv", index=False)
print(pd.DataFrame(rows).to_string(index=False))
