"""
Build synthetic mass-calculation shards im_batch_{1..20}.sqlite.

Written with the repo's own SqliteArrayShardWriter, in the layout a
distributed mass-calculation run (submit_data.sh stage 1) leaves behind:
one shard per batch job, three "parsed files" per batch, one chunk row per
(file, final state, IM combination), and one final_state_counts row per
(file, final state).

Usage:  python make_synthetic_shards.py OUT_DIR
Writes  OUT_DIR/data/im_batch_*.sqlite   (unweighted, like data)
        OUT_DIR/mc/im_batch_*.sqlite     (same events plus _mcw weights,
                                          about 12% negative)
        OUT_DIR/truth.json               (events per final state per batch)

No real data is read. Fixed seed, so every run makes identical shards.
"""
import json
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)

from services.pipelines.im_pipeline import MC_WEIGHT_SUFFIX  # noqa: E402
from services.storage.sqlite_shards import SqliteArrayShardWriter  # noqa: E402

N_BATCHES = 20
FILES_PER_BATCH = 3
SEED = 20261207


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
    body = 150.0 + rng.gamma(2.0, 30.0, n - n_far)
    body = np.minimum(body, 399.0)
    far = rng.uniform(880.0, 950.0, n_far)
    return np.concatenate([body, far])


def _two_peaks(rng, n):
    """Two narrow peaks of equal expected height at ~305 and ~505 GeV on a flat floor."""
    n_floor = n // 5
    n_peak = (n - n_floor) // 2
    a = rng.uniform(300.0, 310.0, n_peak)
    b = rng.uniform(500.0, 510.0, n - n_floor - n_peak)
    floor = rng.uniform(250.0, 700.0, n_floor)
    return np.concatenate([a, b, floor])


def _generic(rng, n):
    return 200.0 + rng.gamma(2.0, 100.0, n)


# name -> (final state, IM combinations, generator, events per batch)
# events per batch: an int (the same in every batch) or a {batch: n} dict.
SIGNATURES = {
    "Z_dimuon": ("0e_2m_0j_0b", ["m0m1"], _z_dimuon, 1500),
    "emu": ("1e_1m_1j_0b", ["e0m0", "e0m0j0"], _emu, 800),
    "gap_above_peak": ("0e_1m_2j_0b", ["m0j0"], _gap_above_peak, 1000),
    "two_peaks": ("0e_0m_4j_0b", ["j0j1"], _two_peaks, 400),
    # total 300 >= 100, but only 15 per batch (< 100, >= 10)
    "sparse_15_per_batch": ("1e_0m_3j_0b", ["e0j0j1j2"], _sparse, 15),
    # total 160 >= 100, but only 8 per batch (< 10)
    "sparse_8_per_batch": ("3e_0m_0j_0b", ["e0e1", "e0e2"], _sparse, 8),
    # the reverse: everything in ONE batch
    "only_batch13_150": ("2e_0m_2j_0b", ["e0e1j0"], _generic, {13: 150}),
    "only_batch7_60": ("0e_3m_0j_0b", ["m0m1m2"], _generic, {7: 60}),
    "only_batch3_7": ("1e_2m_0j_0b", ["e0m0m1"], _generic, {3: 7}),
    # total 95 (< 100, >= 10), 5 in each of 19 batches
    "total95_5_per_batch": ("0e_1m_3j_0b", ["m0j0j1"], _generic, {b: 5 for b in range(1, 20)}),
}


def _split(n, parts, rng):
    """Split n events over the parsed files of one batch."""
    if n == 0:
        return [0] * parts
    cuts = np.sort(rng.integers(0, n + 1, parts - 1))
    return list(np.diff(np.concatenate([[0], cuts, [n]])).astype(int))


def build(out_dir):
    rng = np.random.default_rng(SEED)
    truth = {"seed": SEED, "n_batches": N_BATCHES, "signatures": {}}
    # One draw per (batch, file, final state); data and MC get the same masses.
    plan = []  # (batch, prefix, name, fs, ims, masses_by_im, weights_by_im)
    for b in range(1, N_BATCHES + 1):
        for name, (fs, ims, gen, per_batch) in SIGNATURES.items():
            n_b = per_batch if isinstance(per_batch, int) else per_batch.get(b, 0)
            truth["signatures"].setdefault(name, {"final_state": fs, "ims": ims, "per_batch": {}})
            truth["signatures"][name]["per_batch"][b] = n_b
            for f, n_f in enumerate(_split(n_b, FILES_PER_BATCH, rng), start=1):
                if n_f == 0:
                    continue
                prefix = f"data_synth_b{b:02d}_f{f}"
                masses, weights = {}, {}
                for im in ims:
                    m = gen(rng, n_f)
                    w = rng.normal(0.02, 0.004, len(m))
                    w[rng.random(len(m)) < 0.12] *= -1.0
                    masses[im], weights[im] = m.astype(np.float64), w.astype(np.float64)
                plan.append((b, prefix, n_f, fs, ims, masses, weights))
    for kind in ("data", "mc"):
        os.makedirs(os.path.join(out_dir, kind), exist_ok=True)
        for b in range(1, N_BATCHES + 1):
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
    for name, s in truth["signatures"].items():
        s["total_events"] = int(sum(s["per_batch"].values()))
    with open(os.path.join(out_dir, "truth.json"), "w") as fh:
        json.dump(truth, fh, indent=1)
    return truth


if __name__ == "__main__":
    t = build(sys.argv[1])
    for name, s in t["signatures"].items():
        print(f"{name:22s} FS={s['final_state']:12s} total={s['total_events']}")
