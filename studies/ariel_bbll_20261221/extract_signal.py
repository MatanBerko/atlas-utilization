#!/usr/bin/env python
"""LQ signal per-event e+b / mu+b masses (21 Dec 2026): LQToBEle M-500/700 (42267, 42281; produced today with the
unchanged 12 Dec chain) and LQToBMu M-500/700 (42411, 42425; the 12 Dec production shards), read only.

Steps = studies/lq_signals_20261212/lq_build.py (as ../lq_2d_significance_20261218/make_signal.py did for one file):
  1. per production job (runs/record<id>/job_<i>), copy the rare4 inclusive shard to a fresh local folder;
  2. build_mc_delivery.write_mcw_siblings(shard, 1.0, caps)   -> _mcw = genWeight x L1PreFiringWeight_Nom;
  3. regroup_shard (upstream40) on every copy, then prune_final_states_below_min_events(all copies, 1);
  4. bbll_core per-event columns (union mask, alignment checked), 1D per pairing.
Also records Sigma genWeight per file exactly as lq_build.py reports it (bmd.sigma_w_for_sample). The weights are
NOT normalised here; the scale sigma x BR x L / Sigma genWeight is applied on the Mac (assemble.py).
Imports the chain code from --repo (the 12 Dec LQ checkout, whose chain code equals the production pin).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbll_core as C  # noqa: E402

RECORDS = {"42267": "LQToBEle_M-500_pair", "42281": "LQToBEle_M-700_pair",
           "42411": "LQToBMu_M-500_pair", "42425": "LQToBMu_M-700_pair"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--runs", action="append", required=True, help="runs dir(s); each record is looked up in all")
    ap.add_argument("--work", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.repo)
    from studies.cms_mc_weights_v3.deliver import build_mc_delivery as bmd
    from studies.cms_mc_weights_v3.deliver.cms_shard_pruning import prune_final_states_below_min_events
    from studies.cms_datasets.common.multiplicity import regroup_shard

    work, out = Path(a.work), Path(a.out_dir)
    work.mkdir(parents=True, exist_ok=False)
    if out.exists():
        raise SystemExit(f"STOP: {out} exists")
    out.mkdir(parents=True)
    arrays, report = {}, {}
    fs_list = [fs for fs, _ in C.FINAL_STATES.values()]
    for rid, sample in RECORDS.items():
        found = [Path(r) for r in a.runs if (Path(r) / f"record{rid}").is_dir()]
        if len(found) != 1:
            raise SystemExit(f"STOP: record {rid} found in {len(found)} runs dirs")
        jobs = bmd.discover_jobs(found[0], {int(rid)}, None)[rid]
        sw = bmd.sigma_w_for_sample(rid, jobs)
        if sw["n_files_excluded"]:
            raise SystemExit(f"STOP: {rid}: {sw['n_files_excluded']} file(s) failed the Sigma-w check")
        rw = work / rid
        rw.mkdir()
        shards = []
        for job in sw["surviving"]:
            dst = rw / f"job_{job['file_index']}_{bmd.SHARD_NAME}"
            shutil.copy2(job["shard"], dst)
            caps = bmd.read_cap_scales(str(dst))
            if caps:
                raise SystemExit(f"STOP: {rid} capped signatures {sorted(caps)}")
            bmd.write_mcw_siblings(str(dst), 1.0, caps)
            shards.append(str(dst))
        for p in shards:
            regroup_shard(p)
        pruned = prune_final_states_below_min_events(shards, 1)
        pooled = {}
        for p in shards:
            for sig, ch in C.read_signatures(p, fs_list).items():
                if sig in pooled:
                    raise SystemExit(f"STOP: {sig} in two shards")
                pooled[sig] = ch
        rep = {"sample": sample, "runs_dir": str(found[0]), "n_files": len(shards),
               "sum_genweight_files": [x.get("file_sum_genweight") for x in sw["per_file"]],
               "sum_genweight": float(sum(x["file_sum_genweight"] for x in sw["per_file"])),
               "runs_gen_event_sumw": sw["sigma_w"], "n_events": sum(x["n_events_read"] for x in sw["per_file"]),
               "pruned_final_states": pruned}
        for key, (fs, lep) in C.FINAL_STATES.items():
            st = {}
            ev = C.events_from_chunks(pooled, fs, lep, weighted=True, stats=st)
            st = C.finish_stats(st)
            if not st["identity_pass"]:
                raise SystemExit(f"STOP: alignment identity failed, {rid} {key}: {st}")
            rep[key] = st
            for c in C.COLS:
                arrays[f"s{rid}|{key}|{c}"] = ev[c].astype(np.float64)
            arrays[f"s{rid}|{key}|w"] = ev["w"]
            rep[key]["sum_w_unscaled"] = float(ev["w"].sum())
            rep[key]["n_negative_w"] = int((ev["w"] < 0).sum())
        shutil.rmtree(rw)
        report[rid] = rep
        print(rid, json.dumps({k: v for k, v in rep.items() if k in ("sample", "n_files", "sum_genweight")}), flush=True)
    np.savez_compressed(out / "signal_events.npz", **arrays)
    (out / "signal_events_report.json").write_text(json.dumps(report, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
