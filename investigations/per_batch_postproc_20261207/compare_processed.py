"""
Exact comparison at the processed-array level: for every FS_IM key and part
(_main / _outliers), the sorted multiset of (mass, weight) pairs written by a
run's post-processing, against the single-job reference.

Usage:  python compare_processed.py REF_RUN_DIR RUN_DIR [RUN_DIR ...]
Prints one JSON line per run.
"""
import glob
import json
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)

from services.pipelines.im_pipeline import MC_WEIGHT_SUFFIX  # noqa: E402
from services.storage.sqlite_shards import iter_arrays_for_signature, list_signatures  # noqa: E402


def load(run_dir):
    out = {}
    for path in sorted(glob.glob(os.path.join(run_dir, "im_arrays_processed", "processed_batch_*.sqlite"))):
        for sig in list_signatures(path):
            if sig.endswith(MC_WEIGHT_SUFFIX):
                continue
            ms = list(iter_arrays_for_signature(path, sig))
            ws = list(iter_arrays_for_signature(path, sig + MC_WEIGHT_SUFFIX))
            m = np.concatenate(ms)
            w = np.concatenate(ws) if ws else np.full(len(m), np.nan)
            pm, pw = out.get(sig, (np.zeros(0), np.zeros(0)))
            out[sig] = (np.concatenate([pm, m]), np.concatenate([pw, w]))
    for sig, (m, w) in out.items():
        order = np.lexsort((w, m))
        out[sig] = (m[order], w[order])
    return out


def compare(ref, run):
    res = {"only_in_reference": sorted(set(ref) - set(run)), "only_in_run": sorted(set(run) - set(ref)),
           "identical": [], "different": {}}
    for sig in sorted(set(ref) & set(run)):
        (rm, rw), (m, w) = ref[sig], run[sig]
        same = len(rm) == len(m) and np.array_equal(rm, m) and np.array_equal(rw, w, equal_nan=True)
        if same:
            res["identical"].append(sig)
        else:
            res["different"][sig] = {"n_ref": int(len(rm)), "n_run": int(len(m))}
    res["all_identical"] = not res["only_in_reference"] and not res["only_in_run"] and not res["different"]
    return res


if __name__ == "__main__":
    ref = load(sys.argv[1])
    for rd in sys.argv[2:]:
        r = compare(ref, load(rd))
        print(json.dumps({"run": os.path.basename(rd), "all_identical": r["all_identical"],
                          "n_identical": len(r["identical"]), "only_in_reference": r["only_in_reference"],
                          "only_in_run": r["only_in_run"], "different": r["different"]}))
