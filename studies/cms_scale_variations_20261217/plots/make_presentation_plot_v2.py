#!/usr/bin/env python
"""Presentation plot v2 of the CMS QCD scale variations: "nominal with uncertainty bands" (18 Dec 2026).
Same inputs as make_presentation_plot.py (read-only): nominal = 13 Dec summed MC; variations = 18 Dec delivery,
with peak removal. Final state 0 electrons + 1 muon + 1 light jet + 0 b-jets (one histogram, m(muon, jet)).
Bins: the delivered 10 GeV bins (no rebinning), from the first filled bin (peak-removal cut) up to the last bin before
the first one whose nominal relative MC statistical error reaches 10 %.
Bands, bin by bin: renormalisation = [min, max] of (muR x2, muR x0.5); factorisation = [min, max] of (muF x2, muF x0.5).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from make_presentation_plot import FILE, summed_category  # noqa: E402

BLUE, ORANGE = "#6baed6", "#fdae6b"


def band(ax, edges, lo, hi, color, alpha, z, label, hatch=None, ec=None):
    """Step-shaped band between lo and hi (one value per bin)."""
    ax.fill_between(edges, np.append(lo, lo[-1]), np.append(hi, hi[-1]), step="post", facecolor=color,
                    alpha=alpha, lw=0, zorder=z, label=label, hatch=hatch, edgecolor=ec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nominal-dir", default=str(Path.home() / "Desktop/CMS_delivary_13_Dec/MC"))
    ap.add_argument("--var-dir", default=str(Path.home() / "Desktop/CMS_delivary_18_Dec/with_peakremoval"))
    ap.add_argument("--max-rel-err", type=float, default=0.10)
    ap.add_argument("--out", required=True, nargs="+")
    a = ap.parse_args()

    v0, w20, names = summed_category(Path(a.nominal_dir) / FILE)
    first = int(np.nonzero(v0)[0][0])
    rel_all = np.sqrt(w20) / np.where(v0 > 0, v0, np.inf)
    stop = first + int(np.nonzero(~(rel_all[first:] < a.max_rel_err))[0][0])   # first bin with error >= limit
    sl = slice(first, stop)
    edges = np.arange(first, stop + 1) * 10.0
    V0, rel = v0[sl], rel_all[sl]
    var = {}
    for folder in ("GEN_muR_20_muF_10", "GEN_muR_05_muF_10", "GEN_muR_10_muF_20", "GEN_muR_10_muF_05"):
        v, _, n2 = summed_category(Path(a.var_dir) / folder / "MC" / FILE)
        if n2 != names:
            raise SystemExit(f"{folder}: histogram names differ from nominal")
        var[folder] = v[sl]
    r_lo = np.minimum(var["GEN_muR_20_muF_10"], var["GEN_muR_05_muF_10"])
    r_hi = np.maximum(var["GEN_muR_20_muF_10"], var["GEN_muR_05_muF_10"])
    f_lo = np.minimum(var["GEN_muR_10_muF_20"], var["GEN_muR_10_muF_05"])
    f_hi = np.maximum(var["GEN_muR_10_muF_20"], var["GEN_muR_10_muF_05"])

    plt.rcParams.update({"font.size": 20, "hatch.color": "#7f7f7f", "hatch.linewidth": 0.8})
    fig, (ax, rx) = plt.subplots(2, 1, figsize=(16, 9), dpi=100, sharex=True,
                                 gridspec_kw={"height_ratios": [2.3, 1], "hspace": 0.05})
    fig.patch.set_facecolor("white")
    lr, lf = "renormalisation scale x2 / x0.5", "factorisation scale x2 / x0.5"
    band(ax, edges, r_lo, r_hi, BLUE, 0.55, 1, lr)
    band(ax, edges, f_lo, f_hi, ORANGE, 0.55, 2, lf)
    ax.stairs(V0, edges, color="black", lw=2.2, label="nominal", zorder=5)
    ax.set_yscale("log")
    ax.set_ylabel("events / 10 GeV")
    ax.set_title("Simulated background, 1 muon + 1 jet, CMS 2016 (16.4 fb$^{-1}$)", fontsize=24, pad=12)
    ax.tick_params(labelsize=18)

    band(rx, edges, r_lo / V0, r_hi / V0, BLUE, 0.55, 1, lr)
    band(rx, edges, f_lo / V0, f_hi / V0, ORANGE, 0.55, 2, lf)
    band(rx, edges, 1 - rel, 1 + rel, "none", 1.0, 3, "MC statistical uncertainty", hatch="////", ec="#7f7f7f")
    rx.axhline(1.0, color="black", lw=1.6, zorder=4)
    rx.set_ylim(0.85, 1.15)
    rx.set_xlim(edges[0], edges[-1])
    rx.set_ylabel("variation / nominal", fontsize=18)
    rx.set_xlabel("invariant mass of the muon and the jet [GeV]")
    rx.tick_params(labelsize=18)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = rx.get_legend_handles_labels()
    order = ["nominal", lr, lf, "MC statistical uncertainty"]
    hl = dict(zip(l1 + l2, h1 + h2))
    ax.legend([hl[k] for k in order], order, frameon=False, fontsize=18, loc="upper right")
    fig.subplots_adjust(left=0.09, right=0.98, top=0.92, bottom=0.11)
    for o in a.out:
        fig.savefig(o, dpi=100, facecolor="white")
    print(f"histograms: {names}\nrange {edges[0]:.0f}-{edges[-1]:.0f} GeV, {len(V0)} bins of 10 GeV; "
          f"max rel err kept {rel.max():.4f}; next bin's rel err {rel_all[stop]:.4f}\n"
          f"renormalisation band / nominal: low {np.min(r_lo / V0):.3f}-{np.max(r_lo / V0):.3f}, high {np.min(r_hi / V0):.3f}-{np.max(r_hi / V0):.3f}\n"
          f"factorisation band / nominal:   low {np.min(f_lo / V0):.3f}-{np.max(f_lo / V0):.3f}, high {np.min(f_hi / V0):.3f}-{np.max(f_hi / V0):.3f}\n"
          f"bins where a band leaves 0.85-1.15: {int(np.sum((r_lo / V0 < 0.85) | (r_hi / V0 > 1.15) | (f_lo / V0 < 0.85) | (f_hi / V0 > 1.15)))}")


if __name__ == "__main__":
    main()
