#!/usr/bin/env python
"""Every row of the 29 Nov start-mass table that differs from the 14 Nov one. REPORT ONLY.

A row "differs" when any column differs. The MC integrals change in (almost) every row because samples were added,
so the start-mass columns are reported apart: data_first_filled_gev, mc_first_filled_gev, common_start_gev,
data_last_filled_gev, mc_last_filled_gev, status.

    python start_masses_diff.py OLD.csv NEW.csv OUT.json
"""
from __future__ import annotations

import csv
import json
import sys

MASS_COLS = ["status", "data_first_filled_gev", "mc_first_filled_gev", "shift_mc_minus_data_gev", "common_start_gev",
             "data_last_filled_gev", "mc_last_filled_gev"]


def rows(p):
    with open(p, newline="") as f:
        return {r["histogram"]: r for r in csv.DictReader(f)}


def main() -> int:
    old, new = rows(sys.argv[1]), rows(sys.argv[2])
    out = {"old": sys.argv[1], "new": sys.argv[2], "n_rows_old": len(old), "n_rows": len(new),
           "only_old": sorted(set(old) - set(new)), "only_new": sorted(set(new) - set(old))}
    any_diff, mass_diff = [], []
    for n in sorted(set(old) & set(new)):
        o, w = old[n], new[n]
        cols = [c for c in w if o.get(c) != w.get(c)]
        if cols:
            any_diff.append(n)
        mc = [c for c in MASS_COLS if o.get(c) != w.get(c)]
        if mc:
            mass_diff.append({"histogram": n, "final_state": w["final_state"],
                              **{c: [o.get(c), w.get(c)] for c in mc}})
    out["n_rows_changed"] = len(any_diff) + len(out["only_new"]) + len(out["only_old"])
    out["n_rows_start_mass_columns_changed"] = len(mass_diff)
    out["n_mc_first_changed"] = sum("mc_first_filled_gev" in d for d in mass_diff)
    out["n_common_start_changed"] = sum("common_start_gev" in d for d in mass_diff)
    out["n_data_first_changed"] = sum("data_first_filled_gev" in d for d in mass_diff)
    out["rows_start_mass_columns_changed"] = mass_diff
    with open(sys.argv[3], "w") as f:
        json.dump(out, f, indent=1)
    print({k: v for k, v in out.items() if k != "rows_start_mass_columns_changed"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
