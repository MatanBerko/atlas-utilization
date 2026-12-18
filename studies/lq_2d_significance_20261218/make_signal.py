#!/usr/bin/env python
"""Signal for the 2D LQ maps: the LQToBMu pair M-500 (42411) and M-700 (42425) shards.

Steps (identical to studies/lq_signals_20261212/lq_build.py, the 12 Dec build, which the 13 Dec
normalised delivery rescaled):
  1. copy the production shard (runs/record<id>/job_0) to a fresh local folder (never in place);
  2. build_mc_delivery.write_mcw_siblings(shard, 1.0, caps)  -> _mcw = genWeight x L1PreFiringWeight_Nom;
  3. regroup_shard (upstream40 multiplicity rule) and prune_final_states_below_min_events(.., 1);
  4. lq2d_core: 2D maps and 1D validation histograms, with _mcw;
  5. multiply contents by the approved 13 Dec scale (sigma x BR x 16.393 fb^-1 / sum genWeight) and
     sum w^2 by the scale squared, exactly as normalise_lq_nopeakcut.py did to the 1D files.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))
import lq2d_core as C  # noqa: E402
from studies.cms_mc_weights_v3.deliver import build_mc_delivery as bmd  # noqa: E402
from studies.cms_mc_weights_v3.deliver.cms_shard_pruning import prune_final_states_below_min_events  # noqa: E402
from studies.cms_datasets.common.multiplicity import regroup_shard  # noqa: E402

# Approved by Matan 13 Dec 2026 (normalise_lq_nopeakcut.py APPROVED_SCALE); NOT recomputed here.
SAMPLES = {
    "500": {"record": 42411, "sample": "LQToBMu_M-500_pair", "scale": 0.126782},
    "700": {"record": 42425, "sample": "LQToBMu_M-700_pair", "scale": 0.125892},
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard-dir", required=True, help="folder with record42411/ and record42425/ copies")
    ap.add_argument("--work", required=True, help="fresh local working folder")
    ap.add_argument("--out", required=True, help="output npz")
    ap.add_argument("--bin-gev", type=float, default=50.0)
    ap.add_argument("--max-gev", type=float, default=2000.0)
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=False)
    e = C.edges_2d(a.bin_gev, a.max_gev)
    arrays, report = {"edges": e}, {}
    for mass, s in SAMPLES.items():
        src = Path(a.shard_dir) / f"record{s['record']}" / bmd.SHARD_NAME
        dst = work / f"{s['record']}_{bmd.SHARD_NAME}"
        shutil.copy2(src, dst)
        caps = bmd.read_cap_scales(str(dst))
        if caps:
            raise SystemExit(f"{dst}: capped signatures, not expected for LQ")
        wstats = bmd.write_mcw_siblings(str(dst), 1.0, caps)
        regroup_shard(str(dst))
        pruned = prune_final_states_below_min_events([str(dst)], 1)
        acc = C.Accumulator(e, e)
        acc.add_shard(C.read_2mu_signatures(str(dst)))
        k, k2 = s["scale"], s["scale"] ** 2
        for (x, y), h in acc.h2.items():
            arrays[f"s{mass}|2d|{x}{y}|w"] = h["w"] * k
            arrays[f"s{mass}|2d|{x}{y}|w2"] = h["w2"] * k2
            arrays[f"s{mass}|2d|{x}{y}|n"] = h["n"]
        for name, (sw, sw2) in acc.finish_1d().items():
            arrays[f"s{mass}|1d|{name}|w"] = sw * k
            arrays[f"s{mass}|1d|{name}|w2"] = sw2 * k2
        report[mass] = {**s, "weight_write": {kk: v for kk, v in wstats.items() if not isinstance(v, (list, dict))},
                        "pruned_final_states": pruned, "stats": dict(acc.stats)}
        print(mass, dict(acc.stats))
    np.savez_compressed(a.out, **arrays)
    Path(a.out).with_suffix(".json").write_text(json.dumps(report, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
