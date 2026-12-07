"""
Edge cases + fuzz: PROTOTYPE O1 (scan + 20 x apply) against the UNMODIFIED
single-job _process_im_sqlite, compared exactly (sorted mass/weight values per
processed signature). Synthetic shards are built in a temp folder.

Usage:  python test_prototype_edges.py WORK OUT_JSON
"""
import json
import logging
import os
import shutil
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

import prototype_o1 as proto  # noqa: E402
import services.pipelines.post_processing_pipeline as ppp  # noqa: E402
from compare_processed import compare, load  # noqa: E402
from services.pipelines.im_pipeline import MC_WEIGHT_SUFFIX  # noqa: E402
from services.storage.sqlite_shards import SqliteArrayShardWriter  # noqa: E402

LOG = logging.getLogger("edges")
NB = 20


def case_arrays(rng):
    """name -> (fs, im, {batch: masses}, {batch: weights or None})"""
    cases = {}

    def add(name, fs, im, per_batch, weights=None):
        cases[name] = (fs, im, per_batch, weights)

    add("all_same_on_edge", "0e_0m_2j_0b", "j0j1", {3: np.full(150, 500.0)})
    add("max_exactly_on_edge", "0e_0m_3j_0b", "j0j2", {b: np.r_[rng.uniform(200, 399.9, 8), 400.0] for b in range(1, NB + 1)})
    add("value_at_10000", "0e_0m_4j_0b", "j1j2", {b: np.r_[rng.uniform(9000, 9999, 6), 10000.0, 10000.5] for b in range(1, NB + 1)})
    near = np.array([109.99999999999999, 110.0, 110.00000000000001, 119.99999999999999, 120.0, 129.99999999999997])
    add("near_edges_dilepton", "0e_2m_1j_0b", "m0m1", {b: np.r_[near, rng.uniform(110, 300, 5)] for b in range(1, NB + 1)})
    add("near_edges_other", "1e_1m_0j_0b", "e0m0", {b: np.r_[near, rng.uniform(100, 300, 5)] for b in range(1, NB + 1)})
    add("single_bin_then_gap", "0e_1m_1j_0b", "m0j0", {b: np.r_[np.full(10, 305.0), [905.0]] for b in range(1, NB + 1)})
    w_tie = {b: None for b in range(1, NB + 1)}
    m_tie = {}
    for b in range(1, NB + 1):
        m_tie[b] = np.array([305.0, 505.0, 705.0]) if b <= 2 else rng.uniform(300, 800, 5)
        w_tie[b] = np.array([0.37, 0.37, 0.37]) if b <= 2 else np.full(5, 0.0001)
    add("weighted_exact_tie", "2e_0m_1j_0b", "e0j0", m_tie, w_tie)
    add("weighted_all_negative", "2e_0m_2j_0b", "e0j1",
        {b: rng.uniform(200, 600, 6) for b in range(1, NB + 1)}, {b: -np.abs(rng.normal(0.1, 0.02, 6)) for b in range(1, NB + 1)})
    # fuzz: many small keys with sparse batches and random weights
    for k in range(200):
        fs = f"{k % 7}e_{(k // 7) % 5}m_{k % 4}j_{(k // 3) % 3}b"
        im = ["e0m0", "e0e1", "m0m1", "j0j1", "e0j0", "m0b0"][k % 6]
        batches = rng.choice(np.arange(1, NB + 1), size=rng.integers(1, NB + 1), replace=False)
        per = {int(b): np.round(rng.gamma(1.5, 150.0, rng.integers(1, 12)) + 20.0, rng.integers(0, 3)) for b in batches}
        weights = {b: rng.normal(0.05, 0.05, len(v)) for b, v in per.items()} if k % 2 else None
        name = f"fuzz_{k:03d}"
        if any(c[0] == fs and c[1] == im for c in cases.values()):
            continue
        add(name, fs, im, per, weights)
    return cases


def build(in_dir, cases, kind):
    os.makedirs(in_dir)
    writers = {b: SqliteArrayShardWriter(os.path.join(in_dir, f"im_batch_{b}.sqlite")) for b in range(1, NB + 1)}
    for name, (fs, im, per_batch, weights) in cases.items():
        for b, m in per_batch.items():
            w = writers[b]
            w.record_final_state_count(fs, 200)  # always above the threshold here
            sig = f"edge_b{b:02d}_FS_{fs}_IM_{im}"
            rows = {sig: np.asarray(m, dtype=np.float64)}
            if kind == "mc":
                ww = weights[b] if weights is not None else np.ones(len(m))
                rows[sig + MC_WEIGHT_SUFFIX] = np.asarray(ww, dtype=np.float64)
            w.append_many(rows)
    for w in writers.values():
        w.close()


def main(work):
    rng = np.random.default_rng(42)
    cases = case_arrays(rng)
    out = {}
    for kind in ("data", "mc"):
        tmp = tempfile.mkdtemp(prefix=f"edges_{kind}_", dir=work)
        try:
            in_dir = os.path.join(tmp, "im_arrays")
            build(in_dir, cases, kind)
            ref_dir = os.path.join(tmp, "ref")
            cfg = {"input_dir": in_dir, "output_dir": os.path.join(ref_dir, "im_arrays_processed"),
                   "peak_detection_bin_width_gev": 10.0, "z_peak_cutoff": 110.0, "max_mass_cutoff": 10000.0,
                   "batch_job_index": None, "min_events_per_fs": 100}
            os.makedirs(cfg["output_dir"])
            ppp._process_im_sqlite(cfg, sorted(os.listdir(in_dir)), LOG)
            doc = proto.scan(in_dir, 100)
            o1_dir = os.path.join(tmp, "o1")
            for b in range(1, NB + 1):
                proto.apply(in_dir, os.path.join(o1_dir, "im_arrays_processed"), doc, b)
            r = compare(load(ref_dir), load(o1_dir))
            name_of = {f"_FS_{fs}_IM_{im}": n for n, (fs, im, _p, _w) in cases.items()}
            diff_cases = sorted({name_of.get(s.rsplit("_", 1)[0], s) for s in
                                 [*r["different"], *r["only_in_reference"], *r["only_in_run"]]})
            out[kind] = {"n_cases": len(cases), "n_processed_signatures_ref": len(load(ref_dir)),
                         "all_identical": r["all_identical"], "cases_that_differ": diff_cases,
                         "named_edge_cases": {n: doc["cuts"].get(f"_FS_{c[0]}_IM_{c[1]}") for n, c in cases.items()
                                              if not n.startswith("fuzz")}}
        finally:
            shutil.rmtree(tmp)
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    res = main(sys.argv[1])
    with open(sys.argv[2], "w") as fh:
        json.dump(res, fh, indent=1)
    for kind, v in res.items():
        print(kind, "cases:", v["n_cases"], "processed signatures:", v["n_processed_signatures_ref"],
              "all identical:", v["all_identical"], "differ:", v["cases_that_differ"])
