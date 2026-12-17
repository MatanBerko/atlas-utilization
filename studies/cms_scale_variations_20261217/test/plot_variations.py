#!/usr/bin/env python
"""Comparison plots, nominal vs the four scale variations, from the stage-1 test builds.

Top: event yield per bin (log y). Bottom: variation / nominal. muR in blue, muF in orange
(default palette slots 1-2), up = solid, down = dashed, nominal = dark grey.
  python plot_variations.py BUILDS_DIR OUT_DIR [file-name] [histogram ...]
"""
from __future__ import annotations

import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import uproot  # noqa: E402

INK, INK2, GRID = "#222222", "#6b6b6b", "#e6e6e6"
STYLE = {  # variation -> (label, colour, linestyle)
    "GEN_muR_20_muF_10": ("muR x2", "#257de0", "-"),
    "GEN_muR_05_muF_10": ("muR x0.5", "#257de0", "--"),
    "GEN_muR_10_muF_20": ("muF x2", "#f47230", "-"),
    "GEN_muR_10_muF_05": ("muF x0.5", "#f47230", "--"),
}


def load(path):
    f = uproot.open(path)
    return {k.split(";")[0]: f[k] for k in f.keys()}


def plot(builds, out, fname, name, norm="rs"):
    nom = load(builds / "nominal_new" / fname)[name]
    edges, v0 = nom.axis().edges(), nom.values()
    nz = np.nonzero(v0)[0]
    lo, hi = nz[0], nz[-1] + 1
    # rebin by 10 GeV x k so the plot is readable; same grouping for every curve
    k = max(1, (hi - lo) // 60)
    def grp(v):
        v = v[lo:hi]
        n = (len(v) // k) * k
        return v[:n].reshape(-1, k).sum(1)
    e = edges[lo:hi + 1][::k][: len(grp(v0)) + 1]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.5, 5.6), sharex=True,
                                 gridspec_kw={"height_ratios": [2.2, 1], "hspace": 0.06})
    g0 = grp(v0)
    a1.stairs(g0, e, color=INK, lw=2, label="nominal")
    for var, (lab, col, ls) in STYLE.items():
        h = load(builds / f"{var}_{norm}" / fname)[name]
        g = grp(h.values())
        a1.stairs(g, e, color=col, lw=1.6, ls=ls, label=lab)
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.where(g0 > 0, g / g0, np.nan)
        a2.stairs(r, e, color=col, lw=1.6, ls=ls)
    a2.axhline(1, color=INK2, lw=1)
    a1.set_yscale("log")
    a1.set_ylabel("events per bin (test files only)", color=INK)
    a2.set_ylabel("variation / nominal", color=INK)
    a2.set_xlabel("invariant mass [GeV]", color=INK)
    a2.set_ylim(0.7, 1.3)
    for a in (a1, a2):
        a.grid(True, color=GRID, lw=0.8)
        a.set_axisbelow(True)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        a.tick_params(colors=INK2)
    a1.legend(frameon=False, ncol=5, fontsize=8.5, loc="upper right")
    a1.set_title(f"{name}  ({fname.replace('.root', '')}, "
                 f"{'nominal normalisation' if norm == 'rs' else 'shape-only'})", fontsize=9.5, color=INK)
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"variations_{fname.replace('.root', '')}_{name}_{norm}.png"
    fig.savefig(p, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return p


if __name__ == "__main__":
    builds, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    fname = sys.argv[3] if len(sys.argv) > 3 else "test_summedSM_mc.root"
    names = sys.argv[4:]
    if not names:  # the 4 histograms with most nominal entries
        h = load(builds / "nominal_new" / fname)
        names = sorted(h, key=lambda n: -h[n].values().sum())[:4]
    for n in names:
        print(plot(builds, out, fname, n))
