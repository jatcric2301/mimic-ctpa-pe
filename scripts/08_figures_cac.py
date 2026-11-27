"""Figures for the CAC manuscript.

Usage: python scripts/08_figures_cac.py [--outdir outputs/figures]
Figure 1: study flowchart. Upstream counts are from MIMIC-IV-Ext-PE (Lam et al., Res Pract Thromb Haemost 2025);
          the study population is read from private/coded.parquet.
Figure 2: documentation of CAC (primary definition) by age at CTPA and sex, from outputs/cac/documentation_by_age_sex.csv.
Requires matplotlib and Pillow. Figures contain aggregate counts only.
"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--coded", default="private/coded.parquet")
ap.add_argument("--outdir", default="outputs/figures")
ap.add_argument("--n-development", type=int, default=150)
ap.add_argument("--n-validation", type=int, default=100)
ap.add_argument("--n-enriched", type=int, default=126)
a = ap.parse_args()
out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
coded = pd.read_parquet(a.coded)
N, n_sub = len(coded), int(coded.subsegmental.sum())

# MIMIC-IV-Ext-PE source counts
SRC = dict(radiology=2321355, likely_ctpa=21948, ctpa=19942, ctpa_patients=15875, acute=1591, acute_subseg=233,
           negative=18351, chronic=345, equivocal=104)


def save(fig, name):
    png = out / f"{name}.png"
    fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.15); plt.close(fig)
    Image.open(png).convert("RGB").save(out / f"{name}.tif", dpi=(300, 300), compression="tiff_lzw")


# ---- Figure 1: flowchart
fig, ax = plt.subplots(figsize=(8.6, 10.4)); ax.set_xlim(0, 100); ax.axis("off")
FS = 9.2
def box(x, y, w, h, text, bold=False, fc="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=fc, ec="#333", lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=FS, fontweight="bold" if bold else "normal", linespacing=1.35)
def arrow(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#333", lw=1, mutation_scale=11, shrinkA=0, shrinkB=0))
MX, MW = 4, 52; cx = MX + MW / 2; EX, EW = 62, 36
hl = lambda t: 4.6 + 3.0 * (t.count("\n") + 1)
main = [f"Radiology reports in MIMIC-IV-Note\nn = {SRC['radiology']:,}",
        f"Likely CTPA reports (regular expressions)\nn = {SRC['likely_ctpa']:,}",
        f"Confirmed CTPA reports (manual review)\nn = {SRC['ctpa']:,} ({SRC['ctpa_patients']:,} patients)",
        f"Reports positive for acute PE\n(two-physician adjudication, kappa 0.82)\nn = {SRC['acute']} ({SRC['acute_subseg']} subsegmental only)",
        f"Study population: first acute PE report per patient\nn = {N} reports from {N} patients\n({n_sub} isolated subsegmental)"]
excl = [f"Not CTPA\nn = {SRC['radiology'] - SRC['likely_ctpa']:,}", f"Not CTPA on manual review\nn = {SRC['likely_ctpa'] - SRC['ctpa']}",
        f"Negative for acute PE, n = {SRC['negative']:,}\n(including chronic PE only, n = {SRC['chronic']};\nequivocal findings, n = {SRC['equivocal']})",
        f"Later reports from the same patient\nn = {SRC['acute'] - N}"]
gap = 13; y = 122
for i, t in enumerate(main):
    h = hl(t); y -= h
    box(MX, y, MW, h, t, bold=(i == 4), fc="#eef3fa" if i == 4 else "white")
    if i < 4:
        top, bot = y, y - gap; mid = (top + bot) / 2; eh = hl(excl[i])
        arrow(cx, top, cx, bot); arrow(cx, mid, EX, mid); box(EX, mid - eh / 2, EW, eh, excl[i]); y = bot
sy = y - gap; sh = hl("a\nb\nc"); sw = 30; xs = [4, 35, 66]
samples = [f"Development sample\nn = {a.n_development}", f"Random validation\nsample\nn = {a.n_validation}", f"Enriched blinded\nreview sample\nn = {a.n_enriched}"]
ax.plot([cx, cx], [y, y - gap / 2], color="#333", lw=1); ax.plot([xs[0] + sw / 2, xs[2] + sw / 2], [y - gap / 2] * 2, color="#333", lw=1)
ax.text(cx + 1, y - gap / 2 + 1.0, "Samples for validation of the text coding", ha="left", va="bottom", fontsize=8, color="#555")
for x, t in zip(xs, samples):
    arrow(x + sw / 2, y - gap / 2, x + sw / 2, sy); box(x, sy - sh, sw, sh, t)
ax.set_ylim(sy - sh - 1, 123)
save(fig, "Figure_1")

# ---- Figure 2: documentation by age band and sex (denominator: all reports in each group)
by = pd.read_csv("outputs/cac/documentation_by_age_sex.csv")
bands = ["<40", "40-49", "50-59", "60-69", "70-79", "80+"]; C = {"Women": "#2a78d6", "Men": "#d97a1e"}
fig, ax = plt.subplots(figsize=(9, 4.2)); w = 0.38
for j, sx in enumerate(["Women", "Men"]):
    for i, b in enumerate(bands):
        r = by[(by.age_band == b) & (by.sex == sx)].iloc[0]; k, n = int(r["sum"]), int(r["count"]); p = 100 * k / n
        x = i + (j - 0.5) * (w + 0.03)
        ax.bar(x, p, w, color=C[sx], label=sx if i == 0 else None)
        ax.text(x, p + 0.8, f"{p:.0f}%", ha="center", va="bottom", fontsize=9, color="#222")
        ax.text(x, -1.4, f"{k}/{n}", ha="center", va="top", fontsize=7, color="#666")
ax.set_xticks(range(len(bands))); ax.set_xticklabels(bands, fontsize=10); ax.tick_params(axis="x", pad=24, length=0)
ax.set_ylim(0, 50); ax.set_ylabel("Reports documenting CAC (%)", fontsize=10, color="#333"); ax.set_xlabel("Age at CTPA, years", fontsize=10, color="#333")
for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#bbb"); ax.yaxis.grid(True, color="#eee"); ax.set_axisbelow(True); ax.tick_params(axis="y", colors="#555", length=0)
ax.legend(frameon=False, loc="upper left", fontsize=10); fig.tight_layout()
save(fig, "Figure_2")
print(f"Figures written to {out}/")
