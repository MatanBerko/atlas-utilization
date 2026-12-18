#!/usr/bin/env python
"""Background for the COMBINED 2D map: same read-only pattern as extract_background.py (each record copied to
node-local disk, only 0e_2m signatures read, copy deleted); fills lq2d_combined.CombinedAccumulator per record.
Writes ONE npz and ONE json into --out-dir."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lq2d_core as C  # noqa: E402
from lq2d_combined import CombinedAccumulator  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--local", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--records", default="")
    a = ap.parse_args()
    scratch, local, out = Path(a.scratch), Path(a.local), Path(a.out_dir)
    if out.exists():
        raise SystemExit(f"STOP: {out} exists")
    out.mkdir(parents=True)
    e = C.edges_2d(50.0, 2000.0)
    recs = sorted(p.name for p in scratch.iterdir() if p.is_dir() and p.name.startswith("record_"))
    if a.records:
        recs = [r for r in recs if r in {f"record_{x}" for x in a.records.split(",")}]
    arrays, report, t0 = {"edges": e}, {"records": {}}, time.time()
    for rec in recs:
        t1 = time.time()
        dst = local / rec
        dst.mkdir(parents=True)
        for f in sorted((scratch / rec).iterdir()):
            shutil.copy2(f, dst / f.name)
        acc = CombinedAccumulator(e)
        shards = sorted(p for p in dst.iterdir() if p.name.endswith(".sqlite"))
        for sh in shards:
            acc.add_shard(C.read_2mu_signatures(str(sh)))
        shutil.rmtree(dst)
        rid = rec.split("_")[1]
        for k, v in acc.h.items():
            arrays[f"r{rid}|comb|{k}"] = v
        for fs, hh in acc.h_cat.items():
            for k, v in hh.items():
                arrays[f"r{rid}|combcat|{fs}|{k}"] = v
        report["records"][rid] = {"n_shards": len(shards), "seconds": round(time.time() - t1, 1),
                                  "stats": dict(acc.stats), "per_category": {k: dict(v) for k, v in acc.per_cat.items()}}
        print(f"{rec}: {len(shards)} shards, {time.time()-t1:.0f} s, checked {acc.stats.get('n_signatures_checked', 0):.0f}", flush=True)
    report["seconds_total"] = round(time.time() - t0, 1)
    np.savez_compressed(out / "background_combined.npz", **arrays)
    (out / "background_combined_report.json").write_text(json.dumps(report, indent=1))
    print("done", report["seconds_total"], "s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
