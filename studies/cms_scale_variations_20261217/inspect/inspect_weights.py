#!/usr/bin/env python
"""
Step 1 (read-only): what theory-weight branches does each of our 77 CMS MC samples carry?

For every record in the 29 Nov 2026 build report (77 samples) one input file is opened over
XRootD (uproot, read-only; nothing is ever written to an input) -- the file of the record's
lowest file_index, taken from that job's job_metadata.json. Recorded per sample:

  Events: LHEScaleWeight / LHEPdfWeight / PSWeight -- present?, title (the NanoAOD doc
          string), per-event vector length (all lengths seen in the first N_PEEK events);
  Runs:   genEventSumw, LHEScaleSumw (full vector), LHEPdfSumw length;
  closure (--closure): over the WHOLE file, sum(genWeight * LHEScaleWeight[i]) / sum(genWeight)
          compared with Runs.LHEScaleSumw[i] -- this tests the definition of LHEScaleSumw.

Output: one JSON per record in --out-dir (written as each record finishes, so a crash keeps the
finished ones) and nothing else.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
import traceback

import numpy as np
import uproot

N_PEEK = 2000
BRANCHES = ("LHEScaleWeight", "LHEPdfWeight", "PSWeight")


def first_job(runs_dirs, rid):
    for rd in runs_dirs:
        d = pathlib.Path(rd) / f"record{rid}"
        if d.is_dir():
            jobs = sorted((int(p.name.split("_")[1]), p) for p in d.glob("job_*"))
            for _, p in jobs:
                m = p / "job_metadata.json"
                if m.exists():
                    meta = json.loads(m.read_text())
                    return meta["file_url"], meta["file_index"], str(p)
    raise SystemExit(f"no job_metadata.json for record {rid}")


def inspect_file(url, closure):
    out = {"file_url": url}
    with uproot.open(url, timeout=600) as f:
        ev = f["Events"]
        keys = set(ev.keys())
        out["n_events"] = int(ev.num_entries)
        for b in BRANCHES:
            info = {"present": b in keys}
            if b in keys:
                info["title"] = ev[b].title
                n = min(N_PEEK, ev.num_entries)
                arr = ev[b].array(entry_stop=n, library="ak")
                import awkward as ak
                lens = np.asarray(ak.num(arr))
                info["lengths_seen_first_events"] = sorted(set(int(x) for x in lens))
                info["n_events_peeked"] = int(n)
                if b == "LHEScaleWeight" and len(arr):
                    info["first_event_values"] = [float(x) for x in arr[0]]
            out[b] = info
        runs = f["Runs"]
        rk = set(runs.keys())
        out["runs_branches"] = sorted(k for k in rk if "Sumw" in k or "Count" in k)
        out["genEventSumw"] = float(np.sum(runs["genEventSumw"].array(library="np")))
        out["genEventCount"] = int(np.sum(runs["genEventCount"].array(library="np")))
        for b in ("LHEScaleSumw", "LHEPdfSumw", "PSSumw"):
            if b in rk:
                v = runs[b].array(library="np")
                vals = [list(map(float, x)) for x in v]
                out[b] = {"present": True, "title": runs[b].title, "n_runs_entries": len(vals),
                          "values": vals[0] if len(vals) == 1 else vals,
                          "length": len(vals[0]) if vals else 0}
            else:
                out[b] = {"present": False}
        if closure and out["LHEScaleWeight"]["present"]:
            t0 = time.time()
            gw = ev["genWeight"].array(library="np").astype(np.float64)
            import awkward as ak
            sc = ev["LHEScaleWeight"].array(library="ak")
            lens = np.asarray(ak.num(sc))
            res = {"lengths_all_events": sorted(set(int(x) for x in lens)), "per_index": []}
            if len(set(lens)) == 1 and lens[0] > 0:
                m = ak.to_numpy(sc).astype(np.float64)
                sgw = gw.sum()
                runs_vals = out["LHEScaleSumw"].get("values") if out["LHEScaleSumw"]["present"] else None
                for i in range(m.shape[1]):
                    mine = float((gw * m[:, i]).sum() / sgw)
                    entry = {"index": i, "sum_genw_x_w_over_sum_genw": mine,
                             "mean_w": float(m[:, i].mean()),
                             "min_w": float(m[:, i].min()), "max_w": float(m[:, i].max())}
                    if runs_vals is not None and isinstance(runs_vals[0], float) and i < len(runs_vals):
                        entry["runs_LHEScaleSumw"] = runs_vals[i]
                        entry["rel_diff"] = abs(mine - runs_vals[i]) / abs(runs_vals[i]) if runs_vals[i] else None
                    res["per_index"].append(entry)
                res["sum_genweight_file"] = float(sgw)
            res["seconds"] = round(time.time() - t0, 1)
            out["closure"] = res
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-report", required=True)
    ap.add_argument("--registry", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--closure", action="store_true")
    ap.add_argument("--records", default=None)
    a = ap.parse_args()
    rep = json.loads(pathlib.Path(a.build_report).read_text())
    reg = json.loads(pathlib.Path(a.registry).read_text())["records"]
    runs_dirs = [rep["runs_dir"], *rep["extra_runs_dirs"]]
    records = sorted(rep["samples"], key=int)
    if a.records:
        records = [r for r in records if r in a.records.split(",")]
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for rid in records:
        dest = out / f"record{rid}.json"
        if dest.exists():
            continue
        url, fi, jobdir = first_job(runs_dirs, rid)
        t0 = time.time()
        rec = {"record_id": rid, "physics_short": reg[rid].get("physics_short"),
               "n_files_in_build": rep["samples"][rid]["n_files_included"],
               "file_index": fi, "job_dir": jobdir}
        for attempt in range(3):
            try:
                rec.update(inspect_file(url, a.closure))
                rec.pop("error", None)
                break
            except Exception as e:  # network hiccups: retry, then record the error
                rec["error"] = f"{type(e).__name__}: {e}"
                rec["traceback"] = traceback.format_exc()[-2000:]
                time.sleep(20)
        rec["seconds"] = round(time.time() - t0, 1)
        dest.write_text(json.dumps(rec, indent=1) + "\n")
        print(rid, rec.get("physics_short"), "error" if "error" in rec else "ok", rec["seconds"], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
