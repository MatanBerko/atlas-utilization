"""
B3/B5 stress set: the synthetic data shards plus many small final states.

Each small final state has 20-80 events in total (pruned at
min_events_per_fs = 100, kept at 10), spread over all 20 shards and over
FILES parsed-file prefixes per shard, with COMBOS IM combinations each. At
100 events, every post-processing job then tries to DELETE
FILES * N_SMALL * COMBOS rows from every one of the 20 shared shard files.
That is the situation of a full-data run, where most final states are rare
(the row counts used here are an UNVERIFIED guess at that scale).

Usage:  python make_stress_shards.py WORK [N_SMALL] [FILES] [COMBOS]
Reads   WORK/shards/data/im_batch_*.sqlite
Writes  WORK/shards/stress/im_batch_*.sqlite and WORK/shards/stress_info.json
"""
import json
import os
import shutil
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)

from services.storage.sqlite_shards import SqliteArrayShardWriter  # noqa: E402

COMBO_NAMES = ["e0m0", "e0j0", "m0j0", "e0b0", "m0b0", "j0b0", "e0m0j0", "e0j0b0", "m0j0b0", "e0m0b0",
               "e0m0j0b0", "j0j1", "e0j1", "m0j1", "b0b1"]


def build(work, n_small=300, files=30, combos=10):
    src = os.path.join(work, "shards", "data")
    dst = os.path.join(work, "shards", "stress")
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    rng = np.random.default_rng(7)
    # unique, pattern-valid final-state strings (the counts are just labels here)
    fs_names = [f"{a}e_{b}m_{c}j_{d}b" for a in range(5, 14) for b in range(5, 14) for c in range(5, 14)
                for d in range(5, 14)][:n_small]
    totals = rng.integers(20, 81, n_small)
    rows = 0
    for b in range(1, 21):
        writer = SqliteArrayShardWriter(os.path.join(dst, f"im_batch_{b}.sqlite"))
        for k, fs in enumerate(fs_names):
            # spread this final state's total over 20 shards x `files` parsed files
            n_b = int(totals[k] // 20 + (1 if b <= totals[k] % 20 else 0))
            if n_b == 0:
                continue
            per_file = np.bincount(rng.integers(0, files, n_b), minlength=files)
            for f in range(files):
                if per_file[f] == 0:
                    continue
                writer.record_final_state_count(fs, int(per_file[f]))
                arrays = {f"data_stress_b{b:02d}_f{f:03d}_FS_{fs}_IM_{im}": 200.0 + rng.gamma(2.0, 80.0, int(per_file[f]))
                          for im in COMBO_NAMES[:combos]}
                rows += writer.append_many(arrays)
        writer.close()
    info = {"n_small_final_states": n_small, "files_per_shard": files, "combos": combos,
            "small_fs_total_events_min": int(totals.min()), "small_fs_total_events_max": int(totals.max()),
            "rows_added_all_shards": rows, "rows_added_per_shard_avg": rows / 20}
    with open(os.path.join(work, "shards", "stress_info.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    return info


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[2:]]
    print(json.dumps(build(sys.argv[1], *args)))
