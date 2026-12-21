#!/usr/bin/env python
"""MC (SM background) per-event e+b / mu+b masses from the 29 Nov MC build's KEPT scratch, read only (21 Dec 2026).

As ../lq_2d_significance_20261218/extract_background.py: for each of the 77 records of full/scratch_20261129 (the
shards the 13 Dec / 14 Dec MC histograms were filled from: _mcw written, caps applied, upstream40 and >=100 rule
applied), in sorted record order, copy the record's shard files to node-local disk (WAL mode: never opened in
place), read only the 2e_0m_0j_2b and 0e_2m_0j_2b signatures, keep the per-event columns (bbll_core, alignment
checked) and the per-record 1D histograms (entries in sorted-signature order, as name_arrays_for_shards fills
them), then delete the copy. Writes ONE npz and ONE json into --out-dir.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bbll_core as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--local", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    scratch, local, out = Path(a.scratch), Path(a.local), Path(a.out_dir)
    if out.exists():
        raise SystemExit(f"STOP: {out} exists")
    out.mkdir(parents=True)
    recs = sorted(p.name for p in scratch.iterdir() if p.is_dir() and p.name.startswith("record_"))
    arrays, report = {}, {"records": {}}
    t0 = time.time()
    fs_list = [fs for fs, _ in C.FINAL_STATES.values()]
    for rec in recs:
        t1 = time.time()
        dst = local / rec
        dst.mkdir(parents=True)
        nbytes = 0
        for f in sorted((scratch / rec).iterdir()):
            shutil.copy2(f, dst / f.name)
            nbytes += f.stat().st_size
        shards = sorted(p for p in dst.iterdir() if p.name.endswith(".sqlite"))
        pooled = {}
        for sh in shards:      # signatures carry the file index, so they never collide between shards
            for sig, ch in C.read_signatures(str(sh), fs_list).items():
                if sig in pooled:
                    raise SystemExit(f"STOP: {sig} in two shards of {rec}")
                pooled[sig] = ch
        shutil.rmtree(dst)
        rid = rec.split("_")[1]
        rrep = {"n_shards": len(shards), "bytes_copied": nbytes}
        for key, (fs, lep) in C.FINAL_STATES.items():
            st = {}
            ev = C.events_from_chunks(pooled, fs, lep, weighted=True, stats=st)
            st = C.finish_stats(st)
            if not st["identity_pass"]:
                raise SystemExit(f"STOP: alignment identity failed, {rec} {key}: {st}")
            rrep[key] = st
            if len(ev["w"]) == 0:
                continue
            for c in C.COLS:
                arrays[f"r{rid}|{key}|{c}"] = ev[c].astype(np.float64)
            arrays[f"r{rid}|{key}|w"] = ev["w"]
            for c in C.HISTS:
                sw, sw2 = C.hist1d_from_events(ev, c)
                arrays[f"r{rid}|{key}|h1d|{c}|w"] = sw
                arrays[f"r{rid}|{key}|h1d|{c}|w2"] = sw2
        rrep["seconds"] = round(time.time() - t1, 1)
        report["records"][rid] = rrep
        print(f"{rec}: {len(shards)} shards {nbytes/1e9:.2f} GB {rrep['seconds']} s "
              f"ee {rrep['ee_bb'].get('n_events_kept_union', 0)} mumu {rrep['mumu_bb'].get('n_events_kept_union', 0)}",
              flush=True)
    report["seconds_total"] = round(time.time() - t0, 1)
    np.savez_compressed(out / "mc_events.npz", **arrays)
    (out / "mc_events_report.json").write_text(json.dumps(report, indent=1, default=str))
    print("done", report["seconds_total"], "s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
