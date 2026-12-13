#!/usr/bin/env python
"""
Tidy-master proof (13 Dec 2026): bit-for-bit comparison of ROOT histogram files
(and CSV tables) between two outputs. Read only.

For every pair A B (two files, or two folders compared file by file over the
*.root and *.csv names they hold; the name sets must match unless --rename maps
them) and every histogram: same names, class, title, edges, contents (with
under/overflow), variances (fSumw2, or "none" for both), fEntries -- all
EXACTLY equal (np.array_equal on float64, == on scalars). CSV files must be
byte-identical text.

    python compare_proof.py --out result.json --pair LABEL A B [--pair LABEL A B ...]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import uproot


def load(path):
    out = {}
    with uproot.open(str(path)) as f:
        for k, cls in f.classnames().items():
            name = k.split(";")[0]
            h = f[k]
            try:
                sw2 = np.asarray(h.member("fSumw2"), dtype=np.float64)
            except Exception:
                sw2 = np.zeros(0)
            out[name] = {"class": cls, "title": h.member("fTitle"),
                         "edges": np.asarray(h.axis().edges(), dtype=np.float64),
                         "values": np.asarray(h.values(flow=True), dtype=np.float64),
                         "sumw2": sw2, "entries": float(h.member("fEntries"))}
    return out


def cmp_root(a, b):
    ha, hb = load(a), load(b)
    bad = []
    if set(ha) != set(hb):
        bad.append({"names_only_in_a": sorted(set(ha) - set(hb))[:20],
                    "names_only_in_b": sorted(set(hb) - set(ha))[:20]})
    n_bins = 0
    for k in sorted(set(ha) & set(hb)):
        x, y = ha[k], hb[k]
        diffs = [f for f in ("class", "title", "entries") if x[f] != y[f]]
        diffs += [f for f in ("edges", "values", "sumw2") if not np.array_equal(x[f], y[f])]
        n_bins += len(x["values"])
        if diffs:
            bad.append({k: diffs})
    return {"n_histograms_a": len(ha), "n_histograms_b": len(hb), "n_bins_compared": n_bins,
            "sum_contents_a": float(sum(h["values"].sum() for h in ha.values())),
            "n_bad": len(bad), "bad": bad[:20], "identical": not bad}


def cmp_pair(a, b):
    a, b = Path(a), Path(b)
    if a.is_file():
        if a.suffix == ".csv":
            return {"csv": a.name, "identical": a.read_bytes() == b.read_bytes()}
        return cmp_root(a, b)
    files_a = sorted(p.name for p in a.iterdir() if p.suffix in (".root", ".csv"))
    files_b = sorted(p.name for p in b.iterdir() if p.suffix in (".root", ".csv"))
    res = {"n_files_a": len(files_a), "n_files_b": len(files_b), "same_file_names": files_a == files_b,
           "files": {}}
    for fn in sorted(set(files_a) & set(files_b)):
        res["files"][fn] = cmp_pair(a / fn, b / fn)
    res["n_histograms"] = sum(v.get("n_histograms_a", 0) for v in res["files"].values())
    res["n_bins_compared"] = sum(v.get("n_bins_compared", 0) for v in res["files"].values())
    res["n_files_not_identical"] = sum(not v["identical"] for v in res["files"].values())
    res["identical"] = res["same_file_names"] and res["n_files_not_identical"] == 0
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--pair", nargs=3, action="append", required=True, metavar=("LABEL", "A", "B"))
    a = ap.parse_args()
    res = {}
    for label, x, y in a.pair:
        res[label] = {"a": x, "b": y, **cmp_pair(x, y)}
        r = res[label]
        print(f"{label}: identical={r['identical']} histograms={r.get('n_histograms', r.get('n_histograms_a'))} "
              f"bins={r.get('n_bins_compared')}", flush=True)
    res["all_identical"] = all(v["identical"] for v in res.values() if isinstance(v, dict))
    Path(a.out).write_text(json.dumps(res, indent=1, default=str) + "\n")
    print("all_identical", res["all_identical"])
    return 0 if res["all_identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
