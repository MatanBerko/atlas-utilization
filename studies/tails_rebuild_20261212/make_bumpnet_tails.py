#!/usr/bin/env python
"""
Tails rebuild (12 Dec 2026): the BumpNet folder, made with the 2 Dec script
studies/nominal6_additions_20261127/bumpnet_input_20261202/crop_mc_bumpnet.py
UNCHANGED (same rules: MC cropped to first..last bin != 0, TH1D with exact
variances; data cropped by the data builder to first..last bin > 0 and only
verified here; common-start table + checks a-f). Only its two output FILE
NAMES are set to the tails-kept names. Then the new common-start table is
compared with the 2 Dec one: the start columns must be identical.

    conda run -n hep python make_bumpnet_tails.py --data-cropped D_c.root --data-uncropped D_u.root \
        --mc MC.root --table start_masses_tails.csv --out-dir OUT --old-table OLD_2DEC.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "studies/nominal6_additions_20261127/bumpnet_input_20261202"))
import crop_mc_bumpnet as cmb  # noqa: E402

TAG = "tailskept2026-12-12"
cmb.MC_OUT = f"CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_{TAG}_mc_bumpnet_cropped.root"
cmb.TABLE_OUT = f"CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_{TAG}_common_start_masses.csv"

START_COLS = ("status", "data_first_filled_gev", "mc_first_filled_gev", "shift_mc_minus_data_gev",
              "common_start_gev", "data_cropped_first_edge_gev", "mc_cropped_first_edge_gev")


def main() -> int:
    ap = argparse.ArgumentParser()
    for x in ("--data-cropped", "--data-uncropped", "--mc", "--table", "--out-dir", "--old-table"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    sys.argv = ["crop_mc_bumpnet.py", "--data-cropped", a.data_cropped, "--data-uncropped", a.data_uncropped,
                "--mc", a.mc, "--table", a.table, "--out-dir", a.out_dir]
    rc = cmb.main()

    out = Path(a.out_dir)
    old = {r["histogram"]: r for r in csv.DictReader(open(a.old_table, newline=""))}
    new = {r["histogram"]: r for r in csv.DictReader(open(out / cmb.TABLE_OUT, newline=""))}
    diffs = []
    for k in sorted(set(old) | set(new)):
        if k not in old or k not in new:
            diffs.append([k, "only in " + ("new" if k in new else "old")])
            continue
        for c in START_COLS:
            if old[k][c] != new[k][c]:
                diffs.append([k, c, old[k][c], new[k][c]])
    changed_last = sum(old[k]["mc_last_filled_gev"] != new[k]["mc_last_filled_gev"] for k in new if k in old)
    changed_last_d = sum(old[k]["data_last_filled_gev"] != new[k]["data_last_filled_gev"]
                         for k in new if k in old and new[k]["status"] == "both")
    res = {"start_columns_compared": START_COLS, "n_rows_old": len(old), "n_rows_new": len(new),
           "n_differences": len(diffs), "differences": diffs,
           "n_mc_last_filled_changed": changed_last, "n_data_last_filled_changed": changed_last_d,
           "pass": not diffs}
    chk = json.loads((out / "checks.json").read_text())
    chk["g_common_start_unchanged_vs_2dec"] = res
    chk["all_pass"] = bool(chk["all_pass"] and res["pass"])
    (out / "checks.json").write_text(json.dumps(chk, indent=1, default=str) + "\n")
    print("common start vs 2 Dec:", {k: v for k, v in res.items() if k != "differences"}, diffs[:5])
    return 0 if (rc == 0 and res["pass"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
