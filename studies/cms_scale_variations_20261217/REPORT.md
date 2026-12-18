# CMS muR/muF scale variations: stage 1 (17 Dec 2026)

Branch `feature/cms-scale-variations-20261217` (fork only; from master 86043d4). Every number is labelled
**VERIFIED BY RUNNING** (VR) or **ESTIMATE** (projected from measured numbers, not run).
Stage 2 (the full production) was **not** started.

## 1. Inspection of the 77 samples (VR, PBS 5821960)
One file per sample, read-only over XRootD. Table: `inspect/scale_weights_table.csv`; summary:
`inspect/SUMMARY.md`.

| scale weights (LHEScaleWeight) | samples |
|---|---:|
| 9 entries, standard order | 63 |
| 8 entries (nominal left out, later entries shifted down) | 11 |
| none (branch present but empty) | 3 |

- **No important background lacks the weights.** The three without are tiny Higgs samples:
  40062 gg→ZH→ZZ→4l (JHUGen), 71145 W⁺H→Zγ, 74292 ZH→Zγ (each < 1e-5 % of the MC yield).
  The pure-Pythia ZZ/QCD samples mentioned in the task are not among our 77 (ZZTo4L is Powheg, 9 entries).
- 8-entry samples: DY M-10to50 (1.5 % of the yield), WW→lνqq (0.4 %), WZ→qqll, WZ→lνqq, ZZ→qqll,
  WZ→lννν, and five rare ones (≤ 0.002 % each).
- No non-standard order. Two doc spellings: `MUF="1.0" MUR="0.5"` (MadGraph/aMC@NLO) and
  `renscfact=0.5d0 facscfact=1d0` (Powheg). The index is parsed per file from the doc string.
- LHEPdfWeight in all 74 with scale weights (101 or 103 entries); PSWeight (4 entries: ISR/FSR ×2, ×0.5) in all 77.
- Runs-tree check: `LHEScaleSumw[i]` = sum(genWeight × LHEScaleWeight[i]) / sum(genWeight) over the whole
  file, to ≤ 3e-5 relative, in every sample.

## 2. Implementation (CMS only)
- `studies/cms_datasets/common/scale_weights.py` (new): the four names
  `GEN_muR_20_muF_10`, `GEN_muR_05_muF_10` (PR #46's), `GEN_muR_10_muF_20`, `GEN_muR_10_muF_05`;
  doc-string parser.
- `studies/cms_datasets/cluster/run_dataset_on_file.py`: new flag `--scale-weights`. One re-read of a
  file stores all four variations as extra per-event columns next to the existing ones, plus the file's
  LHEScaleSumw. Without the flag nothing changes.
- `studies/cms_mc_weights_v3/deliver/build_mc_delivery.py`: new options
  `--weight-variation` (none = nominal), `--variation-normalisation {rate+shape, shape-only}`
  (default rate+shape), `--keep-tail` (the 13 Dec tails setting), `--cuts-from-report` (reuse the nominal
  build's cut positions). A sample without the weight uses nominal, with a warning in the log and a
  list in the build report (`scale_variation_missing_samples`). A sample where only some files have it is
  refused.
- **No upstream (ATLAS) file was changed**; the gate prints nothing. Yuval's PR #46 was read, not merged.

### The two normalisation options, in plain words
- **rate+shape (default):** each sample is still divided by its *nominal* total weight. If the
  variation makes the generator predict more or fewer events overall, the histograms go up or down.
  So both the total and the shape can move.
- **shape-only:** each sample is additionally divided by its own "varied total / nominal total"
  (LHEScaleSumw) so its total *before any selection* equals the nominal one; only how events
  spread across histograms and masses changes (totals after selection can still move a little).
- **Yuval's ATLAS version** replaces only the per-event weight and keeps the normalisation from the
  dataset's metadata `sumOfWeights`, which is the *nominal* sum. That is our **rate+shape**.

## 3. Test (VR; driver array 5821977, build 5821978)
Files: ttbar dilepton 67801 (9 entries) files 8, 37; DY M-10to50 35631 (8 entries) files 2, 3;
ZH→Zγ 74292 (none) files 2, 6; plus two re-runs without the flag. Builds use the 13 Dec BumpNet MC
settings (weighted peak, combined cuts, raw ≥100 rule, upstream40, tail kept) and the 13 Dec cut
positions. Results: `test/results/compare.json`.

| check | result |
|---|---|
| new shards vs original production, all original contents | identical (8/8 files); only the scale columns are added |
| nominal histograms from new shards vs from original shards | bit-identical, 4/4 files (749 histograms) |
| sample without weights: every variation vs nominal | identical (8/8) |
| original inputs | SHA-256 unchanged before/after |
| existing builder/driver test suites (6) + 14 new unit checks | all pass |

Size of the changes (test files summed, nominal normalisation):

| | total change | typical bin change (median) | 90 % of bins within |
|---|---|---|---|
| muR ×2 / ×0.5 | −10.0 % / +10.9 % | 11 % | 22 % |
| muF ×2 / ×0.5 | −0.7 % / +1.0 % | 5 % | 16 % |

ttbar alone: muR −10 % / +11 %, muF −2 % / +3 %. DY M-10to50: muR −10 % / +11 %, muF +3.5 % / −4 %.
**Up and down move in opposite directions in 97 % (muR) and 98 % (muF) of bins.**
With shape-only, ttbar totals move by ≤ 0.4 % and the summed total by 2–6 %.

**Cut positions:** if each variation re-found its own peak-removal point instead of reusing nominal's,
12–25 of 222 histograms (5–11 %) would start at a different mass (shifts of 10–150 GeV);
`test/results/own_cuts_vs_nominal.json`. Default here: reuse nominal's (a question for Maryna).

Plots (`plots/`): summed test MC for μ+jet, e+jet, μ+2 jets (jj and μjj masses), e+μ+2b, and μ+jet
shape-only, plus DY jj. Top: yields; bottom: variation / nominal (muR blue, muF orange, dashed = ×0.5).

## 4. Production plan (ESTIMATE; nothing submitted)
**One re-read filling all four variations** (cheaper than four runs: the expensive part is reading
the 1,868 files; the four builds are cheap).

| step | jobs | job-hours | wall time | disk |
|---|---|---|---|---|
| re-read 1,868 files (`--scale-weights`), ~20 files per job, outputs packed into one tar per job | ~140 | 170–250 (original 167 h VR; the 6 test files took 0.5–2.0× their original time each, 1.07× in total) | ~12–15 h (32 jobs at once with io=25) | ~39 GB (original 20.9 GB VR × 1.75–1.9, the measured growth) |
| nominal re-build from the new files (proof it equals the 13 Dec delivery) + 4 variation builds | 5 | ~10 (29 Nov build: 1 h 21 min, 33 GB RAM VR) | ~2 h in parallel | node-local only |
| BumpNet crop + checks per variation | 1 | < 1 | minutes | < 0.5 GB |

**Files on /storage** (now 135,430 VR): ~140 tars + ~140 logs (stdout and stderr joined) + ~10 folders
and lists + ~40 outputs (per variation: summed file, BumpNet file, report, start masses, and the 77
per-sample files **packed in one tar**) ≈ **350 → about 135,780, under 135,900**. Fits, narrowly.
Unpacking the 77 per-sample files on the cluster (+~310) would not fit; the full folder structure
is assembled on the Mac instead. The old one-file-per-job layout (~7,500 files) does not fit.

**Optional headroom.** These are our own old intermediate folders, with file counts (VR). **Nothing was deleted.**
| folder (under /storage/agrp/berkom/atlas-utilization/) | files | what it is |
|---|---:|---|
| work/fullrun_20261017 | 7,564 | 17–18 Oct full run, superseded by 25 Oct |
| work/mcexp_20261103/full/scratch_20261109 | 5,427 | scratch of the 14 Nov (71-sample) build, superseded by 29 Nov |
| work/cms_mc_v3_pilot_20261011 | 3,834 | Oct MC pilot |
| work/cms_mc_v3_impl_20261011 | 2,271 | Oct MC implementation tests |
| work/cms_mc_v3_design_20261010 | 1,862 | Oct MC design tests |
| checkouts/zzcheck_20261103, mcplan2_20261031, mcplan_20261026 | 1,678 / 1,487 / 1,280 | old pinned checkouts |

After stage 2 is verified, the old per-file shards (work/mcexp_20261103/full/runs 12,949;
work/fullrun_20261025/mc 7,560; nominal6_runs_20261128 1,015) would be fully covered by the new ones.
They are the source of the delivered nominal, though, so keeping or deleting them is your call.

**Output layout:** the same structure and names as the 13 Dec MC delivery, one folder per variation:
`MC_GEN_muR_20_muF_10/`, `MC_GEN_muR_05_muF_10/`, `MC_GEN_muR_10_muF_20/`, `MC_GEN_muR_10_muF_05/`, each with
the summed file, `per_sample/` (77), the BumpNet cropped file, README and checksums. File names = the
13 Dec names with `_GEN_muR_20_muF_10` (etc.) added.

## 5. Questions for Maryna before stage 2
1. Normalisation: rate+shape (as Yuval's ATLAS) or shape-only, or both?
2. Peak-removal/start points: reuse nominal's (default; bins line up) or re-find per variation?
3. BumpNet crop: the same range as the nominal file (default)?
4. Only the four single variations, or also muR and muF together (×2/×2, ×0.5/×0.5, the usual 7-point envelope)?
   PDF (101–103) and parton-shower (4) weights are also in the files: does she want any?
5. Is "nominal for the 3 tiny Higgs samples without weights" acceptable?
6. Per-sample files for each variation, or only the summed and BumpNet files (fewer files)?

## 6. Housekeeping notes
- During the test set-up I created a code checkout on /storage; it added 2,374 files (count 137,655 > 135,900). I
  removed that clone of mine at once (135,281). All jobs now clone a one-file bundle into node-local disk.
- Cluster work folder: `work/scale_variations_20261217/` (inspect, test, logs, scripts, bundle).

## 7. Stage 2: full production (17–18 Dec 2026)

Maryna's answers: rate+shape; only the 4 single variations, as 4 separate folders named
`GEN_muR_20_muF_10`, `GEN_muR_05_muF_10`, `GEN_muR_10_muF_20`, `GEN_muR_10_muF_05`, each with the nominal's
internal structure and file names (only the base path changes); per-sample + summed + BumpNet files; two
versions: with the standard peak removal (counterpart: 13 Dec MC) and without (counterpart: 14 Dec MC_nopeakcut).
The 3 samples without weights keep the nominal weight (warning in the log).

**Code** (commit `e51d938`): builder `--peak-removal on|off` (off = the 14 Dec `nopeakcut_build_mc.py` behaviour);
`stage2/`: read mapping (96 balanced jobs), `pbs_read.sh` (each file's outputs appended one by one to the job's own tar,
never deleting anything on /storage), `gate_check.py` (every one of the 1,868 files present once, with weights
metadata), `pbs_build.sh` (nominal + 4 variations, both peak settings, assemble into the delivery layout, BumpNet
crop), `checks_stage2.py`, `pbs_post.sh` (checks, SHA256SUMS, packing), `launch_chain.sh` (file guard + whole PBS
chain with afterok). Regression before launch: builder end-to-end 24/24, peak scope 12/12, mc_weights_v3 47/47.
Smoke chain (4 files, 5830549–56): ALL PASS.

**Run** (PBS 5830602[] read ×96, 5830603 gate, 5830604–08 builds, 5830609 post), 17 Dec 20:33 → 18 Dec 08:35 UTC:
all 96 read jobs ok on first try, gate PASS, 5 builds 3.6–4.0 h each, post ALL CHECKS PASS.
Job-hours (PBS accounting): read 158.8, gate 0.1, builds 19.0, post 0.2 → **178 job-hours** (plan ≤280).
File count (lfs quota): 135,430 start → 135,472 after smoke → 125,600 after the approved clean-up
(scratch_20261109 + 3 old checkouts, −9,872) → 125,817 at the end (= the planned maximum +217).

**Checks** (VERIFIED BY RUNNING, `stage2/results/checks.json`, ALL PASS):
- d: nominal rebuilt with the new code = delivered nominal, every file, every bin/error/statistic (82 files with, 78 without).
- a/b: each variation × version: same file list, histogram names/count/class/binning/crop as the nominal; 0–10 TeV 10 GeV grid.
- c: 40062, 71145, 74292 identical to nominal (rebuilt and delivered) in all 8 folders.
- e: totals with / without peak removal: muR×2 −7.7 % / −7.6 %, muR×0.5 +7.7 % / +7.6 %, muF×2 +1.1 % / +1.4 %,
  muF×0.5 −1.3 % / −1.7 % (stage 1: muR ~±10 %, muF ~±1 %). Up/down opposite in 98 % of bins (muR and muF);
  median |bin change| 9.8 % (muR), 8.4–8.8 % (muF). Tables: `per_sample_totals_*.csv`, `summed_histogram_ratios_*.csv`.
- f: SHA256SUMS per version (332 / 316 files) + a top-level one (651), all verified on the Mac after unpacking.
- Plots: `stage2/results/plots/` (nominal vs 4 variations with ratio panel, 4 summed histograms per version).

**Flags (anything odd):**
- ST s-channel (64635): all 4 variations ≈ −50 %. In this sample every alternative weight (scale and all 100 PDF
  members; `LHEScaleSumw` 0.48–0.52) is stored at ≈0.5 of the central weight: a fault in the sample's weights, not
  physics. It is 0.04 % of all MC and at most 1.6 % of any summed histogram (>1 % in 8 of 331, all 2-b-jet), so the
  summed variations there are biased by ≤0.8 % (`results/st_schannel_share_check.txt`). Corrected on 18 Dec (section 8).
- ZJetsToNuNu HT-2500ToInf (74900): muF −13 % / +16 % on a 0.46-event sample; plausible.
- Build jobs reported 98–112 GB used memory against 64 GB requested (likely node-local file cache counted); PBS did
  not stop them and all exited 0.

**Delivery (first draft):** Mac `~/Desktop/CMS_syst_scale_2026-12-17/` (712 MB), never sent; superseded on
18 Dec by `~/Desktop/CMS_delivary_18_Dec/` (section 8) and removed from the Desktop. Cluster copies of this
first run: `work/scale_variations_20261217/stage2/full/{delivery,checks,builds,read}`.

## 8. ST s-channel (64635) correction and final delivery (18 Dec 2026)

**The fault (VERIFIED BY RUNNING, all 19 files, 5,471,000 events, read only).** `LHEScaleWeight` has the standard
9-entry layout; the central entry [4] (muR = muF = 1) is exactly 1.0 in every event, and
`LHEWeight_originalXWGTUP / genWeight` = 1. All alternative weights are stored at about half of it: the 8 scale
entries (sample `LHEScaleSumw` 0.481–0.519; per event e.g. [7]/[4] median 0.475, [1]/[4] 0.530) and all 100 PDF
members (mean 0.50005). So Matan's first proposal (divide by the central entry) would have changed nothing; we
stopped and asked (18 Dec), and he chose the PDF-based factor.

**The factor (VERIFIED BY RUNNING, `stage2/compute_pdf_factor.py`, `stage2/evidence/pdf_factor_64635.json`).** The
mean of the 100 PDF member weights should equal the central weight. M = Σ_files Σ_runs genEventSumw ×
mean(LHEPdfSumw[1..100]) / Σ genEventSumw = 0.5000525938078855 (per file 0.50004–0.50011); factor = 1/M =
**1.9997896468949996**. Controls (same quantity, one file each): ST_tWll 0.9998, DYJetsToLL M-50 1.0001, TTTT 0.9997
(ST t-channel 0.957 = its own LHEPdfWeight[0], i.e. the members match its central PDF member).

**The correction (commit `338bee4`).** Builder option `--scale-weight-correction 64635=1.9997896468949996`: multiplies
this sample's normalisation in the four variation builds only (= its varied per-event weight × factor); refused
without `--weight-variation`, so the nominal cannot change; recorded in each build report (`options` and the sample's
`scale_variation.correction_factor`) and in every variation README.txt. Regression tests still pass
(24/24, 12/12, 47/47; `stage2/evidence/regression_tests_fix64635/`). Cluster test (PBS 5835182, 64635 alone): every
bin = factor × uncorrected (worst 4.9e-14 on the scale max(|v|, √var); the naive |Δv|/|v| of 2e-10 is a bin whose
positive and negative weights cancel to 1e-9), and the nominal-with-option call is refused.

**Rerun (builds only, from the full run's read tars, read only).** PBS 5835183–87 (128 GB each; used 92–114 GB),
post 5835188. Builds 2.0–3.7 h; **13.9 job-hours** in total incl. tests (stage 2 overall: 178 + 14 ≈ 192).
File count 125,817 → 125,847 (scripts_fix 6 files, logs, tars; plan ≤ +21 for the chain).

**Checks.** Standard checks a–e on the new builds: ALL PASS (`stage2/results_fix64635/checks.json`), nominal
rebuilt = delivered nominal (d). `compose_fix.py` against the first delivery: on the cluster it failed only because
it required the start-mass CSV tables to be text-identical; they also hold MC yields above the start
(`mc_from_common_start`, its error, `mc_own_range`, the data/MC ratios), which must follow the fix (max 0.86 %),
while every start/end/crop position and data column is identical. Rule corrected (only those 5 columns may differ)
and the whole check re-run on the Mac on the packed delivery: **FIX CHECKS ALL PASS** (`fix_checks.json`;
the cluster's version is kept as `fix_checks_cluster_old_csv_rule.json`):
- g: same 648 files; 612 byte-identical to the first delivery (unchanged content keeps the old bytes); the 36 that
  differ are exactly the 64635 per-sample file, the summed file, the BumpNet MC cropped file, the two start-mass
  tables (MC-yield columns only) and README.txt per folder (`files_changed_vs_previous.txt`);
- 64635 per-sample = factor × before (values), factor² × before (variances), every bin;
- summed: new − before = (factor − 1) × 64635 contribution in every bin (variances factor² − 1);
- BumpNet MC cropped: changed only in histograms where 64635 contributes.
- h: 64635 totals (variation / nominal), before → after:

| | muR×2 | muR×0.5 | muF×2 | muF×0.5 |
|---|---:|---:|---:|---:|
| with peak removal | 0.484 → 0.967 | 0.520 → 1.040 | 0.501 → 1.002 | 0.498 → 0.996 |
| no peak removal | 0.484 → 0.969 | 0.519 → 1.038 | 0.502 → 1.005 | 0.497 → 0.993 |

  next to the other single-top samples (t-channel, tW: muR ≈ 0.946 / 1.054, muF within ~2 %; `st_totals_*.csv`).
  Remaining flag: only ZJetsToNuNu HT-2500ToInf (muF −13 % / +16 %, 0.46 events).
- Totals on all MC (with / without): muR×2 −7.7 % / −7.6 %, muR×0.5 +7.8 % / +7.6 %, muF×2 +1.1 % / +1.4 %,
  muF×0.5 −1.3 % / −1.7 %.

**Delivery:** Mac `~/Desktop/CMS_delivary_18_Dec/` (712 MB; `with_peakremoval/` 355 MB, `no_peakremoval/` 357 MB,
`README.md`, `SHA256SUMS.txt` of all 651 files), SHA256SUMS verified there (651/651, 332/332, 316/316). README copy:
`stage2/delivery_README.md`. Not uploaded or sent. Cluster: `work/scale_variations_20261217/stage2/fix64635/`.
