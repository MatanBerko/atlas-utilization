"""
Prune hazard probe: prune_final_states_below_min_events DELETEs rows from the
mass-calculation shards (im_arrays), so post-processing the SAME run again with
a lower min_events_per_fs cannot bring the pruned final states back.

Runs the UNMODIFIED process_im_arrays (single-job mode) on one scratch copy of
the synthetic data shards: first with 100, then again with 10, and compares
with a fresh copy processed directly with 10.

Usage:  python probe_prune_is_destructive.py WORK OUT_JSON
"""
import json
import os
import shutil
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)

import services.pipelines.post_processing_pipeline as ppp  # noqa: E402
from services.storage.sqlite_shards import list_signatures  # noqa: E402


def keys_out(out_dir):
    return sorted({s for f in os.listdir(out_dir) if f.endswith(".sqlite")
                   for s in list_signatures(os.path.join(out_dir, f)) if not s.endswith("_mcw")})


def run(in_dir, out_dir, me):
    cfg = {"input_dir": in_dir, "output_dir": out_dir, "peak_detection_bin_width_gev": 10.0,
           "z_peak_cutoff": 110.0, "max_mass_cutoff": 10000.0, "batch_job_index": None, "min_events_per_fs": me}
    ppp.process_im_arrays(cfg)
    return keys_out(out_dir)


def main(work):
    tmp = tempfile.mkdtemp(prefix="prune_", dir=work)
    try:
        a, b = os.path.join(tmp, "same_run"), os.path.join(tmp, "fresh")
        shutil.copytree(os.path.join(work, "shards", "data"), a)
        shutil.copytree(os.path.join(work, "shards", "data"), b)
        first_100 = run(a, os.path.join(tmp, "out_a100"), 100)
        again_10 = run(a, os.path.join(tmp, "out_a10"), 10)
        fresh_10 = run(b, os.path.join(tmp, "out_b10"), 10)
    finally:
        shutil.rmtree(tmp)
    return {"same_run_first_100": len(first_100), "same_run_then_10": len(again_10), "fresh_run_10": len(fresh_10),
            "missing_when_rerun_with_10": sorted(set(fresh_10) - set(again_10))}


if __name__ == "__main__":
    res = main(sys.argv[1])
    with open(sys.argv[2], "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1))
