#!/usr/bin/env python
"""Write MANIFEST.md of the Nominal-6 MC delivery draft (29 Nov 2026): the 14 Nov MANIFEST
(studies/mc_expansion_20261103/delivery/MANIFEST.md) with the package/registry/build facts replaced, its README
value -> source table kept (same code, pin 6de9d3e: every file:line there is unchanged), and a new section with the
source of every value that changed or was added on 29 Nov.

    python studies/nominal6_additions_20261127/build_20261129/make_manifest_20261129.py
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
N6 = HERE.parent
REPO = N6.parents[1]
EV = N6 / "evidence" / "build_20261129"
OLD = (REPO / "studies/mc_expansion_20261103/delivery/MANIFEST.md").read_text()
FNAME = "CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc.root"
REGSHA = "ba67941a73709a845ff898591c7dd2aab11a9f21d545b73f79f7a7b4d04e63ee"


def main():
    b = json.loads((EV / "build_summary_20261129.json").read_text())
    reg = json.loads((REPO / "studies/cms_mc_weights_v3/cms_mc_normalisation_v6.json").read_text())
    assert b["registry_sha256"] == REGSHA and b["n_built"] == 77 and not b["missing"] and not b["extra"]
    # keep the 14 Nov "README value -> source" table and the start-mass / per-sample sections (same code at the pin)
    keep = OLD[OLD.index("## README value → source"):]
    keep = keep.replace("registry v5 `records[<id>]` (`cross_section_pb`, `decision_2026_11_07` / `decision_2026_11_03` / "
                        "`decision_2026_10_15`, `estimate`)",
                        "registry v6 `records[<id>]` (`cross_section_pb`, `decision_2026_11_28` / `decision_2026_11_07` / "
                        "`decision_2026_11_03` / `decision_2026_10_15`, `estimate`, `matan_hand_check`)")
    keep = keep.replace("| 40062 ESTIMATE 6.22392e-05 pb | registry v5 `records[\"40062\"]` (`estimate: true`) |\n",
                        "| 40062 9.27518e-05 pb (corrected; 14 Nov 6.22392e-05 pb ESTIMATE) | registry v6 "
                        "`records[\"40062\"].decision_2026_11_28` (`old_value_v5_pb`, `new_over_old`), "
                        "`matan_hand_check` = VERIFIED BY MATAN 2026-11-28 |\n")
    keep = keep.replace("| D3 counts, 69717 share of the summed yield, per-sample table, names/edges, data/MC | "
                        "`evidence/final_build/checks_final.json` (`post/checks_final.py` at d7fc115) |",
                        "| D3 counts, 69717 share of the summed yield, per-sample table, names/edges, data/MC | "
                        "`studies/nominal6_additions_20261127/evidence/build_20261129/checks_n6.json` "
                        "(`build_20261129/checks_n6.py` at 207709f, PBS 5677833) |")
    keep = keep.replace("| R1–R7 all pass (67801, 69715, 67841, 64759) | cluster `full/evidence/rule_check_mc_<rid>_20261109.json` "
                        "(`all_rules_pass: true`) |",
                        "| R1–R7 all pass (67801, 69715, 67841, 64759, 72648) | cluster "
                        "`full/evidence/rule_check_mc_<rid>_20261129.json` (`all_rules_pass: true`; copies in "
                        "`evidence/build_20261129/`; PBS 5677828, `build_20261129/pbs_rules_20261129.sh`) |")
    keep = keep.replace("`evidence/final_build/start_masses_20261114.json`", "`evidence/build_20261129/start_masses_20261129.json`")
    keep = keep.replace("`checks_final.json`", "`checks_n6.json`")
    keep = keep.replace("`evidence/final_build/per_sample_sumcheck_20261114.json`",
                        "`evidence/build_20261129/per_sample_sumcheck_20261129.json`")
    keep = keep.replace("165 of 313 differ; shift distribution; 109 by one bin; 111 MC later",
                        "165 of 313 differ (unchanged since 14 Nov); shift distribution; 109 by one bin; 111 MC later")
    keep = keep.replace("71 per-sample files = byte copies of `full/build_20261109/fullrun_record<r>_mc.root` | PBS job 5541835 "
                        "(`full/build_jobs/pbs_persample_20261114.sh`)",
                        "77 per-sample files = byte copies of `full/build_20261129/fullrun_record<r>_mc.root` | PBS job 5677834 "
                        "(`full/build_jobs/pbs_deliver_20261129.sh`)")
    keep = keep.replace("names from `full/build_jobs/per_sample_names_20261114.txt`",
                        "names from `full/build_jobs/per_sample_names_20261129.txt`")
    keep = keep.replace("largest relative difference 4.8e-16 (contents), 5.8e-16 (Sumw2); 19,587 histograms in all",
                        "largest relative difference 6.4e-16 (contents), 5.8e-16 (Sumw2); 21,512 histograms in all")
    keep = keep.replace("registry v5 + `v7_decisions_2026-11-14.json` (via `make_readme.py` helpers)",
                        "registry v6 + `v7_decisions_2026-11-14.json` + `v10_hand_check_2026-11-28.json` (via "
                        "`build_20261129/make_delivery_docs_20261129.py`)")
    keep = keep.replace("generator `delivery/make_per_sample_readmes.py`", "generator `build_20261129/make_delivery_docs_20261129.py`")
    keep = keep.replace("`mappings/inputs_20261103.json` and `mappings/inputs_D15_20261107.json`",
                        "`mappings/inputs_20261103.json`, `mappings/inputs_D15_20261107.json` and (6 new samples) "
                        "`studies/nominal6_additions_20261127/production_20261128/mappings/inputs_20261128.json`")
    keep = keep.replace("`start_masses_20261114.json`", "`start_masses_20261129.json`")
    keep = keep.replace("| E1 (CMS ÷ ATLAS 0.92–1.24 by process), E2 | registry v5 `decisions`;",
                        "| E1 (CMS ÷ ATLAS 0.92–1.24 by process), E2 | registry v5 `decisions` (carried into v6);")
    new_rows = []
    for rid in ("75561", "72648", "71636", "71640", "72720", "74314", "40062"):
        r = reg["records"][rid]
        d = r["decision_2026_11_28"]
        new_rows.append(f"| {rid} {r['physics_short']}: {r['cross_section_pb']:.6g} pb, {r['matan_hand_check']} | "
                        f"registry v6 `records[\"{rid}\"].decision_2026_11_28` (construction `{d['construction']}`); "
                        f"hand check `sources/v10_hand_check_2026-11-28.json` `records[\"{rid}\"]` |")
    head = f"""# MANIFEST: sources of every value in the MC delivery README (29 Nov 2026)

Delivery package (DRAFT: NOT uploaded, NOT sent): `{FNAME}` on the cluster at
`/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/deliver_20261129/`. It is a byte copy (`cp -p`, then
`cmp` OK; PBS 5677834) of `full/build_20261129/fullrun_summedSM_mc.root`. It SUPERSEDES the 14 Nov package
(`full/deliver_20261109/`, unchanged) and is used with the unchanged 25 Oct data delivery
(`work/fullrun_20261025/deliver/data/`, uncropped file sha256 fc954519…dbaf, re-checked by PBS 5677834).

Code: pin `6de9d3e605900a628bae372bdba4ea3308e9750f` (no code change since 14 Nov). All file:line references below are
at that commit; they are the 14 Nov references, and I re-printed a sample of them on 2 Dec 2026 with
`git show 6de9d3e:<file> | sed -n <line>p` (selection.py:56, build_mc_delivery.py:21,646,826,1081,1084,149,
post_processing_pipeline.py:434, multiplicity.py:58; VERIFIED BY READING).
Registry: `studies/cms_mc_weights_v3/cms_mc_normalisation_v6.json` at the hand-check commit 871b2a5. The cluster copy is
`full/registry/cms_mc_normalisation_v6.json`, sha256 `{REGSHA}`, equal to the git blob and checked by the build job
before it started (`sha256sum -c`; VERIFIED BY RUNNING). It was passed explicitly with `--registry` (the builder's
default is v3: `build_mc_delivery.py:1081-1083`).

## How the README was made

`studies/nominal6_additions_20261127/build_20261129/make_delivery_docs_20261129.py` (the 14 Nov generators
`delivery/make_readme.py` and `make_per_sample_readmes.py`, changed only where the content changed) reads:
- registry v6 (sample table, σ_eff, construction, order, source, status) and the v5 value of 40062 (old value);
- `sources/v7_decisions_2026-11-14.json` (14 Nov decisions, unchanged) and `sources/v10_hand_check_2026-11-28.json`
  (Matan's hand check of the 7 new/changed values);
- `studies/nominal6_additions_20261127/DOCUMENTED_EXCEPTIONS.md` (copied in full into the README);
- `evidence/build_20261129/`: `build_summary_20261129.json` (from `build_summary_n6.py` on the build report),
  `checks_n6.json` (PBS 5677833), `checks_v4.json` (pin `post/checks_v4.py`, same job; Z peaks, NaN), `zpeak_n6.json`,
  `start_masses_20261129.json` (pin-era `delivery/start_masses.py` at 070a569, PBS 5677834),
  `start_masses_diff_20261129.json` (`build_20261129/start_masses_diff.py`, 14 Nov vs 29 Nov CSV),
  `cuts_14nov_vs_29nov.json` (peak/split masses of the two build reports), `per_sample_sumcheck_20261129.json`
  (`delivery/per_sample_sumcheck.py` at bac88d7, PBS 5677834), `rule_check_mc_<rid>_20261129.json`;
- the 14 Nov values for comparison: `evidence/build_20261129/ref_14nov/` (copies of the 14 Nov evidence).

## Build metadata (fullrun_build_report.json, sha256 {b['source'].split('sha256 ')[1].rstrip(')')}; VERIFIED BY RUNNING)

| value | report key |
|---|---|
| code commit {b['git_commit']} | `git_commit` |
| registry = full/registry/cms_mc_normalisation_v6.json (sha256 above) | `registry` |
| extra runs dirs = fullrun_20261025/mc/runs (13 reused samples) and mcexp_20261103/nominal6_runs_20261128/runs (6 new) | `extra_runs_dirs` |
| {b['n_built']} samples = exactly the v6 `full_run_records` (none missing, none extra; 69771 and the 8 Dalitz records absent) | `samples` vs registry |
| σ_eff in the build = registry for all 77 (max relative difference {b['sigma_eff_max_rel_diff_build_vs_registry']}); k_factor = gen_filt_eff = 1 | `samples[*].cross_section_pb_sigma_eff` |
| peak_on weighted, peak_scope combined, min_events_basis raw, output both, min 100, rule upstream40 | `options` |
| L 16.393, Z cut 110, max 10,000, 10 GeV, 1000 bins, tolerance 1e-6 | `constants` |
| capped signatures {b['n_capped_signatures_total']}; {b['n_files_included_total']} files used; 1 file excluded (75589:98, as on 14 Nov); read-back assertions pass ({b['n_readback_files']} files) | `samples[*]`, `readback_assertions` |
| {b['summed_sm']['n_histograms']} histograms in the summed file | `summed_sm` |

## Values that changed or were added on 29 Nov 2026

| README value | source |
|---|---|
{chr(10).join(new_rows)}
| production of the 6 new samples: 82/82 subjobs exit 0, 9 files each, Σw self-check passes; 72720 has 1,149,069 events (measured) | `studies/nominal6_additions_20261127/production_20261128/status_20261129.json`; audit `studies/nominal6_additions_20261127/build_20261129/production_audit_nominal6_20261129.json` (pin `audit_production.py`, PBS 5677826, verdict OK) |
| the 1,289 earlier subjobs and the 13 reused 25 Oct records unchanged since their audits | `build_20261129/unchanged_check_20261129.json` (`unchanged_check.py` at 3cdeb3d, PBS 5677826: file counts, bytes, mtimes) |
| no start mass changed; the split (tail) mass lies later in 234 of 331 histograms | `evidence/build_20261129/cuts_14nov_vs_29nov.json`; `start_masses_diff_20261129.json` |
| Z peaks μμ 1.0439, ee 0.9757 (76–106 GeV, 0 jets) | `evidence/build_20261129/checks_v4.json` `check3_zpeak` (= `zpeak_n6.json`) |
| data/MC per final state, 14 Nov value | `checks_n6.json` `data_mc_categories` (`data_over_mc_new`, `data_over_mc_old` = 14 Nov build) |
| full DOCUMENTED DIFFERENCES text | `studies/nominal6_additions_20261127/DOCUMENTED_EXCEPTIONS.md`; decisions `sources/v8_decisions_2026-11-27.json`, `v9_decisions_2026-11-28.json` |
| "supersedes the 14 Nov delivery; same 25 Oct data" | task decision of 29 Nov 2026 (README step 7); 25 Oct data file unchanged (sha256 above) |

"""
    out = N6 / "delivery_20261129" / "MANIFEST.md"
    out.write_text(head + keep)
    print("wrote", out)


if __name__ == "__main__":
    main()
