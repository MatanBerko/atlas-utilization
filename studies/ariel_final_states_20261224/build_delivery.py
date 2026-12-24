#!/usr/bin/env python
"""Desktop delivery for Ariel (24 Dec 2026): README.md, results.csv, the count table, the new plots and copies of the
22 Dec mu mu + b b plots (b-mu LQ) and ee + b b data-alone plots. The LQ->be plots are NOT included; LQ plots of the
non-mu-mu-b final states (not_delivered/) are NOT included (Ariel's correction).

    python build_delivery.py --render DIR --dec22 ~/Desktop/BumpNet_CMS2016_bbll_for_Ariel_2026-12-22 \
        --dec22-csv ../ariel_bbll_20261221/results_100draws.csv --out ~/Desktop/BumpNet_CMS2016_for_Ariel_2026-12-24
"""
from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def f1(x):
    return f"{float(x):.1f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", required=True)
    ap.add_argument("--dec22", required=True)
    ap.add_argument("--dec22-csv", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out, ren, d22 = Path(a.out).expanduser(), Path(a.render).expanduser(), Path(a.dec22).expanduser()
    out.mkdir(parents=False, exist_ok=False)
    p1 = out / "1_corrected_bbll_test"
    (p1 / "ee_bb").mkdir(parents=True)
    shutil.copytree(d22 / "mumu_bb", p1 / "mumu_bb")
    shutil.copytree(d22 / "ee_bb" / "1_data_only", p1 / "ee_bb" / "1_data_only")
    shutil.copy2(HERE / "lq_bmu_counts_by_final_state.csv", p1 / "lq_bmu_counts_by_final_state.csv")
    p2 = out / "2_new_final_states"
    p2.mkdir()
    for d in sorted(ren.iterdir()):
        if d.is_dir() and d.name != "not_delivered":
            shutil.copytree(d, p2 / d.name)
    # results.csv: every delivered plot
    rows = []
    for r in csv.DictReader(open(HERE / "results_all.csv")):
        if r["delivered"] != "yes":
            continue
        r = {k: v for k, v in r.items() if k != "delivered"}
        r["plot_file"] = f"2_new_final_states/{r['plot_file']}" if r["plot_file"] else ""
        rows.append(r)
    stem = {"e1b1": "1D_l1b1", "e2b2": "1D_l2b2", "e1b2": "1D_l1b2", "e2b1": "1D_l2b1",
            "mu1b1": "1D_l1b1", "mu2b2": "1D_l2b2", "mu1b2": "1D_l1b2", "mu2b1": "1D_l2b1"}
    lab = {"e1b1": "m(e1, b1)", "e2b2": "m(e2, b2)", "e1b2": "m(e1, b2)", "e2b1": "m(e2, b1)",
           "mu1b1": "m(μ1, b1)", "mu2b2": "m(μ2, b2)", "mu1b2": "m(μ1, b2)", "mu2b1": "m(μ2, b1)"}
    for r in csv.DictReader(open(Path(a.dec22_csv))):
        fs = r["final_state"]
        if r["n_draws"] == "1":
            rows.append({"item": f"bbll_{fs}", "final_state": {"ee_bb": "2 electrons + 2 b-jets",
                         "mumu_bb": "2 muons + 2 b-jets"}[fs], "pipeline_category": {"ee_bb": "2e_0m_0j_2b",
                         "mumu_bb": "0e_2m_0j_2b"}[fs], "histogram": lab[r["histogram"]],
                         "plot_file": f"1_corrected_bbll_test/{fs}/1_data_only/{stem[r['histogram']]}.png",
                         "version": "data alone (fixed, no random draw)",
                         "data_alone_maxZ": r["maxZ_anywhere_median"],
                         "data_alone_maxZ_position_gev": r["maxZ_anywhere_position_gev"]})
        elif fs == "mumu_bb":
            M = r["lq_mass_gev"]
            rows.append({"item": "bbll_mumu_bb", "final_state": "2 muons + 2 b-jets", "pipeline_category": "0e_2m_0j_2b",
                         "histogram": lab[r["histogram"]], "lq_mass_gev": M,
                         "plot_file": f"1_corrected_bbll_test/mumu_bb/{'2' if M == '500' else '3'}_data_plus_LQ{M}/{stem[r['histogram']]}.png",
                         "version": f"data + LQ(b mu) M{M}, 100 random draws (22 Dec)",
                         "expected_LQ_events": r["expected_signal_events_in_histogram"],
                         "signal_region_gev": r["signal_region_gev"],
                         **{k: r[k] for k in r if k.startswith("maxZ_signal_region_")},
                         "maxZ_anywhere_median": r["maxZ_anywhere_median"],
                         "frac_max_anywhere_outside_signal_region": r["frac_max_anywhere_outside_signal_region"],
                         "data_alone_maxZ_signal_region": r["data_alone_maxZ_signal_region"],
                         "shown_draw": r["shown_draw"], "shown_seed": r["shown_seed"]})
    cols = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    with open(out / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    shutil.copy2(HERE / "README.md", out / "README.md")
    print(len(rows), "rows in results.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
