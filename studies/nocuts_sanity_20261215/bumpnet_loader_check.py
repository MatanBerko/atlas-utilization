"""BumpNet's own input loader on the nocuts BumpNet files (15 Dec 2026). Read only.

For each file: BumpNet's load_ATLAS (utilities/data_loading.py, unchanged; MC=True for MC files = its spike fix,
MC=False for data) once without cuts (does it read every histogram without error?) and once with the raw cuts of
configs/analysis.yaml (min_num_bins 25, min_total_events 100, min_num_events 1.0, min_first_last_drop 10,
skipped_bins 0.0) passed to the loader itself; the per-histogram reasons come from its apply_histogram_cuts.

    python bumpnet_loader_check.py <BumpNet-main dir> <out.json> <label>=<mc|data>:<file> [...]
"""
import collections
import json
import sys

bn, out_json = sys.argv[1], sys.argv[2]
sys.path.insert(0, bn)
from utilities.data_loading import load_ATLAS, apply_histogram_cuts  # noqa: E402

CUTS = dict(min_num_bins=25, min_total_events=100, min_num_events=1.0, min_first_last_drop=10, skipped_bins=0.0)
res = {"bumpnet_dir": bn, "raw_cuts": CUTS, "files": {}}
for arg in sys.argv[3:]:
    label, rest = arg.split("=", 1)
    kind, path = rest.split(":", 1)
    mc = kind == "mc"
    r = {"path": path, "MC_flag": mc}
    try:
        d = load_ATLAS(path, MC=mc)
        r["n_loaded_no_cuts"] = int(len(d["names"]))
        reasons = collections.Counter()
        passed = []
        for n, c in zip(d["names"], d["bin_content"]):
            rng, why = apply_histogram_cuts(CUTS, n, c)
            reasons[why or "PASS"] += 1
            if rng is not None:
                passed.append(str(n))
        r["raw_cuts_reasons"] = dict(reasons)
        r["n_pass_raw_cuts"] = len(passed)
        d2 = load_ATLAS(path, cuts=CUTS, MC=mc)
        r["n_loaded_with_cuts_by_loader"] = int(len(d2["names"]))
        r["passing_names"] = sorted(passed)
        r["error"] = None
    except Exception as e:  # report, do not hide
        r["error"] = f"{type(e).__name__}: {e}"
    res["files"][label] = r
    print(label, {k: v for k, v in r.items() if k != "passing_names"}, flush=True)
json.dump(res, open(out_json, "w"), indent=1)
ok = all(f["error"] is None for f in res["files"].values())
print("all files read without error:", ok)
sys.exit(0 if ok else 1)
