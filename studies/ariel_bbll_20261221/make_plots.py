#!/usr/bin/env python
"""PNG plots for Ariel (21 Dec 2026): real CMS 2016 data, without and with an injected leptoquark (LQ).

Layout (Matan's final instruction, 21 Dec):
  <out>/ee_bb|mumu_bb/{1_data_only, 2_data_plus_LQ500, 3_data_plus_LQ700}/
      1D_l1b1.png 1D_l2b2.png 1D_l1b2.png 1D_l2b1.png 2D_both_pairings.png
1D: the histogram (10 GeV bins, 0-2000 GeV shown) with BumpNet's per-bin significance underneath.
2D: both pairings in one map, 50 GeV squares over 0-2000 GeV; a marker at (M, M) in the LQ folders.
Pipeline index 0/1 = plot label 1/2 (leading / sub-leading in pT).
22 Dec 2026 (--titles, from analyze_100.py): the LQ plots show one of 100 random draws (the one closest to the
median window-B max Z; for the 2D the one closest to the medians of all four), with the 100-draw summary in the
significance-panel title and the signal region (bins where the expected LQ signal is >= 50% of its highest bin)
shaded.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402

# reference palette (dataviz skill, light mode)
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9a9a9a"
plt.rcParams.update({"font.size": 13, "axes.titlesize": 14, "axes.labelsize": 13, "legend.fontsize": 11,
                     "xtick.labelsize": 11, "ytick.labelsize": 11, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK})

FOLDERS = [("1_data_only", "data_only", None), ("2_data_plus_LQ500", "data_plus_LQ500", 500),
           ("3_data_plus_LQ700", "data_plus_LQ700", 700)]
FS = {"ee_bb": {"lep": "e", "word": "electron", "title": "2 electrons + 2 b-jets", "cat": "2ex_0mx_0jx_2bx",
                "lq": "leptoquark decaying to an electron and a b-quark"},
      "mumu_bb": {"lep": "m", "word": "muon", "title": "2 muons + 2 b-jets", "cat": "0ex_2mx_0jx_2bx",
                  "lq": "leptoquark decaying to a muon and a b-quark"}}
PLOTS = [("1D_l1b1", "l0b0", "leading", "leading", "straight"), ("1D_l2b2", "l1b1", "second", "second", "straight"),
         ("1D_l1b2", "l0b1", "leading", "second", "crossed"), ("1D_l2b1", "l1b0", "second", "leading", "crossed")]
XMAX = 2000.0
EDGES = np.linspace(0, 10000, 1001)


def sym(fs_key):
    return {"ee_bb": "e", "mumu_bb": "μ"}[fs_key]


TITLES: dict = {}


def version_words(mass, draw=None):
    if mass is None:
        return "Real CMS 2016 data"
    if draw is None:
        return f"Real CMS 2016 data + simulated leptoquark, M = {mass} GeV (one random sample)"
    return f"Real CMS 2016 data + simulated leptoquark, M = {mass} GeV\n(shown: random draw no. {draw} of 100, the one closest to the median)"


def plot_1d(path, fs_key, version, mass, col, l_rank, b_rank, pairing, H, BN, BJ):
    f = FS[fs_key]
    s = sym(fs_key)
    n_l = "1" if l_rank == "leading" else "2"
    n_b = "1" if b_rank == "leading" else "2"
    v = H[f"{fs_key}|{version}|1D|{col}|w"]
    d0 = H[f"{fs_key}|data_only|1D|{col}|w"]
    name = f"ROI_mass_{col.replace('l', f['lep'])}_cat_{f['cat']}_width_10.0"
    key = f"{version}@{fs_key}|{name}"
    cent = 0.5 * (EDGES[:-1] + EDGES[1:])
    show = cent < XMAX
    fig, (ax, az) = plt.subplots(2, 1, figsize=(10, 8.6), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.1], "hspace": 0.16})
    tt = TITLES.get(f"{fs_key}|{mass}|{col}") if mass is not None else None
    title = f"{f['title']}  |  {version_words(mass, tt['draw'] if tt else None)}"
    fig.suptitle(title, fontsize=14, x=0.08, ha="left", y=0.97 if tt else 0.95)
    ax.set_title(f"Mass of the {l_rank} {f['word']} + the {b_rank} b-jet:  m({s}{n_l}, b{n_b})   "
                 f"[{pairing} pairing]", fontsize=12.5, loc="left", color=INK2)
    nz = show & (v > 0)
    if mass is not None:
        ax.step(EDGES[:-1][show], d0[show], where="post", color=GREY, lw=1.6, label="Data alone (for comparison)")
    ax.errorbar(cent[nz], v[nz], yerr=np.sqrt(v[nz]), fmt="o", ms=3.5, color=INK, ecolor=INK, elinewidth=1,
                label="Data" if mass is None else "Data + leptoquark")
    if mass is not None:
        ax.axvline(mass, color=ORANGE, ls="--", lw=2, label=f"Leptoquark mass ({mass} GeV)")
    ax.set_yscale("log")
    ax.set_ylim(0.5, max(v[show].max() * 3, 10))
    ax.set_ylabel("Events per 10 GeV")
    ax.grid(True, color=GRID, lw=0.8)
    ax.legend(loc="upper right", frameon=False)
    # BumpNet
    meta = BJ["histograms"].get(key, {"pass": False, "reason": "not run"})
    if meta.get("pass"):
        z = BN[f"{key}|z"]
        s0, e0 = (int(x) for x in BN[f"{key}|window"])
        x = EDGES[s0:e0]
        n = e0 - s0
        first = int(np.floor(0.1 * n))
        az.step(x, z, where="post", color=BLUE, lw=2, label="BumpNet significance per bin")
        az.axvspan(0, EDGES[s0 + first], color="#ececec", zorder=0, label="Not scanned (outside BumpNet's window or in its first 10%)")
        if tt:
            lo, hi = tt["region"]
            az.axvspan(lo, hi, color=ORANGE, alpha=0.15, zorder=0,
                       label=f"Signal region ({lo:.0f}–{hi:.0f} GeV)")
        az.axhline(5, color=INK2, ls=":", lw=1.4, label="5 sigma")
        zmax, pos = meta["max_z"], meta["max_z_bin_centre_gev"]
        az.plot([pos], [zmax], "o", ms=9, mfc="none", mec=INK, mew=1.6)
        line = f"BumpNet: largest significance in the scanned bins = {zmax:.1f} sigma at {pos:.0f} GeV (circled)"
        if tt:
            line = (f"Median over 100 draws: {tt['median']:.1f} sigma (range {tt['p16']:.1f}–{tt['p84']:.1f}); "
                    f">5 sigma at the signal region ({tt['region'][0]:.0f}–{tt['region'][1]:.0f} GeV) in {tt['n_gt5']}/100\n"
                    f"This draw: largest significance in the scanned bins = {zmax:.1f} sigma at {pos:.0f} GeV (circled)")
        az.set_title(line, fontsize=11.5, loc="left", color=INK)
        top = max(9.5, float(np.nanmax(z)) * 1.6)
        az.set_ylim(min(0.0, float(np.nanmin(z)) * 1.1), top)
    else:
        az.text(0.5, 0.5, f"BumpNet not run: the histogram fails BumpNet's input cuts ({meta.get('reason')})",
                transform=az.transAxes, ha="center", va="center", color=INK2)
    az.set_ylabel("Significance\n(sigma)")
    az.set_xlabel(f"m({s}{n_l}, b{n_b})  [GeV]")
    az.set_xlim(0, XMAX)
    az.grid(True, color=GRID, lw=0.8)
    az.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="none", framealpha=1, fontsize=9.5, ncol=1)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return meta


def plot_2d(path, fs_key, version, mass, H):
    f = FS[fs_key]
    s = sym(fs_key)
    w = H[f"{fs_key}|{version}|2D|w"].astype(np.float64)[:200, :200]        # 0-2000 GeV at 10 GeV
    w50 = w.reshape(40, 5, 40, 5).sum(axis=(1, 3))                          # 50 GeV squares
    e = np.arange(0, XMAX + 1, 50)
    fig, ax = plt.subplots(figsize=(9.2, 8))
    t2 = TITLES.get(f"{fs_key}|{mass}|2D") if mass is not None else None
    vw = version_words(mass) if t2 is None else \
        f"Real CMS 2016 data + simulated leptoquark, M = {mass} GeV\n(shown: random draw no. {t2['draw']} of 100, the one closest to the median)"
    fig.suptitle(f"{f['title']}  |  {vw}\nBoth pairings in one map", fontsize=13.5, x=0.06, ha="left", y=1.02 if t2 else 0.99)
    m = np.ma.masked_where(w50 <= 0, w50)
    pc = ax.pcolormesh(e, e, m.T, cmap="Blues", norm=LogNorm(vmin=1, vmax=max(w50.max(), 2)), shading="flat")
    cb = fig.colorbar(pc, ax=ax, pad=0.02)
    cb.set_label("Entries per 50 x 50 GeV square (each event counts twice)")
    from matplotlib.lines import Line2D
    ax.set_title(f"Each event = 2 points: (m({s}1,b1), m({s}2,b2)) and (m({s}1,b2), m({s}2,b1))",
                 fontsize=11, loc="left", color=INK2)
    if mass is not None:
        ax.plot([mass], [mass], marker="o", ms=30, mfc="none", mec=ORANGE, mew=2.5, ls="none", zorder=5)
        ax.plot([mass], [mass], marker="+", ms=10, mec=ORANGE, mew=2, ls="none", zorder=5)
        h = Line2D([], [], marker="o", ms=14, mfc="none", mec=ORANGE, mew=2.5, ls="none",
                   label=f"Leptoquark mass (M, M) = ({mass}, {mass}) GeV")
        ax.legend(handles=[h], loc="upper right", frameon=True, framealpha=0.92, fontsize=11)
    ax.set_xlabel(f"m({s}1, b1) or m({s}1, b2)  [GeV]\n(leading {f['word']} + a b-jet)")
    ax.set_ylabel(f"(second {f['word']} + the other b-jet)\nm({s}2, b2) or m({s}2, b1)  [GeV]")
    ax.set_xlim(0, XMAX)
    ax.set_ylim(0, XMAX)
    ax.set_aspect("equal")
    ax.grid(True, color=GRID, lw=0.6, alpha=0.6)
    shown = w50.sum()
    tot = H[f"{fs_key}|{version}|2D|w"].astype(np.float64).sum()
    ax.text(0.0, -0.2, f"{shown:.0f} of {tot:.0f} entries ({tot/2:.0f} events x 2) lie inside 0-2000 GeV on both axes",
            transform=ax.transAxes, fontsize=9.5, color=INK2)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hists", required=True)
    ap.add_argument("--bumpnet-npz", required=True)
    ap.add_argument("--bumpnet-json", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--table", required=True, help="json with the BumpNet max-Z table (outside the delivery)")
    ap.add_argument("--titles", help="plot_titles.json from analyze_100.py (22 Dec, 100 draws)")
    a = ap.parse_args()
    if a.titles:
        TITLES.update(json.loads(Path(a.titles).read_text()))
    H = np.load(a.hists)
    BN = np.load(a.bumpnet_npz)
    BJ = json.loads(Path(a.bumpnet_json).read_text())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    table = []
    for fs_key in FS:
        for folder, version, mass in FOLDERS:
            d = out / fs_key / folder
            d.mkdir(parents=True)
            for fname, col, lr, br, pairing in PLOTS:
                meta = plot_1d(d / f"{fname}.png", fs_key, version, mass, col, lr, br, pairing, H, BN, BJ)
                table.append({"final_state": fs_key, "version": version, "plot": fname, **meta})
            plot_2d(d / "2D_both_pairings.png", fs_key, version, mass, H)
    Path(a.table).write_text(json.dumps(table, indent=1))
    for r in table:
        print(r["final_state"], r["version"], r["plot"], r.get("max_z"), r.get("max_z_bin_centre_gev"), r.get("reason", ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
