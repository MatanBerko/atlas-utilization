#!/usr/bin/env python
"""Results of the 100 LQ pseudo-experiments (22 Dec 2026) and the inputs for the updated plots.

Inputs: pe100_inputs.npz / pe100_draws.json (pseudo_100.py), pe100_outputs.npz/.json (bumpnet_bbll.py, job),
expected_peak.json (expected_peak.py, job), yesterday's arrays (bbll_histograms.npz, bumpnet_outputs.npz/.json,
signal_events.npz, info.json).

Per case (final state x LQ mass x histogram) and draw i, from BumpNet's per-bin significance Z over the scanned bins
[floor(0.1 n), n) of the window (exactly as 8d197b8):
  max Z in window B = largest Z over scanned bins whose centre is within +-20 GeV of the histogram's expected signal
                      peak (expected_peak.py; the 16 Dec best-histogram definition) -> headline;
  max Z in window A = the same within +-20 GeV of the nominal LQ mass (the 16 Dec headline/family definition);
  max Z anywhere    = largest Z over all scanned bins (the number on yesterday's plots), and its position.
Shown draw per 1D plot: the draw whose window-B max Z is closest to the median (ties: lowest draw number).
Shown draw for the 2D map: the draw minimising sum over the four histograms of |window-B max Z - its median|.

    python analyze_100.py --raw ~/Research/bbll_raw_20261221 --out DIR --csv results_100draws.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bbll_core as C  # noqa: E402
from pseudo_100 import NPE, SIGNALS, draw, seed_of, signal_events  # noqa: E402

TOL, THR = 20.0, 5.0
EDGES = np.linspace(0, 10000, 1001)
CENT = 0.5 * (EDGES[:-1] + EDGES[1:])
PLOTNAME = {"l0b0": "l1b1", "l1b1": "l2b2", "l0b1": "l1b2", "l1b0": "l2b1"}


def scanned(BN, key):
    s0, e0 = (int(x) for x in BN[f"{key}|window"])
    z = BN[f"{key}|z"]
    first = int(np.floor(0.1 * (e0 - s0)))
    return CENT[s0 + first:e0], z[first:]


def win_max(x, z, centre):
    m = np.abs(x - centre) <= TOL + 1e-6
    return float(np.max(z[m])) if m.any() else float("nan")


def stats(v):
    v = np.asarray(v, float)
    return {"median": float(np.median(v)), "p16": float(np.percentile(v, 16)), "p84": float(np.percentile(v, 84)),
            "min": float(v.min()), "max": float(v.max()), "frac_gt5": float(np.mean(v > THR))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--csv", required=True)
    a = ap.parse_args()
    raw, out = Path(a.raw).expanduser(), Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    P = raw / "pe100"
    BN = np.load(P / "pe100_outputs.npz")
    BJ = json.loads((P / "pe100_outputs.json").read_text())["histograms"]
    EP = json.loads((P / "expected_peak.json").read_text())["cases"]
    DR = json.loads((P / "pe100_draws.json").read_text())
    Y = np.load(raw / "bumpnet_out/bumpnet_outputs.npz")
    YJ = json.loads((raw / "bumpnet_out/bumpnet_outputs.json").read_text())["histograms"]
    H = np.load(raw / "assembled/bbll_histograms.npz")
    S = np.load(raw / "inputs/signal_events.npz")
    info = json.loads((raw / "assembled/info.json").read_text())
    checks = {"pe100_inputs_and_bumpnet": DR["checks"]}

    # ---- check: data alone bit for bit vs 8d197b8; yesterday's draw reproduces yesterday's BumpNet values
    same_d, same_y, n_d, n_y = 0, 0, 0, 0
    for k in YJ:
        ver, rest = k.split("@", 1)
        new = k if ver == "data_only" else k.replace("data_plus_", "yday_")
        eq = all(np.array_equal(Y[f"{k}|{p}"], BN[f"{new}|{p}"]) for p in ("z", "b", "window")) and \
            YJ[k]["max_z"] == BJ[new]["max_z"] and YJ[k]["max_z_bin_centre_gev"] == BJ[new]["max_z_bin_centre_gev"]
        if ver == "data_only":
            n_d, same_d = n_d + 1, same_d + eq
        else:
            n_y, same_y = n_y + 1, same_y + eq
    checks["data_alone_bit_identical_to_8d197b8"] = f"{same_d}/{n_d}"
    checks["yesterday_draw_bumpnet_bit_identical_to_8d197b8"] = f"{same_y}/{n_y}"
    n_fail = sum(1 for k, v in BJ.items() if not v["pass"])
    checks["histograms_failing_bumpnet_cuts"] = n_fail

    rows, sel_1d, sel_2d, over_h, over_bn, over_meta, titles = [], {}, {}, {}, {}, {}, {}
    for fs_key, (fs, lep) in C.FINAL_STATES.items():
        for c in C.HISTS:                                     # data alone: fixed
            name = C.bumpnet_name(c, fs)
            x, z = scanned(BN, f"data_only@{fs_key}|{name}")
            j = int(np.argmax(z))
            r = {"final_state": fs_key, "lq_mass_gev": "none", "histogram": PLOTNAME[c].replace("l", "e" if lep == "e" else "mu"),
                 "version": "data alone (fixed, no random draw)", "n_draws": 1, "signal_peak_gev": "",
                 "maxZ_anywhere_median": round(float(z[j]), 3), "maxZ_anywhere_position_gev": float(x[j])}
            rows.append(r)
        for mass in (500, 700):
            rid = SIGNALS[fs_key][mass]
            zB_all = {}
            for c in C.HISTS:
                name = C.bumpnet_name(c, fs)
                ep = EP[f"{fs_key}|M{mass}|{c}"]
                pk = ep["expected_peak_gev"]
                zB, zA, zmax, zpos = [], [], [], []
                for i in range(NPE):
                    key = f"pe{i:03d}_LQ{mass}@{fs_key}|{name}"
                    assert BJ[key]["pass"], key
                    x, z = scanned(BN, key)
                    zB.append(win_max(x, z, pk))
                    zA.append(win_max(x, z, mass))
                    j = int(np.argmax(z))
                    zmax.append(float(z[j]))
                    zpos.append(float(x[j]))
                    assert zmax[-1] == BJ[key]["max_z"] and zpos[-1] == BJ[key]["max_z_bin_centre_gev"]
                zB, zA, zpos = np.array(zB), np.array(zA), np.array(zpos)
                assert np.all(np.isfinite(zB)) and np.all(np.isfinite(zA)), (fs_key, mass, c)
                zB_all[c] = zB
                sB, sA = stats(zB), stats(zA)
                shown = int(np.argmin(np.abs(zB - sB["median"])))
                sel_1d[(fs_key, mass, c)] = shown
                yk = f"yday_LQ{mass}@{fs_key}|{name}"
                xy, zy = scanned(BN, yk)
                r = {"final_state": fs_key, "lq_mass_gev": mass,
                     "histogram": PLOTNAME[c].replace("l", "e" if lep == "e" else "mu"),
                     "version": "data + LQ, 100 random draws", "n_draws": NPE, "signal_peak_gev": pk,
                     "window_B_gev": f"{pk - TOL:.0f}-{pk + TOL:.0f}",
                     **{f"maxZ_B_{k}": round(v, 3) for k, v in sB.items()},
                     "window_A_gev": f"{mass - TOL:.0f}-{mass + TOL:.0f}",
                     **{f"maxZ_A_{k}": round(v, 3) for k, v in sA.items()},
                     "maxZ_anywhere_median": round(float(np.median(zmax)), 3),
                     "frac_max_anywhere_outside_B": float(np.mean(np.abs(zpos - pk) > TOL + 1e-6)),
                     "frac_max_anywhere_outside_A": float(np.mean(np.abs(zpos - mass) > TOL + 1e-6)),
                     "shown_draw": shown, "shown_seed": f"SeedSequence(20261222, spawn_key=({DR['fs_index'][fs_key]}, {mass}, {shown}))",
                     "shown_maxZ_B": round(float(zB[shown]), 3),
                     "single_draw_8d197b8_maxZ_B": round(win_max(xy, zy, pk), 3),
                     "single_draw_8d197b8_maxZ_anywhere": round(float(BJ[yk]["max_z"]), 3),
                     "expected_signal_events_in_histogram": round(ep["expected_signal_total"], 2),
                     "signal_highest_bin_gev": ep["signal_highest_bin_gev"]}
                rows.append(r)
                titles[(fs_key, mass, c)] = {"median": sB["median"], "p16": sB["p16"], "p84": sB["p84"],
                                            "n_gt5": int(round(sB["frac_gt5"] * NPE)), "peak": pk, "draw": shown,
                                            "seed": r["shown_seed"]}
                # overrides for the plots: data + the shown draw
                k_sel = f"pe{shown:03d}_LQ{mass}@{fs_key}|{name}"
                k_plot = f"data_plus_LQ{mass}@{fs_key}|{name}"
                inp = np.load(P / "pe100_inputs.npz")
                over_h[f"{fs_key}|data_plus_LQ{mass}|1D|{c}|w"] = inp[k_sel]
                for p in ("z", "b", "window"):
                    over_bn[f"{k_plot}|{p}"] = BN[f"{k_sel}|{p}"]
                over_meta[k_plot] = BJ[k_sel]
            # 2D: joint draw, rebuilt from its seed
            med = {c: np.median(zB_all[c]) for c in C.HISTS}
            dist = sum(np.abs(zB_all[c] - med[c]) for c in C.HISTS)
            j2 = int(np.argmin(dist))
            sel_2d[(fs_key, mass)] = j2
            sev = signal_events(S, rid, fs_key, info["signals"][rid]["scale_applied"])
            n, pe = draw(sev, seed_of(fs_key, mass, j2))
            assert n == DR["cases"][f"{fs_key}|M{mass}"]["drawn_N"][j2]
            p2 = C.hist2d_from_events(pe)
            d2 = H[f"{fs_key}|data_only|2D|w"]
            h2 = d2 + p2[0]
            # check: 2D projections == sums of the same draw's 1D
            inp = np.load(P / "pe100_inputs.npz")
            nm = {c: f"pe{j2:03d}_LQ{mass}@{fs_key}|{C.bumpnet_name(c, fs)}" for c in C.HISTS}
            dx = np.max(np.abs(h2.sum(axis=1) - inp[nm["l0b0"]] - inp[nm["l0b1"]]))
            dy = np.max(np.abs(h2.sum(axis=0) - inp[nm["l1b1"]] - inp[nm["l1b0"]]))
            checks.setdefault("2D_projection_max_abs_diff", {})[f"{fs_key}|M{mass}"] = float(max(dx, dy))
            checks.setdefault("2D_points_dropped_above_10TeV", {})[f"{fs_key}|M{mass}"] = int(p2[2])
            over_h[f"{fs_key}|data_plus_LQ{mass}|2D|w"] = h2
            titles[(fs_key, mass, "2D")] = {"draw": j2, "seed": f"SeedSequence(20261222, spawn_key=({DR['fs_index'][fs_key]}, {mass}, {j2}))",
                                           "zB": {c: float(zB_all[c][j2]) for c in C.HISTS},
                                           "median": {c: float(med[c]) for c in C.HISTS}}
    # merged plot inputs: yesterday's arrays with the LQ versions replaced by the shown draws
    Hm = {k: H[k] for k in H.files}
    Hm.update(over_h)
    np.savez_compressed(out / "plot_hists.npz", **Hm)
    Bm = {k: Y[k] for k in Y.files}
    Bm.update(over_bn)
    np.savez_compressed(out / "plot_bumpnet.npz", **Bm)
    YJall = json.loads((raw / "bumpnet_out/bumpnet_outputs.json").read_text())
    YJall["histograms"].update(over_meta)
    (out / "plot_bumpnet.json").write_text(json.dumps(YJall, indent=1))
    (out / "plot_titles.json").write_text(json.dumps({"|".join(map(str, k)): v for k, v in titles.items()}, indent=1))
    checks["all_pass"] = (same_d == n_d == 8 and same_y == n_y == 16 and n_fail == 0
                          and DR["checks"]["yesterday_draw_inputs_bit_identical"] == "16/16"
                          and DR["checks"]["expected_mu_equal_yesterday"]
                          and max(checks["2D_projection_max_abs_diff"].values()) == 0)
    (out / "checks_100draws.json").write_text(json.dumps(checks, indent=1))
    cols = []
    for r in sorted(rows, key=lambda r: r["n_draws"] != NPE):     # LQ rows first: their column order
        cols += [k for k in r if k not in cols]
    for r in rows:
        cols += [k for k in r if k not in cols]
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(checks, indent=1))
    for r in rows:
        if r["n_draws"] == NPE:
            print(f"{r['final_state']:8s} M{r['lq_mass_gev']} {r['histogram']:5s} pk {r['signal_peak_gev']:.0f} "
                  f"B med {r['maxZ_B_median']:5.2f} [{r['maxZ_B_p16']:5.2f},{r['maxZ_B_p84']:5.2f}] "
                  f"min {r['maxZ_B_min']:5.2f} max {r['maxZ_B_max']:5.2f} >5 {r['maxZ_B_frac_gt5']:.2f} | "
                  f"A med {r['maxZ_A_median']:5.2f} >5 {r['maxZ_A_frac_gt5']:.2f} | any {r['maxZ_anywhere_median']:5.2f} "
                  f"outB {r['frac_max_anywhere_outside_B']:.2f} | shown {r['shown_draw']} ({r['shown_maxZ_B']:.2f}) "
                  f"yday B {r['single_draw_8d197b8_maxZ_B']:.2f}")
        else:
            print(f"{r['final_state']:8s} data  {r['histogram']:5s} fixed {r['maxZ_anywhere_median']:.2f} @ {r['maxZ_anywhere_position_gev']:.0f}")
    return 0 if checks["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
