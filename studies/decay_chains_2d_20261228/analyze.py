#!/usr/bin/env python
"""Checks, box table, plots. Needs the two npz of extract.py and the delivered ROOT files (read only)."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import background as B  # noqa: E402
import chains as C  # noqa: E402

GRID = np.arange(0, 10001, 10.0)


def fill(m, w=None):
    m = m.astype(np.float64)
    ok = m <= 10000
    m = np.where(m == 10000, np.nextafter(10000.0, 0), m)
    return np.bincount((m[ok] // 10).astype(int), None if w is None else w[ok], minlength=1000)


def checks(D, M, a):
    import uproot
    log, bad = {"data_1d": {}, "both_bumps": {}, "mc_1d": {}}, []
    un, cr = uproot.open(a.data_uncropped), uproot.open(a.data_cropped)
    names = {k.split(";")[0] for k in cr.keys()}
    for fs in C.FS:
        for im in C.combos(fs):
            n = C.hist_name(im, fs)
            if n not in names:
                bad.append(f"{n} not delivered")
                continue
            mine = fill(D[f"{fs}|{im}"])
            deliv = un[n].values()
            edges, vals = cr[n].axis().edges(), cr[n].values()
            i0 = int(round(edges[0] / 10))
            same = np.array_equal(mine[i0:], deliv[i0:]) and np.array_equal(mine[i0:i0 + len(vals)], vals)
            log["data_1d"][n] = {"start_gev": float(edges[0]), "events": int(deliv.sum()), "equal": bool(same),
                                 "events_below_start_removed_in_delivery": int(mine[:i0].sum()),
                                 "bins_different": (np.where(mine[i0:] != deliv[i0:])[0] * 10 + i0 * 10).tolist()[:10]}
            if not same:
                bad.append(f"{n} differs")
    for k, (_c, fs, p, mp, d, md, want) in C.PAIRS.items():
        P, Y = D[f"{fs}|{p}"], D[f"{fs}|{d}"]
        n = int(((P >= mp - 15) & (P < mp + 15) & (Y >= md - 15) & (Y < md + 15)).sum())
        log["both_bumps"][k] = {"found": n, "wanted": want}
        if n != want:
            bad.append(f"pair {k}: {n} events in both bumps, expected {want}")
    if M is not None:
        mc = uproot.open(a.mc_nopeakcut)
        for fs, im in sorted({(v[1], x) for v in C.PAIRS.values() for x in (v[2], v[4])}):
            n = C.hist_name(im, fs)
            mine, ref = fill(M[f"{fs}|{im}"], M[f"{fs}|w"]), mc[n].values()
            d = float(np.max(np.abs(mine - ref)) / ref.max())
            log["mc_1d"][n] = {"sum": float(mine.sum()), "delivered_sum": float(ref.sum()), "max_abs_diff_over_peak": d}
            if d > 1e-6:
                bad.append(f"MC {n} differs {d}")
    log["failed"] = bad
    log["n_data_1d_equal"] = sum(v["equal"] for v in log["data_1d"].values())
    return log


def ids(D, path):
    """{(fs, record, file): {(im, mass rounded to 1e-4): {(run, lumi, event)}}} from the excess list."""
    cat = {"_cat_" + C.hist_name("x", fs).split("_cat_")[1]: fs for fs in C.FS}
    t = defaultdict(lambda: defaultdict(set))
    for r in csv.DictReader(open(path)):
        im, rest = r["histogram"][len("ROI_mass_"):].split("_cat_")
        fs = cat.get("_cat_" + rest)
        if fs:
            t[fs, int(r["opendata_record_id"]), int(r["file_index_in_record"])][im, round(float(r["mass_gev"]), 4)].add(
                (int(r["run"]), int(r["luminosityBlock"]), int(r["event"])))
    return t


def main():
    ap = argparse.ArgumentParser()
    for x in ("--data", "--data-cropped", "--data-uncropped", "--events-csv", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--mc")
    ap.add_argument("--mc-nopeakcut")
    ap.add_argument("--checks-only", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    D = dict(np.load(a.data))
    M = dict(np.load(a.mc)) if a.mc else None
    log = checks(D, M, a)
    json.dump(log, open(out / "checks.json", "w"), indent=1)
    print("data histograms equal:", log["n_data_1d_equal"], "of", len(log["data_1d"]))
    print("both bumps:", {k: (v["found"], v["wanted"]) for k, v in log["both_bumps"].items()})
    print("MC max diff/peak:", max([v["max_abs_diff_over_peak"] for v in log["mc_1d"].values()], default=None))
    if log["failed"]:
        raise SystemExit("STOP, checks failed: " + "; ".join(log["failed"]))
    if a.checks_only:
        return
    import plots
    table = ids(D, a.events_csv)
    rows, evrows, detail = [], [], {}
    for k, (cand, fs, pim, mp, dim, md, _n) in C.PAIRS.items():
        P, Y = D[f"{fs}|{pim}"].astype(float), D[f"{fs}|{dim}"].astype(float)
        one = np.ones(len(P))
        pw, dw = C.window(mp, k, "parent"), C.window(md, k, "daughter")
        pn, dn = C.neighbours(pw), C.neighbours(dw)
        bw = plots.bin_width(P, Y, mp, md)
        ep, ed = plots.edges(mp, bw), plots.edges(md, bw)
        A = B.estimate(P, Y, one, pw, pn, dw, ed)
        Bb = B.estimate(Y, P, one, dw, dn, pw, ep)
        era = np.vectorize(C.ERA.get)(D[f"{fs}|record"])
        E = {}
        for r in "GH":
            m = era == r
            E[r] = (B.estimate(P[m], Y[m], one[m], pw, pn, dw), B.estimate(Y[m], P[m], one[m], dw, dn, pw))
        PM, YM, WM = (M[f"{fs}|{c}"].astype(float) for c in (pim, dim, "w"))
        MA, MB = B.estimate(PM, YM, WM, pw, pn, dw), B.estimate(YM, PM, WM, dw, dn, pw)
        obs = int(A["observed"])
        zA, zB = (B.significance(obs, r["expected"], r["expected_unc"]) for r in (A, Bb))
        f = lambda v: "" if v is None else round(v, 2)  # noqa: E731
        row = {"pair": k, "candidate": cand, "final_state": fs, "parent": pim, "parent_gev": mp, "daughter": dim,
               "daughter_gev": md, "parent_window": f"{pw[0]}-{pw[1]}", "daughter_window": f"{dw[0]}-{dw[1]}",
               "observed": obs}
        for t, r, z in (("A", A, zA), ("B", Bb, zB)):
            row |= {f"expected_{t}": f(r["expected"]), f"unc_{t}": f(r["expected_unc"]),
                    f"difference_{t}": f(obs - r["expected"]), f"significance_{t}": f(z),
                    f"expected_{t}_lower_neighbour": f(r["each"][0]), f"expected_{t}_upper_neighbour": f(r["each"][1]),
                    f"neighbour_disagreement_sigma_{t}": f(r["disagreement_sigma"]),
                    f"n_events_window_{t}": int(r["n_window"]),
                    f"n_events_neighbours_{t}": "/".join(str(int(v)) for v in r["n_neighbours"])}
        for r in "GH":
            row |= {f"observed_{r}": int(E[r][0]["observed"]), f"expected_A_{r}": f(E[r][0]["expected"]),
                    f"unc_A_{r}": f(E[r][0]["expected_unc"]), f"expected_B_{r}": f(E[r][1]["expected"]),
                    f"unc_B_{r}": f(E[r][1]["expected_unc"])}
        row |= {"simulation": f(MA["observed"]), "simulation_unc": f(MA["observed_unc"]),
                "method_on_simulation_A": f(MA["expected"]), "method_on_simulation_A_unc": f(MA["expected_unc"]),
                "method_on_simulation_B": f(MB["expected"]), "method_on_simulation_B_unc": f(MB["expected_unc"]),
                "verdict": C.verdict(obs, A["expected"], A["expected_unc"], zA, Bb["expected"], Bb["expected_unc"], zB)}
        rows.append(row)
        box = np.where((P >= pw[0]) & (P < pw[1]) & (Y >= dw[0]) & (Y < dw[1]))[0]
        n_id = 0
        for i in box:
            rec, fil = int(D[f"{fs}|record"][i]), int(D[f"{fs}|file"][i])
            t = table.get((fs, rec, fil), {})
            hit = [t[im, round(float(D[f"{fs}|{im}"][i]), 4)] for im in C.combos(fs)
                   if (im, round(float(D[f"{fs}|{im}"][i]), 4)) in t]
            ok = set.intersection(*hit) if hit else set()
            if hit and len(ok) != 1:
                raise SystemExit(f"STOP: ambiguous event number, pair {k}, record {rec} file {fil}: {hit}")
            r, l, e = next(iter(ok)) if ok else ("", "", "")
            n_id += bool(ok)
            evrows.append({"pair": k, "run": r, "lumi_block": l, "event": e, "run_period": C.ERA[rec],
                           "parent_mass_gev": round(P[i], 2), "daughter_mass_gev": round(Y[i], 2),
                           "opendata_record_id": rec, "file_index_in_record": fil})
        row["events_with_run_lumi_event"] = n_id
        detail[k] = {"A": {x: v for x, v in A.items() if x != "curve"}, "B": {x: v for x, v in Bb.items() if x != "curve"},
                     "bin_width": bw}
        plots.make(out / f"candidate_{cand}", k, fs, pim, mp, dim, md, pw, dw, pn, dn, bw,
                   (P, Y), (PM, YM, WM), A, Bb)
    for name, rr in (("results.csv", rows), ("events_in_boxes.csv", evrows)):
        with open(out / name, "w", newline="") as fh:
            wr = csv.DictWriter(fh, rr[0].keys())
            wr.writeheader()
            wr.writerows(rr)
    json.dump(detail, open(out / "detail.json", "w"), indent=1)
    for r in rows:
        print({x: r[x] for x in ("pair", "observed", "expected_A", "unc_A", "significance_A", "expected_B", "unc_B",
              "significance_B", "neighbour_disagreement_sigma_A", "neighbour_disagreement_sigma_B", "observed_G",
              "expected_A_G", "observed_H", "expected_A_H", "simulation", "method_on_simulation_A",
              "method_on_simulation_B", "events_with_run_lumi_event", "verdict")})


if __name__ == "__main__":
    main()
