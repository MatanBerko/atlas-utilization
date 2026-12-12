#!/usr/bin/env python
"""
Tails rebuild (12 Dec 2026): checks a-d, old (tail cut) vs new (tail kept), for
the data, the summed MC and every per-process MC file. Read only.

  a. histogram names: old vs new, per file (added/removed listed);
  b. every bin BELOW the old split is bit-identical (contents and variances);
     every old bin at/after the split is exactly 0 (so the new content there is
     the tail alone); first filled bin (start mass) unchanged;
  c. per histogram: tail added (events for data, weight for MC), how many
     histograms gained a tail, the largest tails;
  d. per-process MC files sum to the summed SM; no NaN/inf; no negative
     variances.

Split position: MC -- the combined split mass of each name from the rebuild's
report (equal to the 29 Nov report, which the rebuild proves); data -- the old
histogram's last filled bin + 1 (inside the main part every bin has >= 1 entry,
so the old main part ends exactly at the first empty bin).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import uproot

BIN = 10.0


def load(path):
    f = uproot.open(path)
    out = {}
    for k in sorted({k.split(";")[0] for k in f.keys()}):
        h = f[k]
        v = np.asarray(h.values(flow=False), dtype=np.float64)
        s = h.variances(flow=False)
        s = np.asarray(v if s is None else s, dtype=np.float64)
        out[k] = (v, s, np.asarray(h.axis().edges()), h.classname)
    return out


def first_filled(v):
    nz = np.nonzero(v != 0)[0]
    return None if nz.size == 0 else int(nz[0])


def compare(old, new, split_idx_of, kind):
    """Per-histogram comparison; split_idx_of(key, old_v) -> index of the old split."""
    rows, bad_b = [], []
    for k in sorted(set(old) | set(new)):
        if k not in new:
            rows.append({"histogram": k, "status": "removed"})
            bad_b.append([k, "removed"])
            continue
        nv, ns, ne, _ = new[k]
        if k in old:
            ov, os_, oe, _ = old[k]
            status = "both"
        else:
            ov, os_, oe = np.zeros_like(nv), np.zeros_like(ns), ne
            status = "added"
        if len(ov) != len(nv) or not np.allclose(oe, ne, rtol=0, atol=1e-9):
            bad_b.append([k, "grid differs"])
            continue
        i = split_idx_of(k, ov)
        ok_below = np.array_equal(ov[:i], nv[:i]) and np.array_equal(os_[:i], ns[:i])
        ok_old_after = (not np.any(ov[i:])) and (not np.any(os_[i:]))
        f_old, f_new = first_filled(ov), first_filled(nv)
        ok_start = status == "added" or f_old == f_new
        if not (ok_below and ok_old_after and ok_start):
            bad_b.append([k, {"below_identical": ok_below, "old_zero_after_split": ok_old_after,
                              "start_unchanged": ok_start}])
        tail_v, tail_s = nv[i:], ns[i:]
        n_tail_bins = int(np.count_nonzero(tail_v)) if kind == "data" else int(np.count_nonzero(tail_s))
        last_new = np.nonzero(nv != 0)[0]
        rows.append({
            "histogram": k, "status": status,
            "split_gev": float(ne[i]) if i < len(ne) - 1 else None,
            "start_gev": None if f_new is None else float(ne[f_new]),
            "old_last_edge_gev": None if first_filled(ov) is None else float(oe[np.nonzero(ov != 0)[0][-1] + 1]),
            "new_last_edge_gev": None if last_new.size == 0 else float(ne[last_new[-1] + 1]),
            "old_total": float(ov.sum()), "new_total": float(nv.sum()),
            "tail_added": float(tail_v.sum()), "tail_added_variance": float(tail_s.sum()),
            "tail_fraction": float(tail_v.sum() / nv.sum()) if nv.sum() != 0 else None,
            "n_tail_filled_bins": n_tail_bins,
        })
    return rows, bad_b


def finite_report(hists):
    bad_nan = [k for k, (v, s, _, _) in hists.items() if not (np.all(np.isfinite(v)) and np.all(np.isfinite(s)))]
    bad_negvar = [k for k, (v, s, _, _) in hists.items() if np.any(s < 0)]
    return bad_nan, bad_negvar


def summary(rows, kind):
    got = [r for r in rows if r.get("n_tail_filled_bins")]
    top = sorted(got, key=lambda r: -abs(r["tail_added"]))[:10]
    topf = sorted([r for r in got if r["tail_fraction"] is not None], key=lambda r: -abs(r["tail_fraction"]))[:10]
    keep = ("histogram", "tail_added", "tail_fraction", "n_tail_filled_bins", "split_gev", "old_last_edge_gev",
            "new_last_edge_gev")
    return {"n_histograms": len(rows),
            "n_added": sum(r["status"] == "added" for r in rows),
            "n_removed": sum(r["status"] == "removed" for r in rows),
            "n_with_tail": len(got),
            "total_tail_added": float(sum(r.get("tail_added", 0.0) for r in rows)),
            "total_old": float(sum(r.get("old_total", 0.0) for r in rows)),
            "largest_tails": [{k: r[k] for k in keep} for r in top],
            "largest_tail_fractions": [{k: r[k] for k in keep} for r in topf],
            "unit": "events" if kind == "data" else "weighted events (sigma x 16.393 fb^-1)"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old-data", required=True)
    ap.add_argument("--new-data", required=True)
    ap.add_argument("--old-mc-dir", required=True)
    ap.add_argument("--new-mc-dir", required=True)
    ap.add_argument("--prefix", default="fullrun")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-csv-dir", required=True)
    a = ap.parse_args()
    out_csv = Path(a.out_csv_dir)
    out_csv.mkdir(parents=True, exist_ok=False)

    rep = json.loads((Path(a.new_mc_dir) / "tails_mc_report.json").read_text())
    if not rep["reproduction_proof"]["pass"]:
        raise SystemExit("STOP: the MC rebuild did not reproduce the 29 Nov build")
    split_gev = {f"ROI_{n}_width_10.0": c["split_mass"] for n, c in rep["combined_cuts"].items()}

    def mc_split(k, ov):
        s = split_gev[k]
        return len(ov) if s is None else int(round(s / BIN))

    def data_split(k, ov):
        nz = np.nonzero(ov != 0)[0]
        return 0 if nz.size == 0 else int(nz[-1]) + 1

    res = {"what": "tails rebuild checks a-d (old = tail cut, new = tail kept)"}
    # ---- data
    od, nd = load(a.old_data), load(a.new_data)
    rows, bad = compare(od, nd, data_split, "data")
    nan_, negv = finite_report(nd)
    res["data"] = {"a_names": {"old": len(od), "new": len(nd), "added": sorted(set(nd) - set(od)),
                               "removed": sorted(set(od) - set(nd)), "pass": set(od) == set(nd)},
                   "b_below_split_identical": {"n_bad": len(bad), "bad": bad, "pass": not bad},
                   "c_tails": summary(rows, "data"),
                   "d_finite": {"nan_inf": nan_, "negative_variance": negv, "pass": not nan_ and not negv}}
    write_csv(out_csv / "tails_data.csv", rows)

    # ---- MC: summed and per record
    files = sorted(p.name for p in Path(a.new_mc_dir).glob(f"{a.prefix}_*_mc.root"))
    old_files = sorted(p.name for p in Path(a.old_mc_dir).glob(f"{a.prefix}_*_mc.root"))
    res["mc_files"] = {"old": len(old_files), "new": len(files), "same_file_set": files == old_files}
    per_record, all_rows = {}, []
    new_by_file = {}
    for fn in files:
        o, n = load(Path(a.old_mc_dir) / fn), load(Path(a.new_mc_dir) / fn)
        new_by_file[fn] = n
        rows, bad = compare(o, n, mc_split, "mc")
        nan_, negv = finite_report(n)
        classes = sorted({c for *_, c in n.values()})
        per_record[fn] = {"n_old": len(o), "n_new": len(n), "added": sorted(set(n) - set(o)),
                          "removed": sorted(set(o) - set(n)), "b_bad": bad, "nan_inf": nan_,
                          "negative_variance": negv, "classes": classes,
                          "c": summary(rows, "mc")}
        for r in rows:
            r["file"] = fn
        all_rows.extend(rows)
    summed_fn = f"{a.prefix}_summedSM_mc.root"
    s = per_record[summed_fn]
    res["mc_summed"] = {
        "a_names": {"old": s["n_old"], "new": s["n_new"], "added": s["added"], "removed": s["removed"],
                    "pass": not s["added"] and not s["removed"]},
        "b_below_split_identical": {"n_bad": len(s["b_bad"]), "bad": s["b_bad"], "pass": not s["b_bad"]},
        "c_tails": s["c"],
        "d_finite": {"nan_inf": s["nan_inf"], "negative_variance": s["negative_variance"], "classes": s["classes"],
                     "pass": not s["nan_inf"] and not s["negative_variance"] and s["classes"] == ["TH1D"]}}
    recs = {k: v for k, v in per_record.items() if k != summed_fn}
    res["mc_per_process"] = {
        "n_files": len(recs),
        "a_names": {"n_files_with_added": sum(bool(v["added"]) for v in recs.values()),
                    "n_names_added": sum(len(v["added"]) for v in recs.values()),
                    "added": {k: v["added"] for k, v in recs.items() if v["added"]},
                    "n_names_removed": sum(len(v["removed"]) for v in recs.values()),
                    "pass_no_removed": not any(v["removed"] for v in recs.values())},
        "b_below_split_identical": {"n_bad": sum(len(v["b_bad"]) for v in recs.values()),
                                    "bad": {k: v["b_bad"] for k, v in recs.items() if v["b_bad"]},
                                    "pass": not any(v["b_bad"] for v in recs.values())},
        "c_tails_per_file": {k: {kk: v["c"][kk] for kk in ("n_histograms", "n_with_tail", "total_tail_added",
                                                           "total_old")} for k, v in recs.items()},
        "d_finite": {"nan_inf": {k: v["nan_inf"] for k, v in recs.items() if v["nan_inf"]},
                     "negative_variance": {k: v["negative_variance"] for k, v in recs.items() if v["negative_variance"]},
                     "classes": sorted({c for v in recs.values() for c in v["classes"]}),
                     "pass": not any(v["nan_inf"] or v["negative_variance"] for v in recs.values())}}
    # ---- d. per-process files sum to the summed SM
    summed = new_by_file[summed_fn]
    worst_v, worst_s, missing = 0.0, 0.0, []
    for k, (sv, ss, _, _) in summed.items():
        tv, ts = np.zeros_like(sv), np.zeros_like(ss)
        for fn, h in new_by_file.items():
            if fn != summed_fn and k in h:
                tv += h[k][0]
                ts += h[k][1]
        scale_v = max(np.abs(sv).max(), 1e-300)
        scale_s = max(np.abs(ss).max(), 1e-300)
        worst_v = max(worst_v, float(np.abs(tv - sv).max() / scale_v))
        worst_s = max(worst_s, float(np.abs(ts - ss).max() / scale_s))
    extra = sorted({k for fn, h in new_by_file.items() if fn != summed_fn for k in h} - set(summed))
    res["mc_sum_check"] = {"max_rel_diff_contents": worst_v, "max_rel_diff_variances": worst_s,
                           "names_in_per_process_not_in_summed": extra,
                           "note": "relative to the largest |bin| of each summed histogram",
                           "pass": worst_v < 1e-12 and worst_s < 1e-12 and not extra}
    write_csv(out_csv / "tails_mc_summed.csv", [r for r in all_rows if r["file"] == summed_fn])
    write_csv(out_csv / "tails_mc_per_process.csv", [r for r in all_rows if r["file"] != summed_fn])

    res["all_pass"] = all([res["data"]["a_names"]["pass"], res["data"]["b_below_split_identical"]["pass"],
                           res["data"]["d_finite"]["pass"], res["mc_files"]["same_file_set"],
                           res["mc_summed"]["a_names"]["pass"], res["mc_summed"]["b_below_split_identical"]["pass"],
                           res["mc_summed"]["d_finite"]["pass"], res["mc_per_process"]["a_names"]["pass_no_removed"],
                           res["mc_per_process"]["b_below_split_identical"]["pass"],
                           res["mc_per_process"]["d_finite"]["pass"], res["mc_sum_check"]["pass"]])
    Path(a.out_json).write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({"all_pass": res["all_pass"],
                      "data": {k: v.get("pass") for k, v in res["data"].items() if isinstance(v, dict)},
                      "data_tails": {k: res["data"]["c_tails"][k] for k in ("n_with_tail", "total_tail_added")},
                      "mc_summed_tails": {k: res["mc_summed"]["c_tails"][k] for k in ("n_with_tail", "total_tail_added")},
                      "mc_per_process_added_names": res["mc_per_process"]["a_names"]["n_names_added"],
                      "sum": res["mc_sum_check"]}, default=str, indent=1))
    return 0 if res["all_pass"] else 1


def write_csv(path, rows):
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    raise SystemExit(main())
