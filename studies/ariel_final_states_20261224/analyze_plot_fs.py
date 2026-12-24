#!/usr/bin/env python
"""Results and PNGs for the new final states (24 Dec 2026), items 1-6, from the BumpNet job outputs.

Per histogram:
  data alone: BumpNet max Z over the scanned bins [floor(0.1 n), n) of its window, and its position;
  data + LQ(b mu) M500 / M700 (only if >= 1 expected LQ event): 100 draws; max Z inside the SIGNAL REGION (bins
  around the highest bin of the expected LQ histogram with expected signal >= 50% of that bin, one connected range;
  22 Dec rule), only scanned bins count; median, 16-84% range, min, max, share > 5 sigma; shown draw = closest to the
  median (ties: lowest draw number).
Ariel's correction (24 Dec): LQ plots are delivered ONLY for the mu mu + b final states (F.INJECT_ITEMS); LQ draws
of other items that were already run are plotted under <out>/not_delivered/ and marked delivered = no.
Checks: data-alone Z, background and window bit-identical to the 16 Dec real-data run (data_alone.npz) for every
histogram it holds; data totals = category events x 1 entry per event (Z cut: entries below 110 GeV removed from
masses with a same-flavour lepton pair, cross-checked with the Z-cut-off build).

    python analyze_plot_fs.py --raw ~/Research/finalstates_raw_20261224 --out PNGDIR --csv results.csv --json checks.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fs_common as F  # noqa: E402

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9a9a9a"
plt.rcParams.update({"font.size": 13, "axes.titlesize": 14, "axes.labelsize": 13, "legend.fontsize": 11,
                     "xtick.labelsize": 11, "ytick.labelsize": 11, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK})
XMAX = 2000.0
TWO_BODY = ("mb", "mj")      # mu + b or mu + j: the LQ decay pair -> mark the LQ mass


def scanned(BN, key):
    s0, e0 = (int(x) for x in BN[f"{key}|window"])
    z = BN[f"{key}|z"]
    first = int(np.floor(0.1 * (e0 - s0)))
    return F.CENT[s0 + first:e0], z[first:], (s0, e0, first)


def region_max(x, z, lo, hi):
    m = (x > lo) & (x < hi)
    return (float(np.max(z[m])) if m.any() else float("nan")), int(m.sum())


def plot(path, title, label, d, v, mass, BN, key, meta, tt, two_body):
    fig, (ax, az) = plt.subplots(2, 1, figsize=(10, 8.6), sharex=True,
                                 gridspec_kw={"height_ratios": [2.2, 1.1], "hspace": 0.16})
    if mass is None:
        vw = "Real CMS 2016 data"
    else:
        vw = (f"Real CMS 2016 data + simulated b-μ leptoquark, M = {mass} GeV\n"
              f"(shown: random draw no. {tt['draw']} of 100, the one closest to the median)")
    fig.suptitle(f"{title}  |  {vw}", fontsize=14, x=0.08, ha="left", y=0.97 if mass else 0.95)
    ax.set_title(f"Mass {label}", fontsize=12.5, loc="left", color=INK2)
    show = F.CENT < XMAX
    nz = show & (v > 0)
    if mass is not None:
        ax.step(F.EDGES[:-1][show], d[show], where="post", color=GREY, lw=1.6, label="Data alone (for comparison)")
    ax.errorbar(F.CENT[nz], v[nz], yerr=np.sqrt(v[nz]), fmt="o", ms=3.5, color=INK, ecolor=INK, elinewidth=1,
                label="Data" if mass is None else "Data + leptoquark")
    if mass is not None and two_body:
        ax.axvline(mass, color=ORANGE, ls="--", lw=2, label=f"Leptoquark mass ({mass} GeV)")
    ax.set_yscale("log")
    ax.set_ylim(0.5, max(v[show].max() * 3, 10))
    ax.set_ylabel("Events per 10 GeV")
    ax.grid(True, color=GRID, lw=0.8)
    ax.legend(loc="upper right", frameon=False)
    if meta.get("pass"):
        z = BN[f"{key}|z"]
        s0, e0 = (int(x) for x in BN[f"{key}|window"])
        first = int(np.floor(0.1 * (e0 - s0)))
        az.step(F.EDGES[s0:e0], z, where="post", color=BLUE, lw=2, label="BumpNet significance per bin")
        az.axvspan(0, F.EDGES[s0 + first], color="#ececec", zorder=0,
                   label="Not scanned (outside BumpNet's window or in its first 10%)")
        if tt:
            lo, hi = tt["region"]
            az.axvspan(lo, hi, color=ORANGE, alpha=0.15, zorder=0, label=f"Signal region ({lo:.0f}–{hi:.0f} GeV)")
        az.axhline(5, color=INK2, ls=":", lw=1.4, label="5 sigma")
        zmax, pos = meta["max_z"], meta["max_z_bin_centre_gev"]
        az.plot([pos], [zmax], "o", ms=9, mfc="none", mec=INK, mew=1.6)
        line = f"BumpNet: largest significance in the scanned bins = {zmax:.1f} sigma at {pos:.0f} GeV (circled)"
        if tt:
            line = (f"Median over 100 draws: {tt['median']:.1f} sigma (range {tt['p16']:.1f}–{tt['p84']:.1f}); "
                    f">5 sigma in the signal region ({tt['region'][0]:.0f}–{tt['region'][1]:.0f} GeV) in {tt['n_gt5']}/100\n"
                    f"This draw: largest significance in the scanned bins = {zmax:.1f} sigma at {pos:.0f} GeV (circled)")
        az.set_title(line, fontsize=11.5, loc="left", color=INK)
        az.set_ylim(min(0.0, float(np.nanmin(z)) * 1.1), max(9.5, float(np.nanmax(z)) * 1.6))
    else:
        az.text(0.5, 0.5, f"BumpNet not run: the histogram fails BumpNet's input cuts ({meta.get('reason')})",
                transform=az.transAxes, ha="center", va="center", color=INK2)
    az.set_ylabel("Significance\n(sigma)")
    az.set_xlabel(f"{label}  [GeV]")
    az.set_xlim(0, XMAX)
    az.grid(True, color=GRID, lw=0.8)
    az.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="none", framealpha=1, fontsize=9.5)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


def stats(v):
    v = np.asarray(v, float)
    return {"median": float(np.median(v)), "p16": float(np.percentile(v, 16)), "p84": float(np.percentile(v, 84)),
            "min": float(v.min()), "max": float(v.max()), "frac_gt5": float(np.mean(v > 5.0))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args()
    raw, out = Path(a.raw).expanduser(), Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    sets = []      # (tag, items, data version name)
    sets.append(("fs17", F.ITEMS, "data_only"))
    if (raw / "out_item4").is_dir():
        sets.append(("item4", [F.ITEM4], "data_alone"))
    D16 = np.load(raw / "refs/data_alone_16dec.npz", allow_pickle=True)
    n16 = {str(n): i for i, n in enumerate(D16["names"])}
    rows, checks = [], {"data_alone_bit_identical_to_16Dec": {}, "draws_failing_bumpnet_cuts": {}}
    for tag, items, dver in sets:
        BN = np.load(raw / f"out_{tag}/outputs.npz")
        BJ = json.loads((raw / f"out_{tag}/outputs.json").read_text())["histograms"]
        idir = raw / ("inputs17" if tag == "fs17" else "inputs_item4")
        INP = np.load(idir / "fs_inputs.npz")
        EXP = np.load(idir / "fs_expected.npz")
        meta_in = json.loads((idir / "fs_inputs_meta.json").read_text())
        hidx = {(r["item"], r["name"]): r for r in meta_in["hists"]}
        for item, cat, title, hists in items:
            for im, stem, label in hists:
                name = F.bumpnet_name(im, cat) if tag == "fs17" else f"item4_{im}"
                hm = hidx[(item, name)]
                d = EXP[f"{item}|{name}|data"]
                dk = f"{dver}@{item}|{name}"
                dmeta = BJ[dk]
                # check vs 16 Dec
                if name in n16:
                    i = n16[name]
                    same = bool(D16["passed"][i]) == bool(dmeta["pass"])
                    if dmeta["pass"]:
                        s0, e0 = (int(x) for x in BN[f"{dk}|window"])
                        same = same and s0 == int(D16["start"][i]) and e0 == int(D16["end"][i]) and \
                            np.array_equal(BN[f"{dk}|z"].astype(np.float32), D16["z"][i]) and \
                            np.array_equal(BN[f"{dk}|b"].astype(np.float32), D16["b"][i])
                    checks["data_alone_bit_identical_to_16Dec"][f"{item}|{im}"] = same
                two_body = any(im.startswith(p[0]) and p[1] in im and len(im) == 4 for p in TWO_BODY)
                ddir = out / item / "data_alone"
                ddir.mkdir(parents=True, exist_ok=True)
                plot(ddir / f"{stem}.png", title, label, d, d, None, BN, dk, dmeta, None, two_body)
                base = {"delivered": "yes", "item": item, "final_state": title, "pipeline_category": cat, "histogram": label,
                        "plot_file": f"{item}/data_alone/{stem}.png", "bumpnet_name": name}
                if dmeta["pass"]:
                    rows.append({**base, "version": "data alone (fixed, no random draw)",
                                 "data_alone_maxZ": round(dmeta["max_z"], 3),
                                 "data_alone_maxZ_position_gev": dmeta["max_z_bin_centre_gev"],
                                 "data_events_in_histogram": int(d.sum())})
                else:
                    rows.append({**base, "version": "data alone (fixed, no random draw)",
                                 "note": f"BumpNet not run: fails its input cuts ({dmeta.get('reason')})",
                                 "data_events_in_histogram": int(d.sum())})
                for M in F.MASSES:
                    deliv = item in F.INJECT_ITEMS
                    vdir = (out if deliv else out / "not_delivered") / item / f"data_plus_LQbmu{M}"
                    s = EXP[f"{item}|{name}|LQ{M}"]
                    n_exp = float(s.sum())
                    r = {**base, "plot_file": f"{'' if deliv else 'not_delivered/'}{item}/data_plus_LQbmu{M}/{stem}.png",
                         "version": f"data + LQ(b mu) M{M}, 100 random draws", "lq_mass_gev": M,
                         "expected_LQ_events": round(n_exp, 3), "delivered": "yes" if deliv else "no"}
                    if not deliv and not hm[f"injected_LQ{M}"]:
                        continue                  # nothing to keep: not delivered and never drawn
                    if not hm[f"injected_LQ{M}"]:
                        r.update({"plot_file": "", "note": f"no LQ events expected here (N = {n_exp:.2f})"})
                        rows.append(r)
                        continue
                    lo_b, hi_b = F.signal_region(s)
                    lo, hi = float(F.EDGES[lo_b]), float(F.EDGES[hi_b + 1])
                    zS, zpos, npass, nscan = [], [], 0, []
                    for i in range(F.NPE):
                        k = f"pe{i:03d}_LQ{M}@{item}|{name}"
                        if not BJ[k]["pass"]:
                            zS.append(np.nan)
                            zpos.append(np.nan)
                            continue
                        npass += 1
                        x, z, _ = scanned(BN, k)
                        v_, ns = region_max(x, z, lo, hi)
                        zS.append(v_)
                        nscan.append(ns)
                        zpos.append(BJ[k]["max_z_bin_centre_gev"])
                    zS, zpos = np.array(zS), np.array(zpos)
                    checks["draws_failing_bumpnet_cuts"][f"{item}|{im}|M{M}"] = F.NPE - npass
                    ok = np.isfinite(zS)
                    if ok.sum() == 0:
                        r.update({"signal_region_gev": f"{lo:.0f}-{hi:.0f}",
                                  "note": "signal region outside the scanned bins in every draw"})
                        rows.append(r)
                        continue
                    st = stats(zS[ok])
                    shown = int(np.nanargmin(np.where(ok, np.abs(zS - st["median"]), np.inf)))
                    if dmeta["pass"]:
                        xd, zd, _ = scanned(BN, dk)
                        dz = region_max(xd, zd, lo, hi)[0]
                    else:
                        dz = float("nan")
                    vdir.mkdir(parents=True, exist_ok=True)
                    tt = {"median": st["median"], "p16": st["p16"], "p84": st["p84"],
                          "n_gt5": int(round(st["frac_gt5"] * ok.sum())), "region": [lo, hi], "draw": shown}
                    ks = f"pe{shown:03d}_LQ{M}@{item}|{name}"
                    plot(vdir / f"{stem}.png", title, label, d, INP[ks], M, BN, ks, BJ[ks], tt, two_body)
                    r.update({"signal_region_gev": f"{lo:.0f}-{hi:.0f}",
                              **{f"maxZ_signal_region_{k2}": round(v2, 3) for k2, v2 in st.items()},
                              "n_draws_used": int(ok.sum()),
                              "signal_region_bins_scanned_min_max_of_total": f"{min(nscan) if nscan else 0}-{max(nscan) if nscan else 0}/{hi_b - lo_b + 1}",
                              "maxZ_anywhere_median": round(float(np.nanmedian([BJ[f'pe{i:03d}_LQ{M}@{item}|{name}'].get('max_z', np.nan) for i in range(F.NPE)])), 3),
                              "frac_max_anywhere_outside_signal_region": round(float(np.mean((zpos[ok] < lo) | (zpos[ok] > hi))), 3),
                              "data_alone_maxZ_signal_region": round(dz, 3) if np.isfinite(dz) else "",
                              "shown_draw": shown,
                              "shown_seed": f"SeedSequence({F.SEED}, spawn_key=({hm['hist_index']}, {M})) row {shown}",
                              "median_injected_events": hm.get(f"median_injected_LQ{M}")})
                    rows.append(r)
                for M in F.MASSES:      # folder note when no plot (delivered LQ items only)
                    vdir = out / item / f"data_plus_LQbmu{M}"
                    if item in F.INJECT_ITEMS and not any(vdir.glob("*.png")):
                        vdir.mkdir(parents=True, exist_ok=True)
                        n_exp = float(EXP[f"{item}|{F.bumpnet_name(hists[0][0], cat) if tag == 'fs17' else 'item4_' + hists[0][0]}|LQ{M}"].sum())
                        (vdir / "no_LQ_events_expected.txt").write_text(
                            f"No plots here: no LQ events expected in this final state at M = {M} GeV "
                            f"(N = {n_exp:.2f} expected events).\n")
    cols = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    checks["all_data_alone_identical"] = all(checks["data_alone_bit_identical_to_16Dec"].values())
    Path(a.json).write_text(json.dumps(checks, indent=1))
    print(json.dumps(checks, indent=1))
    for r in rows:
        if "maxZ_signal_region_median" in r:
            print(f"{r['item']:11s} {r['histogram']:20s} M{r['lq_mass_gev']} N {r['expected_LQ_events']:8.2f} "
                  f"SR {r['signal_region_gev']:10s} med {r['maxZ_signal_region_median']:6.2f} "
                  f"[{r['maxZ_signal_region_p16']:.2f},{r['maxZ_signal_region_p84']:.2f}] >5 {r['maxZ_signal_region_frac_gt5']:.2f} "
                  f"data-alone in SR {r['data_alone_maxZ_signal_region']}")
        elif "data_alone_maxZ" in r:
            print(f"{r['item']:11s} {r['histogram']:20s} data alone {r['data_alone_maxZ']:.2f} @ {r['data_alone_maxZ_position_gev']:.0f}")
        else:
            print(f"{r['item']:11s} {r['histogram']:20s} {r.get('note')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
