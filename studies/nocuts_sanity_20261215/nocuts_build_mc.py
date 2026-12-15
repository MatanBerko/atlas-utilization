#!/usr/bin/env python
"""
"No cuts" sanity build (15 Dec 2026), MC: the 13 Dec MC (tails rebuild,
exclude_outliers = false; delivered in CMS_delivary_13_Dec/MC) rebuilt with TWO
switches. Both default to the 13 Dec behaviour:

  --z-cut on|off          on (default): the Z cut (Z_PEAK_CUTOFF = 110 GeV,
                          masses below 110 GeV removed when the mass combination
                          holds a same-flavour lepton pair). off: the builder's
                          z_peak_keep_mask keeps every entry.
  --peak-removal on|off   on (default): the left-side peak removal at the
                          combined weighted rightmost-highest peak of each name.
                          off: peak mass None (the LQ / 14 Dec nopeakcut
                          mechanism), so nothing below the peak is removed.

This is studies/mc_nopeakcut_20261214/nopeakcut_build_mc.py (14 Dec; itself the
13 Dec driver plus --peak-removal) with the Z switch added. The 10 TeV cap, the
tails kept in the same histogram, the weights and the min-events rule (applied
in the 29 Nov scratch, before any of these cuts) are unchanged.

Several settings may be built from ONE read of the inputs with
--also ZCUT:PEAK [ZCUT:PEAK ...] (e.g. --also on:off off:off). Each setting is
written to <out-dir>/zcut_<z>_peak_<p>/.

Combined cuts: with the Z cut ON they are recomputed and must equal the 29 Nov
report (as on 13 and 14 Dec). With the Z cut OFF they are recomputed with the Z
cut off (this only matters if peak removal is on: with both off nothing of them
is used except the 10 TeV cap, which is not part of them).

Inputs, exactly as on 13 and 14 Dec: the 29 Nov build's KEPT scratch
(full/scratch_20261129). Each record's shards are COPIED to node-local disk and
read there (SQLite in WAL mode; never opened in place). Builder code from the
CLEAN checkout of 6de9d3e; no file of it is edited.

STOP conditions (exit 1, nothing new written):
  - the recomputed Z-on combined cuts differ from the 29 Nov report;
  - --ref-dir given and setting on:on built: it must equal the 13 Dec files
    (names, every bin's content and sum w^2, edges);
  - --ref-nopeak-dir given and setting on:off built: it must equal the 14 Dec
    nopeakcut files in the same way.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import numpy as np

MC_PIN = "6de9d3e605900a628bae372bdba4ea3308e9750f"
SHARD = "dataset_shard_rare4_inclusive.sqlite"
ONOFF = ("on", "off")


def parse_setting(s: str) -> tuple[str, str]:
    z, p = s.split(":")
    if z not in ONOFF or p not in ONOFF:
        raise argparse.ArgumentTypeError(f"bad setting {s!r}; use ZCUT:PEAK with on/off")
    return z, p


def tag(setting) -> str:
    return f"zcut_{setting[0]}_peak_{setting[1]}"


def cuts_for_peak(cuts_by_name: dict, peak_removal: str) -> dict:
    """'on' = the combined cuts unchanged; 'off' = the same with peak_mass None."""
    if peak_removal == "on":
        return cuts_by_name
    return {n: {**c, "peak_mass": None} for n, c in cuts_by_name.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="clean checkout of 6de9d3e")
    ap.add_argument("--old-build", required=True, help="full/build_20261129 (only its report JSON is read)")
    ap.add_argument("--scratch", required=True, help="full/scratch_20261129 (read only, copied per record)")
    ap.add_argument("--local", required=True, help="node-local folder for the per-record copies")
    ap.add_argument("--ref-dir", default=None, help="node-local COPY of the 13 Dec mc_build folder")
    ap.add_argument("--ref-nopeak-dir", default=None, help="node-local COPY of the 14 Dec build/peak_off folder")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--out-prefix", default="fullrun")
    ap.add_argument("--z-cut", choices=ONOFF, default="on", help="on (default) = 13 Dec; off = no Z cut")
    ap.add_argument("--peak-removal", choices=ONOFF, default="on", help="on (default) = 13 Dec; off = nopeakcut")
    ap.add_argument("--also", nargs="*", type=parse_setting, default=[],
                    help="extra settings ZCUT:PEAK built from the same read, e.g. on:on on:off")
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
    settings = list(dict.fromkeys([(a.z_cut, a.peak_removal)] + list(a.also)))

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

    # ---- the Z switch: the builder's z_peak_keep_mask is looked up in its module
    # globals by postprocess_in_lockstep and by combined_cuts (via z_and_max_mass_mask)
    orig_zmask = bmd.z_peak_keep_mask
    zlog = {"n_calls": 0, "n_calls_that_would_remove": 0, "n_entries_kept_by_z_off": 0}

    def zmask_off(masses, signature):
        would = orig_zmask(masses, signature)
        zlog["n_calls"] += 1
        n_rm = int(len(masses) - np.count_nonzero(would))
        zlog["n_calls_that_would_remove"] += int(n_rm > 0)
        zlog["n_entries_kept_by_z_off"] += n_rm
        return np.ones(len(masses), dtype=bool)

    @contextmanager
    def zcut(state):
        bmd.z_peak_keep_mask = orig_zmask if state == "on" else zmask_off
        try:
            yield
        finally:
            bmd.z_peak_keep_mask = orig_zmask

    # ---- read every record's arrays from node-local copies of its scratch shards (as 13/14 Dec)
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

    # ---- combined cuts, exactly as build(); Z on: compared with the 29 Nov report
    names = sorted(set().union(*(x.keys() for x in arrays_by_record.values())))

    def all_combined_cuts():
        out_ = {}
        for name in names:
            present = [arrays_by_record[r][name] for r in record_order if name in arrays_by_record[r]]
            out_[name] = bmd.combined_cuts([(m, w) for m, w, _ in present], present[0][2], args.peak_on)
        return out_

    cuts_by_z = {}
    with zcut("on"):
        cuts_by_z["on"] = all_combined_cuts()
    cut_mismatch = [n for n in names if cuts_by_z["on"][n] != old_report["combined_cuts"].get(n)]
    if set(names) != set(old_report["combined_cuts"]):
        cut_mismatch.append("name sets differ")
    if cut_mismatch:
        raise SystemExit(f"STOP: combined cuts differ from the 29 Nov report: {cut_mismatch[:20]}")
    if any(z == "off" for z, _ in settings):
        with zcut("off"):
            cuts_by_z["off"] = all_combined_cuts()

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

    hists = {s: {} for s in settings}
    vdiag = {s: {} for s in settings}
    bmd.postprocess_in_lockstep = keep_tail
    try:
        for rid in record_order:
            arrays = arrays_by_record.pop(rid)
            for s in settings:
                d = copy.deepcopy(diags[rid])
                with zcut(s[0]):
                    hists[s][rid] = bmd.histograms_from_name_arrays(arrays, d, args,
                                                                    cuts_for_peak(cuts_by_z[s[0]], s[1]))
                vdiag[s][rid] = {k: {kk: vv for kk, vv in x.items() if kk != "negative_bin_inventory"}
                                 for k, x in d["per_histogram"].items()}
            del arrays
            print(f"[{rid}] " + " / ".join(f"{tag(s)}: {len(hists[s][rid])}" for s in settings) + " histogram(s)",
                  flush=True)
    finally:
        bmd.postprocess_in_lockstep = original
        bmd.z_peak_keep_mask = orig_zmask

    # ---- controls: on:on must equal 13 Dec, on:off must equal 14 Dec nopeakcut (bin for bin)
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

    controls = {}
    for s, ref_dir, label in ((("on", "on"), a.ref_dir, "13 Dec"), (("on", "off"), a.ref_nopeak_dir, "14 Dec nopeakcut")):
        if s not in settings or not ref_dir:
            continue
        ref = Path(ref_dir)
        res = {rid: compare(ref / f"{a.out_prefix}_record{rid}_mc.root", hists[s][rid])
               for rid in record_order if hists[s][rid] or (ref / f"{a.out_prefix}_record{rid}_mc.root").exists()}
        res["summedSM"] = compare(ref / f"{a.out_prefix}_summedSM_mc.root", bmd.sum_histograms(hists[s]))
        n_bad = sum(len(x) for x in res.values())
        n_ref_files = len(list(ref.glob("*.root")))
        c = {"reference": label, "n_files_compared": len(res), "n_reference_files": n_ref_files,
             "n_differences": n_bad, "differences": {k: x for k, x in res.items() if x},
             "pass": n_bad == 0 and len(res) == n_ref_files}
        controls[tag(s)] = c
        print(f"control {tag(s)} vs {label}:", {k: x for k, x in c.items() if k != "differences"}, flush=True)
        if not c["pass"]:
            out.mkdir(parents=True)
            (out / "nocuts_mc_report.json").write_text(json.dumps({"controls": controls}, indent=1, default=str))
            raise SystemExit(f"STOP: {tag(s)} does not reproduce the {label} files; nothing new is written")

    # ---- write with the builder's own writer
    out.mkdir(parents=True)
    written = {}
    for s in settings:
        vd = out / tag(s)
        vd.mkdir()
        for rid in record_order:
            if hists[s][rid]:
                p = vd / f"{a.out_prefix}_record{rid}_mc.root"
                written[f"{tag(s)}/{p.name}"] = bmd.write_weighted_root(p, hists[s][rid])
        summed = bmd.sum_histograms(hists[s])
        p = vd / f"{a.out_prefix}_summedSM_mc.root"
        written[f"{tag(s)}/{p.name}"] = bmd.write_weighted_root(p, summed)

    report = {
        "what": "nocuts sanity MC (15 Dec 2026): 13 Dec tails-kept MC refill with --z-cut and --peak-removal switches",
        "mc_code_pin": MC_PIN, "repo": str(repo), "inputs_scratch": str(scratch), "old_build": str(old_dir),
        "options": opts, "settings": [tag(s) for s in settings], "record_order": record_order,
        "combined_cuts_zon_equal_29nov_report": True,
        "controls": controls, "z_switch_log": zlog,
        "n_histograms": {tag(s): {"summed": len(bmd.sum_histograms(hists[s])),
                                  "per_record": {r: len(hists[s][r]) for r in record_order}} for s in settings},
        "combined_cuts": {f"zcut_{z}": c for z, c in cuts_by_z.items()},
        "per_record_postprocessing": {tag(s): vdiag[s] for s in settings},
        "outputs": written,
    }
    (out / "nocuts_mc_report.json").write_text(json.dumps(report, indent=1, default=str) + "\n")
    print("done; wrote", len(written), "files", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
