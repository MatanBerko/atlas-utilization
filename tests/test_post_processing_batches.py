"""
Batch post-processing (post_processing_scan + per-batch jobs) must give
exactly what one post-processing job gives. Synthetic shards only.

Run:  python -m pytest tests/test_post_processing_batches.py
The full end-to-end matrix (main.py, histograms, merge) is
tests/run_batch_postproc_matrix.py; the last test here runs a reduced set.
"""
import hashlib
import inspect
import json
import logging
import os
import shutil
import sqlite3

import numpy as np
import pytest

import batch_postproc_harness as harness
import services.pipelines.post_processing_pipeline as ppp
from services.pipelines.im_pipeline import MC_WEIGHT_SUFFIX
from services.storage.sqlite_shards import (
    SqliteArrayShardWriter,
    final_states_below_min_events,
    prune_final_states_below_min_events,
    signature_entry_counts,
)

LOG = logging.getLogger("test_post_processing_batches")


def _config(input_dir, run_dir, min_events, batch_idx=None):
    return {
        "input_dir": input_dir,
        "output_dir": os.path.join(run_dir, "im_arrays_processed"),
        "cuts_path": os.path.join(run_dir, ppp.CUTS_FILENAME),
        "peak_detection_bin_width_gev": 10.0,
        "z_peak_cutoff": 110.0,
        "max_mass_cutoff": 10000.0,
        "batch_job_index": batch_idx,
        "min_events_per_fs": min_events,
    }


def _digest(folder):
    """Content hash of every shard (SQLite's empty -wal/-shm side files left by readers are not shards)."""
    return {f: hashlib.sha256(open(os.path.join(folder, f), "rb").read()).hexdigest()
            for f in sorted(os.listdir(folder)) if f.endswith(".sqlite")}


def _single_job(shards_dir, run_dir, min_events):
    """The unchanged single job (it prunes, so it gets its own copy of the shards)."""
    im_dir = os.path.join(run_dir, "im_arrays")
    shutil.copytree(shards_dir, im_dir)
    cfg = _config(im_dir, run_dir, min_events)
    os.makedirs(cfg["output_dir"])
    ppp._process_im_sqlite(cfg, sorted(os.listdir(im_dir)), LOG)
    return harness.load_processed(cfg["output_dir"])


def _scan_and_batches(shards_dir, run_dir, min_events, n_batches, read_only=True):
    """Scan + one job per batch, on a read-only copy of the shards; checks nothing was written."""
    im_dir = os.path.join(run_dir, "im_arrays")
    shutil.copytree(shards_dir, im_dir)
    before = _digest(im_dir)
    if read_only:
        for f in os.listdir(im_dir):
            os.chmod(os.path.join(im_dir, f), 0o444)
        os.chmod(im_dir, 0o555)
    try:
        cfg = _config(im_dir, run_dir, min_events)
        ppp.scan_post_processing_cuts(cfg)
        files = sorted(os.listdir(im_dir))
        for i in range(1, n_batches + 1):
            ppp._process_im_sqlite(_config(im_dir, run_dir, min_events, batch_idx=i), files, LOG)
    finally:
        os.chmod(im_dir, 0o755)
    assert _digest(im_dir) == before, "batch mode changed the mass-calculation shards"
    return harness.load_processed(cfg["output_dir"])


@pytest.fixture(scope="session")
def shards(tmp_path_factory):
    """Synthetic shards per number of batches, built once."""
    cache = {}

    def get(n_batches):
        if n_batches not in cache:
            cache[n_batches] = harness.make_shards(str(tmp_path_factory.mktemp(f"shards{n_batches}")), n_batches)
        return cache[n_batches]

    return get


# --------------------------------------------------------------------------- #
# T1: exact shard selection
# --------------------------------------------------------------------------- #
def test_each_batch_selects_exactly_its_own_shard():
    names = [f"im_batch_{i}.sqlite" for i in range(1, 121)] + ["processed_batch_1.sqlite", "im_batch_x.sqlite"]
    rng = np.random.default_rng(1)
    rng.shuffle(names)
    for i in range(1, 121):
        assert ppp._select_batch_shard(names, i) == f"im_batch_{i}.sqlite"


def test_missing_or_ambiguous_shard_fails_loudly(tmp_path):
    names = [f"im_batch_{i}.sqlite" for i in (1, 2, 10, 20, 100)]
    with pytest.raises(ValueError, match="expected exactly one im_batch_3.sqlite"):
        ppp._select_batch_shard(names, 3)
    with pytest.raises(ValueError, match="expected exactly one im_batch_1.sqlite"):
        ppp._select_batch_shard(names + ["im_batch_01.sqlite"], 1)

    im_dir = tmp_path / "im_arrays"
    for i in (1, 2):
        SqliteArrayShardWriter(str(im_dir / f"im_batch_{i}.sqlite")).close()
    cfg = _config(str(im_dir), str(tmp_path), 0, batch_idx=3)
    with pytest.raises(ValueError, match="im_batch_3.sqlite"):
        ppp.process_im_arrays(cfg)


# --------------------------------------------------------------------------- #
# T2 (processed level) + T4: N batches == 1 job, shards never written
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("n_batches", [3, 7, 20, 25])
@pytest.mark.parametrize("min_events", [10, 100])
@pytest.mark.parametrize("kind", ["data", "mc"])
def test_batches_equal_single_job(shards, tmp_path, kind, min_events, n_batches):
    shards_dir = os.path.join(shards(n_batches), kind)
    single = _single_job(shards_dir, str(tmp_path / "single"), min_events)
    batches = _scan_and_batches(shards_dir, str(tmp_path / "batches"), min_events, n_batches)
    result = harness.compare_processed(single, batches)
    assert result["identical"], result
    assert result["n_signatures"] > 0


# --------------------------------------------------------------------------- #
# T5: a write lock on a shard does not stop the scan or the batch jobs
# --------------------------------------------------------------------------- #
def test_write_lock_on_a_shard_does_not_block(shards, tmp_path):
    shards_dir = os.path.join(shards(20), "data")
    run_dir = tmp_path / "locked"
    im_dir = run_dir / "im_arrays"
    shutil.copytree(shards_dir, im_dir)
    holder = sqlite3.connect(str(im_dir / "im_batch_5.sqlite"), isolation_level=None)
    holder.execute("BEGIN IMMEDIATE")
    try:
        cfg = _config(str(im_dir), str(run_dir), 100)
        ppp.scan_post_processing_cuts(cfg)
        files = sorted(os.listdir(im_dir))
        for i in range(1, 21):
            ppp._process_im_sqlite(_config(str(im_dir), str(run_dir), 100, batch_idx=i), files, LOG)
    finally:
        holder.execute("COMMIT")
        holder.close()
    single = _single_job(shards_dir, str(tmp_path / "single"), 100)
    assert harness.compare_processed(single, harness.load_processed(cfg["output_dir"]))["identical"]


# --------------------------------------------------------------------------- #
# T7: missing or mismatched cuts file
# --------------------------------------------------------------------------- #
def _scanned_run(shards_dir, run_dir, min_events=100):
    im_dir = os.path.join(run_dir, "im_arrays")
    shutil.copytree(shards_dir, im_dir)
    ppp.scan_post_processing_cuts(_config(im_dir, run_dir, min_events))
    return im_dir


def test_batch_job_without_cuts_file_fails(shards, tmp_path):
    im_dir = os.path.join(str(tmp_path), "im_arrays")
    shutil.copytree(os.path.join(shards(3), "data"), im_dir)
    with pytest.raises(FileNotFoundError, match="post_processing_scan"):
        ppp._process_im_sqlite(_config(im_dir, str(tmp_path), 100, batch_idx=1), sorted(os.listdir(im_dir)), LOG)
    assert not os.path.exists(os.path.join(str(tmp_path), "im_arrays_processed", "processed_batch_1.sqlite"))


@pytest.mark.parametrize("key, value", [
    ("min_events_per_fs", 10),
    ("peak_detection_bin_width_gev", 5.0),
    ("z_peak_cutoff", 100.0),
    ("max_mass_cutoff", 8000.0),
])
def test_batch_job_with_other_config_fails(shards, tmp_path, key, value):
    im_dir = _scanned_run(os.path.join(shards(3), "data"), str(tmp_path))
    cfg = _config(im_dir, str(tmp_path), 100, batch_idx=1)
    cfg[key] = value
    with pytest.raises(ValueError, match="rerun post_processing_scan with the same config"):
        ppp._process_im_sqlite(cfg, sorted(os.listdir(im_dir)), LOG)


def test_batch_job_with_stale_or_old_cuts_file_fails(shards, tmp_path):
    im_dir = _scanned_run(os.path.join(shards(3), "data"), str(tmp_path))
    cfg = _config(im_dir, str(tmp_path), 100, batch_idx=2)
    files = sorted(os.listdir(im_dir))

    writer = SqliteArrayShardWriter(os.path.join(im_dir, "im_batch_2.sqlite"))
    writer.append_array("late_FS_0e_2m_0j_0b_IM_m0m1", np.array([500.0]))
    writer.close()
    with pytest.raises(ValueError, match="im_batch_2.sqlite has .* entries but the scan"):
        ppp._process_im_sqlite(cfg, files, LOG)

    with open(cfg["cuts_path"]) as fh:
        doc = json.load(fh)
    doc["format_version"] = ppp.CUTS_FORMAT_VERSION + 1
    with open(cfg["cuts_path"], "w") as fh:
        json.dump(doc, fh)
    with pytest.raises(ValueError, match="format version"):
        ppp._process_im_sqlite(_config(im_dir, str(tmp_path), 100, batch_idx=1), files, LOG)


def test_scan_rejects_unexpected_sqlite_files(shards, tmp_path):
    im_dir = os.path.join(str(tmp_path), "im_arrays")
    shutil.copytree(os.path.join(shards(3), "data"), im_dir)
    SqliteArrayShardWriter(os.path.join(im_dir, "extra.sqlite")).close()
    with pytest.raises(ValueError, match="extra.sqlite"):
        ppp.scan_post_processing_cuts(_config(im_dir, str(tmp_path), 100))


# --------------------------------------------------------------------------- #
# Single-job prune: unchanged behaviour, and the read-only count agrees
# --------------------------------------------------------------------------- #
def test_prune_and_read_only_count_agree(shards, tmp_path):
    im_dir = os.path.join(str(tmp_path), "im_arrays")
    shutil.copytree(os.path.join(shards(20), "mc"), im_dir)
    paths = [os.path.join(im_dir, f) for f in sorted(os.listdir(im_dir))]
    before = _digest(im_dir)
    listed = final_states_below_min_events(paths, 100)
    assert _digest(im_dir) == before
    assert listed == ["_FS_0e_1m_3j_0b", "_FS_0e_3m_0j_0b", "_FS_1e_2m_0j_0b"]
    assert prune_final_states_below_min_events(paths, 100) == listed
    left = {s for p in paths for s in signature_entry_counts(p)}
    assert left and not any(fs in s for s in left for fs in listed)


# --------------------------------------------------------------------------- #
# T6: edge cases and fuzz, against the single job
# --------------------------------------------------------------------------- #
def _edge_cases(rng, n_batches):
    """name -> (final state, IM, {batch: masses}, {batch: weights} or None)"""
    cases = {}
    cases["all_same_on_edge"] = ("0e_0m_2j_0b", "j0j1", {3: np.full(150, 500.0)}, None)
    cases["max_exactly_on_edge"] = ("0e_0m_3j_0b", "j0j2", {
        b: np.r_[rng.uniform(200, 399.9, 8), 400.0] for b in range(1, n_batches + 1)}, None)
    cases["value_at_10000"] = ("0e_0m_4j_0b", "j1j2", {
        b: np.r_[rng.uniform(9000, 9999, 6), 10000.0, 10000.5] for b in range(1, n_batches + 1)}, None)
    near = np.array([109.99999999999999, 110.0, 110.00000000000001,
                     119.99999999999999, 120.0, 129.99999999999997])
    cases["near_edges_dilepton"] = ("0e_2m_1j_0b", "m0m1", {
        b: np.r_[near, rng.uniform(110, 300, 5)] for b in range(1, n_batches + 1)}, None)
    cases["near_edges_other"] = ("1e_1m_0j_0b", "e0m0", {
        b: np.r_[near, rng.uniform(100, 300, 5)] for b in range(1, n_batches + 1)}, None)
    cases["single_bin_then_gap"] = ("0e_1m_1j_0b", "m0j0", {
        b: np.r_[np.full(10, 305.0), [905.0]] for b in range(1, n_batches + 1)}, None)
    tie_m = {b: np.array([305.0, 505.0, 705.0]) if b <= 2 else rng.uniform(300, 800, 5)
             for b in range(1, n_batches + 1)}
    tie_w = {b: np.full(3, 0.37) if b <= 2 else np.full(5, 0.0001) for b in range(1, n_batches + 1)}
    cases["weighted_exact_tie"] = ("2e_0m_1j_0b", "e0j0", tie_m, tie_w)
    cases["weighted_all_negative"] = ("2e_0m_2j_0b", "e0j1", {
        b: rng.uniform(200, 600, 6) for b in range(1, n_batches + 1)}, {
        b: -np.abs(rng.normal(0.1, 0.02, 6)) for b in range(1, n_batches + 1)})
    used = {(fs, im) for fs, im, _m, _w in cases.values()}
    for k in range(200):
        fs = f"{k % 7}e_{(k // 7) % 5}m_{k % 4}j_{(k // 3) % 3}b"
        im = ["e0m0", "e0e1", "m0m1", "j0j1", "e0j0", "m0b0"][k % 6]
        if (fs, im) in used:
            continue
        used.add((fs, im))
        batches = rng.choice(np.arange(1, n_batches + 1), size=rng.integers(1, n_batches + 1), replace=False)
        per = {int(b): np.round(rng.gamma(1.5, 150.0, rng.integers(1, 12)) + 20.0, rng.integers(0, 3))
               for b in batches}
        weights = {b: rng.normal(0.05, 0.05, len(v)) for b, v in per.items()} if k % 2 else None
        cases[f"fuzz_{k:03d}"] = (fs, im, per, weights)
    return cases


@pytest.mark.parametrize("kind", ["data", "mc"])
def test_edge_cases_match_single_job(tmp_path, kind):
    n_batches = 20
    cases = _edge_cases(np.random.default_rng(42), n_batches)
    shards_dir = tmp_path / "shards"
    writers = {b: SqliteArrayShardWriter(str(shards_dir / f"im_batch_{b}.sqlite")) for b in range(1, n_batches + 1)}
    for fs, im, per_batch, weights in cases.values():
        for b, masses in per_batch.items():
            writers[b].record_final_state_count(fs, 200)
            sig = f"edge_b{b:02d}_FS_{fs}_IM_{im}"
            rows = {sig: np.asarray(masses, dtype=np.float64)}
            if kind == "mc":
                w = weights[b] if weights is not None else np.ones(len(masses))
                rows[sig + MC_WEIGHT_SUFFIX] = np.asarray(w, dtype=np.float64)
            writers[b].append_many(rows)
    for writer in writers.values():
        writer.close()

    single = _single_job(str(shards_dir), str(tmp_path / "single"), 100)
    batches = _scan_and_batches(str(shards_dir), str(tmp_path / "batches"), 100, n_batches)
    result = harness.compare_processed(single, batches)
    assert result["identical"], result
    assert result["n_signatures"] > 200


# --------------------------------------------------------------------------- #
# T8: the helpers CMS imports keep their names and signatures
# --------------------------------------------------------------------------- #
CMS_IMPORT_SIGNATURES_0F4C614 = {
    "_aligned_bin_edges": "(im_array: numpy.ndarray, bin_width: float) -> numpy.ndarray",
    "_dilepton_flavor": "(signature: str) -> bool",
    "_find_rightmost_highest_peak": "(im_array: numpy.ndarray, bin_width: float, logger: logging.Logger, "
                                    "weights: Optional[numpy.ndarray] = None) -> Optional[float]",
    "_apply_z_peak_cut": "(arr: numpy.ndarray, signature: str, z_peak_cutoff: float, "
                         "logger: logging.Logger) -> numpy.ndarray",
    "_split_by_first_empty_bin": "(im_array: numpy.ndarray, bin_width: float, logger: logging.Logger) "
                                 "-> Tuple[numpy.ndarray, numpy.ndarray]",
}


def test_cms_imported_helpers_unchanged():
    current = {name: str(inspect.signature(getattr(ppp, name))) for name in CMS_IMPORT_SIGNATURES_0F4C614}
    assert current == CMS_IMPORT_SIGNATURES_0F4C614


# --------------------------------------------------------------------------- #
# T2 end to end (main.py, histograms, merge), reduced set
# --------------------------------------------------------------------------- #
def test_end_to_end_reduced_matrix(tmp_path):
    pytest.importorskip("uproot")
    pytest.importorskip("ROOT")
    if shutil.which("hadd") is None:
        pytest.skip("hadd not on PATH")
    import run_batch_postproc_matrix as matrix

    rows = matrix.run_matrix(str(tmp_path), matrix.REDUCED_SET)
    failed = [row for row in rows if not row["pass"]]
    assert not failed, json.dumps(failed, indent=1)
