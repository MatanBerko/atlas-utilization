#!/usr/bin/env python
"""Signal for the COMBINED 2D map: the same steps as make_signal.py (copy, write_mcw_siblings(.., 1.0, caps),
regroup_shard, prune(.., 1)), then lq2d_combined.CombinedAccumulator; contents x approved 13 Dec scale, w^2 x scale^2."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import lq2d_core as C  # noqa: E402
from lq2d_combined import CombinedAccumulator  # noqa: E402
from make_signal import SAMPLES  # noqa: E402
from studies.cms_mc_weights_v3.deliver import build_mc_delivery as bmd  # noqa: E402
from studies.cms_mc_weights_v3.deliver.cms_shard_pruning import prune_final_states_below_min_events  # noqa: E402
from studies.cms_datasets.common.multiplicity import regroup_shard  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard-dir", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=False)
    e = C.edges_2d(50.0, 2000.0)
    arrays, report = {"edges": e}, {}
    for mass, s in SAMPLES.items():
        dst = work / f"{s['record']}_{bmd.SHARD_NAME}"
        shutil.copy2(Path(a.shard_dir) / f"record{s['record']}" / bmd.SHARD_NAME, dst)
        caps = bmd.read_cap_scales(str(dst))
        if caps:
            raise SystemExit("capped LQ signatures")
        bmd.write_mcw_siblings(str(dst), 1.0, caps)
        regroup_shard(str(dst))
        prune_final_states_below_min_events([str(dst)], 1)
        acc = CombinedAccumulator(e)
        acc.add_shard(C.read_2mu_signatures(str(dst)))
        k = s["scale"]
        arrays[f"s{mass}|comb|w"] = acc.h["w"] * k
        arrays[f"s{mass}|comb|w2"] = acc.h["w2"] * k * k
        arrays[f"s{mass}|comb|n"] = acc.h["n"]
        for fs, hh in acc.h_cat.items():
            arrays[f"s{mass}|combcat|{fs}|w"] = hh["w"] * k
            arrays[f"s{mass}|combcat|{fs}|w2"] = hh["w2"] * k * k
            arrays[f"s{mass}|combcat|{fs}|n"] = hh["n"]
        report[mass] = {**s, "stats": dict(acc.stats),
                        "per_category_unscaled": {c: dict(v) for c, v in acc.per_cat.items()}}
        print(mass, dict(acc.stats), {c: (v["n_P1"], v["n_P2"]) for c, v in acc.per_cat.items()})
    np.savez_compressed(a.out, **arrays)
    Path(a.out).with_suffix(".json").write_text(json.dumps(report, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
