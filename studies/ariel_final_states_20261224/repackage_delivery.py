#!/usr/bin/env python
"""Repackage the 24 Dec Ariel delivery as ONE folder per final state (Matan, 24 Dec 2026). No new physics.

Every picture is copied byte for byte from the git tree of commit 7634eb5 (git show), never regenerated:
  22 Dec mumu+bb / ee+bb pictures: studies/ariel_bbll_20261221/plots_100draws/<fs>/<folder>/<file>
  new final states:                studies/ariel_final_states_20261224/plots/<item>/<version>/<file>
plots/not_delivered/ and the LQ->be pictures (ee_bb/2_*, 3_*) are not used. results.csv: the 7634eb5 delivery table
(results_delivered_7634eb5.csv) with plot paths (and the item column) moved to the new layout.

    python repackage_delivery.py --repo REPO --out ~/Desktop/BumpNet_CMS2016_for_Ariel_2026-12-24
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMIT = "7634eb5"
OLD22 = "studies/ariel_bbll_20261221/plots_100draws"
NEW24 = "studies/ariel_final_states_20261224/plots"
V22 = {"1_data_only": "data_alone", "2_data_plus_LQ500": "data_plus_LQbmu500", "3_data_plus_LQ700": "data_plus_LQbmu700"}
ITEMS = {"1_emubb": "emu_bb", "2_mumubj": "mumu_bj", "3_mumujj": "mumu_jj", "4_mumubbjj": "mumu_bbjj",
         "5_mumub": "mumu_b", "6_mumubb": "mumu_bb"}


def git(repo, *args, text=True):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=text).stdout


def plan(repo):
    """[(git path, new relative path, old delivery relative path)] for the 51 delivered pictures."""
    files = git(repo, "ls-tree", "-r", "--name-only", COMMIT).splitlines()
    out = []
    for p in files:
        if not p.endswith(".png"):
            continue
        if p.startswith(OLD22 + "/"):
            fs, folder, name = p[len(OLD22) + 1:].split("/")
            if fs == "mumu_bb" or (fs == "ee_bb" and folder == "1_data_only"):
                out.append((p, f"{fs}/{V22[folder]}/{name}", f"1_corrected_bbll_test/{fs}/{folder}/{name}"))
        elif p.startswith(NEW24 + "/") and "/not_delivered/" not in p:
            item, ver, name = p[len(NEW24) + 1:].split("/")
            out.append((p, f"{ITEMS[item]}/{ver}/{name}", f"2_new_final_states/{item}/{ver}/{name}"))
    return out


def move_path(old):
    if not old:
        return old
    if old.startswith("1_corrected_bbll_test/"):
        fs, folder, name = old.split("/")[1:]
        return f"{fs}/{V22[folder]}/{name}"
    item, ver, name = old.split("/")[1:]
    return f"{ITEMS[item]}/{ver}/{name}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    out.mkdir(parents=False, exist_ok=False)
    pics = plan(a.repo)
    log = {"commit": COMMIT, "pictures": []}
    for src, dst, old in pics:
        blob = git(a.repo, "show", f"{COMMIT}:{src}", text=False)
        (out / dst).parent.mkdir(parents=True, exist_ok=True)
        (out / dst).write_bytes(blob)
        ok = (out / dst).read_bytes() == blob
        log["pictures"].append({"new": dst, "git_source": src, "old_delivery_path": old,
                                "sha256": hashlib.sha256(blob).hexdigest(), "byte_identical": ok})
    rows = list(csv.DictReader(open(HERE / "results_delivered_7634eb5.csv")))
    new_paths = {p[1] for p in pics}
    for r in rows:
        r["plot_file"] = move_path(r["plot_file"])
        assert not r["plot_file"] or r["plot_file"] in new_paths, r["plot_file"]
        if r["plot_file"]:
            r["item"] = r["plot_file"].split("/")[0]
    with open(out / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    shutil.copy2(out / "results.csv", HERE / "results.csv")           # committed copy of the delivered table
    shutil.copy2(HERE / "README.md", out / "README.md")
    shutil.copy2(HERE / "lq_bmu_counts_by_final_state.csv", out / "lq_bmu_counts_by_final_state.csv")
    log["n_pictures"] = len(pics)
    log["all_byte_identical"] = all(p["byte_identical"] for p in log["pictures"])
    (HERE / "evidence" / "repackage_log.json").write_text(json.dumps(log, indent=1))
    print(len(pics), "pictures, all byte-identical:", log["all_byte_identical"], "| results rows", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
