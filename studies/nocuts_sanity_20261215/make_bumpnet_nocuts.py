#!/usr/bin/env python
"""
"No cuts" sanity build (15 Dec 2026): the BumpNet folder, in the format of the
13 Dec BumpNet/ folder, made the same way as on 13 Dec
(studies/tails_rebuild_20261212/make_bumpnet_tails.py): the 2 Dec script
studies/nominal6_additions_20261127/bumpnet_input_20261202/crop_mc_bumpnet.py
UNCHANGED, with only its two output FILE NAMES set to the nocuts names.

Its rules (unchanged): MC cropped to first..last bin != 0 (TH1D, exact
variances); data cropped by the data builder to first..last bin > 0 (only
verified here); the common-start table (start_masses.py, 070a569) gives, per
histogram name, common start = the later of the data and MC first non-empty
bins. With no peak removal and no Z cut, the first non-empty bin is simply
where each spectrum begins. The cropped data file is copied into the folder
under the nocuts name, as on 13 Dec.

Adjustments made here, after crop_mc_bumpnet.main() (nothing in it changes):
  - its check d has the 13 Dec counts (313 data, 331 MC) written in; it is
    re-judged here with the same conditions but the counts of this build;
  - check h (new): for every name in both files, common start == max(first
    non-empty data bin, first non-empty MC bin) of the cropped files, and the
    starts are compared with the 2 Dec / 13 Dec table (--old-table).

    python make_bumpnet_nocuts.py --data-cropped D_c.root --data-uncropped D_u.root --mc MC.root \
        --table start_masses.csv --out-dir OUT --old-table OLD_2DEC.csv
"""
from __future__ import annotations

import argparse
import csv
import filecmp
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
for cand in (HERE.parents[1] / "studies/nominal6_additions_20261127/bumpnet_input_20261202", HERE):
    if (cand / "crop_mc_bumpnet.py").exists():
        sys.path.insert(0, str(cand))
        break
import crop_mc_bumpnet as cmb  # noqa: E402

TAG = "nocuts2026-12-15"
cmb.MC_OUT = f"CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_{TAG}_mc_bumpnet_cropped.root"
cmb.TABLE_OUT = f"CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_{TAG}_common_start_masses.csv"
DATA_OUT = ("CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_"
            f"{TAG}_data_bumpnet_cropped.root")


def main() -> int:
    ap = argparse.ArgumentParser()
    for x in ("--data-cropped", "--data-uncropped", "--mc", "--table", "--out-dir", "--old-table"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    sys.argv = ["crop_mc_bumpnet.py", "--data-cropped", a.data_cropped, "--data-uncropped", a.data_uncropped,
                "--mc", a.mc, "--table", a.table, "--out-dir", a.out_dir]
    rc = cmb.main()
    out = Path(a.out_dir)
    shutil.copy2(a.data_cropped, out / DATA_OUT)
    copy_ok = filecmp.cmp(a.data_cropped, out / DATA_OUT, shallow=False)

    chk = json.loads((out / "checks.json").read_text())
    c = chk["checks"]
    d = c["d_structure"]
    d["pass_with_13dec_counts_313_331"] = d["pass"]
    d["pass"] = bool(not d["bad_data"] and not d["bad_mc"] and d["mc_names_equal_source"]
                     and d["data_names_subset_of_mc"] and d["first_bin_positive_mc"] == d["n_mc_cropped"]
                     and d["first_bin_positive_data"] == d["n_data_cropped"])
    d["note"] = "re-judged with this build's counts (crop_mc_bumpnet.py has 313 / 331 written in)"

    new = {r["histogram"]: r for r in csv.DictReader(open(out / cmb.TABLE_OUT, newline=""))}
    old = {r["histogram"]: r for r in csv.DictReader(open(a.old_table, newline=""))}
    bad, moved, start_below_110 = [], Counter(), 0
    for k, r in new.items():
        if r["status"] != "both":
            continue
        want = max(float(r["data_cropped_first_edge_gev"]), float(r["mc_cropped_first_edge_gev"]))
        if float(r["common_start_gev"]) != want:
            bad.append([k, r["common_start_gev"], want])
        start_below_110 += float(r["common_start_gev"]) < 110
        if k in old and old[k]["status"] == "both":
            moved[float(old[k]["common_start_gev"]) - float(r["common_start_gev"])] += 1
    c["h_common_start_is_first_nonempty"] = {
        "n_both": sum(r["status"] == "both" for r in new.values()),
        "n_mc_only": sum(r["status"] == "mc_only" for r in new.values()),
        "n_mismatch": len(bad), "mismatches": bad, "n_common_start_below_110": int(start_below_110),
        "start_moved_down_vs_2dec_13dec_gev": {str(k): v for k, v in sorted(moved.items())},
        "names_only_in_new_table": sorted(set(new) - set(old)), "names_only_in_old_table": sorted(set(old) - set(new)),
        "data_copy_identical": copy_ok, "pass": not bad and copy_ok}
    chk["outputs"][DATA_OUT] = cmb.sha(out / DATA_OUT)
    chk["all_pass"] = all(v.get("pass") in (True, None) for v in c.values() if isinstance(v, dict))
    (out / "checks.json").write_text(json.dumps(chk, indent=1, default=str) + "\n")
    print("crop_mc_bumpnet rc", rc, "| d re-judged:", d["pass"], "| h:",
          {k: v for k, v in c["h_common_start_is_first_nonempty"].items() if k != "mismatches"})
    print("all_pass", chk["all_pass"])
    return 0 if chk["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
