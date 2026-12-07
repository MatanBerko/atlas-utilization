"""
Drive the UNMODIFIED pipeline (main.py) on a copy of the synthetic shards.

Modes (post-processing stage only; everything else is identical):
  ref  single post-processing job, no --batch-job-index (as submit_mc.sh)
  seq  20 post-processing jobs --batch-job-index 1..20, one after another
  par  the same 20 jobs started at the same time (as PBS may run them)
  b1fix  PROTOTYPE: global prune once, then 20 parallel jobs each on exactly
         its own shard with the real _process_im_sqlite (B1 fixed, B2 kept)
  o1     PROTOTYPE of option O1: one read-only scan job, then 20 parallel
         apply jobs (prototype_o1.py)

Then, as submit_data.sh stages 3-4: 20 histogram jobs
(--batch-job-index i --total-batch-jobs 20) and one --merge-only job.
The histogram stage is run once per exclude_outliers setting on its own
copy of im_arrays_processed (post-processing output does not depend on it).

Usage:
  python run_pipeline_modes.py WORK DATASET MIN_EVENTS MODE TAG [pp_only]
    WORK        scratch folder holding shards/<DATASET>/im_batch_*.sqlite
    DATASET     data | mc | stress
    MIN_EVENTS  min_events_per_fs (10 or 100)
    MODE        ref | seq | par | b1fix | o1
    TAG         run label (e.g. par_r2)
    pp_only     stop after the post-processing stage (used for the stress set)
Writes WORK/runs/<DATASET>_me<MIN_EVENTS>_<TAG>/ and prints a JSON status line.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import yaml

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
N_JOBS = 20
HIST_NAME = "synthetic_bumpnet.root"


def write_config(path, run_base, min_events, exclude_outliers):
    with open(os.path.join(REPO, "config.yaml")) as fh:
        cfg = yaml.safe_load(fh)
    cfg["run_metadata"]["base_output_dir"] = run_base
    cfg["mass_calculation_task_config"]["min_events_per_fs"] = int(min_events)
    cfg["histogram_creation_task_config"]["exclude_outliers"] = bool(exclude_outliers)
    cfg["histogram_creation_task_config"]["output_filename"] = HIST_NAME
    with open(path, "w") as fh:
        yaml.safe_dump(cfg, fh, sort_keys=False)


def main_py(args, log_stem, log_dir):
    cmd = [sys.executable, "-u", "main.py", *args]
    with open(f"{log_dir}/{log_stem}.out", "w") as out, open(f"{log_dir}/{log_stem}.err", "w") as err:
        return subprocess.Popen(cmd, cwd=REPO, stdout=out, stderr=err)


def run(work, dataset, min_events, mode, tag, pp_only=False):
    run_dir = os.path.join(work, "runs", f"{dataset}_me{min_events}_{tag}")
    if os.path.exists(run_dir):
        shutil.rmtree(run_dir)
    os.makedirs(os.path.join(run_dir, "logs"))
    shutil.copytree(os.path.join(work, "shards", dataset), os.path.join(run_dir, "im_arrays"))
    cfg = os.path.join(run_dir, "config_pp.yaml")
    write_config(cfg, run_dir, min_events, exclude_outliers=False)
    logs = os.path.join(run_dir, "logs")
    status = {"run_dir": run_dir, "dataset": dataset, "min_events": min_events, "mode": mode, "tag": tag}

    # lock_injection.py sets this so its lock holder starts before the jobs do
    time.sleep(float(os.environ.get("PBPP_START_DELAY", "0")))
    t0 = time.time()
    pp = ["--config", cfg, "--tasks", "post_processing", "--run-dir", run_dir]
    if mode == "ref":
        rcs = {"ref": main_py(pp, "postproc", logs).wait()}
    elif mode == "seq":
        rcs = {}
        for i in range(1, N_JOBS + 1):
            p = main_py(pp + ["--batch-job-index", str(i), "--total-batch-jobs", str(N_JOBS)], f"postproc_{i}", logs)
            rcs[i] = p.wait()
    elif mode == "par":
        # PBPP_STAGGER (seconds between job starts) imitates PBS starting jobs at different times
        stagger = float(os.environ.get("PBPP_STAGGER", "0"))
        procs = {}
        for i in range(1, N_JOBS + 1):
            procs[i] = main_py(pp + ["--batch-job-index", str(i), "--total-batch-jobs", str(N_JOBS)], f"postproc_{i}", logs)
            time.sleep(stagger)
        rcs = {i: p.wait() for i, p in procs.items()}
    elif mode in ("b1fix", "o1"):
        proto = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "prototype_o1.py")]
        im, out = os.path.join(run_dir, "im_arrays"), os.path.join(run_dir, "im_arrays_processed")

        def sub(args, stem):
            with open(f"{logs}/{stem}.out", "w") as o, open(f"{logs}/{stem}.err", "w") as e:
                return subprocess.Popen(proto + args, cwd=REPO, stdout=o, stderr=e)

        if mode == "b1fix":
            rcs = {"prune_global": sub(["prune_global", im, str(min_events)], "prune_global").wait()}
            procs = {i: sub(["b1fix", im, out, str(i)], f"postproc_{i}") for i in range(1, N_JOBS + 1)}
        else:
            cuts = os.path.join(run_dir, "o1_cuts.json")
            rcs = {"scan": sub(["scan", im, cuts, str(min_events)], "scan").wait()}
            procs = {i: sub(["apply", im, out, cuts, str(i)], f"postproc_{i}") for i in range(1, N_JOBS + 1)}
        rcs.update({i: p.wait() for i, p in procs.items()})
    else:
        raise SystemExit(f"unknown mode {mode}")
    status["postproc_rc"] = rcs
    status["postproc_sec"] = round(time.time() - t0, 1)

    # Histogram stage + merge, once per exclude_outliers setting.
    status["hist"] = {}
    for excl in (() if pp_only else (False, True)):
        hdir = os.path.join(run_dir, f"hist_excl{int(excl)}")
        os.makedirs(os.path.join(hdir, "logs"))
        shutil.copytree(os.path.join(run_dir, "im_arrays_processed"), os.path.join(hdir, "im_arrays_processed"))
        hcfg = os.path.join(hdir, "config_hist.yaml")
        write_config(hcfg, hdir, min_events, exclude_outliers=excl)
        hlogs = os.path.join(hdir, "logs")

        def hist_job(i):
            return main_py(["--config", hcfg, "--tasks", "histogram_creation", "--batch-job-index", str(i),
                            "--total-batch-jobs", str(N_JOBS), "--run-dir", hdir], f"hist_{i}", hlogs).wait()

        with ThreadPoolExecutor(max_workers=10) as ex:
            hrcs = dict(zip(range(1, N_JOBS + 1), ex.map(hist_job, range(1, N_JOBS + 1))))
        mrc = main_py(["--config", hcfg, "--merge-only", "--run-dir", hdir], "merge", hlogs).wait()
        merged = os.path.join(hdir, "histograms", HIST_NAME)
        status["hist"][f"excl{int(excl)}"] = {
            "hist_rc": hrcs, "merge_rc": mrc, "merged": merged if os.path.exists(merged) else None,
        }
    status["total_sec"] = round(time.time() - t0, 1)
    with open(os.path.join(run_dir, "status.json"), "w") as fh:
        json.dump(status, fh, indent=1)
    return status


if __name__ == "__main__":
    w, ds, me, mode, tag = sys.argv[1:6]
    s = run(w, ds, int(me), mode, tag, pp_only=len(sys.argv) > 6 and sys.argv[6] == "pp_only")
    bad = {k: v for k, v in s["postproc_rc"].items() if v != 0}
    print(json.dumps({"run": os.path.basename(s["run_dir"]), "postproc_failed": bad,
                      "merged": {k: bool(v["merged"]) for k, v in s["hist"].items()},
                      "hist_failed": {k: [i for i, r in v["hist_rc"].items() if r] for k, v in s["hist"].items()},
                      "merge_rc": {k: v["merge_rc"] for k, v in s["hist"].items()},
                      "sec": s["total_sec"]}))
