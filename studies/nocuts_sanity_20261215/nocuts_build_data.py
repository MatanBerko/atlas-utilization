#!/usr/bin/env python
"""
"No cuts" sanity build (15 Dec 2026), DATA: the 13 Dec data (tails rebuild,
exclude_outliers = false; delivered in CMS_delivary_13_Dec/data) rebuilt with
TWO switches added. Both default to the 13 Dec behaviour:

  --z-cut on|off          on (default): the Z cut (Z_PEAK_CUTOFF = 110 GeV;
                          masses below 110 GeV are removed when the mass
                          combination holds a same-flavour lepton pair).
                          off: that step is skipped (every mass is kept).
  --peak-removal on|off   on (default): the left-side peak removal (entries
                          below the rightmost highest peak are removed).
                          off: the peak finder returns None, so nothing is
                          removed (the builder's own "no peak" path).

This is studies/tails_rebuild_20261212/tails_build_data.py (the driver that
made the 13 Dec data) with these two switches. As there, it imports the 25 Oct
data builder (studies/cms_datasets/deliver/build_four_dataset_delivery.py) from
a CLEAN checkout of 75b399e, replaces functions only in memory, and runs the
builder's own main() with the 25 Oct arguments. No repository file is edited.

The three replaced names live in merge_and_count's globals, where
run_funnel_at_threshold looks them up:
  _split_by_first_empty_bin   -> keep everything (13 Dec: tails kept; ALWAYS)
  _apply_z_peak_cut           -> identity          (only with --z-cut off)
  _find_rightmost_highest_peak-> None              (only with --peak-removal off)
Everything else (shard pooling and de-duplication, multiplicity rule, >= 100
events per final state, the 10 TeV cap, the fixed 0-10 TeV grid of 10 GeV
bins, names, the cropping rule) is the builder's own code.

--runs-dir MUST be a node-local COPY of work/fullrun_20261025/data/runs: the
builder opens the original SQLite shards before it makes its own scratch
copies, and on 12 Dec that rewrote 1,566 -wal/-shm side files in place.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

DATA_PIN = "75b399e2dfdacc50affd4e2c78bc865b12f000cc"
FIVE = "DoubleMuon,SingleMuon,DoubleEG,MuonEG,SingleElectron"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="clean checkout of 75b399e")
    ap.add_argument("--runs-dir", required=True, help="node-local COPY of the 25 Oct per-file outputs")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--out-prefix", default="fullrun")
    ap.add_argument("--z-cut", choices=["on", "off"], default="on")
    ap.add_argument("--peak-removal", choices=["on", "off"], default="on")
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
        raise SystemExit(f"STOP: {out} exists; this driver never writes into an existing folder")

    sys.path.insert(0, str(repo))
    from studies.cms_coverage.cluster import merge_and_count as mac
    from studies.cms_datasets.deliver import build_four_dataset_delivery as b4

    log = {"z_cut": a.z_cut, "peak_removal": a.peak_removal, "tails": "kept (13 Dec)",
           "n_split_calls": 0, "n_tail_entries_kept": 0,
           "n_z_calls": 0, "n_z_calls_that_would_remove": 0, "n_entries_kept_by_z_off": 0,
           "n_peak_calls": 0, "n_entries_kept_by_peak_off": 0}

    orig_split = mac._split_by_first_empty_bin
    orig_z = mac._apply_z_peak_cut
    orig_peak = mac._find_rightmost_highest_peak

    def keep_tail(im_array, bin_width, logger):
        main_arr, tail = orig_split(im_array, bin_width, logger)
        if main_arr.size + tail.size != im_array.size:
            raise SystemExit("STOP: the upstream split is not a partition")
        log["n_split_calls"] += 1
        log["n_tail_entries_kept"] += int(tail.size)
        return im_array, np.empty(0, dtype=im_array.dtype)

    def z_off(arr, signature, cutoff, logger):
        # what the cut WOULD remove, for the log only; the array is returned whole
        would_keep = orig_z(arr, signature, cutoff, logger)
        log["n_z_calls"] += 1
        log["n_z_calls_that_would_remove"] += int(would_keep.size < arr.size)
        log["n_entries_kept_by_z_off"] += int(arr.size - would_keep.size)
        return arr

    def peak_off(arr, bin_width, logger, *args, **kw):
        p = orig_peak(arr, bin_width, logger, *args, **kw)
        log["n_peak_calls"] += 1
        if p is not None:
            log["n_entries_kept_by_peak_off"] += int(np.count_nonzero(arr < p))
        return None

    mac._split_by_first_empty_bin = keep_tail
    if a.z_cut == "off":
        mac._apply_z_peak_cut = z_off
    if a.peak_removal == "off":
        mac._find_rightmost_highest_peak = peak_off
    # run_funnel_at_threshold resolves these names in merge_and_count's globals;
    # refuse if the builder module holds its own reference to any of them.
    for nm in ("_split_by_first_empty_bin", "_apply_z_peak_cut", "_find_rightmost_highest_peak"):
        if getattr(b4, nm, None) is not None and getattr(b4, nm) is not getattr(mac, nm):
            raise SystemExit(f"STOP: build_four_dataset_delivery holds its own {nm}")

    sys.argv = ["build_four_dataset_delivery.py", "--runs-dir", a.runs_dir, "--datasets", FIVE,
                "--out-dir", str(out), "--out-prefix", a.out_prefix]
    print(f"nocuts build (data): z_cut={a.z_cut} peak_removal={a.peak_removal} tails kept; builder args:",
          sys.argv[1:], flush=True)
    try:
        rc = b4.main()
    finally:
        mac._split_by_first_empty_bin, mac._apply_z_peak_cut, mac._find_rightmost_highest_peak = \
            orig_split, orig_z, orig_peak
    if log["n_split_calls"] == 0:
        raise SystemExit("STOP: the split was never called -- the patch did not take effect")
    if a.z_cut == "off" and log["n_z_calls"] == 0:
        raise SystemExit("STOP: the Z cut was never called -- the patch did not take effect")
    if a.peak_removal == "off" and log["n_peak_calls"] == 0:
        raise SystemExit("STOP: the peak finder was never called -- the patch did not take effect")
    (out / "nocuts_driver_log.json").write_text(json.dumps(
        {"data_code_pin": DATA_PIN, "repo": str(repo), "builder_args": sys.argv[1:], **log}, indent=1) + "\n")
    print("nocuts driver:", log, flush=True)
    return int(rc or 0)


if __name__ == "__main__":
    raise SystemExit(main())
