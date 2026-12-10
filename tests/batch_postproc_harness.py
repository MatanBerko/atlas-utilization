"""
Helpers for the batch post-processing tests (synthetic data only).

- make_shards: mass-calculation shards im_batch_{1..N}.sqlite written with
  the repo's SqliteArrayShardWriter, in the layout a distributed
  mass-calculation run leaves behind (fixed seed, data and MC).
- run_chain: runs main.py the way submit_data.sh does (post-processing,
  histogram array, merge) on a copy of the shards.
- load_processed / compare_processed: processed (mass, weight) values, exact.
- read_hists / compare_hists: merged histogram contents.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import yaml

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from services.pipelines.im_pipeline import MC_WEIGHT_SUFFIX  # noqa: E402
from services.storage.sqlite_shards import (  # noqa: E402
    SqliteArrayShardWriter,
    iter_arrays_for_signature_readonly,
    signature_entry_counts,
)

FILES_PER_BATCH = 3
SEED = 20261207
HIST_NAME = "synthetic_bumpnet.root"


def _z_dimuon(rng, n):
    """Z peak plus a falling Drell-Yan tail (the Z cut at 110 GeV removes the peak)."""
    n_z = int(0.7 * n)
    z = 91.19 + 2.5 * rng.standard_cauchy(n_z)
    dy = 60.0 + rng.exponential(80.0, n - n_z)
    out = np.concatenate([z, dy])
    return out[(out > 20) & (out < 3000)]


def _emu(rng, n):
    return 15.0 + rng.gamma(3.0, 40.0, n)


def _sparse(rng, n):
    return np.exp(rng.normal(np.log(900.0), 0.6, n))


def _gap_above_peak(rng, n):
    """Body 150-400 GeV, nothing in 400-850 GeV, a 5% cluster at 880-950 GeV."""
    n_far = max(1, n // 20)
    body = np.minimum(150.0 + rng.gamma(2.0, 30.0, n - n_far), 399.0)
    return np.concatenate([body, rng.uniform(880.0, 950.0, n_far)])


def _two_peaks(rng, n):
    """Two narrow peaks of equal expected height at ~305 and ~505 GeV on a flat floor."""
    n_floor = n // 5
    n_peak = (n - n_floor) // 2
    a = rng.uniform(300.0, 310.0, n_peak)
    b = rng.uniform(500.0, 510.0, n - n_floor - n_peak)
    return np.concatenate([a, b, rng.uniform(250.0, 700.0, n_floor)])


def _generic(rng, n):
    return 200.0 + rng.gamma(2.0, 100.0, n)


# name -> (final state, IM combinations, generator, events per batch)
# events per batch: an int (the same in every batch) or a {batch: n} dict.
SIGNATURES = {
    "Z_dimuon": ("0e_2m_0j_0b", ["m0m1"], _z_dimuon, 1500),
    "emu": ("1e_1m_1j_0b", ["e0m0", "e0m0j0"], _emu, 800),
    "gap_above_peak": ("0e_1m_2j_0b", ["m0j0"], _gap_above_peak, 1000),
    "two_peaks": ("0e_0m_4j_0b", ["j0j1"], _two_peaks, 400),
    "sparse_15_per_batch": ("1e_0m_3j_0b", ["e0j0j1j2"], _sparse, 15),
    "sparse_8_per_batch": ("3e_0m_0j_0b", ["e0e1", "e0e2"], _sparse, 8),
    "only_batch13_150": ("2e_0m_2j_0b", ["e0e1j0"], _generic, {13: 150}),
    "only_batch7_60": ("0e_3m_0j_0b", ["m0m1m2"], _generic, {7: 60}),
    "only_batch3_7": ("1e_2m_0j_0b", ["e0m0m1"], _generic, {3: 7}),
    "total95_5_per_batch": ("0e_1m_3j_0b", ["m0j0j1"], _generic, {b: 5 for b in range(1, 20)}),
}


def _split(n, parts, rng):
    """Split n events over the parsed files of one batch."""
    if n == 0:
        return [0] * parts
    cuts = np.sort(rng.integers(0, n + 1, parts - 1))
    return list(np.diff(np.concatenate([[0], cuts, [n]])).astype(int))


def make_shards(out_dir, n_batches=20, kinds=("data", "mc")):
    """Write out_dir/<kind>/im_batch_{1..n_batches}.sqlite; MC adds _mcw weights (~12% negative)."""
    rng = np.random.default_rng(SEED)
    plan = []
    for b in range(1, n_batches + 1):
        for fs, ims, gen, per_batch in SIGNATURES.values():
            n_b = per_batch if isinstance(per_batch, int) else per_batch.get(b, 0)
            for f, n_f in enumerate(_split(n_b, FILES_PER_BATCH, rng), start=1):
                if n_f == 0:
                    continue
                masses, weights = {}, {}
                for im in ims:
                    m = gen(rng, n_f)
                    w = rng.normal(0.02, 0.004, len(m))
                    w[rng.random(len(m)) < 0.12] *= -1.0
                    masses[im], weights[im] = m.astype(np.float64), w.astype(np.float64)
                plan.append((b, f"data_synth_b{b:02d}_f{f}", n_f, fs, ims, masses, weights))
    for kind in kinds:
        os.makedirs(os.path.join(out_dir, kind), exist_ok=True)
        for b in range(1, n_batches + 1):
            path = os.path.join(out_dir, kind, f"im_batch_{b}.sqlite")
            if os.path.exists(path):
                os.remove(path)
            writer = SqliteArrayShardWriter(path)
            for pb, prefix, n_f, fs, ims, masses, weights in plan:
                if pb != b:
                    continue
                writer.record_final_state_count(fs, n_f)
                rows = {}
                for im in ims:
                    sig = f"{prefix}_FS_{fs}_IM_{im}"
                    rows[sig] = masses[im]
                    if kind == "mc":
                        rows[sig + MC_WEIGHT_SUFFIX] = weights[im]
                writer.append_many(rows)
            writer.close()
    return out_dir


# --------------------------------------------------------------------------- #
# main.py driver
# --------------------------------------------------------------------------- #
def write_config(path, run_dir, min_events, exclude_outliers, repo=REPO):
    with open(os.path.join(repo, "config.yaml")) as fh:
        cfg = yaml.safe_load(fh)
    cfg["run_metadata"]["base_output_dir"] = run_dir
    cfg["mass_calculation_task_config"]["min_events_per_fs"] = int(min_events)
    cfg["histogram_creation_task_config"]["exclude_outliers"] = bool(exclude_outliers)
    cfg["histogram_creation_task_config"]["output_filename"] = HIST_NAME
    with open(path, "w") as fh:
        yaml.safe_dump(cfg, fh, sort_keys=False)


def _main_py(args, log_stem, log_dir, repo, env):
    cmd = [sys.executable, "-u", "main.py", *args]
    with open(os.path.join(log_dir, f"{log_stem}.out"), "w") as out, \
            open(os.path.join(log_dir, f"{log_stem}.err"), "w") as err:
        return subprocess.Popen(cmd, cwd=repo, stdout=out, stderr=err, env=env)


def run_chain(shards_dir, run_dir, mode, n_jobs, min_events, excludes=(False, True), parallel=True,
              scan=True, repo=REPO, env=None, hist_workers=10, read_only_inputs=False, on_ready=None):
    """
    Run post-processing, the histogram array and the merge through main.py.

    mode "single": one post-processing job without --batch-job-index (as submit_mc.sh).
    mode "batch":  [one post_processing_scan job, then] n_jobs post-processing jobs
                   with --batch-job-index i (as submit_data.sh), in parallel or one by one.
    The histogram array (n_jobs jobs) and the merge run once per exclude_outliers
    setting, each on its own copy of im_arrays_processed. on_ready(im_dir) is
    called after the shards are copied, before the first job. Returns a status dict.
    """
    env = dict(os.environ if env is None else env)
    if os.path.exists(run_dir):
        shutil.rmtree(run_dir)
    logs = os.path.join(run_dir, "logs")
    os.makedirs(logs)
    im_dir = os.path.join(run_dir, "im_arrays")
    shutil.copytree(shards_dir, im_dir)
    if read_only_inputs:
        for f in os.listdir(im_dir):
            os.chmod(os.path.join(im_dir, f), 0o444)
        os.chmod(im_dir, 0o555)
    cfg = os.path.join(run_dir, "config_pp.yaml")
    write_config(cfg, run_dir, min_events, exclude_outliers=False, repo=repo)
    status = {"mode": mode, "n_jobs": n_jobs, "min_events": min_events, "parallel": parallel, "scan": scan}

    if on_ready is not None:
        on_ready(im_dir)
    t0 = time.time()
    pp = ["--config", cfg, "--run-dir", run_dir]
    rcs = {}
    try:
        if mode == "single":
            rcs["single"] = _main_py(pp + ["--tasks", "post_processing"], "postproc", logs, repo, env).wait()
        else:
            if scan:
                rcs["scan"] = _main_py(pp + ["--tasks", "post_processing_scan"], "scan", logs, repo, env).wait()
            batch = ["--tasks", "post_processing", "--total-batch-jobs", str(n_jobs)]
            procs = {}
            for i in range(1, n_jobs + 1):
                p = _main_py(pp + batch + ["--batch-job-index", str(i)], f"postproc_{i}", logs, repo, env)
                if parallel:
                    procs[i] = p
                else:
                    rcs[i] = p.wait()
            rcs.update({i: p.wait() for i, p in procs.items()})
    finally:
        if read_only_inputs:
            os.chmod(im_dir, 0o755)
    status["postproc_rc"] = {str(k): v for k, v in rcs.items()}
    status["postproc_sec"] = round(time.time() - t0, 1)

    status["hist"] = {}
    for excl in excludes:
        hdir = os.path.join(run_dir, f"hist_excl{int(excl)}")
        hlogs = os.path.join(hdir, "logs")
        os.makedirs(hlogs)
        shutil.copytree(os.path.join(run_dir, "im_arrays_processed"), os.path.join(hdir, "im_arrays_processed"))
        hcfg = os.path.join(hdir, "config_hist.yaml")
        write_config(hcfg, hdir, min_events, exclude_outliers=excl, repo=repo)

        def hist_job(i):
            return _main_py(["--config", hcfg, "--tasks", "histogram_creation", "--batch-job-index", str(i),
                             "--total-batch-jobs", str(n_jobs), "--run-dir", hdir], f"hist_{i}", hlogs,
                            repo, env).wait()

        with ThreadPoolExecutor(max_workers=hist_workers) as ex:
            hrcs = dict(zip(range(1, n_jobs + 1), ex.map(hist_job, range(1, n_jobs + 1))))
        mrc = _main_py(["--config", hcfg, "--merge-only", "--run-dir", hdir], "merge", hlogs, repo, env).wait()
        merged = os.path.join(hdir, "histograms", HIST_NAME)
        status["hist"][f"excl{int(excl)}"] = {
            "hist_rc": {str(k): v for k, v in hrcs.items()}, "merge_rc": mrc,
            "merged": merged if os.path.exists(merged) else None,
        }
    status["total_sec"] = round(time.time() - t0, 1)
    with open(os.path.join(run_dir, "status.json"), "w") as fh:
        json.dump(status, fh, indent=1)
    return status


# --------------------------------------------------------------------------- #
# comparisons
# --------------------------------------------------------------------------- #
def load_processed(processed_dir):
    """{signature: (sorted masses, weights)} over all processed_batch_*.sqlite in a folder."""
    out = {}
    for path in sorted(glob.glob(os.path.join(processed_dir, "processed_batch_*.sqlite"))):
        for sig in signature_entry_counts(path):
            if sig.endswith(MC_WEIGHT_SUFFIX):
                continue
            m = np.concatenate(list(iter_arrays_for_signature_readonly(path, sig)))
            ws = list(iter_arrays_for_signature_readonly(path, sig + MC_WEIGHT_SUFFIX))
            w = np.concatenate(ws) if ws else np.full(len(m), np.nan)
            pm, pw = out.get(sig, (np.zeros(0), np.zeros(0)))
            out[sig] = (np.concatenate([pm, m]), np.concatenate([pw, w]))
    for sig, (m, w) in out.items():
        order = np.lexsort((w, m))
        out[sig] = (m[order], w[order])
    return out


def compare_processed(ref, run):
    """Exact comparison of two load_processed results."""
    different = sorted(
        sig for sig in set(ref) & set(run)
        if not (np.array_equal(ref[sig][0], run[sig][0])
                and np.array_equal(ref[sig][1], run[sig][1], equal_nan=True))
    )
    return {
        "only_in_reference": sorted(set(ref) - set(run)),
        "only_in_run": sorted(set(run) - set(ref)),
        "different": different,
        "n_signatures": len(ref),
        "identical": set(ref) == set(run) and not different,
    }


def read_hists(path):
    """{histogram name: (values, variances)} of a ROOT file, via uproot."""
    import uproot

    out = {}
    with uproot.open(path) as f:
        for key, cls in f.classnames().items():
            if cls.startswith("TH1"):
                h = f[key]
                out[key.split(";")[0]] = (np.asarray(h.values(flow=True), dtype=np.float64),
                                          np.asarray(h.variances(flow=True), dtype=np.float64))
    return out


def compare_hists(ref, run):
    """Histogram list, bit-identical count and the largest relative bin difference."""
    common = sorted(set(ref) & set(run))
    max_rel = 0.0
    n_identical = 0
    for name in common:
        (rv, rvar), (v, var) = ref[name], run[name]
        if rv.shape != v.shape:
            max_rel = float("inf")
            continue
        if np.array_equal(rv, v) and np.array_equal(rvar, var):
            n_identical += 1
            continue
        for a, b in ((rv, v), (rvar, var)):
            diff = np.abs(a - b)
            changed = diff > 0
            if changed.any():
                max_rel = max(max_rel, float(np.max(diff[changed] / np.maximum(np.abs(a[changed]), 1e-300))))
    return {
        "same_list": set(ref) == set(run),
        "only_in_reference": sorted(set(ref) - set(run)),
        "only_in_run": sorted(set(run) - set(ref)),
        "n_histograms": len(ref),
        "n_bit_identical": n_identical,
        "max_rel_diff": max_rel,
        "totals_ref": {n: float(ref[n][0][1:-1].sum()) for n in ref},
        "totals_run": {n: float(run[n][0][1:-1].sum()) for n in run},
    }
