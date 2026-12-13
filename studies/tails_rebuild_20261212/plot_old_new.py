#!/usr/bin/env python
"""
Tails rebuild (12 Dec 2026), check e: data and summed MC, old (tail cut) vs
new (tail kept), log scale, for a few typical histograms. Read only.

    conda run -n hep python plot_old_new.py --old-data .. --new-data .. --old-mc .. --new-mc .. \
        --out-dir DIR HIST [HIST ...]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import uproot  # noqa: E402

NEW, OLD, SPLIT = "#2a78d6", "#0b0b0b", "#eb6834"


def get(path, k):
    h = uproot.open(path)[k]
    return np.asarray(h.values(), dtype=float), np.asarray(h.axis().edges(), dtype=float)


def last_edge(v, e):
    nz = np.nonzero(v != 0)[0]
    return e[nz[-1] + 1] if nz.size else e[-1]


def main() -> int:
    ap = argparse.ArgumentParser()
    for x in ("--old-data", "--new-data", "--old-mc", "--new-mc", "--out-dir"):
        ap.add_argument(x, required=True)
    ap.add_argument("hists", nargs="+")
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for k in a.hists:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), facecolor="#fcfcfb")
        for ax, (label, po, pn) in zip(axes, (("data", a.old_data, a.new_data), ("summed MC", a.old_mc, a.new_mc))):
            ov, oe = get(po, k)
            nv, ne = get(pn, k)
            split = last_edge(ov, oe)
            ax.set_facecolor("#fcfcfb")
            ax.stairs(np.where(nv > 0, nv, np.nan), ne, color=NEW, lw=1.6, label="new: tail kept")
            ax.stairs(np.where(ov > 0, ov, np.nan), oe, color=OLD, lw=1.0, ls="--", label="old: tail cut")
            ax.axvline(split, color=SPLIT, lw=1.0, ls=":", label=f"old end {split:.0f} GeV")
            ax.set_yscale("log")
            first = ne[np.nonzero(nv != 0)[0][0]]
            ax.set_xlim(first - 20, max(last_edge(nv, ne), split) + 50)
            added = nv.sum() - ov.sum()
            unit = "events" if label == "data" else "weighted events"
            ax.set_title(f"{label}: tail adds {added:.4g} {unit} ({added / nv.sum():.2%})", fontsize=9, loc="left")
            ax.set_xlabel("mass [GeV]")
            ax.set_ylabel("events / 10 GeV")
            ax.legend(fontsize=8, frameon=False)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        fig.suptitle(k, fontsize=10, x=0.01, ha="left")
        fig.tight_layout()
        p = out / f"old_vs_new_{k.replace('ROI_mass_', '').replace('_width_10.0', '')}.png"
        fig.savefig(p, dpi=120)
        plt.close(fig)
        print("wrote", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
