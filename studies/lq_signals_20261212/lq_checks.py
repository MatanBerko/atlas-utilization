#!/usr/bin/env python
"""
Checks a-e and the plots for the LQ signal delivery (12 Dec 2026), run on
the copied cluster outputs. Read only on its inputs; writes checks.json,
the per-sample table (CSV + Markdown) and one PNG per version.

  a. events read == events in the portal record (file read directly AND the
     driver's own n_read, Runs-tree count);
  b. sums of weights before / after selection, fraction passing;
  c. per file: histogram count, TH1D, no NaN/inf, no negative variance;
  d. standard vs nopeakcut: same names; nopeakcut >= standard bin by bin and
     equal wherever standard is filled; fraction removed by peak removal;
  e. muon + b-jet: the m0b0 histograms summed over all final-state
     categories (each event is in exactly one category): peak bin vs the
     nominal LQ mass, and the weight in that channel / selected weight.

Usage: python lq_checks.py --inputs DIR --delivery DIR --out-dir DIR
  DIR (inputs) holds event_sums/, build_reports/, compare.json,
  shards_identical.json; DIR (delivery) holds the 14 ROOT files.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import uproot  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
VERSIONS = ("standard", "nopeakcut")
MUB = re.compile(r"^ROI_mass_m0b0_cat_")
DATE = "2026-12-12"


def load_hists(path: pathlib.Path) -> dict:
    out = {}
    with uproot.open(path) as f:
        for k in f.keys():
            h = f[k]
            out[k.split(";")[0]] = {"cls": h.classname, "values": h.values(),
                                    "variances": np.asarray(h.variances()),
                                    "edges": h.axis().edges(),
                                    "flow": h.values(flow=True)}
    return out


def mub_sum(hists: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    names = [k for k in hists if MUB.match(k)]
    if not names:
        return None, None, None, 0
    v = sum(hists[k]["values"] for k in names)
    e = sum(hists[k]["variances"] for k in names)
    return v, e, hists[names[0]]["edges"], len(names)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--inputs", required=True)
    p.add_argument("--delivery", required=True)
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()
    inp, dlv, out = map(pathlib.Path, (a.inputs, a.delivery, a.out_dir))
    out.mkdir(parents=True, exist_ok=True)
    samples = json.loads((HERE / "samples.json").read_text())["records"]

    checks = {"compare_with_background_builder": json.loads((inp / "compare.json").read_text()),
              "production_vs_audit_shards": json.loads((inp / "shards_identical.json").read_text()),
              "samples": {}}
    rows, mub_curves, ok = [], {v: {} for v in VERSIONS}, True
    ok &= checks["compare_with_background_builder"]["all_pass"]
    ok &= checks["production_vs_audit_shards"]["all_identical"]

    for rid, s in samples.items():
        es = json.loads((inp / "event_sums" / f"record{rid}.json").read_text())
        rep = json.loads((inp / "build_reports" / f"{s['out_stem']}_build_report.json").read_text())
        allv, sel = es["all_events"], es["selected_five_flag_union"]
        c = {}
        # a.
        c["a_events"] = {"portal": s["n_events_portal"], "file_read": allv["n_events"],
                         "driver_n_read": es["driver_metadata"]["n_read"],
                         "runs_tree_count": es["driver_metadata"]["mc_sigma_w_self_check"]["runs_gen_event_count"]}
        c["a_pass"] = len({*c["a_events"].values()}) == 1
        # b.
        c["b_weights"] = {
            "sum_genweight_all": allv["sum_genweight"],
            "sum_genweight_runs_tree": es["driver_metadata"]["mc_sigma_w_self_check"]["runs_gen_event_sumw"],
            "sum_genweight_x_l1pf_all": allv["sum_genweight_x_l1prefire"],
            "n_selected": sel["n_events"], "sum_genweight_selected": sel["sum_genweight"],
            "sum_genweight_x_l1pf_selected": sel["sum_genweight_x_l1prefire"],
            "fraction_events_passing": sel["n_events"] / allv["n_events"],
            "fraction_weight_passing": sel["sum_genweight_x_l1prefire"] / allv["sum_genweight_x_l1prefire"],
            "n_genweight_negative": allv["n_genweight_negative"],
            "genweight_min": allv["genweight_min"], "genweight_max": allv["genweight_max"],
            "cross_section_branches_in_file": allv["cross_section_branches"],
        }
        c["b_pass"] = abs(allv["sum_genweight"] - c["b_weights"]["sum_genweight_runs_tree"]) <= 1e-6 * abs(allv["sum_genweight"])
        # c.
        hv = {}
        for v in VERSIONS:
            path = dlv / f"{s['out_stem']}_{v}_{DATE}.root"
            hv[v] = load_hists(path)
            vals = [h["values"] for h in hv[v].values()]
            var = [h["variances"] for h in hv[v].values()]
            c[f"c_{v}"] = {
                "file": path.name, "n_histograms": len(hv[v]),
                "all_TH1D": all(h["cls"] == "TH1D" for h in hv[v].values()),
                "n_bins_each": sorted({len(x) for x in vals}),
                "total_sum_w": float(sum(x.sum() for x in vals)),
                "total_entries_report": int(sum(d.get("n_raw_entries", 0) for d in rep["versions"][v]["per_histogram"].values())),
                "any_nan_or_inf": bool(any(~np.isfinite(x).all() for x in vals + var)),
                "any_negative_variance": bool(any((x < 0).any() for x in var)),
                "any_negative_content": bool(any((x < 0).any() for x in vals)),
                "flow_bins_zero": bool(all(h["flow"][0] == 0 and h["flow"][-1] == 0 for h in hv[v].values())),
            }
        c["c_pass"] = all(c[f"c_{v}"]["all_TH1D"] and not c[f"c_{v}"]["any_nan_or_inf"]
                          and not c[f"c_{v}"]["any_negative_variance"] and c[f"c_{v}"]["flow_bins_zero"]
                          for v in VERSIONS)
        # d.
        names_s, names_n = set(hv["standard"]), set(hv["nopeakcut"])
        ge = eq = True
        removed = {}
        for k in sorted(names_s & names_n):
            vs, vn = hv["standard"][k]["values"], hv["nopeakcut"][k]["values"]
            ge &= bool((vn >= vs).all())
            filled = vs != 0
            eq &= bool(np.array_equal(vs[filled], vn[filled]))
            removed[k] = (float(vn.sum()), float(vs.sum()))
        tot_n = sum(x[0] for x in removed.values())
        tot_s = sum(x[1] for x in removed.values())
        top = sorted(removed.items(), key=lambda kv: -kv[1][0])[:5]
        c["d"] = {"same_names": names_s == names_n, "nopeakcut_ge_standard_every_bin": ge,
                  "equal_where_standard_filled": eq,
                  "fraction_removed_by_peak_removal_all_histograms": 1 - tot_s / tot_n,
                  "largest_5_histograms": {k: {"sum_w_nopeakcut": n, "sum_w_standard": st,
                                               "fraction_removed": 1 - st / n}
                                           for k, (n, st) in top}}
        c["d_pass"] = c["d"]["same_names"] and ge and eq
        # e.
        e = {"n_m0b0_histograms": 0}
        for v in VERSIONS:
            vals, var, edges, n = mub_sum(hv[v])
            e["n_m0b0_histograms"] = n
            if vals is None:
                continue
            i = int(np.argmax(vals))
            mub_curves[v][rid] = (vals, edges)
            e[v] = {"peak_bin_gev": [float(edges[i]), float(edges[i + 1])],
                    "peak_minus_nominal_gev": float(0.5 * (edges[i] + edges[i + 1]) - s["mass_gev"]),
                    "sum_w": float(vals.sum()),
                    "fraction_of_selected_weight": float(vals.sum() / sel["sum_genweight_x_l1prefire"]),
                    "first_filled_gev": float(edges[np.nonzero(vals)[0][0]])}
        c["e_mu_b"] = e
        checks["samples"][rid] = {"sample": s["sample"], **c}
        ok &= c["a_pass"] and c["b_pass"] and c["c_pass"] and c["d_pass"]
        rows.append({
            "sample": s["sample"], "record": rid, "miniaodsim_record": ",".join(s["miniaodsim_record"]),
            "files": s["n_files_portal"], "events_generated": allv["n_events"],
            "sum_genWeight": allv["sum_genweight"], "sum_genWeight_x_L1PreFiringWeight_Nom": allv["sum_genweight_x_l1prefire"],
            "events_selected": sel["n_events"],
            "sum_genWeight_x_L1PreFiringWeight_Nom_selected": sel["sum_genweight_x_l1prefire"],
            "fraction_events_selected": c["b_weights"]["fraction_events_passing"],
            "fraction_weight_selected": c["b_weights"]["fraction_weight_passing"],
            "histograms_standard": c["c_standard"]["n_histograms"],
            "histograms_nopeakcut": c["c_nopeakcut"]["n_histograms"],
            "mu_b_peak_bin_gev": "-".join(f"{x:g}" for x in e["nopeakcut"]["peak_bin_gev"]) if "nopeakcut" in e else "",
            "mu_b_fraction_of_selected": e.get("nopeakcut", {}).get("fraction_of_selected_weight", ""),
            "generator_cross_section": "not in the record or file metadata",
        })

    checks["all_pass"] = bool(ok)
    (out / "checks.json").write_text(json.dumps(checks, indent=2))
    with open(out / f"CMS_2016GH_LQToBMu_signals_table_{DATE}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # Plots: small multiples, one panel per sample, the summed m0b0 spectrum
    # (shape: unit area, 50 GeV display bins), dashed line at the nominal mass.
    for v in VERSIONS:
        fig, axes = plt.subplots(2, 4, figsize=(14, 6.4), constrained_layout=True)
        for ax, (rid, s) in zip(axes.flat, samples.items()):
            if rid not in mub_curves[v]:
                ax.set_axis_off()
                continue
            vals, edges = mub_curves[v][rid]
            vb = vals.reshape(-1, 5).sum(axis=1)
            eb = edges[::5]
            area = vb.sum()
            ax.stairs(vb / area if area else vb, eb, color="#2a6fdb", linewidth=1.6)
            ax.axvline(s["mass_gev"], color="#555555", linestyle="--", linewidth=1.2)
            ax.set_xlim(0, max(2.2 * s["mass_gev"], 1500))
            ax.set_title(f"{s['sample']}  (rec {rid})", fontsize=10)
            ax.set_xlabel("m(leading μ, leading b-jet) [GeV]", fontsize=9)
            ax.grid(alpha=0.25, linewidth=0.6)
            ax.tick_params(labelsize=8)
        axes.flat[-1].set_axis_off()
        axes.flat[-1].text(0.0, 0.5,
                           f"version: {v}\n\nm0b0 histograms summed over\nall final-state categories,\n"
                           "unit area, 50 GeV display bins\n(files have 10 GeV bins).\n\n"
                           "dashed line = nominal LQ mass\n\nweights: genWeight ×\nL1PreFiringWeight_Nom (no\ncross-section normalisation)",
                           fontsize=10, va="center")
        fig.suptitle(f"CMS 2016GH LQ → bμ signal samples: μ + b-jet mass ({v})", fontsize=12)
        fig.savefig(out / f"CMS_2016GH_LQToBMu_mu_b_mass_{v}_{DATE}.png", dpi=130)
        plt.close(fig)
    print(json.dumps({"all_pass": checks["all_pass"]}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
