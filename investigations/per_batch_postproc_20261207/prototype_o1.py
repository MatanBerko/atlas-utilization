"""
PROTOTYPE ONLY - not the fix. Lives in the investigation folder, imports the
unmodified pipeline functions, changes no pipeline file.

Two things are prototyped here:

1. "b1fix": per-batch post-processing with ONLY B1 fixed, to separate the
   double counting (B1) from the per-batch cuts (B2). The global prune runs
   once (the real prune_final_states_below_min_events, over all shards), then
   each job calls the real _process_im_sqlite on exactly its own shard with
   min_events_per_fs = 0 (so it does not prune again with local counts).

2. Option O1, two-pass:
   scan   one light job after all mass-calculation batches. Read-only. Streams
          every FS_IM key chunk by chunk (never the whole key at once) and
          writes, per key, the cut values the single job would compute: the
          peak mass and the main/outlier split mass, on the same 10 GeV grid,
          plus the global prune list. Nothing is deleted.
   apply  one job per batch. Reads only its own shard, skips pruned final
          states, applies the global cut values, writes processed_batch_<i>.

Usage:
  python prototype_o1.py prune_global IN_DIR MIN_EVENTS
  python prototype_o1.py b1fix  IN_DIR OUT_DIR IDX
  python prototype_o1.py scan   IN_DIR CUTS_JSON MIN_EVENTS [BIN_WIDTH Z_CUT MAX_MASS]
  python prototype_o1.py apply  IN_DIR OUT_DIR CUTS_JSON IDX
"""
import json
import logging
import math
import os
import re
import sqlite3
import sys
from collections import defaultdict

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)

import services.pipelines.post_processing_pipeline as ppp  # noqa: E402
from services.pipelines.im_pipeline import MC_WEIGHT_SUFFIX  # noqa: E402
from services.storage.sqlite_shards import (  # noqa: E402
    SqliteArrayShardWriter,
    iter_arrays_for_signature,
    list_signatures,
    prune_final_states_below_min_events,
)

LOG = logging.getLogger("prototype_o1")
SHARD_RE = re.compile(r"^im_batch_(\d+)\.sqlite$")


def shard_files(in_dir):
    """im_batch_<n>.sqlite files, matched EXACTLY (the B1 fix)."""
    return sorted((f for f in os.listdir(in_dir) if SHARD_RE.match(f)), key=lambda f: int(SHARD_RE.match(f).group(1)))


def own_shard(in_dir, idx):
    """Exactly one shard for job idx, else an error (the proposed B1 behaviour)."""
    hits = [f for f in os.listdir(in_dir) if SHARD_RE.match(f) and int(SHARD_RE.match(f).group(1)) == int(idx)]
    if len(hits) != 1:
        raise RuntimeError(f"batch {idx}: expected exactly one im_batch_{idx}.sqlite, found {hits}")
    return hits[0]


def fs_im_key(signature):
    m = re.search(r"(_FS_.+)", signature)
    return m.group(1) if m else signature


# --------------------------------------------------------------------------- #
# prune list without deleting (same counting as prune_final_states_below_min_events)
# --------------------------------------------------------------------------- #
def global_prune_list(db_paths, min_events, table_name="array_chunks"):
    """Read-only copy of the counting half of prune_final_states_below_min_events."""
    db_paths = [p for p in db_paths if os.path.exists(p)]
    if min_events <= 1 or not db_paths:
        return []
    pattern = re.compile(r"(_FS_[0-9a-z_]+)_IM_([0-9a-z]+)(_mcw)?$")
    legacy, explicit = {}, {}
    for path in db_paths:
        counted = set()
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as conn:
            rows = conn.execute(f"SELECT signature, COALESCE(SUM(n_entries), 0) FROM {table_name} GROUP BY signature").fetchall()
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='final_state_counts'").fetchone():
                for fs, count in conn.execute("SELECT final_state, COALESCE(SUM(n_events), 0) FROM final_state_counts GROUP BY final_state"):
                    norm = fs if fs.startswith("_FS_") else f"_FS_{fs}"
                    counted.add(norm)
                    explicit[norm] = explicit.get(norm, 0) + int(count)
        for sig, entries in rows:
            m = pattern.search(sig)
            if not m:
                continue
            fs, comb, is_w = m.groups()
            if fs not in counted and not is_w:
                legacy[(fs, comb)] = legacy.get((fs, comb), 0) + int(entries)
    pops = dict(explicit)
    leg = {}
    for (fs, _c), e in legacy.items():
        leg[fs] = max(leg.get(fs, 0), e)
    for fs, c in leg.items():
        pops[fs] = pops.get(fs, 0) + c
    return sorted(fs for fs, c in pops.items() if c < min_events)


def _final_state_of_key(key):
    m = re.match(r"(_FS_[0-9a-z_]+)_IM_", key)
    return m.group(1) if m else None


# --------------------------------------------------------------------------- #
# scan: global cut values per FS_IM key, streaming
# --------------------------------------------------------------------------- #
def _np_hist_window(acc, kmin, kmax, field):
    """Counts np.histogram would give on edges kmin*bw .. kmax*bw (last bin closed)."""
    if kmax <= kmin:
        return np.zeros(0)
    c = acc[field][kmin:kmax].copy()
    c[-1] += acc[field + "_on_edge"][kmax]  # values exactly on the top edge go in the last bin
    return c


def scan(in_dir, min_events, bin_width=10.0, z_cut=110.0, max_mass=10000.0):
    if max_mass <= 0:
        raise SystemExit("prototype assumes max_mass_cutoff > 0 (fixed absolute grid)")
    files = shard_files(in_dir)
    paths = [os.path.join(in_dir, f) for f in files]
    removed = set(global_prune_list(paths, min_events))
    nb = int(math.ceil(max_mass / bin_width)) + 3
    edges = np.arange(nb + 1, dtype=np.float64) * bin_width  # absolute grid k*bw, exact for bw = 10

    sigs_by_key = defaultdict(lambda: defaultdict(list))  # key -> path -> [signatures]
    for p in paths:
        for s in list_signatures(p):
            if s.endswith(MC_WEIGHT_SUFFIX):
                continue
            sigs_by_key[fs_im_key(s)][p].append(s)

    cuts = {}
    for key in sorted(sigs_by_key):
        if key.endswith(MC_WEIGHT_SUFFIX) or _final_state_of_key(key) in removed:
            continue
        acc = {f: np.zeros(nb + 1) for f in ("n", "w", "n_on_edge", "w_on_edge")}
        bin_min = np.full(nb + 1, np.inf)
        n_mass = n_weight = 0
        gmin, gmax = np.inf, -np.inf
        chunk_pairs = []  # per stored chunk, (n masses, n weights) to decide weighting like the single job
        for p, sigs in sigs_by_key[key].items():
            for s in sigs:
                ms = list(iter_arrays_for_signature(p, s))
                ws = list(iter_arrays_for_signature(p, s + MC_WEIGHT_SUFFIX))
                n_mass += sum(len(a) for a in ms)
                n_weight += sum(len(a) for a in ws)
                chunk_pairs.append((ms, ws))
        weighted = n_weight > 0 and n_weight == n_mass
        for ms, ws in chunk_pairs:
            for i, m in enumerate(ms):
                w = ws[i] if weighted else None
                keep = ppp._z_peak_mask(m, key, z_cut, LOG)
                keep &= m <= max_mass
                m = m[keep]
                if w is not None:
                    w = w[keep]
                if len(m) == 0:
                    continue
                gmin, gmax = min(gmin, float(m.min())), max(gmax, float(m.max()))
                j = np.searchsorted(edges, m, side="right") - 1
                on_edge = m == edges[j]
                np.add.at(acc["n"], j, 1.0)
                np.add.at(acc["n_on_edge"], j[on_edge], 1.0)
                if w is not None:
                    np.add.at(acc["w"], j, w)
                    np.add.at(acc["w_on_edge"], j[on_edge], w[on_edge])
                np.minimum.at(bin_min, j, m)
        if not np.isfinite(gmin):
            continue  # empty after the Z / max-mass cuts: the single job writes nothing
        # --- peak: same arithmetic as _aligned_bin_edges + _find_rightmost_highest_peak
        kmin = int(np.floor(gmin / bin_width))
        kmax = int(np.ceil(gmax / bin_width))
        counts = _np_hist_window(acc, kmin, kmax, "w" if weighted else "n")
        peak_mass, kp = None, None
        if len(counts):
            mx = counts.max()
            i = int(np.nonzero(counts == mx)[0][-1])
            kp = kmin + i
            peak_mass = float(edges[kp])
        # --- split: _main_array_mask on the values >= peak (unweighted counts)
        if kp is None:
            post_min = gmin
            lo = 0
        else:
            lo = kp
            post_min = float(bin_min[kp:].min())
        k2min = int(np.floor(post_min / bin_width))
        k2max = kmax
        c2 = _np_hist_window(acc, k2min, k2max, "n")
        if k2min < lo:  # values below the peak are not in the post-peak array
            c2[: lo - k2min] = 0
        split_mass = None
        if len(c2):
            empty = np.nonzero(c2 == 0)[0]
            if len(empty) and empty[0] > 1:
                split_mass = float(edges[k2min + int(empty[0])])
        cuts[key] = {"peak_mass": peak_mass, "split_mass": split_mass, "weighted": bool(weighted)}
    return {"min_events_per_fs": min_events, "bin_width": bin_width, "z_cut": z_cut, "max_mass": max_mass,
            "removed_final_states": sorted(removed), "cuts": cuts}


# --------------------------------------------------------------------------- #
# apply: one batch, own shard only, no deletes
# --------------------------------------------------------------------------- #
def apply(in_dir, out_dir, cuts_doc, idx):
    shard = own_shard(in_dir, idx)
    path = os.path.join(in_dir, shard)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"processed_batch_{int(idx)}.sqlite")
    if os.path.exists(out):
        os.remove(out)
    cuts, z_cut, max_mass = cuts_doc["cuts"], cuts_doc["z_cut"], cuts_doc["max_mass"]
    by_key = defaultdict(list)
    for s in list_signatures(path):
        if not s.endswith(MC_WEIGHT_SUFFIX):
            by_key[fs_im_key(s)].append(s)
    writer = SqliteArrayShardWriter(out)
    try:
        for key in sorted(by_key):
            c = cuts.get(key)
            if c is None:
                continue  # pruned globally, or empty after the cuts in the single job
            ms, ws = [], []
            for s in sorted(by_key[key]):
                ms.extend(iter_arrays_for_signature(path, s))
                ws.extend(iter_arrays_for_signature(path, s + MC_WEIGHT_SUFFIX))
            if not ms:
                continue
            arr = np.concatenate(ms)
            warr = np.concatenate(ws) if (c["weighted"] and ws) else None
            keep = ppp._z_peak_mask(arr, key, z_cut, LOG)
            if max_mass > 0:
                keep &= arr <= max_mass
            if c["peak_mass"] is not None:
                keep &= arr >= c["peak_mass"]
            arr = arr[keep]
            warr = warr[keep] if warr is not None else None
            if len(arr) == 0:
                continue
            main = arr < c["split_mass"] if c["split_mass"] is not None else np.ones(len(arr), dtype=bool)
            if main.any():
                writer.append_array(f"{key}_main", arr[main])
                if warr is not None:
                    writer.append_array(f"{key}_main{MC_WEIGHT_SUFFIX}", warr[main])
            if (~main).any():
                writer.append_array(f"{key}_outliers", arr[~main])
                if warr is not None:
                    writer.append_array(f"{key}_outliers{MC_WEIGHT_SUFFIX}", warr[~main])
        writer.commit()
    finally:
        writer.close()
    return out


def b1fix(in_dir, out_dir, idx):
    """Real _process_im_sqlite on exactly one shard, no second (local) prune."""
    cfg = {"input_dir": in_dir, "output_dir": out_dir, "peak_detection_bin_width_gev": 10.0,
           "z_peak_cutoff": 110.0, "max_mass_cutoff": 10000.0, "batch_job_index": int(idx),
           "min_events_per_fs": 0}
    os.makedirs(out_dir, exist_ok=True)
    return ppp._process_im_sqlite(cfg, [own_shard(in_dir, idx)], LOG)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    cmd = sys.argv[1]
    if cmd == "prune_global":
        d = sys.argv[2]
        print(json.dumps(prune_final_states_below_min_events([os.path.join(d, f) for f in shard_files(d)], int(sys.argv[3]))))
    elif cmd == "b1fix":
        print(b1fix(sys.argv[2], sys.argv[3], sys.argv[4]))
    elif cmd == "scan":
        extra = [float(x) for x in sys.argv[5:8]]
        doc = scan(sys.argv[2], int(sys.argv[4]), *extra)
        with open(sys.argv[3], "w") as fh:
            json.dump(doc, fh, indent=1)
        print(f"{len(doc['cuts'])} keys, {len(doc['removed_final_states'])} final states pruned")
    elif cmd == "apply":
        with open(sys.argv[4]) as fh:
            print(apply(sys.argv[2], sys.argv[3], json.load(fh), sys.argv[5]))
    else:
        raise SystemExit(__doc__)
