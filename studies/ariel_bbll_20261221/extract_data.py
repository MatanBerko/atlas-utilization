#!/usr/bin/env python
"""DATA per-event e+b / mu+b masses for Ariel's ee+bb and mumu+bb histograms (21 Dec 2026).

Runs the 25 Oct data builder (studies/cms_datasets/deliver/build_four_dataset_delivery.py at 75b399e, CLEAN
checkout, imported, never edited) with the settings of the data the 16 Dec LQ-into-data test used
(/storage/agrp/berkom/cms_nocuts_20261215/data_builds/zcut_on_peak_off): Z cut ON, peak removal OFF, tails kept.
The three in-memory replacements are those of ../nocuts_sanity_20261215/nocuts_build_data.py (branch
feature/nocuts-sanity-20261215), copied here unchanged in effect.

ADDED (read only): merge_and_count.load_chunks_by_signature is wrapped. The wrapper returns the original result
untouched and keeps, for the two final states 2e_0m_0j_2b and 0e_2m_0j_2b, the pooled chunks the builder itself
reads (after copying, the upstream40 regrouping and the >=100-events rule). From them bbll_core builds the
per-event columns (alignment checked, see bbll_core).

--runs-dir MUST be a node-local COPY of work/fullrun_20261025/data/runs (the builder opens the shards before copying).
Writes into --out-dir (must not exist): the builder's own outputs, data_events.npz, extract_data_log.json.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbll_core as C  # noqa: E402

DATA_PIN = "75b399e2dfdacc50affd4e2c78bc865b12f000cc"
FIVE = "DoubleMuon,SingleMuon,DoubleEG,MuonEG,SingleElectron"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--runs-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"], text=True).strip()
    if head != DATA_PIN or dirty:
        raise SystemExit(f"STOP: {repo} is at {head} (dirty={bool(dirty)}), expected a clean {DATA_PIN}")
    if Path(a.runs_dir).resolve().is_relative_to("/storage"):
        raise SystemExit("STOP: --runs-dir is on /storage; pass a node-local copy")
    out = Path(a.out_dir)
    if out.exists():
        raise SystemExit(f"STOP: {out} exists")

    sys.path.insert(0, str(repo))
    from studies.cms_coverage.cluster import merge_and_count as mac
    from studies.cms_datasets.deliver import build_four_dataset_delivery as b4

    log = {"z_cut": "on", "peak_removal": "off", "tails": "kept (13 Dec)", "n_split_calls": 0,
           "n_tail_entries_kept": 0, "n_peak_calls": 0, "n_load_calls": 0}
    orig_split, orig_peak, orig_load = (mac._split_by_first_empty_bin, mac._find_rightmost_highest_peak,
                                        mac.load_chunks_by_signature)
    captured = {}

    def keep_tail(im_array, bin_width, logger):
        main_arr, tail = orig_split(im_array, bin_width, logger)
        if main_arr.size + tail.size != im_array.size:
            raise SystemExit("STOP: the upstream split is not a partition")
        log["n_split_calls"] += 1
        log["n_tail_entries_kept"] += int(tail.size)
        return im_array, np.empty(0, dtype=im_array.dtype)

    def peak_off(arr, bin_width, logger, *args, **kw):
        orig_peak(arr, bin_width, logger, *args, **kw)
        log["n_peak_calls"] += 1
        return None

    def load_and_keep(shard_paths):
        res = orig_load(shard_paths)
        log["n_load_calls"] += 1
        fs_tags = [f"_FS_{fs}_IM_" for fs, _ in C.FINAL_STATES.values()]
        captured.clear()
        for sig, chunks in res.items():
            if any(t in sig for t in fs_tags):
                captured[sig] = [np.array(c, copy=True) for c in chunks]
        return res

    mac._split_by_first_empty_bin = keep_tail
    mac._find_rightmost_highest_peak = peak_off
    mac.load_chunks_by_signature = load_and_keep
    for nm in ("_split_by_first_empty_bin", "_find_rightmost_highest_peak", "load_chunks_by_signature"):
        if getattr(b4, nm, None) is not None and getattr(b4, nm) is not getattr(mac, nm):
            raise SystemExit(f"STOP: build_four_dataset_delivery holds its own {nm}")

    sys.argv = ["build_four_dataset_delivery.py", "--runs-dir", a.runs_dir, "--datasets", FIVE,
                "--out-dir", str(out), "--out-prefix", "fullrun"]
    try:
        rc = b4.main()
    finally:
        mac._split_by_first_empty_bin, mac._find_rightmost_highest_peak, mac.load_chunks_by_signature = \
            orig_split, orig_peak, orig_load
    if log["n_split_calls"] == 0 or log["n_peak_calls"] == 0 or log["n_load_calls"] != 1:
        raise SystemExit(f"STOP: a patch did not take effect as expected: {log}")

    arrays, stats_all = {}, {}
    for key, (fs, lep) in C.FINAL_STATES.items():
        st = {}
        ev = C.events_from_chunks(captured, fs, lep, weighted=False, stats=st)
        stats_all[key] = C.finish_stats(st)
        for c in C.COLS:
            arrays[f"{key}|{c}"] = ev[c].astype(np.float64)
        arrays[f"{key}|base"] = ev["base"].astype("U")
        # 1D from the captured entries, each name in the builder's order (pooled chunks), for the job's own check
        for c in C.HISTS:
            sw, _ = C.hist1d_from_events(ev, c, use_w=False)
            arrays[f"{key}|h1d|{c}"] = sw
        if not stats_all[key]["identity_pass"]:
            raise SystemExit(f"STOP: alignment identity failed for {key}: {stats_all[key]}")
    np.savez_compressed(out / "data_events.npz", **arrays)
    (out / "extract_data_log.json").write_text(json.dumps(
        {"data_code_pin": DATA_PIN, "builder_args": sys.argv[1:], "builder_rc": rc, **log,
         "n_captured_signatures": len(captured), "per_final_state": stats_all}, indent=1, default=str) + "\n")
    print("extract_data:", json.dumps(stats_all, default=str), flush=True)
    return int(rc or 0)


if __name__ == "__main__":
    raise SystemExit(main())
