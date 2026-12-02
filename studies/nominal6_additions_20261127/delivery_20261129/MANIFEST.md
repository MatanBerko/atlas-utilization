# MANIFEST: sources of every value in the MC delivery README (29 Nov 2026)

Delivery package (DRAFT: NOT uploaded, NOT sent): `CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc.root` on the cluster at
`/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/full/deliver_20261129/`. It is a byte copy (`cp -p`, then
`cmp` OK; PBS 5677834) of `full/build_20261129/fullrun_summedSM_mc.root`. It SUPERSEDES the 14 Nov package
(`full/deliver_20261109/`, unchanged) and is used with the unchanged 25 Oct data delivery
(`work/fullrun_20261025/deliver/data/`, uncropped file sha256 fc954519…dbaf, re-checked by PBS 5677834).

Code: pin `6de9d3e605900a628bae372bdba4ea3308e9750f` (no code change since 14 Nov). All file:line references below are
at that commit; they are the 14 Nov references, and I re-printed a sample of them on 2 Dec 2026 with
`git show 6de9d3e:<file> | sed -n <line>p` (selection.py:56, build_mc_delivery.py:21,646,826,1081,1084,149,
post_processing_pipeline.py:434, multiplicity.py:58; VERIFIED BY READING).
Registry: `studies/cms_mc_weights_v3/cms_mc_normalisation_v6.json` at the hand-check commit 871b2a5. The cluster copy is
`full/registry/cms_mc_normalisation_v6.json`, sha256 `ba67941a73709a845ff898591c7dd2aab11a9f21d545b73f79f7a7b4d04e63ee`, equal to the git blob and checked by the build job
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

## Build metadata (fullrun_build_report.json, sha256 fc949d63e1b7af0294f0bb316f935aa973e5ddfbb357d9958fdf3602c22a37e6; VERIFIED BY RUNNING)

| value | report key |
|---|---|
| code commit 6de9d3e605900a628bae372bdba4ea3308e9750f | `git_commit` |
| registry = full/registry/cms_mc_normalisation_v6.json (sha256 above) | `registry` |
| extra runs dirs = fullrun_20261025/mc/runs (13 reused samples) and mcexp_20261103/nominal6_runs_20261128/runs (6 new) | `extra_runs_dirs` |
| 77 samples = exactly the v6 `full_run_records` (none missing, none extra; 69771 and the 8 Dalitz records absent) | `samples` vs registry |
| σ_eff in the build = registry for all 77 (max relative difference 0.0); k_factor = gen_filt_eff = 1 | `samples[*].cross_section_pb_sigma_eff` |
| peak_on weighted, peak_scope combined, min_events_basis raw, output both, min 100, rule upstream40 | `options` |
| L 16.393, Z cut 110, max 10,000, 10 GeV, 1000 bins, tolerance 1e-6 | `constants` |
| capped signatures 0; 1867 files used; 1 file excluded (75589:98, as on 14 Nov); read-back assertions pass (78 files) | `samples[*]`, `readback_assertions` |
| 331 histograms in the summed file | `summed_sm` |

## Values that changed or were added on 29 Nov 2026

| README value | source |
|---|---|
| 75561 ZZJJTo4L_EWKnotop-madgraph-pythia8: 0.0009928 pb, VERIFIED BY MATAN 2026-11-28 | registry v6 `records["75561"].decision_2026_11_28` (construction `0.0009928 (generator LO, portal total_value, rule R1; k_factor = gen_filt_eff = 1.0)`); hand check `sources/v10_hand_check_2026-11-28.json` `records["75561"]` |
| 72648 WWJJToLNuLNu_EWK_noTop-madgraph-pythia8: 0.09219 pb, VERIFIED BY MATAN 2026-11-28 | registry v6 `records["72648"].decision_2026_11_28` (construction `0.09219 (generator LO, portal total_value, rule R1; k_factor = gen_filt_eff = 1.0)`); hand check `sources/v10_hand_check_2026-11-28.json` `records["72648"]` |
| 71636 WpWpJJ_EWKnotop-madgraph-pythia8: 0.02694 pb, VERIFIED BY MATAN 2026-11-28 | registry v6 `records["71636"].decision_2026_11_28` (construction `0.02694 (generator LO, portal total_value, rule R1; k_factor = gen_filt_eff = 1.0)`); hand check `sources/v10_hand_check_2026-11-28.json` `records["71636"]` |
| 71640 WpWpJJ_QCDnotop-madgraph-pythia8: 0.02037 pb, VERIFIED BY MATAN 2026-11-28 | registry v6 `records["71640"].decision_2026_11_28` (construction `0.02037 (generator LO, portal total_value, rule R1; k_factor = gen_filt_eff = 1.0)`); hand check `sources/v10_hand_check_2026-11-28.json` `records["71640"]` |
| 72720 WZ2JetsTo3LNu_MJJ-100toInf_TuneCP5_EWKnotop_13TeV_madgraph-pythia8: 0.0137 pb, VERIFIED BY MATAN 2026-11-28 | registry v6 `records["72720"].decision_2026_11_28` (construction `0.0137 (generator LO, portal total_value, rule R1; k_factor = gen_filt_eff = 1.0)`); hand check `sources/v10_hand_check_2026-11-28.json` `records["72720"]` |
| 74314 ZH_HToZZ_4LFilter_M125_powheg2-minlo-HZJ_JHUGenV7011_pythia8: 0.000576938 pb, VERIFIED BY MATAN 2026-11-28 | registry v6 `records["74314"].decision_2026_11_28` (construction `0.7612 x 0.02619 x (2 x 0.10099 - 0.10099^2) x 0.1509`); hand check `sources/v10_hand_check_2026-11-28.json` `records["74314"]` |
| 40062 GluGluToZH_HToZZTo4L_M125-jhugenv723-pythia8: 9.27518e-05 pb, VERIFIED BY MATAN 2026-11-28 | registry v6 `records["40062"].decision_2026_11_28` (construction `0.1227 x 0.02619 x (2 x 0.10099 - 0.10099^2) x 0.1505`); hand check `sources/v10_hand_check_2026-11-28.json` `records["40062"]` |
| production of the 6 new samples: 82/82 subjobs exit 0, 9 files each, Σw self-check passes; 72720 has 1,149,069 events (measured) | `studies/nominal6_additions_20261127/production_20261128/status_20261129.json`; audit `studies/nominal6_additions_20261127/build_20261129/production_audit_nominal6_20261129.json` (pin `audit_production.py`, PBS 5677826, verdict OK) |
| the 1,289 earlier subjobs and the 13 reused 25 Oct records unchanged since their audits | `build_20261129/unchanged_check_20261129.json` (`unchanged_check.py` at 3cdeb3d, PBS 5677826: file counts, bytes, mtimes) |
| no start mass changed; the split (tail) mass lies later in 234 of 331 histograms | `evidence/build_20261129/cuts_14nov_vs_29nov.json`; `start_masses_diff_20261129.json` |
| Z peaks μμ 1.0439, ee 0.9757 (76–106 GeV, 0 jets) | `evidence/build_20261129/checks_v4.json` `check3_zpeak` (= `zpeak_n6.json`) |
| data/MC per final state, 14 Nov value | `checks_n6.json` `data_mc_categories` (`data_over_mc_new`, `data_over_mc_old` = 14 Nov build) |
| full DOCUMENTED DIFFERENCES text | `studies/nominal6_additions_20261127/DOCUMENTED_EXCEPTIONS.md`; decisions `sources/v8_decisions_2026-11-27.json`, `v9_decisions_2026-11-28.json` |
| "supersedes the 14 Nov delivery; same 25 Oct data" | task decision of 29 Nov 2026 (README step 7); 25 Oct data file unchanged (sha256 above) |

## README value → source

| README value | source (pin 6de9d3e unless stated) |
|---|---|
| muon pT > 25, abs(eta) < 2.4, iso < 0.15, Loose ID | `studies/m0m1j0_cms/selection.py:56,57,58,61` |
| electron pT > 25, abs(eta) < 2.5, cut-based >= 2 | `selection.py:63,64,67` |
| jet pT > 30, abs(eta) < 2.5, dR 0.4 cleaning, tight jet ID | `selection.py:69,70,71,214` |
| b-tag DeepJet 0.2489 | `selection.py:77` |
| e-μ overlap dR < 0.12 | `studies/cms_datasets/cluster/run_dataset_on_file.py:489,833` |
| trigger-object match dR < 0.1 | `run_dataset_on_file.py:247` |
| DoubleMuon paths; >= 2 matched, leading > 17 | `studies/cms_datasets/cluster/datasets_records.py:31`; `run_dataset_on_file.py:248-249` |
| SingleMuon: HLT_IsoMu24 only in matched mode; > 24 | `run_dataset_on_file.py:242,250-251` (generic list `datasets_records.py:38`) |
| DoubleEG path; 2 matched; both > 30 offline | `datasets_records.py:33`; `run_dataset_on_file.py:400-402,416` |
| MuonEG paths; electron leg 12 / 23 | `datasets_records.py:35-36`; `run_dataset_on_file.py:423-426` |
| SingleElectron Ele27; online >= 27, offline > 32 | `datasets_records.py:40`; `run_dataset_on_file.py:323,460-461,1315` |
| data priority DoubleMuon > SingleMuon > DoubleEG > MuonEG > SingleElectron | `run_dataset_on_file.py:272,444` |
| MC trigger-any over all paths, store if any acceptance | `run_dataset_on_file.py:2179,2273` |
| MC event union of the 5 acceptances | `run_dataset_on_file.py:382`; `studies/cms_mc_weights_v3/deliver/build_mc_delivery.py:601-607` |
| stored MC weights genWeight, L1PreFiringWeight_Nom | `run_dataset_on_file.py:352-353,389-390,1441`; `build_mc_delivery.py:409-419` |
| 500,000 entries per signature cap (D8) | `run_dataset_on_file.py:508` |
| weight formula genW × L1PF × σ_eff × 1000 × L / Σw | `build_mc_delivery.py:21-25,365` |
| L = 16.393 fb⁻¹ | `build_mc_delivery.py:149` |
| Σw per-file tolerance 1e-6 | `build_mc_delivery.py:151,252` |
| shard read (rare4 = delivered Version B) | `build_mc_delivery.py:155` |
| multiplicity rule upstream #40, threshold 4 | `studies/cms_datasets/common/multiplicity.py:56,58` |
| 10 GeV bins | `studies/cms_coverage/cluster/merge_and_count.py:60` |
| Z-peak cut 110 GeV, max mass 10,000 GeV, >= 100 events | `merge_and_count.py:71,72,73` |
| peak removal on the weighted combined distribution | `build_mc_delivery.py:1044,1049,1057` |
| rightmost highest peak; split at first empty bin (upstream) | `services/pipelines/post_processing_pipeline.py:370,434` |
| --keep-scratch, --registry, --extra-runs-dir | `build_mc_delivery.py:1076,1081,1084` |
| per-sample σ_eff, construction, order, source, estimate flag | registry v6 `records[<id>]` (`cross_section_pb`, `decision_2026_11_28` / `decision_2026_11_07` / `decision_2026_11_03` / `decision_2026_10_15`, `estimate`, `matan_hand_check`) |
| 40062 9.27518e-05 pb (corrected; 14 Nov 6.22392e-05 pb ESTIMATE) | registry v6 `records["40062"].decision_2026_11_28` (`old_value_v5_pb`, `new_over_old`), `matan_hand_check` = VERIFIED BY MATAN 2026-11-28 |
| E1 (CMS ÷ ATLAS 0.92–1.24 by process), E2 | registry v5 `decisions` (carried into v6); `HANDOFF.md:254-255` (A2 section, E1) |
| E3 (ttZ k = 1) | `studies/cms_mc_weights_v3/sources/v6_decisions_2026-11-07.json`; `HANDOFF.md` "D15 (7 Nov)" |
| QCD excluded (Matan, 14 Nov 2026) | `HANDOFF.md` "Final MC build (14 Nov 2026)"; probe: `studies/mc_expansion_20261103/QCD_PROBE.md` |
| 69717: 30 of 117 files; 72761: 6 of 9 files; 69717 MC luminosity ≈ 0.08 × data (ESTIMATE) | `HANDOFF.md:94,107,258,297`; `evidence/file_index_coverage.json` |
| D3 counts, 69717 share of the summed yield, per-sample table, names/edges, data/MC | `studies/nominal6_additions_20261127/evidence/build_20261129/checks_n6.json` (`build_20261129/checks_n6.py` at 207709f, PBS 5677833) |
| R1–R7 all pass (67801, 69715, 67841, 64759, 72648) | cluster `full/evidence/rule_check_mc_<rid>_20261129.json` (`all_rules_pass: true`; copies in `evidence/build_20261129/`; PBS 5677828, `build_20261129/pbs_rules_20261129.sh`) |

## Start masses section (README "COMPARING THESE MC HISTOGRAMS WITH THE CMS DATA HISTOGRAMS")

| README value | source |
|---|---|
| peak = the rightmost highest 10 GeV bin; masses below its low edge removed | pin 6de9d3e `services/pipelines/post_processing_pipeline.py:370-394` (`_find_rightmost_highest_peak`), grid `:359-367` |
| tail split at the first empty bin above the peak | pin `post_processing_pipeline.py:397-431` (`_main_array_mask`), `:434-438` (`_split_by_first_empty_bin`) |
| data cut found from the data alone | pin `studies/cms_coverage/cluster/merge_and_count.py:220-225` (data via `build_four_dataset_delivery.py`, 25 Oct MANIFEST row "Peak removal") |
| MC cut found from the weighted sum of all samples | pin `studies/cms_mc_weights_v3/deliver/build_mc_delivery.py:456-462` (`find_peak_mass`), `:505-534` (`combined_cuts`), options `:1044,1049`; build report `options` (weighted, combined) |
| ATLAS pipeline also cuts data and MC separately | upstream/master 0f4c614 (VERIFIED BY READING, 14 Nov 2026): separate runs `submit_data.sh:32` (`RUN_DIR=..._data_...`) and `submit_mc.sh:32` (`..._mc_...`); post-processing reads only its run's `im_arrays/` (`utils/paths.py:89-92`); the peak is found per FS_IM key on the arrays of that input dir (`services/pipelines/post_processing_pipeline.py:209,268-270`); no step re-aligns data and MC start masses (`git grep` for align/start mass: none). Since 0f4c614 (14 Nov) the ATLAS data post-processing even runs per batch (`post_processing_pipeline.py:177-179`, `submit_data.sh:79`) |
| same axis 0-10,000 GeV, 10 GeV, 313 shared names equal | `start_masses.py` asserts equal edges for every shared histogram; `checks_n6.json` `names_binning.edges.n_axis_equal` = 313 |
| 165 of 313 differ (unchanged since 14 Nov); shift distribution; 109 by one bin; 111 MC later | `evidence/build_20261129/start_masses_20261129.json` (`n_first_filled_same` 148, `shift_mc_minus_data_gev`) |
| cropped data axis = the data's first..last filled bin (all 313) | `checks_n6.json` `names_binning.edges.per_histogram` (`cropped_data_lo_gev` = `data_first_gev`, `cropped_data_hi_gev` = `data_last_gev`) |
| mu + 1 jet example: 70 / 90 GeV, 1.60 own range, 1.19 from the common start | `start_masses_20261129.json` `examples` |
| 18 MC-only names | `start_masses_20261129.json` `mc_only` |
| single lepton + jets data/MC 1.1-1.9 | `checks_n6.json` `data_mc_categories` (e/mu + 1-3 jets, own and common range) |
| W+jets portal values VERIFIED BY MATAN on the live portal (14 Nov 2026) | `v7_decisions_2026-11-14.json` `wjets_portal_values` |
| 68847 order "NNLO QCD + NLO EW (LHC Higgs WG YR4, mH = 125.00 GeV)" | `v7_decisions_2026-11-14.json` `68847` (value unchanged; registry v5 untouched) |
| binning decided: option C | `v7_decisions_2026-11-14.json` `binning` |

## Per-sample files (README "PER-SAMPLE FILES"; added 15 Nov 2026)

| README value | source |
|---|---|
| 77 per-sample files = byte copies of `full/build_20261129/fullrun_record<r>_mc.root` | PBS job 5677834 (`full/build_jobs/pbs_deliver_20261129.sh`): `cp -p` then `cmp` for each file, `set -e` (VERIFIED BY RUNNING); names from `full/build_jobs/per_sample_names_20261129.txt` (registry `physics_short`, as the 25 Oct names) |
| per-sample files add up to the summed file; largest relative difference 6.4e-16 (contents), 5.8e-16 (Sumw2); 21,512 histograms in all; no name missing either way | `evidence/build_20261129/per_sample_sumcheck_20261129.json` (`delivery/per_sample_sumcheck.py` at bac88d7, same job) |
| each per-sample histogram cut at the SAME peak and split masses as the summed histogram (found once on the weighted sum of all samples) | pin 6de9d3e `studies/cms_mc_weights_v3/deliver/build_mc_delivery.py:36-46` (docstring), `:826-831` (`cuts_by_name = combined_cuts(...)` per name over all records), `:832-837` (each record post-processed with those cuts), `:566` (`peak_mass = cuts["peak_mass"]`), `:580` (`split = cuts["split_mass"]`), `:842-847` (per-sample files written), `:849-853` + `:1003` (`sum_histograms`: summed file = sum of the per-sample histograms); build report `options.peak_scope` = combined |
| per-sample README values (σ_eff, order, construction, source, status, Σw, normalisation, files used, negative-weight fraction, share) | registry v6 + `v7_decisions_2026-11-14.json` + `v10_hand_check_2026-11-28.json` (via `build_20261129/make_delivery_docs_20261129.py`); `checks_n6.json` `samples`; generator `build_20261129/make_delivery_docs_20261129.py` |
| files in the record (published / listed) | `mappings/inputs_20261103.json`, `mappings/inputs_D15_20261107.json` and (6 new samples) `studies/nominal6_additions_20261127/production_20261128/mappings/inputs_20261128.json` (`portal_number_files`, read live 3 and 7 Nov); the 13 samples reused from 25 Oct: every file of the record's complete file index (`studies/mc_expansion_20261103/HANDOFF.md:102,311`: their complete lists equal the 25 Oct input lists; the portal `number_files` of these 13 was not re-read here) |
