#!/usr/bin/env python
"""Z-peak plots of the Nominal-6 build (29 Nov 2026). REPORT ONLY.

Calls the 25 Oct analysis function zpeak() (studies/fullrun_20261025/analysis/analyze_fullrun.py at the pin), exactly
as checks_v4.py does, with only two inputs replaced: the colour groups are the checks_n6.py GROUPS (they cover all 77
samples, incl. the D15 rare top and the 6 new samples; the 14 Nov groups drew neither), and the "missing" note says
what is really missing (QCD multijet, photon processes). The ratios do not depend on the groups (zpeak() sums every MC
record found in the scratch shards), so they must equal checks_v4.py's.

    python zpeak_plots_n6.py --pin-repo REPO_AT_PIN --data-runs DATA_RUNS --mc-scratch SCRATCH --build-dir B --out OUT
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_n6 import GROUPS, MISSING  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    for x in ("--pin-repo", "--data-runs", "--mc-scratch", "--build-dir", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--prefix", default="fullrun")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    built = set(json.loads((Path(a.build_dir) / f"{a.prefix}_build_report.json").read_text())["samples"])
    grouped = [str(r) for _, recs, _ in GROUPS for r in recs]
    if len(grouped) != len(set(grouped)) or set(grouped) != built:
        raise SystemExit(f"STOP: groups {len(set(grouped))} vs built {len(built)}: "
                         f"missing {sorted(built - set(grouped))} extra {sorted(set(grouped) - built)}")
    sys.path.insert(0, str(Path(a.pin_repo) / "studies" / "fullrun_20261025" / "analysis"))
    import analyze_fullrun as AF
    AF.GROUPS = GROUPS
    AF.MISSING_MC = MISSING
    res = AF.zpeak(Path(a.data_runs), Path(a.mc_scratch), out)
    res["groups"] = [[g, [str(r) for r in recs], c] for g, recs, c in GROUPS]
    (out / "zpeak_n6.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    for f, r in res["ratios"].items():
        print(f, {k: round(v["data_over_mc"], 4) for k, v in r.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
