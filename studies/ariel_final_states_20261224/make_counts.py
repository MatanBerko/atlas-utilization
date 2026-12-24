#!/usr/bin/env python
"""Part 1 (24 Dec 2026): where the LQToBMu events land, per final-state category.

Sources (read only):
  - the 12 Dec lq_build.py build reports of 42411 (M500) and 42425 (M700): final_state_population_before_prune =
    per capped (upstream40) category: raw simulated events, Sum genWeight (union mask applied = weighted_yield_union);
  - item 4 (2 mu + 2 b + >= 2 jets, not a pipeline category): extract_item4.py output (job), exact labels
    0e_2m_<k>j_2b with k >= 2; these events are PART of the mumu+bb category (the pipeline drops their jets);
  - data events per category: multiplicity_rule_fullrun.json of the zcut_on_peak_off data build (the 21 Dec data).
Expected events = Sum genWeight x scale (approved 13 Dec: 0.126782 / 0.125892 = sigma x L / Sigma genWeight);
all expected LQ events = scale x Sigma genWeight of the whole sample = sigma(NLO+NNLL) x 16.393 fb^-1.

    python make_counts.py --reports DIR --item4 item4_report.json --data-mult multiplicity.json --csv OUT.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fs_common as F  # noqa: E402

ROWS = [("ee+bb (21 Dec)", "2e_0m_0j_2b"), ("e mu b b (item 1)", "1e_1m_0j_2b"), ("mu mu b j (item 2)", "0e_2m_1j_1b"),
        ("mu mu j j (item 3)", "0e_2m_2j_0b"), ("mu mu b b j j (item 4, part of mu mu b b)", "ITEM4"),
        ("mu mu b (item 5)", "0e_2m_0j_1b"), ("mu mu b b (item 6, reference)", "0e_2m_0j_2b")]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", required=True)
    ap.add_argument("--item4", required=True)
    ap.add_argument("--data-mult", required=True)
    ap.add_argument("--csv", required=True)
    a = ap.parse_args()
    i4 = json.loads(Path(a.item4).read_text())
    dm = json.loads(Path(a.data_mult).read_text())
    data_cap = dm["final_state_events_before_min_events_rule"]
    data_ex = dm["final_state_events_exact_labels"]
    rows, info = [], {}
    for M in F.MASSES:
        rep = json.loads((Path(a.reports) / f"CMS_2016GH_LQToBMu_M-{M}_pair_signal_build_report.json").read_text())
        pop = rep["final_state_population_before_prune"]
        sgw = rep["sigma_w_reported_not_applied"]
        k = F.SCALES[M]
        total = sgw * k
        in_any = sum(v["weighted_yield_union"] for v in pop.values()) * k
        info[M] = {"all_expected": total, "in_any_category": in_any, "n_categories": len(pop),
                   "sum_genweight": sgw}
        for label, cat in ROWS:
            if cat == "ITEM4":
                labs = {l: v for l, v in i4[f"LQ{M}"]["labels"].items() if int(l.split("_")[2][:-1]) >= 2}
                raw = sum(v["n_kept"] for v in labs.values())
                w = sum(v["sum_w"] for v in labs.values())
                nd = sum(v for l, v in data_ex.items() if l.startswith("0e_2m_") and l.endswith("j_2b")
                         and int(l.split("_")[2][:-1]) >= 2)
                catname = "0e_2m_>=2j_2b (exact labels; pipeline puts them in 0e_2m_0j_2b)"
            else:
                v = pop.get(cat, {"n_events": 0, "weighted_yield_union": 0.0})
                raw, w, nd, catname = v["n_events"], v["weighted_yield_union"], data_cap.get(cat, 0), cat
            rows.append({"lq_mass_gev": M, "final_state": label, "pipeline_category": catname,
                         "raw_simulated_events": raw, "expected_events_2016": round(w * k, 2),
                         "fraction_of_all_expected_LQ_events": round(w * k / total, 4),
                         "data_events_in_category": nd})
    with open(a.csv, "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    for r in rows:
        print(r)
    print(json.dumps(info, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
