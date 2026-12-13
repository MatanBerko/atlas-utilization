#!/usr/bin/env python
"""
Tidy-master proof (13 Dec 2026), MC: refill the 77-sample MC (summed SM + 77
per-process files) of the 29 Nov build from its kept scratch, with the builder
functions of the code tree --repo (OLD or NEW, unpacked from `git archive`), in
BOTH settings:

  <out-root>/cut/   main part only (the 29 Nov delivery);
  <out-root>/kept/  main part + tail in one histogram (the 12 Dec delivery).

The method is that of studies/tails_rebuild_20261212/tails_build_mc.py, without
its git-pin check (an archive has no .git) and without its in-memory comparison
(the separate compare step does it, against OLD/NEW and the deliveries).
Scratch shards are SQLite in WAL mode, so each record's files are COPIED to
node-local disk and read there; the kept scratch is never opened.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

SHARD = "dataset_shard_rare4_inclusive.sqlite"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--old-build", required=True, help="full/build_20261129 (read only: report for shard order)")
    ap.add_argument("--scratch", required=True, help="full/scratch_20261129 (read only, copied per record)")
    ap.add_argument("--local", required=True)
    ap.add_argument("--out-root", required=True)
    a = ap.parse_args()
    out = Path(a.out_root)
    if out.exists():
        raise SystemExit(f"STOP: {out} exists")
    sys.path.insert(0, str(Path(a.repo).resolve()))
    from studies.cms_mc_weights_v3.deliver import build_mc_delivery as bmd

    old_dir, scratch, local = Path(a.old_build), Path(a.scratch), Path(a.local)
    rep29 = json.loads((old_dir / "fullrun_build_report.json").read_text())
    opts = rep29["options"]
    args = SimpleNamespace(peak_on=opts["peak_on"], min_events_basis=opts["min_events_basis"],
                           min_events_per_fs=opts["min_events_per_fs"])
    record_order = sorted(rep29["samples"], key=int)

    arrays_by_record, diags = {}, {}
    for rid in record_order:
        src, dst = scratch / f"record_{rid}", local / f"record_{rid}"
        dst.mkdir(parents=True)
        shards = []
        for fi in [w["file_index"] for w in rep29["samples"][rid]["weight_write_stats"]]:
            for suffix in ("", "-wal", "-shm"):
                f = src / f"job_{fi}_{SHARD}{suffix}"
                if f.exists():
                    shutil.copy2(f, dst / f.name)
            if not (dst / f"job_{fi}_{SHARD}").exists():
                raise SystemExit(f"STOP: missing {src}/job_{fi}_{SHARD}")
            shards.append(str(dst / f"job_{fi}_{SHARD}"))
        arrays_by_record[rid], diags[rid] = bmd.name_arrays_for_shards(shards)
        shutil.rmtree(dst)
        print(f"[{rid}] {len(shards)} shard(s)", flush=True)

    names = sorted(set().union(*(x.keys() for x in arrays_by_record.values())))
    cuts = {}
    for name in names:
        present = [arrays_by_record[r][name] for r in record_order if name in arrays_by_record[r]]
        cuts[name] = bmd.combined_cuts([(m, w) for m, w, _ in present], present[0][2], args.peak_on)

    original = bmd.postprocess_in_lockstep

    def keep_tail(masses, weights, im_str, peak_on, c=None):
        pp = original(masses, weights, im_str, peak_on, c)
        if "main_masses" not in pp:
            return pp
        pp = dict(pp)
        pp["main_masses"] = np.concatenate([pp["main_masses"], pp["outlier_masses"]])
        pp["main_weights"] = np.concatenate([pp["main_weights"], pp["outlier_weights"]])
        pp["outlier_masses"] = pp["outlier_masses"][:0]
        pp["outlier_weights"] = pp["outlier_weights"][:0]
        return pp

    hists = {"cut": {}, "kept": {}}
    for rid in record_order:
        arrays = arrays_by_record.pop(rid)
        for setting, fn in (("cut", original), ("kept", keep_tail)):
            bmd.postprocess_in_lockstep = fn
            hists[setting][rid] = bmd.histograms_from_name_arrays(arrays, copy.deepcopy(diags[rid]), args, cuts)
        bmd.postprocess_in_lockstep = original
        del arrays

    summary = {"options": opts, "record_order": record_order,
               "combined_cuts_equal_29nov_report": cuts == rep29["combined_cuts"]}
    for setting in ("cut", "kept"):
        d = out / setting
        d.mkdir(parents=True)
        n = 0
        for rid in record_order:
            if hists[setting][rid]:
                bmd.write_weighted_root(d / f"fullrun_record{rid}_mc.root", hists[setting][rid])
                n += 1
        bmd.write_weighted_root(d / "fullrun_summedSM_mc.root", bmd.sum_histograms(hists[setting]))
        summary[setting] = {"n_files": n + 1}
    (out / "proof_mc_report.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print("proof_mc:", summary, flush=True)
    return 0 if summary["combined_cuts_equal_29nov_report"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
