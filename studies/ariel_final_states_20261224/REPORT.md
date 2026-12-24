# REPORT: Ariel's corrected leptoquark test and new final states (24 Dec 2026)

Branch `feature/ariel-final-states-20261224` (from `feature/ariel-bbll-20261221` @ 40f811d). Delivery (not sent):
`~/Desktop/BumpNet_CMS2016_for_Ariel_2026-12-24/` + zip. The 21 and 22 Dec folders and zips are untouched.
Labels: VERIFIED BY RUNNING unless marked.

## 1. What changed vs 22 Dec (Ariel's request and correction)
- Only the b-μ leptoquark (LQToBMu 42411 M500, 42425 M700; same records, NNLL-fast NLO+NNLL σ, 16.393 fb⁻¹, approved
  13 Dec scales 0.126782 / 0.125892) is injected, and ONLY in the μμ + b final states (μμbb, μμb). LQ→be not used.
- All other final states (ee+bb, eμbb, μμbj, μμjj, μμbbjj): data alone only. LQ draws that the first BumpNet job had
  already run for eμbb/μμbj/μμjj (before the correction arrived) are kept in `plots/not_delivered/` and
  `results_all.csv` (delivered = no), not in the delivery.

## 2. Part 1: where the LQ events land (`lq_bmu_counts_by_final_state.csv`, "for reference only")
Source: the 12 Dec lq_build.py build reports (final_state_population_before_prune: raw events, Σ genWeight with the
union mask), × scale; item 4 from extract_item4.py. All expected = σ × L = 8,436.95 (M500) / 1,061.22 (M700); in any
category 7,561.6 (89.6%) / 946.0 (89.1%).

| final state | category | M500 raw | M500 expected (share) | M700 raw | M700 expected (share) | data events |
|---|---|---|---|---|---|---|
| ee+bb | 2e_0m_0j_2b | 0 | 0 | 0 | 0 | 23,109 |
| eμbb | 1e_1m_0j_2b | 14 | 2.25 (0.03%) | 13 | 0.26 (0.02%) | 40,476 |
| μμbj | 0e_2m_1j_1b | 14,286 | 2,298.71 (27.2%) | 14,504 | 293.08 (27.6%) | 93,648 |
| μμjj | 0e_2m_2j_0b | 2,289 | 365.81 (4.3%) | 2,317 | 46.47 (4.4%) | 450,862 |
| μμbbjj (part of μμbb) | exact 0e_2m_≥2j_2b | 8,594 | 1,385.44 (16.4%) | 9,941 | 200.91 (18.9%) | 5,491 |
| μμb | 0e_2m_0j_1b | 758 | 118.48 (1.4%) | 525 | 10.18 (1.0%) | 125,730 |
| μμbb | 0e_2m_0j_2b | 21,363 | 3,462.87 (41.0%) | 22,119 | 449.97 (42.4%) | 31,433 |

b-tagging: DeepJet `Jet_btagDeepFlavB > 0.2489`, UL2016 postVFP medium WP (VERIFIED BY READING
`studies/m0m1j0_cms/selection.py:73-77`). No efficiency number is stored in the pipeline (I found none). Per-b-jet tag
rate implied by the LQ categories (2b : 1b1j : 0b2j = ε² : 2ε(1−ε) : (1−ε)²): ε ≈ 0.75 from both ratios at both masses
(ESTIMATE; includes acceptance effects and extra-jet events).

## 3. Histograms and method
- Data: the 21–22 Dec data (cms_nocuts_20261215 zcut_on_peak_off/fullrun_bumpnet.root, sha a0c9476f); LQ: the 13 Dec
  normalised LQToBMu nopeakcut files (sha 5366ebb9 / 964be066). Mapping item → pipeline names: README table.
- Item 4: not a pipeline category (4-object cap). The 25 Oct data shards and 12 Dec LQ shards store exact labels with
  every 4-object combination; `extract_item4.py` reads exact labels 0e_2m_<k>j_2b, k ≥ 2 (= the pipeline's capping rule
  with 6 slots), IMs m{0,1}j0j1b{0,1}, data pooled as the 25 Oct builder (rare4; DoubleMuon inclusive 57 shards +
  SingleMuon 152, DoubleEG 133, MuonEG 48, SingleElectron 151 exclusive). No new production. Validation: the same
  reader's m0b0 over all k equals the delivered μμbb m(μ1,b1) data histogram bin for bin, and the 13 Dec LQ histogram
  to 1.9e-15 (M500) / 1.2e-15 (M700) relative.
- Pseudo-experiments (μμb, μμbb new histograms): per bin Poisson(expected LQ), 100 per histogram and mass, seed
  `default_rng(SeedSequence(20261224, spawn_key=(hist_index, mass))).poisson(s, (100, 1000))` (16 Dec method; same
  distribution as whole-event draws for a 1D histogram). Signal region and shown draw: 22 Dec rules.
- BumpNet: the unchanged wrapper `bumpnet_bbll.py` (sha 6e4e6c43, = 21/22 Dec), network 152430741 best_model.ckpt,
  same window, first-10% exclusion, CPU. BumpNet code md5 unchanged in both jobs.

## 4. Results (delivered)
Data alone, max Z (position): eμbb 2.20 (205), 2.33 (545), 3.18 (335), 2.07 (515); μμbj 3.13 (765), 1.74 (615), 1.94
(555), 1.74 (355); μμjj 2.03 (1745), 1.71 (1065), 2.77 (925), 2.04 (635); μμbbjj 1.70 (775), 2.01 (1405), 3.73 (1075),
2.02 (1405); μμb 1.97 (335), 1.96 (525); μμbb m(μμ) 1.99 (685), m(bb) 2.88 (215), m(μμbb) 2.98 (985). None ≥ 5.

LQ(bμ) injected, max Z in the signal region over 100 draws:

| final state | histogram | M | expected LQ | signal region [GeV] | median | 16–84% | >5σ |
|---|---|---|---|---|---|---|---|
| μμb | m(μ1, b) | 500 | 118.5 | 450–520 | 1.8 | 1.6–2.0 | 0/100 |
| μμb | m(μ2, b) | 500 | 118.5 | 450–520 | 1.9 | 1.6–2.6 | 0/100 |
| μμb | m(μ1, b) | 700 | 10.2 | 660–720 | 1.1 | 1.0–1.2 | 0/100 |
| μμb | m(μ2, b) | 700 | 10.2 | 650–720 | 1.0 | 0.8–1.3 | 0/100 |
| μμbb | m(μ1, μ2) | 500 | 3,332.7 | 160–650 | 1.9 | 1.4–2.5 | 0/100 |
| μμbb | m(b1, b2) | 500 | 3,462.9 | 110–530 | 2.2 | 1.6–2.7 | 0/100 |
| μμbb | m(μ1, μ2, b1, b2) | 500 | 3,462.9 | 940–1240 | 2.9 | 2.2–3.5 | 0/100 |
| μμbb | m(μ1, μ2) | 700 | 441.9 | 210–860 | 1.8 | 1.5–2.3 | 0/100 |
| μμbb | m(b1, b2) | 700 | 450.0 | 140–730 | 2.0 | 1.9–2.2 | 0/100 |
| μμbb | m(μ1, μ2, b1, b2) | 700 | 450.0 | 1320–1730 | 2.2 | 1.8–2.8 | 0/100 |

μμbb lepton + b-jet masses with the LQ: unchanged 22 Dec results (40f811d), 8.4–19.7 σ at 500 GeV, 3.9–10.5 σ at
700 GeV. m(μ1,μ2,b1,b2) at 500 GeV: the added events form a broad excess above ~700 GeV visible by eye, which
BumpNet (built for narrow bumps) does not flag (median 2.9 σ).

Not delivered (Ariel's correction), for the record (`results_all.csv`, `plots/not_delivered/`): the leak into μμbj
would be found at 500 GeV (medians 9.6 / 11.9 σ in m(μ1,b) / m(μ2,b), 5.3 / 9.6 σ in m(μ1,j) / m(μ2,j)); at 700 GeV
≤ 4.6 σ (m(μ2,j), 30/100 above 5); μμjj ≤ 2.0 σ; eμbb (2.25 events at 500 GeV) ≤ 0.3 σ.

## 5. Checks
- μμbb LQ expected counts = 22 Dec: 3,462.87 / 449.97 (2μ2b, one entry per event in m(μ1,b1)). PASS.
- Data totals = category events × 1 entry per event: all 17 pipeline histograms PASS against
  final_state_events_before_min_events_rule of the zcut_on_peak_off build (and the 25 Oct record), except the two
  Z-cut masses in μμbb, as expected: m(μ1,μ2) 10,784 = 31,433 − 20,649 entries below 110 GeV, m(μ1,μ2,b1,b2) 31,427 =
  31,433 − 6 (Z cut, `services/pipelines/post_processing_pipeline.py:33-75`, VERIFIED BY READING; the Z-cut-off
  build `zcut_off_peak_off/fullrun_bumpnet.root` (sha 4d611188) has the totals 31,433). Item 4: 5,491 events in each
  of the four histograms = the sum of the exact-label counts 0e_2m_{2..8}j_2b of the build's multiplicity record.
  PASS.
- Data-alone BumpNet outputs vs the earlier (16 Dec real-data) run, all 17 histograms: windows identical, pass/fail
  identical, max-Z positions identical, max Z equal to ≤ 3e-6 σ; per-bin Z NOT bit-identical (largest difference
  2.8e-5 σ). The 21 Dec run (bit-identical to 22 Dec) differs from 16 Dec by the same order (≤ 2.0e-5 σ in 6 of 8
  histograms), so this is a floating-point difference between runs on different compute nodes (ESTIMATE of the cause),
  not a change of inputs or code. FAIL as stated (not bit-identical), numerically negligible.
- BumpNet job control (data windows = BumpNet's own loader of the 13 Dec data): 17/17. No draw failed BumpNet's cuts.
  Inputs unchanged (SHA-256) in all jobs; 25 Oct data shards and 12 Dec LQ shards unchanged (SHA-256, 3,137 + LQ files).

## 6. Cluster
wipp-campus "No route to host"; wipp-home. Jobs (queue N, CPU, io=25): 5905828 BumpNet 17 histograms (19.0 min wall),
5905829 item-4 read (15.6 min), 5906763 BumpNet item 4 (8 s): ≈ 0.6 job-hours. Files 126,186 → 126,216 at the last job
end (lfs quota). Nothing in /storage/agrp/marybo touched.

## 7. Files here
make_inputs.py, make_inputs_item4.py, extract_item4.py, make_counts.py, analyze_plot_fs.py, build_delivery.py,
fs_common.py, bumpnet_bbll.py (unchanged copy), cluster/*.sh; README.md (= delivery README);
lq_bmu_counts_by_final_state.csv; results_all.csv (incl. not delivered); plots/ (delivered new-final-state PNGs +
not_delivered/); evidence/ (checks, job logs, BumpNet output json, item-4 report, SHA-256 list).

## 8. Next
Matan reviews and sends the 24 Dec folder to Ariel.

## 9. Repackaged delivery (24 Dec, later): one folder per final state
Matan's request: no new physics. `repackage_delivery.py` builds `~/Desktop/BumpNet_CMS2016_for_Ariel_2026-12-24/`
as ee_bb/, emu_bb/, mumu_bb/, mumu_bj/, mumu_jj/, mumu_bbjj/, mumu_b/ (+ README.md, results.csv,
lq_bmu_counts_by_final_state.csv), copying every picture from the git tree of 7634eb5 (`git show`), never regenerated.
mumu_bb/ holds the 22 Dec μ + b-jet and 2D pictures together with m(μμ), m(bb), m(μμbb). Checks (VERIFIED BY RUNNING,
`evidence/repackage_log.json`): 51 pictures as before, all byte-identical to their 7634eb5 git sources and to the
7634eb5 delivery files; results.csv 47 rows as before, only plot paths and the item column changed, all paths exist;
no not_delivered/ and no LQ→be pictures. The 7634eb5 delivery table is kept as `results_delivered_7634eb5.csv`; the new
one as `results.csv`. Zip: 4,715,490 bytes, sha256 1a221a36…. 21 and 22 Dec folders and zips untouched.
