#!/usr/bin/env python
"""One presentation plot of the CMS QCD scale variations (18 Dec 2026). Reads the delivered files READ-ONLY:
  nominal:    ~/Desktop/CMS_delivary_13_Dec/MC/<summed file>
  variations: ~/Desktop/CMS_delivary_18_Dec/with_peakremoval/GEN_muR_xx_muF_yy/MC/<summed file>
Final state: the one with the most MC events, 0 electrons + 1 muon + 1 light jet + 0 b-jets (it has one mass histogram,
m(muon, jet), so the sum over its histograms is that histogram). Bins: 50 GeV starting at the first filled bin (the
peak-removal cut), up to the last bin before the first one whose nominal relative MC error exceeds 10 %.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import uproot  # noqa: E402

FILE = "CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc.root"
CAT = "0ex_1mx_1jx_0bx"
VARIATIONS = [  # folder, label, colour, line style
    ("GEN_muR_20_muF_10", "renormalisation scale ×2", "#1f5fbf", "-"),
    ("GEN_muR_05_muF_10", "renormalisation scale ×0.5", "#1f5fbf", "--"),
    ("GEN_muR_10_muF_20", "factorisation scale ×2", "#e07b00", "-"),
    ("GEN_muR_10_muF_05", "factorisation scale ×0.5", "#e07b00", "--"),
]


def summed_category(path: Path):
    """Sum of every histogram of the final state CAT (contents and Sumw2), 10 GeV bins."""
    with uproot.open(path) as f:
        names = [k.split(";")[0] for k in f.keys() if f"_cat_{CAT}_width" in k]
        v = sum(np.asarray(f[n].values(), float) for n in names)
        w2 = sum(np.asarray(f[n].variances(), float) for n in names)
    return v, w2, names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nominal-dir", default=str(Path.home() / "Desktop/CMS_delivary_13_Dec/MC"))
    ap.add_argument("--var-dir", default=str(Path.home() / "Desktop/CMS_delivary_18_Dec/with_peakremoval"))
    ap.add_argument("--bin-gev", type=int, default=50)
    ap.add_argument("--max-rel-err", type=float, default=0.10)
    ap.add_argument("--out", required=True, nargs="+")
    a = ap.parse_args()

    v0, w20, names = summed_category(Path(a.nominal_dir) / FILE)
    first = int(np.nonzero(v0)[0][0])                 # first filled 10 GeV bin (peak-removal cut)
    f = a.bin_gev // 10
    nb = (len(v0) - first) // f
    sl = lambda x: x[first:first + nb * f].reshape(nb, f).sum(1)
    edges = (first + np.arange(nb + 1) * f) * 10.0
    V0, W0 = sl(v0), sl(w20)
    rel = np.sqrt(W0) / np.where(V0 > 0, V0, np.inf)
    stop = int(np.nonzero(rel > a.max_rel_err)[0][0])  # keep bins before the first one above the limit
    edges, V0, rel = edges[:stop + 1], V0[:stop], rel[:stop]
    var = []
    for folder, lab, col, ls in VARIATIONS:
        v, _, n2 = summed_category(Path(a.var_dir) / folder / "MC" / FILE)
        if n2 != names:
            raise SystemExit(f"{folder}: histogram names differ from nominal")
        var.append((sl(v)[:stop], lab, col, ls))

    plt.rcParams.update({"font.size": 20})
    fig, (ax, rx) = plt.subplots(2, 1, figsize=(16, 9), dpi=100, sharex=True,
                                 gridspec_kw={"height_ratios": [2.3, 1], "hspace": 0.05})
    fig.patch.set_facecolor("white")
    ax.stairs(V0, edges, color="black", lw=2.6, label="nominal", zorder=5)
    for v, lab, col, ls in var:
        ax.stairs(v, edges, color=col, lw=2.2, ls=ls, label=lab)
    ax.set_yscale("log")
    ax.set_ylabel(f"events / {a.bin_gev} GeV")
    ax.legend(frameon=False, fontsize=18, loc="upper right", ncol=1)
    ax.set_title("Simulated background, 1 muon + 1 jet (no b-tag), CMS 2016 (16.4 fb$^{-1}$): QCD scale variations",
                 fontsize=21, pad=12)
    ax.tick_params(labelsize=18)
    rx.fill_between(edges, np.append(1 - rel, 1 - rel[-1]), np.append(1 + rel, 1 + rel[-1]), step="post",
                    color="#d3d3d3", lw=0, label="nominal MC statistical uncertainty")
    rx.axhline(1.0, color="black", lw=1.6)
    for v, lab, col, ls in var:
        rx.stairs(v / V0, edges, color=col, lw=2.2, ls=ls)
    rx.set_ylim(0.85, 1.15)
    rx.set_xlim(edges[0], edges[-1])
    rx.set_ylabel("variation / nominal", fontsize=18)
    rx.set_xlabel("invariant mass of the muon and the jet [GeV]")
    rx.legend(frameon=False, fontsize=15, loc="lower left")
    rx.tick_params(labelsize=18)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.92, bottom=0.11)
    for o in a.out:
        fig.savefig(o, dpi=100, facecolor="white")
    tot = {lab: float(v.sum() / V0.sum()) for v, lab, _, _ in var}
    print(f"histograms summed: {names}\nrange {edges[0]:.0f}-{edges[-1]:.0f} GeV, {len(V0)} bins; "
          f"max rel err kept {rel.max():.3f}; nominal events in range {V0.sum():.0f}\n"
          f"ratio range per variation: " + "; ".join(f"{lab}: {np.min(v / V0):.3f}-{np.max(v / V0):.3f} (total {tot[lab]:.3f})" for v, lab, _, _ in var))


if __name__ == "__main__":
    main()
