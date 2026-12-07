"""
B1 / B4 probe: which im_batch shards does each post-processing job read?

Calls the UNMODIFIED services.pipelines.post_processing_pipeline.process_im_arrays
in-process, once per --batch-job-index 1..20 and once with no index (single
job), on a scratch copy of the synthetic shards. The only instrumentation is
a spy wrapped around the module's iter_arrays_for_signature reference, which
records the shard file each read goes to and passes the call through.

Usage:  python probe_shard_selection.py WORK OUT_JSON
"""
import json
import os
import shutil
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)

import services.pipelines.post_processing_pipeline as ppp  # noqa: E402

N_JOBS = 20


def probe(work):
    tmp = tempfile.mkdtemp(prefix="probe_", dir=work)
    in_dir = os.path.join(tmp, "im_arrays")
    shutil.copytree(os.path.join(work, "shards", "data"), in_dir)
    real_iter = ppp.iter_arrays_for_signature
    seen = set()

    def spy(db_path, signature, *a, **k):
        if not signature.endswith(ppp.MC_WEIGHT_SUFFIX):
            seen.add(os.path.basename(db_path))
        return real_iter(db_path, signature, *a, **k)

    ppp.iter_arrays_for_signature = spy
    result = {}
    try:
        for idx in [*range(1, N_JOBS + 1), None]:
            seen.clear()
            out_dir = os.path.join(tmp, f"out_{idx}")
            cfg = {
                "input_dir": in_dir, "output_dir": out_dir,
                "peak_detection_bin_width_gev": 10.0, "z_peak_cutoff": 110.0,
                "max_mass_cutoff": 10000.0, "batch_job_index": idx, "min_events_per_fs": 100,
            }
            outputs = ppp.process_im_arrays(cfg)
            key = "single_job" if idx is None else f"job_{idx}"
            result[key] = {
                "shards_read": sorted(seen, key=lambda f: int(f.split("_")[-1].split(".")[0])),
                "n_shards_read": len(seen),
                "outputs": outputs,
            }
    finally:
        ppp.iter_arrays_for_signature = real_iter
        shutil.rmtree(tmp)
    reads = {}
    for k, v in result.items():
        if k.startswith("job_"):
            for f in v["shards_read"]:
                reads[f] = reads.get(f, 0) + 1
    summary = {
        "jobs_reading_more_than_one_shard": {k: v["shards_read"] for k, v in result.items()
                                             if k.startswith("job_") and v["n_shards_read"] != 1},
        "times_each_shard_is_read_by_the_20_jobs": dict(sorted(reads.items(), key=lambda kv: int(kv[0].split("_")[-1].split(".")[0]))),
        "single_job": result["single_job"],
    }
    return {"per_job": result, "summary": summary}


if __name__ == "__main__":
    res = probe(sys.argv[1])
    with open(sys.argv[2], "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res["summary"], indent=1))
