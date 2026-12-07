"""
Turn the scratch comparison (compare_runs.py output) into the small committed
result files.

Usage:  python summarize_results.py CMP_ALL_JSON PROCESSED_JSONL OUT_DIR
Writes  OUT_DIR/summary.json and OUT_DIR/summary_tables.md
"""
import json
import os
import sys

SHORT = {
    "ROI_mass_m0m1_cat_0ex_2mx_0jx_0bx_width_10.0": "Z dimuon m0m1",
    "ROI_mass_e0m0_cat_1ex_1mx_1jx_0bx_width_10.0": "e-mu e0m0",
    "ROI_mass_e0m0j0_cat_1ex_1mx_1jx_0bx_width_10.0": "e-mu-jet e0m0j0",
    "ROI_mass_m0j0_cat_0ex_1mx_2jx_0bx_width_10.0": "gap above peak m0j0",
    "ROI_mass_j0j1_cat_0ex_0mx_4jx_0bx_width_10.0": "two peaks j0j1",
    "ROI_mass_e0j0j1j2_cat_1ex_0mx_3jx_0bx_width_10.0": "15/batch e0j0j1j2",
    "ROI_mass_e0e1_cat_3ex_0mx_0jx_0bx_width_10.0": "8/batch e0e1",
    "ROI_mass_e0e2_cat_3ex_0mx_0jx_0bx_width_10.0": "8/batch e0e2",
    "ROI_mass_e0e1j0_cat_2ex_0mx_2jx_0bx_width_10.0": "only batch 13 e0e1j0",
    "ROI_mass_m0m1m2_cat_0ex_3mx_0jx_0bx_width_10.0": "only batch 7 (60 ev) m0m1m2",
    "ROI_mass_m0j0j1_cat_0ex_1mx_3jx_0bx_width_10.0": "total 95 m0j0j1",
}
RUN_LABEL = {
    "ref": "single job (a)", "seq": "20 jobs sequential (b)", "par_r1": "20 jobs parallel (b)",
    "b1fix": "PROTOTYPE: B1 fixed only", "o1": "PROTOTYPE: O1 two-pass",
    "lockstag_hold10": "parallel, injected 10 s lock (jobs 1-4 failed)", "lockstag_hold12": "parallel, injected 12 s lock",
    "lockstag_hold15": "parallel, injected 15 s lock (jobs 1-14 failed)",
}


def fmt(x):
    return "-" if x is None else (f"{x:.0f}" if abs(x - round(x)) < 1e-9 else f"{x:.4g}")


def main(cmp_path, processed_path, out_dir):
    cmp = json.load(open(cmp_path))
    processed = [json.loads(l) for l in open(processed_path)] if os.path.exists(processed_path) else []
    summary = {"histogram_level": {}, "processed_level": processed}
    md = ["# Result tables (VERIFIED BY RUNNING, synthetic shards, 7 Dec 2026)", "",
          "Columns: total content of the merged histogram (events for data, sum of weights for MC),",
          "first and last non-empty bin edge in GeV. `a` = single job (reference).", ""]
    for key, block in cmp["comparisons"].items():
        runs = block["runs"]
        summary["histogram_level"][key] = {
            "reference_histograms": block["reference_histograms"],
            "parallel_repeats_identical_to_each_other": block.get("parallel_repeats_identical_to_each_other"),
            "parallel_identical_to_sequential": block.get("parallel_identical_to_sequential"),
            "runs": {},
        }
        for tag, e in runs.items():
            ent = {k: e.get(k) for k in ("postproc_failed_jobs", "hist_failed_jobs", "merge_rc", "merged_file",
                                         "only_in_reference", "only_in_run", "n_common", "n_bit_identical")}
            ent["log_error_files"] = len(e.get("log_error_hits", {}))
            ent["database_is_locked_files"] = sum(1 for v in e.get("log_error_hits", {}).values() if "database is locked" in v)
            if "per_histogram" in e:
                ent["per_histogram"] = {SHORT.get(n, n): {k: v[k] for k in ("sum_ref", "sum_run", "n_bins_differ",
                                                                           "max_rel_bin_diff", "first_edge_ref", "first_edge_run",
                                                                           "last_edge_ref", "last_edge_run", "bit_identical")}
                                        for n, v in e["per_histogram"].items()}
            summary["histogram_level"][key]["runs"][tag] = ent
        show = [t for t in ("seq", "par_r1", "b1fix", "o1", "lockstag_hold10", "lockstag_hold15") if t in runs and "per_histogram" in runs[t]]
        md += [f"## {key}", "",
               f"Parallel repeats identical to each other: {block.get('parallel_repeats_identical_to_each_other')}; "
               f"parallel identical to sequential: {block.get('parallel_identical_to_sequential')}.", ""]
        hdr = "| histogram | a: total | a: start | a: end | " + " | ".join(
            f"{RUN_LABEL[t]}: total / start / end" for t in show) + " |"
        md += [hdr, "|" + "---|" * (4 + len(show))]
        names = block["reference_histograms"] or []
        for n in names:
            ref_row = runs["ref"]["per_histogram"][n]
            cells = [SHORT.get(n, n), fmt(ref_row["sum_ref"]), fmt(ref_row["first_edge_ref"]), fmt(ref_row["last_edge_ref"])]
            for t in show:
                v = runs[t]["per_histogram"].get(n)
                if v is None:
                    cells.append("MISSING")
                elif v["bit_identical"]:
                    cells.append("identical")
                else:
                    cells.append(f"{fmt(v['sum_run'])} / {fmt(v['first_edge_run'])} / {fmt(v['last_edge_run'])}"
                                 + (f" (max rel diff {v['max_rel_bin_diff']:.1e})" if v["max_rel_bin_diff"] < 1e-9 else ""))
            md.append("| " + " | ".join(cells) + " |")
        md.append("")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    with open(os.path.join(out_dir, "summary_tables.md"), "w") as fh:
        fh.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
