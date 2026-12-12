#!/usr/bin/env python
"""
Tails rebuild (12 Dec 2026), DATA: the 25 Oct 2026 five-dataset build with
exactly ONE change -- exclude_outliers = false: the sparse high-mass tail
after the first empty bin is kept in the SAME histogram as the main part.

How: this driver imports the 25 Oct data builder
(studies/cms_datasets/deliver/build_four_dataset_delivery.py) from a CLEAN
checkout of the 25 Oct code pin (75b399e), replaces the ONE function that
does the split, and then runs the builder's own main() with the 25 Oct
arguments. No repository file is edited.

The split: studies/cms_coverage/cluster/merge_and_count.py
run_funnel_at_threshold calls upstream's
    main_arr, _outliers = _split_by_first_empty_bin(filtered, BIN_WIDTH_GEV, LOGGER)
and histograms main_arr only. upstream returns
    im_array[main_mask], im_array[~main_mask],
an exact partition of `filtered`. The replacement returns (filtered, empty),
i.e. main part + tail in one array. Data histograms are unweighted counts,
so the order of the entries cannot change any bin. Everything before the
split (shard pooling and de-duplication, multiplicity rule, >= 100 events
per final state, Z-peak cut, 10 TeV cap, peak removal) and after it
(fixed 10 GeV grid, names, cropping rule) is the builder's own code.

Usage (cluster, env atlas-pipeline, TMPDIR on node-local disk):
    python tails_build_data.py --repo <clean 75b399e checkout> \
        --runs-dir work/fullrun_20261025/data/runs --out-dir <NEW dir> --out-prefix fullrun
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
    ap.add_argument("--repo", required=True)
    ap.add_argument("--runs-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--out-prefix", default="fullrun")
    a = ap.parse_args()

    repo = Path(a.repo).resolve()
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"], text=True).strip()
    if head != DATA_PIN or dirty:
        raise SystemExit(f"STOP: {repo} is at {head} (dirty={bool(dirty)}), expected a clean {DATA_PIN}")
    out = Path(a.out_dir)
    if out.exists():
        raise SystemExit(f"STOP: {out} exists; this driver never writes into an existing folder")

    sys.path.insert(0, str(repo))
    from studies.cms_coverage.cluster import merge_and_count as mac
    from studies.cms_datasets.deliver import build_four_dataset_delivery as b4

    original = mac._split_by_first_empty_bin
    log = {"n_calls": 0, "n_calls_with_tail": 0, "n_tail_entries_kept": 0, "n_main_entries": 0}

    def keep_tail(im_array, bin_width, logger):
        main_arr, tail = original(im_array, bin_width, logger)
        if main_arr.size + tail.size != im_array.size:
            raise SystemExit("STOP: the upstream split is not a partition")
        log["n_calls"] += 1
        log["n_main_entries"] += int(main_arr.size)
        log["n_tail_entries_kept"] += int(tail.size)
        log["n_calls_with_tail"] += int(tail.size > 0)
        return im_array, np.empty(0, dtype=im_array.dtype)

    mac._split_by_first_empty_bin = keep_tail
    # run_funnel_at_threshold resolves the name in merge_and_count's globals;
    # make sure no other module holds its own reference to the original.
    if getattr(b4, "_split_by_first_empty_bin", None) is not None:
        b4._split_by_first_empty_bin = keep_tail

    sys.argv = ["build_four_dataset_delivery.py", "--runs-dir", a.runs_dir, "--datasets", FIVE,
                "--out-dir", str(out), "--out-prefix", a.out_prefix]
    print("tails rebuild (data): exclude_outliers = false; builder args:", sys.argv[1:], flush=True)
    rc = b4.main()
    if log["n_calls"] == 0:
        raise SystemExit("STOP: the split was never called -- the patch did not take effect")
    (out / "tails_driver_log.json").write_text(json.dumps(
        {"change": "exclude_outliers = false (main + tail in one histogram)",
         "data_code_pin": DATA_PIN, "repo": str(repo), "builder_args": sys.argv[1:], **log}, indent=1) + "\n")
    print("tails driver:", log, flush=True)
    return int(rc or 0)


if __name__ == "__main__":
    raise SystemExit(main())
