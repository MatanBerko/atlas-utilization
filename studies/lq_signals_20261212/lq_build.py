#!/usr/bin/env python
"""
CMS leptoquark signal samples (12 Dec 2026): one ROOT file per sample, built
with the background MC chain's own functions.

Every step is a call into studies/cms_mc_weights_v3/deliver/build_mc_delivery.py
(and the modules it uses); nothing there is changed. Per sample, in order:

  1. discover_jobs, assert_campaign_ok (UL16 postVFP), sigma_w_for_sample
     (the D4 per-file Sigma-w check; Sigma-w is REPORTED, never applied).
  2. The shard is copied to scratch and write_mcw_siblings(shard, 1.0, caps)
     writes the `_mcw` weight genWeight * L1PreFiringWeight_Nom * 1.0 -- the
     background formula with the normalisation factor set to 1, i.e. no cross
     section, no luminosity and no Sigma-w scaling (decision D2). A coverage
     cap would add a scale factor; a capped signature is refused.
  3. The multiplicity rule (regroup_shard, upstream40) and the
     min-events-per-final-state prune with --min-events-per-fs (1 here, which
     removes nothing, as upstream).
  4. name_arrays_for_shards: the five-flag event union and BumpNet naming.
  5. Post-processing with postprocess_in_lockstep, two versions (D3):
       standard  -- the background's cuts (Z cut, 10 TeV cap, peak removal at
                    the weighted rightmost highest peak, from combined_cuts on
                    this one sample); main part and tail are written as ONE
                    histogram (exclude_outliers = false, as upstream merges
                    `_main` and `_outliers` under one BumpNet name);
       nopeakcut -- the same with peak_mass = None: Z cut and 10 TeV cap only.
  6. fill_weighted_fixed_grid + write_weighted_root: TH1D on the full fixed
     grid (not cropped), Sumw2 = exact sum of w^2, data names, read-back
     asserted.

--diagnostic-main-only also writes the standard version's MAIN part alone,
so it can be compared with build_mc_delivery.py's own output (which writes
only the main part) -- see cross_check_background.py.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
from datetime import datetime, timezone

import numpy as np

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from studies.cms_mc_weights_v3.deliver import build_mc_delivery as bmd  # noqa: E402
from studies.cms_mc_weights_v3.deliver.weighted_histograms import (  # noqa: E402
    fill_weighted_fixed_grid,
    negative_or_empty_bin_inventory,
)
from studies.cms_mc_weights_v3.deliver.cms_shard_pruning import (  # noqa: E402
    prune_final_states_below_min_events,
)
from studies.cms_datasets.common.multiplicity import (  # noqa: E402
    final_state_population,
    regroup_report,
    regroup_shard,
)
from studies.cms_datasets.cluster.run_dataset_on_file import (  # noqa: E402
    MC_SIBLING_ACCEPTANCE,
    MC_WEIGHT_SUFFIX,
    git_commit_hash,
)

VERSIONS = ("standard", "nopeakcut")
PEAK_ON = "weighted"            # the background default (DESIGN.md D6)
NO_NORMALISATION = 1.0          # D2: weight = genWeight * L1PreFiringWeight_Nom


def histograms_for_version(arrays: dict, version: str) -> tuple[dict, dict, dict]:
    """{name: (sum_w, sum_w2, edges, n_raw)} for one version, the standard
    version's main-only histograms (diagnostic), and per-name diagnostics."""
    hists, main_only, diag = {}, {}, {}
    for name, (masses, weights, im_str) in sorted(arrays.items()):
        if version == "standard":
            cuts = bmd.combined_cuts([(masses, weights)], im_str, PEAK_ON)
        else:
            cuts = {"peak_mass": None, "split_mass": None}
        pp = bmd.postprocess_in_lockstep(masses, weights, im_str, PEAK_ON, cuts)
        if "main_masses" not in pp:
            diag[name] = {**bmd._scrub(pp), "kept": False}
            continue
        m = np.concatenate([pp["main_masses"], pp["outlier_masses"]])
        w = np.concatenate([pp["main_weights"], pp["outlier_weights"]])
        if m.size == 0:
            diag[name] = {**bmd._scrub(pp), "kept": False}
            continue
        sum_w, sum_w2, edges = fill_weighted_fixed_grid(m, w)
        hists[name] = (sum_w, sum_w2, edges, int(m.size))
        if version == "standard" and pp["main_masses"].size:
            mw, mw2, me = fill_weighted_fixed_grid(pp["main_masses"], pp["main_weights"])
            main_only[name] = (mw, mw2, me, int(pp["main_masses"].size))
        diag[name] = {
            **bmd._scrub(pp),
            "kept": True,
            "n_raw_entries": int(m.size),
            "sum_w": float(sum_w.sum()),
            "sum_w2": float(sum_w2.sum()),
            "negative_bin_inventory": negative_or_empty_bin_inventory(sum_w, sum_w2),
        }
    return hists, main_only, diag


def build_sample(args) -> dict:
    rid = str(args.record)
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch = pathlib.Path(args.scratch_dir) / f"record_{rid}"
    if scratch.exists():
        raise SystemExit(f"STOP: scratch {scratch} already exists")
    scratch.mkdir(parents=True)

    jobs = bmd.discover_jobs(pathlib.Path(args.runs_dir), {int(rid)}, None)[rid]
    campaign = bmd.assert_campaign_ok(rid, {"portal_dataset_title": args.title})
    sw = bmd.sigma_w_for_sample(rid, jobs)
    if sw["n_files_excluded"]:
        raise SystemExit(f"STOP: record {rid}: {sw['n_files_excluded']} file(s) "
                         "failed the Sigma-w check")

    shards, weight_stats = [], []
    for job in sw["surviving"]:
        dest = scratch / f"job_{job['file_index']}_{bmd.SHARD_NAME}"
        shutil.copy2(job["shard"], dest)
        caps = bmd.read_cap_scales(str(dest))
        if caps:
            raise SystemExit(f"STOP: record {rid} file {job['file_index']} has "
                             f"coverage-capped signatures {sorted(caps)}; a cap "
                             "scale is not covered by decision D2")
        weight_stats.append({"file_index": job["file_index"],
                             **bmd.write_mcw_siblings(str(dest), NO_NORMALISATION, caps)})
        shards.append(str(dest))

    regroup = regroup_report([regroup_shard(p) for p in shards])
    population = final_state_population(
        shards, MC_WEIGHT_SUFFIX, MC_SIBLING_ACCEPTANCE, bmd.event_union_mask)
    pruned = prune_final_states_below_min_events(shards, args.min_events_per_fs)

    arrays, name_diag = bmd.name_arrays_for_shards(shards)

    report = {
        "what": "CMS LQ signal build (studies/lq_signals_20261212/lq_build.py)",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": git_commit_hash(REPO_ROOT),
        "record_id": int(rid),
        "sample": args.sample,
        "campaign_guard": campaign,
        "options": {"peak_on": PEAK_ON, "min_events_per_fs": args.min_events_per_fs,
                    "multiplicity_rule": "upstream40", "exclude_outliers": False,
                    "normalisation_factor": NO_NORMALISATION},
        "constants": {"z_peak_cutoff_gev": bmd.Z_PEAK_CUTOFF,
                      "max_mass_cutoff_gev": bmd.MAX_MASS_CUTOFF,
                      "bin_width_gev": bmd.BIN_WIDTH_GEV, "n_bins": bmd._n_bins()},
        "sigma_w_reported_not_applied": sw["sigma_w"],
        "per_file_sigma_w": sw["per_file"],
        "weight_write_stats": weight_stats,
        "multiplicity_rule_upstream40": regroup,
        "final_state_population_before_prune": population,
        "prune": {"min_events_per_fs": args.min_events_per_fs,
                  "n_final_states_removed": len(pruned), "final_states_removed": pruned},
        "names_before_postprocessing": {k: v for k, v in name_diag.items()
                                        if k != "per_histogram"},
        "versions": {},
    }

    for version in VERSIONS:
        hists, main_only, diag = histograms_for_version(arrays, version)
        path = out_dir / f"{args.out_stem}_{version}_{args.date}.root"
        if path.exists():
            raise SystemExit(f"STOP: {path} already exists")
        written = bmd.write_weighted_root(path, hists)
        report["versions"][version] = {"file": str(path), "n_histograms": len(hists),
                                       "readback": written, "per_histogram": diag}
        if version == "standard" and args.diagnostic_main_only:
            mpath = pathlib.Path(args.diagnostic_main_only) / f"{args.out_stem}_standard_mainonly.root"
            mpath.parent.mkdir(parents=True, exist_ok=True)
            report["diagnostic_main_only"] = bmd.write_weighted_root(mpath, main_only)

    shutil.rmtree(scratch)
    report["scratch_removed"] = str(scratch)
    rpath = out_dir / f"{args.out_stem}_build_report.json"
    rpath.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(f"wrote {rpath}")
    return report


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--runs-dir", required=True)
    p.add_argument("--record", type=int, required=True)
    p.add_argument("--sample", required=True, help="e.g. LQToBMu_M-700_pair")
    p.add_argument("--title", required=True, help="the portal dataset title")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--out-stem", required=True,
                   help="e.g. CMS_2016GH_LQToBMu_M-700_pair_signal")
    p.add_argument("--date", required=True, help="e.g. 2026-12-12")
    p.add_argument("--scratch-dir", required=True)
    p.add_argument("--min-events-per-fs", type=int, default=1)
    p.add_argument("--diagnostic-main-only", default=None,
                   help="directory for the standard version's main-only file")
    build_sample(p.parse_args())
    return 0


if __name__ == "__main__":
    sys.exit(main())
