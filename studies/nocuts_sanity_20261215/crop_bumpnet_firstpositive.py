#!/usr/bin/env python
"""
BumpNet folder of the "no cuts" build, FIRST-POSITIVE rule (Matan's decision, 15 Dec 2026). Read only on inputs.

Why: without the peak removal, some summed-MC histograms begin with a NEGATIVE bin (negative-weight MC events at
the low-mass edge), so the 2 Dec rule (crop to the first non-zero bin, crop_mc_bumpnet.py) would hand BumpNet
histograms whose first bin is negative.

Rule (per histogram name):
  - first positive bin of the data (counts > 0) and of the summed MC (content > 0);
  - common start = the later of the two; BOTH files are cropped to start there (names only in the MC: the MC's own
    first positive bin);
  - if the other file is not positive in that bin (zero or negative), the start is NOT moved: such names are
    listed as exceptions (they fail the "first bin positive" check) for Matan to decide;
  - the end is unchanged: the data's last bin > 0, the MC's last bin != 0 (as on 2 Dec);
  - 10 GeV bins unchanged; data written as TH1F with the data builder's own writer (to_writable_th1f, 75b399e, as
    the delivered cropped data), MC as TH1D with its exact per-bin variances (crop_mc_bumpnet.th1d, as on 2 Dec).
For comparison the start of the 2 Dec rule (common start = later of the first NON-ZERO bins) is computed too, and
every name whose start moved is listed with the shift.

    python crop_bumpnet_firstpositive.py --data-repo <clean 75b399e> --data-uncropped D.root --mc MC_summed.root \
        --out-dir OUT
Writes OUT/<data cropped>.root, OUT/<mc cropped>.root, OUT/<table>.csv, OUT/start_moved.csv, OUT/checks.json.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import uproot

HERE = Path(__file__).resolve().parent
for cand in (HERE.parents[1] / "studies/nominal6_additions_20261127/bumpnet_input_20261202", HERE):
    if (cand / "crop_mc_bumpnet.py").exists():
        sys.path.insert(0, str(cand))
        break
import crop_mc_bumpnet as cmb  # noqa: E402  (only its th1d writer is used)

TAG = "nocuts-firstpositive2026-12-15"
DATA_OUT = ("CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_"
            f"{TAG}_data_bumpnet_cropped.root")
MC_OUT = f"CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_{TAG}_mc_bumpnet_cropped.root"
TABLE_OUT = f"CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_{TAG}_common_start_masses.csv"
NAME = re.compile(r"^ROI_mass_([a-z0-9]+)_cat_(\d+)ex_(\d+)mx_(\d+)jx_(\d+)bx_width_10\.0$")
BIN = 10.0


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def first(mask):
    i = np.flatnonzero(mask)
    return int(i[0]) if i.size else None


def last(mask):
    i = np.flatnonzero(mask)
    return int(i[-1]) if i.size else None


def main() -> int:
    ap = argparse.ArgumentParser()
    for x in ("--data-repo", "--data-uncropped", "--mc", "--out-dir"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(Path(a.data_repo).resolve()))
    from studies.m0m1j0_cms.histograms import to_writable_th1f  # the data builder's own TH1F writer

    fd, fm = uproot.open(a.data_uncropped), uproot.open(a.mc)
    dkeys = sorted({k.split(";")[0] for k in fd.keys()})
    mkeys = sorted({k.split(";")[0] for k in fm.keys()})
    D = {k: (fd[k].values().astype(np.float64), fd[k].axis().edges().astype(np.float64)) for k in dkeys}
    M = {k: (fm[k].values(flow=True).astype(np.float64), fm[k].variances(flow=True).astype(np.float64),
             fm[k].axis().edges().astype(np.float64), fm[k].title, fm[k].member("fEntries")) for k in mkeys}
    bad_input = [k for k in dkeys if k not in M] + [k for k in mkeys if NAME.match(k) is None]
    if bad_input:
        raise SystemExit(f"STOP: data names missing from the MC or bad names: {bad_input[:10]}")

    rows, moved, advanced, problems = [], [], [], []
    win = {}
    for k in mkeys:
        mv_f, ms_f, me, title, entries = M[k]
        mv, ms = mv_f[1:-1], ms_f[1:-1]
        if mv_f[0] or mv_f[-1]:
            problems.append([k, "MC under/overflow not zero"])
        m_fp, m_fnz, m_last = first(mv > 0), first(mv != 0), last(mv != 0)
        g = NAME.match(k)
        r = {"histogram": k, "final_state": "{}e_{}m_{}j_{}b".format(*g.group(2, 3, 4, 5)),
             "status": "both" if k in D else "mc_only",
             "mc_first_positive_gev": me[m_fp], "mc_first_nonzero_gev": me[m_fnz], "mc_last_filled_gev": me[m_last + 1]}
        if k in D:
            dv, de = D[k]
            if not np.array_equal(de, me):
                raise SystemExit(f"STOP: axis differs {k}")
            d_fp, d_last = first(dv > 0), last(dv > 0)
            start = max(d_fp, m_fp)
            start_nz = max(first(dv != 0), m_fnz)          # the 2 Dec rule
            if start > min(d_last, m_last):
                problems.append([k, "common start after the end of the data or the MC"])
                continue
            if not (dv[start] > 0 and mv[start] > 0):   # rule applied as given; listed, not moved
                advanced.append({"histogram": k, "common_start_gev": me[start], "data_in_start_bin": float(dv[start]),
                                 "mc_in_start_bin": float(mv[start])})
            win[k] = (start, d_last, m_last)
            r.update({"data_first_positive_gev": de[d_fp], "data_last_filled_gev": de[d_last + 1],
                      "data_from_common_start": float(dv[start:].sum()),
                      "data_own_range": float(dv.sum())})
        else:
            start = m_fp
            start_nz = m_fnz
            win[k] = (start, None, m_last)
        msum = float(mv[start:].sum())
        r.update({"common_start_gev": me[start], "common_start_first_nonzero_rule_gev": me[start_nz],
                  "start_moved_gev": me[start] - me[start_nz],
                  "mc_from_common_start": msum, "mc_stat_error_from_common_start": float(np.sqrt(ms[start:].sum())),
                  "mc_own_range": float(mv.sum())})
        if k in D:
            r["data_over_mc_from_common_start"] = r["data_from_common_start"] / msum if msum else ""
        if r["start_moved_gev"]:
            moved.append({"histogram": k, "status": r["status"],
                          "start_first_nonzero_rule_gev": me[start_nz], "start_first_positive_rule_gev": me[start],
                          "moved_by_gev": me[start] - me[start_nz],
                          "mc_content_in_skipped_bins": float(mv[start_nz:start].sum()),
                          "data_content_in_skipped_bins": (float(D[k][0][start_nz:start].sum()) if k in D else ""),
                          "mc_first_nonzero_bin_content": float(mv[start_nz])})
        rows.append(r)
    if problems:
        (out / "checks.json").write_text(json.dumps({"problems": problems}, indent=1, default=str) + "\n")
        raise SystemExit(f"STOP: {problems[:5]}")

    # ---- write
    with uproot.recreate(out / DATA_OUT) as fo:
        for k in dkeys:
            s, dl, _ = win[k]
            dv, de = D[k]
            fo[k] = to_writable_th1f(dv[s:dl + 1], de[s:dl + 2], k)
    with uproot.recreate(out / MC_OUT) as fo:
        for k in mkeys:
            s, _, ml = win[k]
            mv_f, ms_f, me, title, entries = M[k]
            fo[k] = cmb.th1d(mv_f[1:-1][s:ml + 1].copy(), ms_f[1:-1][s:ml + 1].copy(), me[s:ml + 2].copy(),
                             title, entries)
    cols = ["histogram", "final_state", "status", "data_first_positive_gev", "mc_first_positive_gev",
            "common_start_gev", "common_start_first_nonzero_rule_gev", "start_moved_gev", "mc_first_nonzero_gev",
            "data_from_common_start", "mc_from_common_start", "mc_stat_error_from_common_start",
            "data_over_mc_from_common_start", "data_own_range", "mc_own_range", "data_last_filled_gev",
            "mc_last_filled_gev"]
    fmt = lambda v: f"{v:.10g}" if isinstance(v, (float, np.floating)) else v
    with open(out / TABLE_OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: fmt(r.get(c, "")) for c in cols})
    with open(out / "start_moved_vs_first_nonzero_rule.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(moved[0]) if moved else ["histogram"])
        w.writeheader()
        for r in moved:
            w.writerow({c: fmt(v) for c, v in r.items()})

    # ---- checks, re-reading the written files
    rd, rm = uproot.open(out / DATA_OUT), uproot.open(out / MC_OUT)
    chk = {}
    bad = []
    for k in dkeys:
        s, dl, _ = win[k]
        h = rd[k]
        if not (h.classname == "TH1F" and np.array_equal(h.values().astype(np.float64), D[k][0][s:dl + 1])
                and np.array_equal(h.axis().edges(), D[k][1][s:dl + 2])):
            bad.append(k)
    chk["data_contents_equal_source_window"] = {"n": len(dkeys), "bad": bad, "pass": not bad}
    bad = []
    for k in mkeys:
        s, _, ml = win[k]
        h = rm[k]
        mv_f, ms_f, me = M[k][:3]
        if not (h.classname == "TH1D" and np.array_equal(h.values(), mv_f[1:-1][s:ml + 1])
                and np.array_equal(h.variances(), ms_f[1:-1][s:ml + 1]) and np.array_equal(h.axis().edges(), me[s:ml + 2])
                and h.values(flow=True)[0] == 0 and h.values(flow=True)[-1] == 0):
            bad.append(k)
    chk["mc_contents_variances_equal_source_window"] = {"n": len(mkeys), "bad": bad, "pass": not bad}
    fp_d = [k for k in dkeys if not rd[k].values()[0] > 0]
    fp_m = [k for k in mkeys if not rm[k].values()[0] > 0]
    same_start = [k for k in dkeys if rd[k].axis().edges()[0] != rm[k].axis().edges()[0]]
    widths = [k for f_, ks in ((rd, dkeys), (rm, mkeys)) for k in ks if not np.all(np.diff(f_[k].axis().edges()) == BIN)]
    nonfinite = [k for f_, ks in ((rd, dkeys), (rm, mkeys)) for k in ks
                 if not (np.all(np.isfinite(f_[k].values())) and np.all(np.isfinite(f_[k].variances())))]
    negvar = [k for k in mkeys if np.any(rm[k].variances() < 0)]
    chk["structure"] = {"n_data": len(dkeys), "n_mc": len(mkeys), "n_mc_only": len(set(mkeys) - set(dkeys)),
                        "first_bin_not_positive_data": fp_d, "first_bin_not_positive_mc": fp_m,
                        "data_mc_start_differs": same_start, "bin_width_not_10": widths, "nan_or_inf": nonfinite,
                        "negative_variance": negvar, "n_mc_ending_in_negative_bin": sum(rm[k].values()[-1] < 0 for k in mkeys),
                        "pass": not (fp_d or fp_m or same_start or widths or nonfinite or negvar)}
    rel = []
    for r in rows:
        k = r["histogram"]
        rel.append(abs(rm[k].values().sum() - r["mc_from_common_start"]) / max(abs(r["mc_from_common_start"]), 1e-300)
                   if r["mc_from_common_start"] else 0.0)
        if k in D:
            rel.append(abs(rd[k].values().astype(np.float64).sum() - r["data_from_common_start"])
                       / r["data_from_common_start"])
    chk["integrals_from_common_start_vs_table"] = {"max_rel_diff": max(rel), "pass": max(rel) < 1e-9}
    chk["start_moved_vs_first_nonzero_rule"] = {
        "n_moved": len(moved), "n_moved_both": sum(m["status"] == "both" for m in moved),
        "n_moved_mc_only": sum(m["status"] == "mc_only" for m in moved),
        "moved": moved}
    chk["exceptions_start_bin_not_positive_in_both"] = {"n": len(advanced), "list": advanced,
                                                        "pass": not advanced}
    chk["n_common_start_below_110"] = sum(float(r["common_start_gev"]) < 110 for r in rows if r["status"] == "both")
    res = {"what": "BumpNet folder, first-positive common-start rule (Matan, 15 Dec 2026)",
           "inputs": {p: {"path": v, "sha256": sha(v)} for p, v in (("data_uncropped", a.data_uncropped), ("mc", a.mc))},
           "outputs": {n: sha(out / n) for n in (DATA_OUT, MC_OUT, TABLE_OUT)}, "checks": chk}
    res["all_pass"] = all(v.get("pass", True) for v in chk.values() if isinstance(v, dict))
    (out / "checks.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({k: ({kk: (len(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()}
                          if isinstance(v, dict) else v) for k, v in chk.items()}, default=str))
    for m in moved:
        print("moved", m)
    print("all_pass", res["all_pass"])
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
