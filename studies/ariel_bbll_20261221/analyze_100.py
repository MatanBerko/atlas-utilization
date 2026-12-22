#!/usr/bin/env python
"""Results of the 100 LQ pseudo-experiments (22 Dec 2026) and the inputs for the updated plots.

Inputs: pe100_inputs.npz / pe100_draws.json (pseudo_100.py), pe100_outputs.npz/.json (bumpnet_bbll.py, job),
expected_peak.json (expected_peak.py, job), yesterday's arrays (bbll_histograms.npz, bumpnet_outputs.npz/.json,
signal_events.npz, info.json).

Per case (final state x LQ mass x histogram) and draw i, from BumpNet's per-bin significance Z over the scanned bins
[floor(0.1 n), n) of the window (exactly as 8d197b8):
  max Z in the SIGNAL REGION (headline since 22 Dec evening, Matan's fix) = largest Z over scanned bins inside the
                      signal region: the contiguous run of bins around the highest bin of the expected LQ signal
                      histogram (the same one per plot as before) in which the expected signal is >= 50% of that
                      highest bin;
  max Z in window B (CSV: expected_peak_pm20) = largest Z over scanned bins whose centre is within +-20 GeV of the histogram's expected signal
                      peak (expected_peak.py; the 16 Dec best-histogram definition) (headline in 975062c);
  max Z in window A (CSV: nominal_mass_pm20) = the same within +-20 GeV of the nominal LQ mass (the 16 Dec headline/family definition);
  max Z anywhere    = largest Z over all scanned bins (the number on yesterday's plots), and its position.
Shown draw per 1D plot: the draw whose signal-region max Z is closest to the median (ties: lowest draw number).
Shown draw for the 2D map: the draw minimising sum over the four histograms of |signal-region max Z - its median|.
With --previous-csv (the 975062c CSV), the change of each median vs the window-B median of 975062c is reported.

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


def signal_region(s):
    """(first, last) bin index, inclusive: contiguous bins around argmax(s) with s >= 0.5 max(s)."""
    k = int(np.argmax(s))
    half = 0.5 * s[k]
    lo, hi = k, k
    while lo > 0 and s[lo - 1] >= half:
        lo -= 1
    while hi < len(s) - 1 and s[hi + 1] >= half:
        hi += 1
    return lo, hi


def region_max(x, z, lo_gev, hi_gev):
    m = (x > lo_gev) & (x < hi_gev)
    return (float(np.max(z[m])) if m.any() else float("nan")), int(m.sum())


def stats(v):
    v = np.asarray(v, float)
    return {"median": float(np.median(v)), "p16": float(np.percentile(v, 16)), "p84": float(np.percentile(v, 84)),
            "min": float(v.min()), "max": float(v.max()), "frac_gt5": float(np.mean(v > THR))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--previous-csv", help="results_100draws.csv of 975062c, for the change of the medians")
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
                s_exp = H[f"{fs_key}|LQ{mass}_signal|1D|{c}|w"]
                assert np.allclose(s_exp.sum(), ep["expected_signal_total"])
                slo, shi = signal_region(s_exp)
                lo_g, hi_g = float(EDGES[slo]), float(EDGES[shi + 1])
                zS, zB, zA, zmax, zpos, nscan = [], [], [], [], [], []
                for i in range(NPE):
                    key = f"pe{i:03d}_LQ{mass}@{fs_key}|{name}"
                    assert BJ[key]["pass"], key
                    x, z = scanned(BN, key)
                    v, ns = region_max(x, z, lo_g, hi_g)
                    zS.append(v)
                    nscan.append(ns)
                    zB.append(win_max(x, z, pk))
                    zA.append(win_max(x, z, mass))
                    j = int(np.argmax(z))
                    zmax.append(float(z[j]))
                    zpos.append(float(x[j]))
                    assert zmax[-1] == BJ[key]["max_z"] and zpos[-1] == BJ[key]["max_z_bin_centre_gev"]
                zS, zB, zA, zpos = np.array(zS), np.array(zB), np.array(zA), np.array(zpos)
                assert np.all(np.isfinite(zS)) and np.all(np.isfinite(zB)) and np.all(np.isfinite(zA)), (fs_key, mass, c)
                # region bins inside the scanned range (a wide region can start inside the unscanned first 10%)
                checks.setdefault("signal_region_bins_scanned_min_max_of_total", {})[f"{fs_key}|M{mass}|{c}"] = \
                    [int(min(nscan)), int(max(nscan)), shi - slo + 1]
                zB_all[c] = zS
                sS, sB, sA = stats(zS), stats(zB), stats(zA)
                shown = int(np.argmin(np.abs(zS - sS["median"])))
                sel_1d[(fs_key, mass, c)] = shown
                yk = f"yday_LQ{mass}@{fs_key}|{name}"
                xy, zy = scanned(BN, yk)
                r = {"final_state": fs_key, "lq_mass_gev": mass,
                     "histogram": PLOTNAME[c].replace("l", "e" if lep == "e" else "mu"),
                     "version": "data + LQ, 100 random draws", "n_draws": NPE,
                     "signal_region_gev": f"{lo_g:.0f}-{hi_g:.0f}",
                     **{f"maxZ_signal_region_{k}": round(v, 3) for k, v in sS.items()},
                     "expected_peak_gev": pk,
                     "expected_peak_pm20_gev": f"{pk - TOL:.0f}-{pk + TOL:.0f}",
                     **{f"maxZ_expected_peak_pm20_{k}": round(v, 3) for k, v in sB.items()},
                     "nominal_mass_pm20_gev": f"{mass - TOL:.0f}-{mass + TOL:.0f}",
                     **{f"maxZ_nominal_mass_pm20_{k}": round(v, 3) for k, v in sA.items()},
                     "maxZ_anywhere_median": round(float(np.median(zmax)), 3),
                     "frac_max_anywhere_outside_signal_region": float(np.mean((zpos < lo_g) | (zpos > hi_g))),
                     "frac_max_anywhere_outside_expected_peak_pm20": float(np.mean(np.abs(zpos - pk) > TOL + 1e-6)),
                     "frac_max_anywhere_outside_nominal_mass_pm20": float(np.mean(np.abs(zpos - mass) > TOL + 1e-6)),
                     "data_alone_maxZ_signal_region": round(region_max(*scanned(BN, f"data_only@{fs_key}|{name}"), lo_g, hi_g)[0], 3),
                     "shown_draw": shown, "shown_seed": f"SeedSequence(20261222, spawn_key=({DR['fs_index'][fs_key]}, {mass}, {shown}))",
                     "shown_maxZ_signal_region": round(float(zS[shown]), 3),
                     "single_draw_8d197b8_maxZ_signal_region": round(region_max(xy, zy, lo_g, hi_g)[0], 3),
                     "single_draw_8d197b8_maxZ_anywhere": round(float(BJ[yk]["max_z"]), 3),
                     "expected_signal_events_in_histogram": round(ep["expected_signal_total"], 2),
                     "signal_highest_bin_gev": ep["signal_highest_bin_gev"]}
                rows.append(r)
                titles[(fs_key, mass, c)] = {"median": sS["median"], "p16": sS["p16"], "p84": sS["p84"],
                                            "n_gt5": int(round(sS["frac_gt5"] * NPE)), "region": [lo_g, hi_g],
                                            "draw": shown, "seed": r["shown_seed"]}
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
                                           "z_signal_region": {c: float(zB_all[c][j2]) for c in C.HISTS},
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
    if a.previous_csv:
        prev = {(p["final_state"], p["lq_mass_gev"], p["histogram"]): p for p in csv.DictReader(open(a.previous_csv))}
        ch = {}
        for r in rows:
            p = prev[(r["final_state"], str(r["lq_mass_gev"]), r["histogram"])]
            if r["n_draws"] == NPE:
                r["previous_975062c_expected_peak_pm20_median"] = float(p["maxZ_B_median"])
                r["change_of_median_vs_975062c"] = round(r["maxZ_signal_region_median"] - float(p["maxZ_B_median"]), 3)
                ch[f"{r['final_state']}|M{r['lq_mass_gev']}|{r['histogram']}"] = r["change_of_median_vs_975062c"]
            else:
                ch[f"{r['final_state']}|data|{r['histogram']}"] = round(r["maxZ_anywhere_median"] - float(p["maxZ_anywhere_median"]), 6)
        checks["change_of_median_vs_975062c"] = ch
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
            q = "maxZ_signal_region_"
            print(f"{r['final_state']:8s} M{r['lq_mass_gev']} {r['histogram']:5s} SR {r['signal_region_gev']:9s} "
                  f"med {r[q + 'median']:5.2f} [{r[q + 'p16']:5.2f},{r[q + 'p84']:5.2f}] min {r[q + 'min']:5.2f} "
                  f"max {r[q + 'max']:5.2f} >5 {r[q + 'frac_gt5']:.2f} | B {r['maxZ_expected_peak_pm20_median']:5.2f} "
                  f"A {r['maxZ_nominal_mass_pm20_median']:5.2f} any {r['maxZ_anywhere_median']:5.2f} "
                  f"outSR {r['frac_max_anywhere_outside_signal_region']:.2f} | shown {r['shown_draw']} "
                  f"({r['shown_maxZ_signal_region']:.2f}) | change {r.get('change_of_median_vs_975062c', '')}")
        else:
            print(f"{r['final_state']:8s} data  {r['histogram']:5s} fixed {r['maxZ_anywhere_median']:.2f} @ {r['maxZ_anywhere_position_gev']:.0f}")
    return 0 if checks["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
