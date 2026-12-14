#!/usr/bin/env python
"""
MC "nopeakcut" background (14 Dec 2026, Maryna's request): the 13 Dec 2026 MC
(tails rebuild, exclude_outliers = false; delivered in CMS_delivary_13_Dec/MC)
rebuilt WITHOUT the left-side peak removal. Nothing else changes.

This is studies/tails_rebuild_20261212/tails_build_mc.py (the driver that made
the 13 Dec MC) with ONE added switch, --peak-removal:

  on  (DEFAULT) -- exactly the 13 Dec behaviour: Z cut, 10 TeV cap, the peak
                   removal at the combined weighted rightmost-highest peak of
                   each histogram name, main part and tail in ONE histogram.
  off           -- the same, except the peak mass handed to the builder's
                   postprocess_in_lockstep is None, so no entries below the
                   peak are removed. This is the LQ "nopeakcut" mechanism
                   (studies/lq_signals_20261212/lq_build.py: peak_mass None).
                   The Z cut and the 10 TeV cap are applied as before.

Several values may be given (--peak-removal on off): the arrays are read once
and each version is written to <out-dir>/peak_<value>/.

Inputs, exactly as on 13 Dec: the 29 Nov build's KEPT scratch
(full/scratch_20261129, 1,867 shards that already carry the sigma x L weights at
16.393 fb^-1, the multiplicity rule and the min-events rule). Each record's
shards are COPIED to node-local disk and read there (they are SQLite in WAL
mode; never opened in place). The builder code is imported from the CLEAN
checkout of 6de9d3e; no file of it is edited.

Proofs done here (any failure = STOP, exit 1, nothing new written):
  - the recomputed combined cuts equal the 29 Nov build report, per name;
  - the 13 Dec reference files (--ref-dir, a node-local COPY of the 13 Dec
    mc_build folder) are compared with the "on" version, if it is built:
    same names, every bin's content and sum w^2 equal bit for bit.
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


def cuts_for_version(cuts_by_name: dict, peak_removal: str) -> dict:
    """The per-name cuts handed to the builder. 'on' = unchanged (13 Dec);
    'off' = the same dict with peak_mass None (LQ nopeakcut mechanism)."""
    if peak_removal == "on":
        return cuts_by_name
    if peak_removal == "off":
        return {n: {**c, "peak_mass": None} for n, c in cuts_by_name.items()}
    raise ValueError(peak_removal)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="clean checkout of 6de9d3e")
    ap.add_argument("--old-build", required=True, help="full/build_20261129 (only its report JSON is read)")
    ap.add_argument("--scratch", required=True, help="full/scratch_20261129 (read only, copied per record)")
    ap.add_argument("--local", required=True, help="node-local folder for the per-record copies")
    ap.add_argument("--ref-dir", default=None, help="node-local COPY of the 13 Dec mc_build folder")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--out-prefix", default="fullrun")
    ap.add_argument("--peak-removal", nargs="+", choices=["on", "off"], default=["on"],
                    help="on (default) = the 13 Dec behaviour; off = nopeakcut")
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

    # ---- read every record's arrays from node-local copies of its scratch shards (as 13 Dec)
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
    if cut_mismatch:
        raise SystemExit(f"STOP: combined cuts differ from the 29 Nov report: {cut_mismatch[:20]}")

    # ---- the 13 Dec tails-kept wrapper, unchanged
    original = bmd.postprocess_in_lockstep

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

    versions = list(dict.fromkeys(a.peak_removal))
    hists = {v: {} for v in versions}
    vdiag = {v: {} for v in versions}
    bmd.postprocess_in_lockstep = keep_tail
    try:
        for rid in record_order:
            arrays = arrays_by_record.pop(rid)
            for v in versions:
                d = copy.deepcopy(diags[rid])
                hists[v][rid] = bmd.histograms_from_name_arrays(arrays, d, args, cuts_for_version(cuts_by_name, v))
                vdiag[v][rid] = {k: {kk: vv for kk, vv in x.items() if kk != "negative_bin_inventory"}
                                 for k, x in d["per_histogram"].items()}
            del arrays
            print(f"[{rid}] " + " / ".join(f"{v}: {len(hists[v][rid])}" for v in versions) + " histogram(s)",
                  flush=True)
    finally:
        bmd.postprocess_in_lockstep = original

    # ---- control: the "on" version must equal the 13 Dec files bin for bin
    def compare(path, hs):
        bad = []
        with uproot.open(path) as f:
            keys = {k.split(";")[0] for k in f.keys()}
            want = {roi_key(n, upstream_width_suffix=True): x for n, x in hs.items()}
            if keys != set(want):
                bad.append(["names differ", sorted(keys ^ set(want))[:10]])
            for k in sorted(keys & set(want)):
                h = f[k]
                if not (np.array_equal(h.values(flow=False), want[k][0])
                        and np.array_equal(h.variances(flow=False), want[k][1])
                        and np.array_equal(h.axis().edges(), want[k][2])):
                    bad.append(k)
        return bad

    control = None
    if "on" in versions and a.ref_dir:
        ref = Path(a.ref_dir)
        res = {rid: compare(ref / f"{a.out_prefix}_record{rid}_mc.root", hists["on"][rid])
               for rid in record_order}
        res["summedSM"] = compare(ref / f"{a.out_prefix}_summedSM_mc.root", bmd.sum_histograms(hists["on"]))
        n_bad = sum(len(x) for x in res.values())
        control = {"n_files_compared": len(res), "n_differences": n_bad,
                   "differences": {k: x for k, x in res.items() if x}, "pass": n_bad == 0}
        print("control vs 13 Dec:", {k: x for k, x in control.items() if k != "differences"}, flush=True)
        if not control["pass"]:
            out.mkdir(parents=True)
            (out / "nopeakcut_mc_report.json").write_text(json.dumps({"control": control}, indent=1, default=str))
            raise SystemExit("STOP: peak removal ON does not reproduce the 13 Dec files; nothing new is written")

    # ---- write with the builder's own writer
    out.mkdir(parents=True)
    written = {}
    for v in versions:
        vd = out / f"peak_{v}"
        vd.mkdir()
        for rid in record_order:
            if hists[v][rid]:
                p = vd / f"{a.out_prefix}_record{rid}_mc.root"
                written[f"peak_{v}/{p.name}"] = bmd.write_weighted_root(p, hists[v][rid])
        summed = bmd.sum_histograms(hists[v])
        p = vd / f"{a.out_prefix}_summedSM_mc.root"
        written[f"peak_{v}/{p.name}"] = bmd.write_weighted_root(p, summed)

    report = {
        "what": "MC nopeakcut (14 Dec 2026): the 13 Dec tails-kept MC refill with a --peak-removal switch",
        "mc_code_pin": MC_PIN, "repo": str(repo), "inputs_scratch": str(scratch), "old_build": str(old_dir),
        "options": opts, "versions": versions, "record_order": record_order,
        "combined_cuts_equal_29nov_report": True,
        "control_vs_13dec": control,
        "n_histograms": {v: {"summed": len(bmd.sum_histograms(hists[v])),
                             "per_record": {r: len(hists[v][r]) for r in record_order}} for v in versions},
        "combined_cuts": cuts_by_name,
        "per_record_postprocessing": vdiag,
        "outputs": written,
    }
    (out / "nopeakcut_mc_report.json").write_text(json.dumps(report, indent=1, default=str) + "\n")
    print("done; wrote", len(written), "files", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
