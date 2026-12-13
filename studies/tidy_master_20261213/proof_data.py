#!/usr/bin/env python
"""
Tidy-master proof (13 Dec 2026), DATA: run the five-dataset data builder of the
code tree --repo (OLD or NEW, unpacked from `git archive`) on a node-local COPY
of the 25 Oct per-file outputs, in one setting:

  --mode cut   the builder exactly as it is (25 Oct delivery: tail cut);
  --mode kept  the same with exclude_outliers = false: the tail after the first
               empty bin is kept in the same histogram (12 Dec delivery). This is
               the one-function replacement of studies/tails_rebuild_20261212/
               tails_build_data.py (merge_and_count._split_by_first_empty_bin ->
               "keep everything"), without that script's git-pin check (an
               archive has no .git).

Builder arguments = the 25 Oct ones: --datasets DoubleMuon,SingleMuon,DoubleEG,
MuonEG,SingleElectron, everything else default.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

FIVE = "DoubleMuon,SingleMuon,DoubleEG,MuonEG,SingleElectron"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--runs-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", choices=("cut", "kept"), required=True)
    a = ap.parse_args()
    out = Path(a.out_dir)
    if out.exists():
        raise SystemExit(f"STOP: {out} exists")
    sys.path.insert(0, str(Path(a.repo).resolve()))
    from studies.cms_coverage.cluster import merge_and_count as mac
    from studies.cms_datasets.deliver import build_four_dataset_delivery as b4

    log = {"mode": a.mode, "n_calls": 0, "n_tail_entries_kept": 0}
    if a.mode == "kept":
        original = mac._split_by_first_empty_bin

        def keep_tail(im_array, bin_width, logger):
            main_arr, tail = original(im_array, bin_width, logger)
            if main_arr.size + tail.size != im_array.size:
                raise SystemExit("STOP: the upstream split is not a partition")
            log["n_calls"] += 1
            log["n_tail_entries_kept"] += int(tail.size)
            return im_array, np.empty(0, dtype=im_array.dtype)

        mac._split_by_first_empty_bin = keep_tail
        if getattr(b4, "_split_by_first_empty_bin", None) is not None:
            b4._split_by_first_empty_bin = keep_tail

    sys.argv = ["build_four_dataset_delivery.py", "--runs-dir", a.runs_dir, "--datasets", FIVE,
                "--out-dir", str(out), "--out-prefix", "fullrun"]
    rc = b4.main()
    if a.mode == "kept" and log["n_calls"] == 0:
        raise SystemExit("STOP: the split was never called")
    (out / "proof_driver_log.json").write_text(json.dumps(log, indent=1) + "\n")
    print("proof_data:", log, flush=True)
    return int(rc or 0)


if __name__ == "__main__":
    raise SystemExit(main())
