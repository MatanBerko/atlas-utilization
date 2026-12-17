#!/usr/bin/env python
"""
Stage-1 test checks (cms-scale-variations, 17 Dec 2026). Reads only; writes one JSON.

  a) shards: for every test file, the NEW driver's rare4 shard (with --scale-weights, and the
     plain re-run where made) against the ORIGINAL production shard of the same file: every
     original signature must be present with identical arrays (values and dtype); the only
     extra signatures allowed are the four scale siblings `_mcraw_sc*`.
  b) nominal histograms built from the NEW shards == built from the ORIGINAL shards, bin for bin
     (content and sum of w^2), every file (per sample + summed).
  c) each variation vs nominal: per-histogram total ratio, per-bin ratios, and whether muR up and
     muR down (muF up/down) move in opposite directions bin by bin.
  d) a sample without scale weights: every variation histogram == nominal exactly.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
import sys
from collections import defaultdict

import numpy as np
import uproot

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from services.storage.sqlite_shards import _deserialize_array  # noqa: E402
from studies.cms_datasets.common.scale_weights import SCALE_SIBLING_SUFFIXES  # noqa: E402

SHARD = "dataset_shard_rare4_inclusive.sqlite"
VARS = ("GEN_muR_20_muF_10", "GEN_muR_05_muF_10", "GEN_muR_10_muF_20", "GEN_muR_10_muF_05")


def shard_arrays(path):
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        rows = conn.execute("SELECT signature, payload FROM array_chunks ORDER BY id").fetchall()
    finally:
        conn.close()
    out = defaultdict(list)
    for sig, payload in rows:
        out[sig].append(_deserialize_array(payload))
    return out


def compare_shards(old, new):
    a, b = shard_arrays(old), shard_arrays(new)
    extra = sorted(set(b) - set(a))
    bad_extra = [s for s in extra if not s.endswith(SCALE_SIBLING_SUFFIXES)]
    missing = sorted(set(a) - set(b))
    differ = []
    for sig in sorted(set(a) & set(b)):
        ca, cb = a[sig], b[sig]
        if len(ca) != len(cb) or any(x.dtype != y.dtype or not np.array_equal(x, y)
                                     for x, y in zip(ca, cb)):
            differ.append(sig)
    n_scale = sum(1 for s in extra if s.endswith(SCALE_SIBLING_SUFFIXES))
    return {"n_signatures_old": len(a), "n_signatures_new": len(b), "n_scale_siblings_new": n_scale,
            "missing_in_new": missing[:10], "n_missing_in_new": len(missing),
            "unexpected_extra": bad_extra[:10], "n_unexpected_extra": len(bad_extra),
            "n_differing": len(differ), "differing": differ[:10],
            "identical": not missing and not bad_extra and not differ}


def read_hists(path):
    f = uproot.open(path)
    out = {}
    for k in f.keys():
        h = f[k]
        out[k.split(";")[0]] = (h.values(flow=False).astype(np.float64),
                                h.variances(flow=False).astype(np.float64),
                                h.axis().edges())
    return out


def compare_files(pa, pb):
    a, b = read_hists(pa), read_hists(pb)
    bad = [k for k in sorted(set(a) & set(b))
           if not (np.array_equal(a[k][0], b[k][0]) and np.array_equal(a[k][1], b[k][1])
                   and np.array_equal(a[k][2], b[k][2]))]
    return {"n_hist_a": len(a), "n_hist_b": len(b), "names_equal": set(a) == set(b),
            "n_differing": len(bad), "differing": bad[:10],
            "identical": set(a) == set(b) and not bad}


def variation_stats(nom, up, dn):
    """Bin-level stats of up/down vs nominal, over bins with nominal content > 0."""
    tot = {"nominal": 0.0, "up": 0.0, "down": 0.0}
    rel_up, rel_dn, opp, same, n_moving = [], [], 0, 0, 0
    per_hist = {}
    for k in nom:
        v0 = nom[k][0]
        vu = up[k][0] if k in up else np.zeros_like(v0)
        vd = dn[k][0] if k in dn else np.zeros_like(v0)
        tot["nominal"] += v0.sum(); tot["up"] += vu.sum(); tot["down"] += vd.sum()
        if v0.sum() != 0:
            per_hist[k] = {"up_over_nom": float(vu.sum() / v0.sum()),
                           "down_over_nom": float(vd.sum() / v0.sum())}
        m = v0 > 0
        if m.any():
            du, dd = vu[m] / v0[m] - 1.0, vd[m] / v0[m] - 1.0
            rel_up.append(du); rel_dn.append(dd)
            mv = (np.abs(du) > 1e-9) & (np.abs(dd) > 1e-9)
            n_moving += int(mv.sum())
            opp += int((np.sign(du[mv]) != np.sign(dd[mv])).sum())
            same += int((np.sign(du[mv]) == np.sign(dd[mv])).sum())
    ru = np.concatenate(rel_up) if rel_up else np.zeros(0)
    rd = np.concatenate(rel_dn) if rel_dn else np.zeros(0)

    def q(x):
        if not len(x):
            return None
        return {"n_bins": int(len(x)), "median_abs_pct": float(np.median(np.abs(x)) * 100),
                "p90_abs_pct": float(np.percentile(np.abs(x), 90) * 100),
                "median_pct": float(np.median(x) * 100)}
    tr = [v["up_over_nom"] for v in per_hist.values()]
    trd = [v["down_over_nom"] for v in per_hist.values()]
    return {"totals": tot,
            "total_up_over_nominal": tot["up"] / tot["nominal"] if tot["nominal"] else None,
            "total_down_over_nominal": tot["down"] / tot["nominal"] if tot["nominal"] else None,
            "per_histogram_total_ratio_up": {"median": float(np.median(tr)), "min": float(np.min(tr)),
                                             "max": float(np.max(tr))} if tr else None,
            "per_histogram_total_ratio_down": {"median": float(np.median(trd)), "min": float(np.min(trd)),
                                               "max": float(np.max(trd))} if trd else None,
            "bins_up": q(ru), "bins_down": q(rd),
            "n_bins_both_moving": n_moving, "n_opposite": opp, "n_same_direction": same,
            "fraction_opposite": opp / n_moving if n_moving else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-dir", required=True)
    ap.add_argument("--old-runs", required=True, help="node-local copy of the original job dirs")
    ap.add_argument("--no-weight-records", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t = pathlib.Path(a.test_dir)
    res = {"shards": {}, "nominal_old_vs_new": {}, "variations": {}, "no_weight_sample": {}}

    for new_root, tag in ((t / "runs_sv", "sv"), (t / "runs_plain", "plain")):
        if not new_root.exists():
            continue
        for shard in sorted(new_root.glob(f"record*/job_*/{SHARD}")):
            rel = shard.relative_to(new_root)
            old = pathlib.Path(a.old_runs) / rel
            res["shards"][f"{tag}:{rel.parent}"] = compare_shards(str(old), str(shard))

    b = t / "builds"
    for f in sorted((b / "nominal_old").glob("*.root")):
        res["nominal_old_vs_new"][f.name] = compare_files(f, b / "nominal_new" / f.name)

    pairs = {"muR": ("GEN_muR_20_muF_10", "GEN_muR_05_muF_10"),
             "muF": ("GEN_muR_10_muF_20", "GEN_muR_10_muF_05")}
    for norm in ("rs", "so"):
        for f in sorted((b / "nominal_new").glob("*.root")):
            nom = read_hists(f)
            for scale, (vu, vd) in pairs.items():
                up = read_hists(b / f"{vu}_{norm}" / f.name)
                dn = read_hists(b / f"{vd}_{norm}" / f.name)
                res["variations"][f"{norm}:{scale}:{f.name}"] = variation_stats(nom, up, dn)

    for rid in [r for r in a.no_weight_records.split(",") if r]:
        name = f"test_record{rid}_mc.root"
        for v in VARS:
            for norm in ("rs", "so"):
                p = b / f"{v}_{norm}" / name
                res["no_weight_sample"][f"{rid}:{v}_{norm}"] = (
                    compare_files(b / "nominal_new" / name, p) if p.exists() else "missing file")

    for v in VARS:
        for norm in ("rs", "so"):
            rp = b / f"{v}_{norm}" / "test_build_report.json"
            if rp.exists():
                r = json.loads(rp.read_text())
                res.setdefault("build_reports", {})[f"{v}_{norm}"] = {
                    "missing_samples": r.get("scale_variation_missing_samples"),
                    "n_names_whose_own_cut_differs_from_nominal": len(r.get("combined_cuts_own_differ", [])),
                    "per_sample": {rid: s.get("scale_variation") for rid, s in r["samples"].items()}}

    res["summary"] = {
        "all_shards_identical_apart_from_scale_siblings": all(v["identical"] for v in res["shards"].values()),
        "nominal_old_vs_new_identical": all(v["identical"] for v in res["nominal_old_vs_new"].values())
        and bool(res["nominal_old_vs_new"]),
        "no_weight_sample_equals_nominal": all(isinstance(v, dict) and v["identical"]
                                              for v in res["no_weight_sample"].values()),
    }
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps(res["summary"], indent=1))


if __name__ == "__main__":
    main()
