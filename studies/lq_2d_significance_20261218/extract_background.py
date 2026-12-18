#!/usr/bin/env python
"""Background for the 2D LQ maps: read the 29 Nov 2026 MC build's KEPT scratch read-only.

For each of the 77 records in full/scratch_20261129 (the exact shards the 29 Nov / 13 Dec /
14 Dec MC histograms were filled from: _mcw weights written, caps applied, upstream40
multiplicity rule and the >=100-entries rule already applied), in sorted record order:
  1. copy the record's shard files (.sqlite and its -wal/-shm) to node-local disk, because the
     shards are in WAL mode and even a read-only open may touch -shm;
  2. read only the 0e_2m signatures, check x/y alignment, fill the 2D maps (lq2d_core);
  3. fill the 1D muon+jet histograms on the delivered 10 GeV grid, for the validation;
  4. delete the copy.
Writes ONE npz (per-record 2D and 1D arrays) and ONE json report into --out-dir.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lq2d_core as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--local", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--bin-gev", type=float, default=50.0)
    ap.add_argument("--max-gev", type=float, default=2000.0)
    ap.add_argument("--records", default="", help="comma list for a test; default all")
    a = ap.parse_args()
    scratch, local, out = Path(a.scratch), Path(a.local), Path(a.out_dir)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"STOP: {out} is not empty")
    out.mkdir(parents=True, exist_ok=True)
    e = C.edges_2d(a.bin_gev, a.max_gev)
    recs = sorted(p.name for p in scratch.iterdir() if p.is_dir() and p.name.startswith("record_"))
    if a.records:
        want = {f"record_{r}" for r in a.records.split(",")}
        recs = [r for r in recs if r in want]
    arrays, report = {"edges": e}, {"records": {}, "settings": vars(a), "pairings": [f"{x}{y}" for x, y in C.PAIRINGS]}
    t0 = time.time()
    for rec in recs:
        t1 = time.time()
        src = scratch / rec
        dst = local / rec
        dst.mkdir(parents=True)
        files = sorted(src.iterdir())
        nbytes = 0
        for f in files:
            shutil.copy2(f, dst / f.name)
            nbytes += f.stat().st_size
        acc = C.Accumulator(e, e)
        shards = sorted(p for p in dst.iterdir() if p.name.endswith(".sqlite"))
        for sh in shards:
            acc.add_shard(C.read_2mu_signatures(str(sh)))
        shutil.rmtree(dst)
        rid = rec.split("_")[1]
        for (x, y), h in acc.h2.items():
            for k in ("w", "w2", "n"):
                arrays[f"r{rid}|2d|{x}{y}|{k}"] = h[k]
        for name, (sw, sw2) in acc.finish_1d().items():
            arrays[f"r{rid}|1d|{name}|w"] = sw
            arrays[f"r{rid}|1d|{name}|w2"] = sw2
        report["records"][rid] = {"n_shards": len(shards), "bytes_copied": nbytes,
                                  "seconds": round(time.time() - t1, 1), "stats": dict(acc.stats)}
        print(f"{rec}: {len(shards)} shards, {nbytes/1e9:.2f} GB, {time.time()-t1:.0f} s, "
              f"pairs checked {acc.stats.get('n_pair_signatures_checked', 0):.0f}", flush=True)
    report["seconds_total"] = round(time.time() - t0, 1)
    np.savez_compressed(out / "background_2d_and_1d.npz", **arrays)
    (out / "background_report.json").write_text(json.dumps(report, indent=1))
    print("done", report["seconds_total"], "s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
