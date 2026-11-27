"""Statistical helpers: Wilson CIs, logistic regression ORs, Cohen's kappa with bootstrap CI."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import proportion_confint


def prop(k, n):
    lo, hi = proportion_confint(k, n, method="wilson")
    return {"n": int(k), "N": int(n), "pct": 100 * k / n, "ci_low": 100 * lo, "ci_high": 100 * hi}


def fmt_prop(k, n):
    p = prop(k, n)
    return f"{p['n']} ({p['pct']:.1f}%, {p['ci_low']:.1f}–{p['ci_high']:.1f})"


def logit_or(formula, data, terms):
    m = smf.logit(formula, data=data).fit(disp=0)
    ci = np.exp(m.conf_int())
    rows = [{"term": t, "OR": np.exp(m.params[t]), "ci_low": ci.loc[t, 0], "ci_high": ci.loc[t, 1],
             "p": m.pvalues[t], "n": int(m.nobs)} for t in terms]
    return pd.DataFrame(rows)


def kappa(a, b):
    a, b = np.asarray(a), np.asarray(b)
    cats = sorted(set(a) | set(b))
    po = (a == b).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def kappa_boot_ci(a, b, reps=2000, seed=1):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    ks = []
    for _ in range(reps):
        i = rng.integers(0, len(a), len(a))
        k = kappa(a[i], b[i])
        if not np.isnan(k):
            ks.append(k)
    return (np.percentile(ks, 2.5), np.percentile(ks, 97.5)) if ks else (np.nan, np.nan)
