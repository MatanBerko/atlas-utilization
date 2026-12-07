"""
Compare the merged histogram files of every run against the single-job reference.

Usage:  python compare_runs.py WORK OUT_JSON
Reads   WORK/runs/<dataset>_me<N>_<tag>/hist_excl{0,1}/histograms/synthetic_bumpnet.root
        WORK/runs/*/logs/*.{out,err} and hist_excl*/logs/*  (errors, "database is locked")
        WORK/shards/truth.json
Writes  OUT_JSON (small summary, no paths into the scratch folder).
"""
import glob
import json
import os
import re
import sys

import numpy as np
import uproot

HIST = "synthetic_bumpnet.root"
ERR_PATTERNS = ("database is locked", "Traceback", "OperationalError", "DatabaseError",
                "malformed", " - ERROR - ")


def read_hists(path):
    if path is None or not os.path.exists(path):
        return None
    out = {}
    with uproot.open(path) as f:
        for key, cls in f.classnames().items():
            if not cls.startswith("TH1"):
                continue
            h = f[key]
            name = key.split(";")[0]
            out[name] = {
                "values": np.asarray(h.values(flow=False), dtype=np.float64),
                "variances": np.asarray(h.variances(flow=False), dtype=np.float64),
                "class": cls,
            }
    return out


def first_last_edge(values, edges_width=10.0):
    nz = np.nonzero(values != 0)[0]
    if len(nz) == 0:
        return None, None
    return float(nz[0] * edges_width), float((nz[-1] + 1) * edges_width)


def compare(ref, run):
    names_ref, names_run = set(ref), set(run)
    per_hist = {}
    for n in sorted(names_ref & names_run):
        a, b = ref[n]["values"], run[n]["values"]
        diff = b - a
        changed = np.nonzero(diff != 0)[0]
        fa, la = first_last_edge(a)
        fb, lb = first_last_edge(b)
        per_hist[n] = {
            "sum_ref": float(a.sum()), "sum_run": float(b.sum()),
            "sum_diff": float(b.sum() - a.sum()),
            "sum_ratio": (float(b.sum() / a.sum()) if a.sum() != 0 else None),
            "n_bins_differ": int(len(changed)),
            "max_abs_bin_diff": float(np.max(np.abs(diff))) if len(changed) else 0.0,
            "max_rel_bin_diff": float(np.max(np.abs(diff[changed]) / np.maximum(np.abs(a[changed]), 1e-300)))
            if len(changed) else 0.0,
            "first_edge_ref": fa, "first_edge_run": fb, "last_edge_ref": la, "last_edge_run": lb,
            "bit_identical": bool(np.array_equal(a, b) and np.array_equal(ref[n]["variances"], run[n]["variances"])),
        }
    return {
        "only_in_reference": sorted(names_ref - names_run),
        "only_in_run": sorted(names_run - names_ref),
        "n_common": len(names_ref & names_run),
        "n_bit_identical": sum(v["bit_identical"] for v in per_hist.values()),
        "per_histogram": per_hist,
    }


def scan_logs(run_dir):
    hits = {}
    for path in sorted(glob.glob(os.path.join(run_dir, "**", "logs", "*"), recursive=True)):
        if not (path.endswith(".out") or path.endswith(".err")):
            continue
        with open(path, errors="replace") as fh:
            text = fh.read()
        for pat in ERR_PATTERNS:
            n = text.count(pat)
            if n:
                rel = os.path.relpath(path, run_dir)
                hits.setdefault(rel, {})[pat] = n
    return hits


def main(work, out_json):
    runs = sorted(glob.glob(os.path.join(work, "runs", "*_me*_*")))
    by_key = {}
    for rd in runs:
        m = re.match(r"(data|mc|stress)_me(\d+)_(.+)$", os.path.basename(rd))
        if not m or not os.path.exists(os.path.join(rd, "status.json")):
            continue
        ds, me, tag = m.group(1), int(m.group(2)), m.group(3)
        by_key.setdefault((ds, me), {})[tag] = rd
    summary = {"truth": json.load(open(os.path.join(work, "shards", "truth.json")))["signatures"], "comparisons": {}}
    for (ds, me), tags in sorted(by_key.items()):
        if "ref" not in tags:
            continue
        for excl in (0, 1):
            ref = read_hists(os.path.join(tags["ref"], f"hist_excl{excl}", "histograms", HIST))
            block = {"reference_histograms": sorted(ref) if ref else None,
                     "reference_sums": {n: float(v["values"].sum()) for n, v in (ref or {}).items()},
                     "runs": {}}
            run_values = {}
            for tag, rd in sorted(tags.items()):
                status = json.load(open(os.path.join(rd, "status.json")))
                run = read_hists(os.path.join(rd, f"hist_excl{excl}", "histograms", HIST))
                entry = {
                    "postproc_failed_jobs": {k: v for k, v in status["postproc_rc"].items() if v != 0},
                    "hist_failed_jobs": [i for i, r in status["hist"][f"excl{excl}"]["hist_rc"].items() if r],
                    "merge_rc": status["hist"][f"excl{excl}"]["merge_rc"],
                    "log_error_hits": scan_logs(rd),
                }
                if run is None:
                    entry["merged_file"] = "MISSING"
                else:
                    entry.update(compare(ref, run))
                    run_values[tag] = run
                block["runs"][tag] = entry
            # run-to-run reproducibility among parallel repeats
            par = sorted(t for t in run_values if t.startswith("par"))
            if len(par) > 1:
                same = []
                for t in par[1:]:
                    a, b = run_values[par[0]], run_values[t]
                    same.append(set(a) == set(b) and all(np.array_equal(a[n]["values"], b[n]["values"]) and
                                                         np.array_equal(a[n]["variances"], b[n]["variances"]) for n in a))
                block["parallel_repeats_identical_to_each_other"] = all(same)
                if "seq" in run_values:
                    a, b = run_values["seq"], run_values[par[0]]
                    block["parallel_identical_to_sequential"] = set(a) == set(b) and all(
                        np.array_equal(a[n]["values"], b[n]["values"]) for n in a)
            summary["comparisons"][f"{ds}_me{me}_excl{excl}"] = block
    with open(out_json, "w") as fh:
        json.dump(summary, fh, indent=1)
    return summary


if __name__ == "__main__":
    s = main(sys.argv[1], sys.argv[2])
    for key, block in s["comparisons"].items():
        print(f"== {key}  reference histograms: {len(block['reference_histograms'] or [])}"
              f"  par repeats identical: {block.get('parallel_repeats_identical_to_each_other')}"
              f"  par==seq: {block.get('parallel_identical_to_sequential')}")
        for tag, e in block["runs"].items():
            if "per_histogram" not in e:
                print(f"   {tag:10s} {e}")
                continue
            ph = e["per_histogram"]
            print(f"   {tag:10s} common={e['n_common']} identical={e['n_bit_identical']} "
                  f"missing={e['only_in_reference']} extra={e['only_in_run']} "
                  f"failed_pp={e['postproc_failed_jobs']} errors={sum(len(v) for v in e['log_error_hits'].values())}")
            if tag != "ref":
                for n, v in ph.items():
                    if not v["bit_identical"]:
                        print(f"      {n:40s} sum {v['sum_ref']:12.4f} -> {v['sum_run']:12.4f} "
                              f"(x{(v['sum_ratio'] or 0):.3f}) bins_differ={v['n_bins_differ']:3d} "
                              f"start {v['first_edge_ref']}->{v['first_edge_run']} end {v['last_edge_ref']}->{v['last_edge_run']}")
