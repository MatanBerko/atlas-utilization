#!/usr/bin/env python
"""
Per-sample event counts and sums of weights for the LQ signal table (D2).

Two independent measurements, both read only with respect to the production:

  A. All generated events, straight from the NanoAOD file: N, sum(genWeight),
     sum(genWeight * L1PreFiringWeight_Nom), and every branch of the Runs and
     (if present) Metadata trees whose name mentions a cross section.
  B. The selected events: run_dataset_on_file.main() -- the production
     driver, UNCHANGED, same arguments as pbs_mc_pilot.sh -- into a separate
     audit directory, with run_dataset_on_file.mc_sibling_arrays wrapped so
     the per-event arrays it returns (genWeight, L1PreFiringWeight_Nom and the
     acceptance bitmask of every triggered event) are kept. The wrapper
     returns the original result untouched. "Passing the selection" = in the
     five-flag event union the build uses (bmd.event_union_mask on the
     bitmask). The audit's shards are later compared with the production's.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

import uproot  # noqa: E402

from studies.cms_datasets.cluster import run_dataset_on_file as R  # noqa: E402
from studies.cms_mc_weights_v3.deliver.build_mc_delivery import event_union_mask  # noqa: E402

CAPTURED = []


def _capturing_mc_sibling_arrays(*a, **k):
    out = ORIGINAL(*a, **k)
    CAPTURED.append({s: np.array(v, copy=True) for s, v in out.items()})
    return out


ORIGINAL = R.mc_sibling_arrays


def all_events_sums(file_url: str) -> dict:
    with uproot.open(file_url) as f:
        ev = f["Events"].arrays(["genWeight", "L1PreFiringWeight_Nom"], library="np")
        g = ev["genWeight"].astype(np.float64)
        p = ev["L1PreFiringWeight_Nom"].astype(np.float64)
        xs_branches = {}
        for tree in ("Runs", "Metadata", "LuminosityBlocks"):
            if tree not in f:
                continue
            for b in f[tree].keys():
                if any(s in b.lower() for s in ("xsec", "cross", "xs_")):
                    xs_branches[f"{tree}/{b}"] = np.asarray(f[tree][b].array(library="np")).tolist()
        trees = sorted({k.split(";")[0] for k in f.keys()})
    return {
        "n_events": int(len(g)),
        "sum_genweight": float(g.sum()),
        "sum_genweight_x_l1prefire": float((g * p).sum()),
        "genweight_min": float(g.min()), "genweight_max": float(g.max()),
        "n_genweight_negative": int((g < 0).sum()),
        "l1prefire_min": float(p.min()), "l1prefire_max": float(p.max()),
        "cross_section_branches": xs_branches,
        "top_level_objects": trees,
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--record", type=int, required=True)
    p.add_argument("--file-index", type=int, default=0)
    p.add_argument("--audit-dir", required=True)
    p.add_argument("--out-json", required=True)
    args = p.parse_args()

    audit_dir = pathlib.Path(args.audit_dir)
    if audit_dir.exists():
        raise SystemExit(f"STOP: {audit_dir} already exists")
    url = R.resolve_file_url(args.record, args.file_index, complete=True)
    a = all_events_sums(url)

    R.mc_sibling_arrays = _capturing_mc_sibling_arrays
    sys.argv = ["run_dataset_on_file.py", "--is-mc", "--dataset-label", "MC",
                "--record-id", str(args.record), "--file-index", str(args.file_index),
                "--output-dir", str(audit_dir), "--population", "matched4"]
    R.main()
    if len(CAPTURED) != 1:
        raise SystemExit(f"expected one mc_sibling_arrays call, saw {len(CAPTURED)}")
    sib = CAPTURED[0]
    g = sib[R.MC_SIBLING_GENWEIGHT].astype(np.float64)
    l1 = sib[R.MC_SIBLING_L1PREFIRE].astype(np.float64)
    union = event_union_mask(sib[R.MC_SIBLING_ACCEPTANCE])
    meta = json.loads((audit_dir / "job_metadata.json").read_text())

    out = {
        "record_id": args.record, "file_index": args.file_index, "file_url": url,
        "all_events": a,
        "triggered_events": int(len(g)),
        "selected_five_flag_union": {
            "n_events": int(union.sum()),
            "sum_genweight": float(g[union].sum()),
            "sum_genweight_x_l1prefire": float((g[union] * l1[union]).sum()),
        },
        "driver_metadata": {
            "n_read": meta["n_read"],
            "n_stored_in_delivery_union": meta["mc_diagnostics"]["n_stored_in_delivery_union"],
            "mc_sigma_w_self_check": meta["mc_sigma_w_self_check"],
            "git_commit": meta["git_commit"],
        },
    }
    if out["selected_five_flag_union"]["n_events"] != out["driver_metadata"]["n_stored_in_delivery_union"]:
        raise SystemExit("captured union count disagrees with the driver's own count")
    pathlib.Path(args.out_json).write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != "all_events"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
