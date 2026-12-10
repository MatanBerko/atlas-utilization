"""
End-to-end check that batch post-processing gives the single job's output,
through main.py exactly as submit_data.sh runs it (scan, post-processing
array, histogram array, merge). Synthetic shards only.

For every case: one single post-processing job (the reference) and the
batch runs on the same shards; each run makes histograms with
exclude_outliers false and true. A batch run passes when every job exits 0,
the processed (mass, weight) values are identical, the histogram list is
the same, and the histograms are bit-identical (data) or within 1e-12
relative (MC: weights are summed in a different order).

Usage:  python tests/run_batch_postproc_matrix.py WORK [--full] [--out JSON]
Without --full it runs REDUCED_SET (what the pytest test runs).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batch_postproc_harness as harness  # noqa: E402

MC_REL_TOL = 1e-12

# (kind, min_events_per_fs, number of batches, batch runs: (tag, parallel))
REPEATS_20 = [("seq", False), ("par_r1", True), ("par_r2", True), ("par_r3", True)]
FULL_SET = [(kind, me, 20, REPEATS_20) for kind in ("data", "mc") for me in (10, 100)] + [
    (kind, me, n, [("par", True)]) for kind in ("data", "mc") for me in (10, 100) for n in (3, 7, 25)
]
REDUCED_SET = [("data", 100, 3, [("par", True)]), ("mc", 10, 3, [("seq", False)])]


def _all_zero(status):
    rcs = list(status["postproc_rc"].values())
    for h in status["hist"].values():
        rcs += list(h["hist_rc"].values()) + [h["merge_rc"]]
    return all(rc == 0 for rc in rcs)


def run_case(work, kind, min_events, n_batches, batch_runs):
    shards_root = os.path.join(work, f"shards{n_batches}")
    if not os.path.exists(os.path.join(shards_root, kind, f"im_batch_{n_batches}.sqlite")):
        harness.make_shards(shards_root, n_batches)
    shards_dir = os.path.join(shards_root, kind)
    case = f"{kind}_me{min_events}_n{n_batches}"
    ref_dir = os.path.join(work, "runs", f"{case}_single")
    ref = harness.run_chain(shards_dir, ref_dir, "single", n_batches, min_events)
    ref_processed = harness.load_processed(os.path.join(ref_dir, "im_arrays_processed"))
    ref_hists = {e: harness.read_hists(ref["hist"][e]["merged"]) for e in ref["hist"]}

    rows = []
    for tag, parallel in batch_runs:
        run_dir = os.path.join(work, "runs", f"{case}_{tag}")
        status = harness.run_chain(shards_dir, run_dir, "batch", n_batches, min_events, parallel=parallel)
        processed = harness.compare_processed(
            ref_processed, harness.load_processed(os.path.join(run_dir, "im_arrays_processed")))
        row = {"case": case, "run": tag, "jobs_ok": _all_zero(status) and _all_zero(ref),
               "processed_identical": processed["identical"], "n_processed_signatures": processed["n_signatures"],
               "postproc_sec": status["postproc_sec"], "hist": {}}
        ok = row["jobs_ok"] and processed["identical"]
        for excl, h in status["hist"].items():
            if h["merged"] is None or ref["hist"][excl]["merged"] is None:
                row["hist"][excl] = {"merged": False}
                ok = False
                continue
            c = harness.compare_hists(ref_hists[excl], harness.read_hists(h["merged"]))
            if kind == "data":
                hist_ok = c["same_list"] and c["n_bit_identical"] == c["n_histograms"]
            else:
                hist_ok = c["same_list"] and c["max_rel_diff"] <= MC_REL_TOL
            row["hist"][excl] = {k: c[k] for k in ("same_list", "n_histograms", "n_bit_identical", "max_rel_diff")}
            row["hist"][excl]["pass"] = hist_ok
            ok = ok and hist_ok
        row["pass"] = ok
        rows.append(row)
    return rows


def run_matrix(work, cases):
    rows = []
    for case in cases:
        rows += run_case(work, *case)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("work")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--out")
    args = parser.parse_args()
    rows = run_matrix(args.work, FULL_SET if args.full else REDUCED_SET)
    for r in rows:
        hist = "  ".join(f"{e}: {h.get('n_bit_identical')}/{h.get('n_histograms')} identical, "
                         f"max rel {h.get('max_rel_diff', float('nan')):.1e}" for e, h in r["hist"].items())
        print(f"{'PASS' if r['pass'] else 'FAIL'}  {r['case']:18s} {r['run']:7s} jobs_ok={r['jobs_ok']} "
              f"processed_identical={r['processed_identical']}  {hist}")
    if args.out:
        with open(args.out, "w") as fh:
            json.dump(rows, fh, indent=1)
    print(f"{sum(r['pass'] for r in rows)}/{len(rows)} batch runs pass")
    return 0 if all(r["pass"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
