#!/usr/bin/env python
"""
Tails rebuild (12 Dec 2026), MC: the 29 Nov 2026 Nominal-6 build (77 samples,
PBS 5677827, code pin 6de9d3e) with exactly ONE change -- exclude_outliers =
false: the tail after the first empty bin is kept in the SAME histogram as the
main part.

Inputs: the 29 Nov build's KEPT scratch (full/scratch_20261129/). It holds the
exact shards that build histogrammed: copied, `_mcw` weights written (sigma x
16.393 fb^-1 / Sigma-w, caps applied), multiplicity rule upstream40 applied and
the >= 100-events-per-final-state rule applied once on all 1,867 shards. Those
steps are NOT redone. Nothing in the scratch is opened in place: the shards are
SQLite files in WAL mode (-wal/-shm next to them), and even a read-only open may
touch the -shm file, so each record's files are COPIED to node-local disk, read
there with the builder's own reader, and the copy is deleted.

From there everything is the builder's own code (imported from a CLEAN checkout
of 6de9d3e; no file is edited):
  name_arrays_for_shards  (five-flag event union, BumpNet names)
  combined_cuts           (Z cut, 10 TeV cap, weighted rightmost-highest peak on
                           the combined spectrum of all samples, per name)
  histograms_from_name_arrays -> postprocess_in_lockstep -> fill_weighted_fixed_grid
  sum_histograms, write_weighted_root (TH1D, exact Sumw2, data names, read-back)
The one change: postprocess_in_lockstep's result is wrapped so that
main = concat(main, tail) and tail = empty. The split mass is still computed
(it is reported) but no longer removes anything.

Proof of identical inputs: the same arrays are ALSO run through the unwrapped
builder (main only) and every bin (content and sum w^2) of all 77 per-sample
histograms and of the summed SM is compared BIT FOR BIT with the 29 Nov files,
and the recomputed combined cuts with the 29 Nov build report. Any difference
is a STOP (exit 1) and nothing new is trusted.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

MC_PIN = "6de9d3e605900a628bae372bdba4ea3308e9750f"
SHARD = "dataset_shard_rare4_inclusive.sqlite"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="clean checkout of 6de9d3e")
    ap.add_argument("--old-build", required=True, help="full/build_20261129 (read only)")
    ap.add_argument("--scratch", required=True, help="full/scratch_20261129 (read only, copied per record)")
    ap.add_argument("--local", required=True, help="node-local folder for the per-record copies")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--out-prefix", default="fullrun")
    a = ap.parse_args()

    repo = Path(a.repo).resolve()
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"], text=True).strip()
    if head != MC_PIN or dirty:
        raise SystemExit(f"STOP: {repo} is at {head} (dirty={bool(dirty)}), expected a clean {MC_PIN}")
    out = Path(a.out_dir)
    if out.exists():
        raise SystemExit(f"STOP: {out} exists; this driver never writes into an existing folder")
    old_dir, scratch, local = Path(a.old_build), Path(a.scratch), Path(a.local)

    sys.path.insert(0, str(repo))
    import uproot
    from studies.cms_mc_weights_v3.deliver import build_mc_delivery as bmd
    from studies.cms_datasets.deliver.build_dataset_delivery import roi_key

    old_report = json.loads((old_dir / f"{a.out_prefix}_build_report.json").read_text())
    opts = old_report["options"]
    args = SimpleNamespace(peak_on=opts["peak_on"], min_events_basis=opts["min_events_basis"],
                           min_events_per_fs=opts["min_events_per_fs"])
    if opts["peak_scope"] != "combined" or opts["min_events_basis"] != "raw":
        raise SystemExit(f"STOP: unexpected 29 Nov options {opts}")
    record_order = sorted(old_report["samples"], key=int)

    # ---- read every record's arrays from node-local copies of its scratch shards
    arrays_by_record, diags = {}, {}
    for rid in record_order:
        src = scratch / f"record_{rid}"
        dst = local / f"record_{rid}"
        dst.mkdir(parents=True)
        order = [w["file_index"] for w in old_report["samples"][rid]["weight_write_stats"]]
        shards = []
        for fi in order:
            for suffix in ("", "-wal", "-shm"):
                f = src / f"job_{fi}_{SHARD}{suffix}"
                if f.exists():
                    shutil.copy2(f, dst / f.name)
            if not (dst / f"job_{fi}_{SHARD}").exists():
                raise SystemExit(f"STOP: missing scratch shard {src}/job_{fi}_{SHARD}")
            shards.append(str(dst / f"job_{fi}_{SHARD}"))
        n_src = len([p for p in src.iterdir() if p.name.endswith(SHARD)])
        if n_src != len(order):
            raise SystemExit(f"STOP: record {rid}: {n_src} shards in scratch, {len(order)} in the 29 Nov report")
        arrays_by_record[rid], diags[rid] = bmd.name_arrays_for_shards(shards)
        shutil.rmtree(dst)
        print(f"[{rid}] {len(shards)} shard(s), {len(arrays_by_record[rid])} name(s)", flush=True)

    # ---- combined cuts, exactly as build(); compared with the 29 Nov report
    names = sorted(set().union(*(x.keys() for x in arrays_by_record.values())))
    cuts_by_name, cut_mismatch = {}, []
    for name in names:
        present = [arrays_by_record[r][name] for r in record_order if name in arrays_by_record[r]]
        cuts_by_name[name] = bmd.combined_cuts([(m, w) for m, w, _ in present], present[0][2], args.peak_on)
        if cuts_by_name[name] != old_report["combined_cuts"].get(name):
            cut_mismatch.append(name)
    if set(names) != set(old_report["combined_cuts"]):
        cut_mismatch.append("name sets differ")

    # ---- the one change
    original = bmd.postprocess_in_lockstep
    tails = {}

    def keep_tail(masses, weights, im_str, peak_on, cuts=None):
        pp = original(masses, weights, im_str, peak_on, cuts)
        if "main_masses" not in pp:
            return pp
        pp = dict(pp)
        pp["n_tail_kept"] = int(pp["outlier_masses"].size)
        pp["main_masses"] = np.concatenate([pp["main_masses"], pp["outlier_masses"]])
        pp["main_weights"] = np.concatenate([pp["main_weights"], pp["outlier_weights"]])
        pp["outlier_masses"] = pp["outlier_masses"][:0]
        pp["outlier_weights"] = pp["outlier_weights"][:0]
        return pp

    old_hists, new_hists, new_diag = {}, {}, {}
    for rid in record_order:
        arrays = arrays_by_record.pop(rid)
        bmd.postprocess_in_lockstep = original
        old_hists[rid] = bmd.histograms_from_name_arrays(arrays, copy.deepcopy(diags[rid]), args, cuts_by_name)
        bmd.postprocess_in_lockstep = keep_tail
        d = copy.deepcopy(diags[rid])
        new_hists[rid] = bmd.histograms_from_name_arrays(arrays, d, args, cuts_by_name)
        bmd.postprocess_in_lockstep = original
        new_diag[rid] = {k: {kk: vv for kk, vv in v.items() if kk != "negative_bin_inventory"}
                         for k, v in d["per_histogram"].items()}
        del arrays
        print(f"[{rid}] old {len(old_hists[rid])} / new {len(new_hists[rid])} histogram(s)", flush=True)

    # ---- proof: the main-only refill equals the 29 Nov files bit for bit
    def compare(path, hists):
        bad = []
        f = uproot.open(path)
        keys = {k.split(";")[0] for k in f.keys()}
        want = {roi_key(n, upstream_width_suffix=True): v for n, v in hists.items()}
        if keys != set(want):
            bad.append(["names differ", sorted(keys ^ set(want))[:10]])
        for k in sorted(keys & set(want)):
            h = f[k]
            if not (np.array_equal(h.values(flow=False), want[k][0])
                    and np.array_equal(h.variances(flow=False), want[k][1])
                    and len(h.axis().edges()) == len(want[k][2])
                    and np.allclose(h.axis().edges(), want[k][2], rtol=0, atol=1e-9)):
                bad.append(k)
        return bad

    repro = {}
    for rid in record_order:
        repro[rid] = compare(old_dir / f"{a.out_prefix}_record{rid}_mc.root", old_hists[rid])
    old_summed = bmd.sum_histograms(old_hists)
    repro["summedSM"] = compare(old_dir / f"{a.out_prefix}_summedSM_mc.root", old_summed)
    n_repro_bad = sum(len(v) for v in repro.values())
    proof = {"n_files_compared": len(repro), "n_differences": n_repro_bad,
             "differences": {k: v for k, v in repro.items() if v},
             "combined_cuts_equal_29nov_report": not cut_mismatch, "combined_cuts_mismatch": cut_mismatch[:20],
             "pass": n_repro_bad == 0 and not cut_mismatch}
    print("reproduction of the 29 Nov build:", {k: v for k, v in proof.items() if k != "differences"}, flush=True)
    out.mkdir(parents=True)
    if not proof["pass"]:
        (out / "tails_mc_report.json").write_text(json.dumps({"reproduction_proof": proof}, indent=1, default=str))
        raise SystemExit("STOP: the inputs do not reproduce the 29 Nov build; nothing new is written")

    # ---- write the new files with the builder's own writer
    written = {}
    for rid in record_order:
        if new_hists[rid]:
            p = out / f"{a.out_prefix}_record{rid}_mc.root"
            written[p.name] = bmd.write_weighted_root(p, new_hists[rid])
    summed = bmd.sum_histograms(new_hists)
    p = out / f"{a.out_prefix}_summedSM_mc.root"
    written[p.name] = bmd.write_weighted_root(p, summed)

    report = {
        "what": "tails rebuild (exclude_outliers = false) of the 29 Nov 2026 MC build",
        "mc_code_pin": MC_PIN, "repo": str(repo), "inputs_scratch": str(scratch), "old_build": str(old_dir),
        "options": opts, "record_order": record_order,
        "reproduction_proof": proof,
        "n_histograms": {"old_summed": len(old_summed), "new_summed": len(summed),
                         "per_record_old": {r: len(old_hists[r]) for r in record_order},
                         "per_record_new": {r: len(new_hists[r]) for r in record_order}},
        "combined_cuts": cuts_by_name,
        "per_record_postprocessing": new_diag,
        "outputs": written,
    }
    (out / "tails_mc_report.json").write_text(json.dumps(report, indent=1, default=str) + "\n")
    print("done; wrote", len(written), "files", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
