#!/usr/bin/env python
"""
Cross-check: lq_build.py reproduces the background builder exactly.

`make-registry` writes a THROWAWAY registry (cross_section_pb = 1.0, marked
CROSS-CHECK ONLY) so build_mc_delivery.py -- unchanged -- accepts the LQ
records. It is never used for a delivered file.

`compare` then checks, per record, that build_mc_delivery.py's per-sample
file (main part only, weights * its normalisation factor) and lq_build.py's
--diagnostic-main-only file agree: same histogram names, contents / norm and
sum-w2 / norm^2 equal to 1e-12 relative.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import uproot


def make_registry(records: dict, out: pathlib.Path) -> None:
    reg = {"what": "CROSS-CHECK ONLY -- throwaway registry for build_mc_delivery.py; "
                   "cross_section_pb = 1.0 is NOT a physics value", "records": {}}
    for rid, info in records.items():
        reg["records"][rid] = {
            "dataset_number": int(rid), "record_id": int(rid),
            "cross_section_pb": 1.0, "k_factor": 1.0, "gen_filt_eff": 1.0,
            "physics_short": info["sample"], "portal_dataset_title": info["title"],
            "in_full_run": True,
        }
    out.write_text(json.dumps(reg, indent=2))


def compare(records: dict, bg_dir: pathlib.Path, bg_prefix: str,
            main_only_dir: pathlib.Path) -> dict:
    bg_report = json.loads((bg_dir / f"{bg_prefix}_build_report.json").read_text())
    result, ok = {}, True
    for rid, info in records.items():
        norm = float(bg_report["samples"][rid]["normalisation_factor"])
        bg_path = bg_dir / f"{bg_prefix}_record{rid}_mc.root"
        lq_path = main_only_dir / f"{info['out_stem']}_standard_mainonly.root"
        with uproot.open(bg_path) as fb, uproot.open(lq_path) as fl:
            kb = {k.split(";")[0] for k in fb.keys()}
            kl = {k.split(";")[0] for k in fl.keys()}
            worst_v = worst_e = 0.0
            for k in sorted(kb & kl):
                vb = fb[k].values() / norm
                vl = fl[k].values()
                eb = np.asarray(fb[k].variances()) / norm ** 2
                el = np.asarray(fl[k].variances())
                scale = max(np.abs(vl).max(), 1e-300)
                worst_v = max(worst_v, float(np.abs(vb - vl).max() / scale))
                worst_e = max(worst_e, float(np.abs(eb - el).max() / max(el.max(), 1e-300)))
        same_names = kb == kl
        passed = same_names and worst_v <= 1e-12 and worst_e <= 1e-12
        ok &= passed
        result[rid] = {"sample": info["sample"], "normalisation_factor": norm,
                       "n_names_background_builder": len(kb), "n_names_lq_build": len(kl),
                       "same_names": same_names, "max_rel_diff_contents": worst_v,
                       "max_rel_diff_variances": worst_e, "pass": passed}
    return {"all_pass": ok, "per_record": result}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("make-registry", "compare"))
    p.add_argument("--samples-json", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--bg-dir")
    p.add_argument("--bg-prefix", default="lqxcheck")
    p.add_argument("--main-only-dir")
    a = p.parse_args()
    records = json.loads(pathlib.Path(a.samples_json).read_text())["records"]
    if a.mode == "make-registry":
        make_registry(records, pathlib.Path(a.out))
        return 0
    res = compare(records, pathlib.Path(a.bg_dir), a.bg_prefix, pathlib.Path(a.main_only_dir))
    pathlib.Path(a.out).write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
