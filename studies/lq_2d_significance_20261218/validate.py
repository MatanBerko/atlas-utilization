#!/usr/bin/env python
"""Validation: the 2D maps against the delivered 1D histograms.

(1) 1D on the native 10 GeV grid, from the same entries as the 2D maps, versus the delivered
    histogram of the same name (every muon+jet name in the 0e_2m categories):
      signal     -> 13 Dec normalised LQ nopeakcut files (CMS_delivary_13_Dec/LQ_signals)
      background -> 14 Dec MC nopeakcut summed file (CMS_delivary_14_Dec/MC_nopeakcut; same weights
                    as the 13 Dec MC delivery, without peak removal)
(2) Projections of each 2D map (x summed over all y bins, y over all x bins; the last bin of each
    axis is the overflow [max, 10 TeV]) versus that delivered 1D histogram rebinned to the 2D bins.
Also (3): background vs the 13 Dec MC (peak removal ON): equal above its peak cut, for information.
Exit code 1 if any comparison in (1) or (2) is off by more than --rtol.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import uproot

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lq2d_core as C  # noqa: E402

MU = {"x": "m0", "y": "m1"}


def ref_hists(path):
    out = {}
    with uproot.open(path) as f:
        for k in f.keys():
            h = f[k]
            out[k.split(";")[0]] = (np.asarray(h.values(), dtype=float), np.asarray(h.variances(), dtype=float))
    return out


def rebin(v, e2d):
    """10 GeV grid -> the 2D axis bins (all edges are multiples of 10 GeV; last = overflow to 10 TeV)."""
    edges10 = np.linspace(0, 10000, 1001)
    out = np.zeros(len(e2d) - 1)
    hi = np.minimum(e2d, 10000.0)
    for i in range(len(out)):
        sel = (edges10[:-1] >= hi[i] - 1e-9) & (edges10[:-1] < hi[i + 1] - 1e-9)
        if i == len(out) - 1:
            sel = edges10[:-1] >= hi[i] - 1e-9
        out[i] = v[sel].sum()
    return out


def reldiff(a, b):
    d = np.abs(a - b)
    scale = np.maximum(np.abs(b), 1e-300)
    nz = (a != 0) | (b != 0)
    return float((d[nz] / scale[nz]).max()) if nz.any() else 0.0, float(d.max()) if len(d) else 0.0


def compare(prefix_sum, ref, e2d, label, rtol, res):
    """prefix_sum: {key: array} already summed over records; key '1d|<im>|<fs>|w' or '2d|<AB>|w'."""
    ok = True
    names_1d = sorted({k.split("|")[1] + "|" + k.split("|")[2] for k in prefix_sum if k.startswith("1d|")})
    rows = []
    for nm in names_1d:
        im, fs = nm.split("|")
        bn = C.bumpnet_name(im, fs)
        mine_w, mine_w2 = prefix_sum[f"1d|{nm}|w"], prefix_sum[f"1d|{nm}|w2"]
        if bn not in ref:
            rows.append({"name": bn, "status": "not in delivered file", "my_sum_w": float(mine_w.sum())})
            if abs(mine_w.sum()) > 0:
                ok = False
            continue
        rv, rw2 = ref[bn]
        r1, a1 = reldiff(mine_w, rv)
        r2, a2 = reldiff(mine_w2, rw2)
        exact = bool(np.array_equal(mine_w, rv) and np.array_equal(mine_w2, rw2))
        rows.append({"name": bn, "bit_exact": exact, "max_rel_diff_w": r1, "max_rel_diff_w2": r2,
                     "sum_w_mine": float(mine_w.sum()), "sum_w_delivered": float(rv.sum())})
        if max(r1, r2) > rtol:
            ok = False
    res[label + "_1d"] = rows
    prow = []
    for (A, B) in C.PAIRINGS:
        w = prefix_sum[f"2d|{A}{B}|w"]
        if w.sum() == 0:
            prow.append({"pairing": f"{A}{B}", "status": "empty (objects never together under the 4-object rule)"})
            continue
        fs = {frozenset({"b0", "b1"}): "0e_2m_0j_2b", frozenset({"b0", "j0"}): "0e_2m_1j_1b",
              frozenset({"j0", "j1"}): "0e_2m_2j_0b"}[frozenset({A, B})]
        for axis, obj in (("x", A), ("y", B)):
            proj = w.sum(axis=1) if axis == "x" else w.sum(axis=0)
            bn = C.bumpnet_name(MU[axis] + obj, fs)
            want = rebin(ref[bn][0], e2d)
            r, d = reldiff(proj, want)
            prow.append({"pairing": f"{A}{B}", "axis": axis, "vs": bn, "max_rel_diff": r, "max_abs_diff": d,
                         "sum_proj": float(proj.sum()), "sum_delivered": float(ref[bn][0].sum())})
            if r > rtol:
                ok = False
    res[label + "_projections"] = prow
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--signal-npz", required=True)
    ap.add_argument("--background-npz", required=True)
    ap.add_argument("--lq-dir", required=True)
    ap.add_argument("--mc-nopeakcut", required=True)
    ap.add_argument("--mc-13dec", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--rtol", type=float, default=1e-12)
    a = ap.parse_args()
    res, ok = {"rtol": a.rtol}, True
    sig = np.load(a.signal_npz)
    e2d = sig["edges"]
    for mass, fname in (("500", "CMS_2016GH_LQToBMu_M-500_pair_signal_nopeakcut_normalised_2026-12-13.root"),
                        ("700", "CMS_2016GH_LQToBMu_M-700_pair_signal_nopeakcut_normalised_2026-12-13.root")):
        d = {k.split("|", 1)[1]: sig[k] for k in sig.files if k.startswith(f"s{mass}|")}
        ok &= compare(d, ref_hists(str(Path(a.lq_dir) / fname)), e2d, f"signal_M{mass}", a.rtol, res)
    bg = np.load(a.background_npz)
    recs = sorted({k.split("|")[0] for k in bg.files if k.startswith("r")})
    summed = {}
    for r in recs:                                   # sum in record order, as sum_histograms
        for k in bg.files:
            if k.startswith(r + "|"):
                kk = k.split("|", 1)[1]
                summed[kk] = summed[kk] + bg[k] if kk in summed else bg[k].copy()
    res["background_n_records"] = len(recs)
    ok &= compare(summed, ref_hists(a.mc_nopeakcut), e2d, "background", a.rtol, res)
    if a.mc_13dec:
        ref13 = ref_hists(a.mc_13dec)
        rows = []
        for k in sorted(summed):
            if not (k.startswith("1d|") and k.endswith("|w")):
                continue
            _, im, fs, _ = k.split("|")
            bn = C.bumpnet_name(im, fs)
            if bn not in ref13:
                continue
            v = ref13[bn][0]
            nz = np.nonzero(v)[0]
            if len(nz) == 0:
                continue
            first = nz[0]                     # peak cut = first filled bin of the peak-removed histogram
            r, _ = reldiff(summed[k][first:], v[first:])
            rows.append({"name": bn, "peak_cut_gev": float(first * 10), "max_rel_diff_above_cut": r,
                         "weight_below_cut_removed_by_peak_cut": float(summed[k][:first].sum())})
        res["background_vs_13Dec_peakremoved_info"] = rows
    res["all_pass"] = bool(ok)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print("ALL PASS" if ok else "FAIL", "->", a.out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
