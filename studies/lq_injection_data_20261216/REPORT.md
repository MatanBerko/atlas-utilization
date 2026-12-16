# Leptoquark injection into REAL CMS 2016 data, with the paper's GAA, and the MC-based comparison (16 Dec 2026)

**What this is.** A proof of concept: BumpNet, trained only on CMS simulation, is shown real CMS 2016 G+H data with
a simulated leptoquark (LQ → b μ) added. The question is whether it forms a family at the right mass, and whether
anything else lights up.
- Network: run `full_20261214`, network 152430741, `best_model.ckpt` (epoch 498).
- The procedure follows arXiv:2501.05603 §4.2. The Global Analysis Algorithm (GAA) is applied exactly as in
  `../realdata_search_20261215/`.
- The same GAA is applied to the MC-based pseudo-experiments of the 15 Dec LQ test, so the two backgrounds can be
  compared side by side.

**Labels.** Every number is **VERIFIED BY RUNNING** unless marked **ESTIMATE**. Interpretations are marked
"(interpretation)".

## 1. Verdict in plain words

- **The control passed.** The data alone, rebuilt without peak removal and processed with the standard peak removal
  and cropping, equal the standard 13 Dec BumpNet data histograms in **313 of 313** histograms, bin for bin. This
  was checked once on the login node and again inside the job.
- **The real data alone stay quiet.** In the data-alone windows of this study:
  - 289 histograms pass BumpNet's cuts; 0 are flagged and there are 0 families;
  - the max Z is 4.68 (eμ, 145 GeV), the same value as on 15 Dec.
- **At the nominal cross section, BumpNet finds the 500 GeV LQ in real data, every time.**
  - A GAA family at 495 GeV forms in **100 of 100** pseudo-experiments.
  - **Members:** "muon 2 + b-jet 1" in the 2μ 2b category and in the 2μ 1j 1b category. Type lepton + jet.
  - **Predicted Z:** median 19.9 (range 18.1-22.0).
  - **700 GeV:** a family in **29 of 100**, at 685-705 GeV. Its best single histogram is detected in 99 of 100;
    the family usually lacks a second category above 5.
  - **1000-2000 GeV:** no family. The expected significance at nominal is only 1.4 for 1000 GeV and ≤ 0.15 for the
    others.
- **At the 5σ scale ("z5", ESTIMATE), single histograms often reach 5, but families rarely form.**
  - Families: 0% at 500 and 700 GeV; 4% at 1000 and at 1300 GeV; 1% at 1500 GeV; 0% at 1600 and 2000 GeV.
  - Best-histogram detection: 52% (500), 87% (700), 72% (1000), 18% (1300), 16% (1500), 0% (1600) and 1% (2000).
  - Why the difference (interpretation): the LQ signal sits mainly in one event category, 2μ 0j 2b. The GAA keeps
    only one histogram per category. So a family needs a second, independent category above 5, and at a scale that
    just brings the best histogram to 5, the second category is too weak.
- **No false families in real data.** Across 1,400 data-based pseudo-experiments (7 samples × 2 strengths × 100),
  there are only **2** families away from ±20 GeV of the LQ mass:
  - both are the LQ itself, 25 GeV below the nominal mass (975 GeV for M-1000 and 1275 GeV for M-1300, z5);
  - the reconstructed LQ peak sits below the nominal mass;
  - the data alone have 0 families.
- **Data vs MC.**
  - With MC as background, the detection rate at nominal is similar: 100% (500 GeV) and 92% (700 GeV).
  - But every MC pseudo-experiment carries **5.3-8.2 false families**.
  - Even with no signal at all, a family happens to sit at the LQ mass in 1-29% of MC pseudo-experiments.
  - This is the weighted-MC noise found on 15 Dec. The real-data background does not have it.
  - **Real data are the cleaner test** (interpretation): every data family can be traced to the injected signal.
- **Bottom line** (interpretation): as a proof of concept, a network trained only on CMS MC finds a new particle
  injected into real CMS data, with zero false families, when the signal is strong (500 GeV at nominal:
  expected per-bin Z 42). At the 5σ edge, the single-histogram trigger works roughly half the time at 500-1000 GeV.
  But the paper's family requirement is rarely met, because this signal populates essentially one event category.
  The underestimate of wide peaks (§7) is the main weakness.

## 2. Inputs (read only)

All inputs were SHA-256 checked before and after the job (`results/evidence/input_sha256_{before,after}.txt`;
identical) and used from node-local copies.

| input | file | SHA-256 (start) |
|---|---|---|
| data, peak removal OFF, Z cut ON | `/storage/agrp/berkom/cms_nocuts_20261215/data_builds/zcut_on_peak_off/fullrun_bumpnet.root` (313 TH1F, 0-10 TeV, 1000 × 10 GeV, integer counts) | `a0c9476f…` = the nocuts study's output list |
| standard 13 Dec data (control reference) | `…/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root` = delivery `CMS_delivary_13_Dec/BumpNet/…data_bumpnet_cropped.root` | `372f325b…` = delivery `SHA256SUMS.txt` |
| 7 LQ signals | `/storage/agrp/berkom/lq_injection_20261215/inputs/CMS_delivary_14_Dec/LQ_signals/` (nopeakcut, σ × BR × 16.393 fb⁻¹) | all 7 equal to `CMS_delivary_14_Dec/SHA256SUMS.txt` |
| network | `bumpnet/work/full_20261214/run/BumpNetModel_152430741/best_model.ckpt`, config `cms_full_20261214.yaml` | recorded |
| MC-based PEs (15 Dec) | `lq_injection_20261215/work/build_job/{inputs,pe_index}.npz`, `work/pred/pred_z.npy` | recorded |

- **Names.** Every signal histogram name exists in the data, except three 4-muon names in the 1300-2000 GeV files
  (`m0m1`, `m0m1m2`, `m0m1m2m3` in `0ex_4mx_0jx_0bx`). They hold 0.00003-0.0002 signal events at nominal, so they
  were skipped and recorded in `build_log.json`.
- **Signal bins.** No signal histogram has a negative bin.

## 3. Method

**Control (step 1).**
- What was checked: `control_data.py` applies `lq_common.peak_and_crop` to the data alone: keep bins from the
  rightmost highest bin on, then crop to the first…last bin ≠ 0. This is the step later applied to data + signal.
- Result: **PASS**, 313/313 histograms with identical names, first and last edges and contents
  (`results/evidence/control_data*.json`).
- Further check in the job: the data-alone windows after BumpNet's raw cuts equal BumpNet's own
  `load_ATLAS(cuts=raw_cuts)` of the 13 Dec file, in all 289 passing histograms.

**Pseudo-experiments (step 2), `inject_data.py`.** For each sample, strength and histogram name i (index in the
sorted 313 data names) with a signal histogram:
- The injected signal is `Poisson(k × expected signal)` per bin, on the full 0-10 TeV grid, as whole numbers.
  - Seeds: `numpy default_rng(SeedSequence(20261216, spawn_key=(sample, strength, i)))`, drawing a (100, 1000)
    array; row p is pseudo-experiment p.
  - The data counts are added unchanged (not re-fluctuated).
- Data histograms without a signal histogram, or where all 1000 drawn bins are 0, are the data alone. They still
  take part in the scan and the GAA.

**Processing of the sum (step 3).** Applied to data + signal of each pseudo-experiment, so each pseudo-experiment
has its own window:
- the standard peak removal (rightmost highest bin);
- the 13 Dec cropping;
- BumpNet's own `apply_histogram_cuts`, imported unchanged: min_num_bins 25, min_total_events 100,
  min_num_events 1.0, min_first_last_drop 10 (asserted equal to the run config);
- the first 10% of bins excluded from every maximum.

**Signal and window checks.**
- The signal never moved the peak-removal start, in any histogram, sample or strength.
- The best histogram passes the cuts in 100% of pseudo-experiments, for every sample and strength.

**Strengths (step 4).**
- **(i) nominal:** × 1.
- **(ii) z5**, the expected (Asimov) significance, **ESTIMATE**:
  - per bin, Z = √(2[(s+b) ln(1+s/b) − s]), with s = k × expected signal and b = the observed data count;
  - bins with 0 data events are skipped;
  - the window is found on data + k × expected signal; the maximum is taken over [floor(0.1 n), n);
  - bisection in log k (60 steps) until the best histogram's value is 5 (check: 5.000 for every sample).

| sample | expected best max Z at nominal (data) | **z5 scale, data** | z5 scale, MC (15 Dec) | alternative: b floored at 1 event (recorded only) |
|---|---|---|---|---|
| M-500 pair | 41.9 | **0.0542** | 0.0432 | 0.0542 |
| M-700 pair | 10.8 | **0.351** | 0.233 | 0.351 |
| M-1000 pair | 1.36 | **5.06** | 1.90 | 4.62 |
| M-1300 pair | 0.149 | **54.7** | 11.3 | 52.4 |
| M-1500 pair | 0.035 | **235** | 47.1 | 228 |
| M-1600 single | 0.023 | **358** | 106 | 358 |
| M-2000 single | 0.0028 | **2975** | 660 | 2874 |

- **Why the data scales are 1.3-4.5× larger than the MC ones** (interpretation). The data window ends after the
  last bin with more than 1 event, which is far below the LQ mass for the high-mass samples. In the 2μ 1j 1b
  histograms the data end below 1.9 TeV. The expected signal at the LQ mass then lies outside the window until it is
  scaled up enough to extend the window itself.
- **The skipped 0-event bins matter little:** flooring b at 1 changes the scales by at most 10%.
- **What z5 means at high mass:** hundreds of injected events (M-2000: 495 in the window) in a region with almost
  no data. That is outside the network's training domain (every training bin ≥ 1 event, 1-bin bumps).

**Prediction (step 5).**
- The network was loaded and called exactly as the validated wrapper (`search_predict_fast.py`, copied here, checked
  against BumpNet's `predict.py` to 3e-4 on 15 Dec).
- Rows were batched per histogram; identical rows were computed once (1,486-2,886 per sample).
- Batched vs one at a time: largest difference **4.96 × 10⁻⁵ in Z** (required < 10⁻³).
- The data alone use the same call.
- **Job 5814712** (queue N, `#PBS -m n`, io=25, 16 CPUs, node wn042): exit 0, 2 h 08 min, 2.8 GB of memory. It
  ran the control, all predictions, and the MC scan (`mc_scan.py`: max Z and position of every one of the 469,600
  stored MC pseudo-experiments, from the stored predictions; nothing re-predicted).

**GAA (step 5), `analyze_lq_data.py`.**
- The GAA is identical to `../realdata_search_20261215/analyze_search.py` (copied here):
  1. seeds in decreasing max Z;
  2. family = flagged histograms within ±20 GeV;
  3. the majority object type (e/m → lepton, j/b → jet);
  4. one histogram per category;
  5. survives with ≥ 2.
- **Data:** run per pseudo-experiment on all histograms that pass the cuts (≈ 289).
- **MC:** run per pseudo-experiment on the histograms of the 15 Dec build: those with a signal histogram that pass
  the cuts, 153-179 per sample.

**Definitions (step 6).**
- **Family at the LQ mass:** a surviving family whose position (the seed's max-Z bin centre) is within ±20 GeV
  (±2 bins) of the nominal mass. Any other surviving family is false.
- **Best histogram:** the one with the highest expected max Z.
- **Best-histogram detection:** predicted max Z > 5 within ±20 GeV of its expected peak.
- **Grouping in the CSVs:** across pseudo-experiments, families of the same type within ±20 GeV are grouped into one
  row. The anchor is the family with the most such neighbours.

**Cross-check of the MC side.** From the stored predictions, the analysis reproduces the 15 Dec report's
best-histogram numbers exactly:
- detection 100% / 24% (500 GeV) and 99% / 28% (700 GeV);
- predicted 20.0 / 4.5 and 10.5 / 4.6.

## 4. Results (VERIFIED BY RUNNING; `results/results_summary.csv`, `results/results_lq_data.json`)

### 4.1 Families: data-based vs MC-based

| LQ sample | strength | data: scale | **data: family at LQ mass** | data: false fam./PE | MC: scale | MC: family at LQ mass (no-signal ref.) | MC: false fam./PE (no-signal ref.) |
|---|---|---|---|---|---|---|---|
| M500 pair | nominal | ×1 | **100%** | 0.00 | ×1 | 100% (29%) | 5.43 (7.11) |
| M500 pair | z5 | ×0.0542 | **0%** | 0.00 | ×0.0432 | 46% (25%) | 7.04 (7.22) |
| M700 pair | nominal | ×1 | **29%** | 0.00 | ×1 | 92% (17%) | 5.30 (6.14) |
| M700 pair | z5 | ×0.351 | **0%** | 0.00 | ×0.233 | 22% (14%) | 6.46 (6.43) |
| M1000 pair | nominal | ×1 | **0%** | 0.00 | ×1 | 11% (11%) | 6.78 (6.35) |
| M1000 pair | z5 | ×5.06 | **4%** | 0.01 | ×1.90 | 16% (9%) | 6.65 (6.53) |
| M1300 pair | nominal | ×1 | **0%** | 0.00 | ×1 | 4% (10%) | 6.84 (6.89) |
| M1300 pair | z5 | ×54.7 | **4%** | 0.01 | ×11.3 | 5% (8%) | 6.86 (6.88) |
| M1500 pair | nominal | ×1 | **0%** | 0.00 | ×1 | 2% (2%) | 5.95 (6.04) |
| M1500 pair | z5 | ×235 | **1%** | 0.00 | ×47.1 | 0% (1%) | 6.24 (5.81) |
| M1600 single | nominal | ×1 | **0%** | 0.00 | ×1 | 0% (0%) | 7.84 (8.01) |
| M1600 single | z5 | ×358 | **0%** | 0.00 | ×106 | 0% (1%) | 7.95 (8.14) |
| M2000 single | nominal | ×1 | **0%** | 0.00 | ×1 | 2% (1%) | 8.20 (7.75) |
| M2000 single | z5 | ×2975 | **0%** | 0.00 | ×660 | 3% (6%) | 8.12 (8.08) |

**Data, no-signal reference:** the data alone, with 0 families and 0 at any LQ mass.

How to read the MC columns:
- A family at the LQ mass in MC is meaningful only above its no-signal reference. That is clearly the case only at
  500 and 700 GeV nominal (100% vs 29%, 92% vs 17%), and mildly at z5 (46% vs 25%, 22% vs 14%).
- At 1000 GeV and above, the MC "families at the mass" are mostly noise families. They are of the jet + jet type
  (`j0j1`, `j0b0`), which also appear without signal.
- The data's 0.01 false families per PE at M-1000 and M-1300 (z5) are the LQ families at 975 and 1275 GeV. They are
  25 GeV below the nominal mass, just outside ±20 GeV. In `results_families.csv` they sit in the at-mass row,
  counted in `n_families_outside_pm20GeV_of_LQ_mass`.

### 4.2 The typical family in real data

| sample, strength | share of PEs | mass position | type | members (share of PEs) | predicted max Z, lead histogram: median [min-max] |
|---|---|---|---|---|---|
| M-500, nominal | 100% | 495 (485-495) GeV | lepton + jet | `m1b0` 2μ 0j 2b (1.00); `m1b0` 2μ 1j 1b (1.00) | 19.9 [18.1-22.0] |
| M-700, nominal | 29% | 695 (685-705) GeV | lepton + jet | `m1j0` 2μ 1j 1b (0.28); `m1b0` 2μ 0j 2b (0.27); `m0b1` 2μ 0j 2b (0.02); `m1b0` 2μ 1j 1b (0.01) | 10.6 [9.1-12.5] |
| M-1000, z5 | 5% (4% within ±20 GeV) | 995 (975-995) GeV | lepton + jet | `m1b0` 2μ 0j 2b (0.04); `m1b0` 2μ 1j 1b (0.04); … | 6.1 [6.0-7.0] |
| M-1300, z5 | 5% (4% within ±20 GeV) | 1285 (1275-1285) GeV | lepton + jet | `m1b0` 2μ 0j 2b (0.04); `m1j0` 2μ 1j 1b (0.03); … | 6.0 [5.3-6.3] |
| M-1500, z5 | 1% | 1505 GeV | lepton + jet | `m1j0` 2μ 1j 1b; `m1b0` 2μ 0j 2b | 5.8 |

- Every real-data family is the expected LQ signature: a muon + b-jet (or + jet) mass in two-muon events.
- MC-based typical families at nominal look the same, with a third member more often (`m1j0` 2μ 1j 0b, 83% of PEs
  at 500 GeV). Full lists: `results/results_families.csv`.

### 4.3 Predicted vs expected max Z in the best histogram

| LQ sample | strength | best histogram (data) | expected max Z (ESTIMATE) @ peak | predicted max Z, mean ± sd (median position) | best-hist. detected | injected events in window, mean | MC: expected / predicted / detected |
|---|---|---|---|---|---|---|---|
| M500 pair | nominal | m1b0 2μ 0j 2b | 41.9 @ 505 | 19.9 ± 0.9 (495) | 100% | 3458 | 47.6 / 20.0 / 100% |
| M500 pair | z5 | m1b0 2μ 0j 2b | 5.0 @ 505 | 5.1 ± 0.8 (495) | 52% | 186 | 5.0 / 4.5 / 24% |
| M700 pair | nominal | m1b0 2μ 0j 2b | 10.8 @ 705 | 10.5 ± 0.9 (695) | 99% | 446 | 13.5 / 10.5 / 99% |
| M700 pair | z5 | m1b0 2μ 0j 2b | 5.0 @ 705 | 6.8 ± 1.0 (685) | 87% | 156 | 5.0 / 4.6 / 28% |
| M1000 pair | nominal | m1b0 2μ 0j 2b | 1.36 @ 975 | 2.8 ± 0.7 (965) | 1% | 34 | 3.4 / 5.7 / 0% |
| M1000 pair | z5 | m1b0 2μ 0j 2b | 5.0 @ 975 | 5.9 ± 0.9 (985) | 72% | 180 | 5.0 / 5.3 / 0% |
| M1300 pair | nominal | m1b0 2μ 0j 2b | 0.15 @ 1265 | 2.3 (305, not at the LQ) | 0% | 2.2 | 1.3 / 5.5 / 0% |
| M1300 pair | z5 | m1b0 2μ 0j 2b | 5.0 @ 1265 | 4.7 ± 1.1 (1285) | 18% | 227 | 5.0 / 5.4 / 0% |
| M1500 pair | nominal | m1b0 2μ 0j 2b | 0.04 @ 1475 | 2.3 (305, not at the LQ) | 0% | 0.4 | 0.47 / 5.6 / 0% |
| M1500 pair | z5 | m1b0 2μ 0j 2b | 5.0 @ 1475 | 4.2 ± 0.9 (1485) | 16% | 250 | 5.0 / 4.9 / 0% |
| M1600 single | nominal | m0b0 2μ 1j 1b | 0.02 @ 1545 | 3.1 (765, not at the LQ) | 0% | 1.0 | 0.23 / 5.2 / 0% |
| M1600 single | z5 | m0b0 2μ 1j 1b | 5.0 @ 1545 | 3.6 ± 0.8 (1595) | 0% | 355 | 5.0 / 5.0 / 0% |
| M2000 single | nominal | m0b0 2μ 1j 1b | 0.003 @ 1915 | 3.1 (765, not at the LQ) | 0% | 0.1 | 0.07 / 5.2 / 0% |
| M2000 single | z5 | m0b0 2μ 1j 1b | 5.0 @ 1915 | 3.3 ± 0.6 (765) | 1% | 495 | 5.0 / 5.1 / 0% |

- **Strong signals are underestimated** by about a factor 2: 41.9 → 19.9 at 500 GeV, nominal. The LQ peaks are
  6-31 bins wide (FWHM 6, 7, 10, 14, 17, 24 and 31 bins for the 7 samples, on the MC signal shape), and BumpNet
  assumes about 1 bin.
- **Near Z = 5 in data, the prediction is at or above the expected value** for 500-1000 GeV (5.1, 6.8, 5.9). On MC it
  was below (4.5-4.6). Interpretation, not tested:
  - the data-based "expected" Z is a per-bin value with b = observed counts, a different and lower reference than
    the MC's;
  - the data-based z5 scales are larger (×1.25, ×1.5, ×2.7 vs MC).
  - So the two z5 strengths are not the same signal size.
- **Above 1300 GeV in data**, the best-histogram detection falls to 0-18%. At 2000 GeV the 495 injected events form
  a 31-bin-wide plateau of ~5-10 events per bin, where the data are near 0 (see the M-2000 figure). The network does
  not read that as a bump (interpretation: outside the training domain).
- In the MC-based test at ≥ 1000 GeV, the predicted max Z (5.2-5.7) comes from MC noise far from the signal
  (15 Dec §6). That is why it is above 5 while detection is 0%.

### 4.4 Figures

Fig.-18 style (`plots/fig18_data_<sample>_<strength>.png`, all 14). Each shows the 3 best histograms, using
pseudo-experiment 0:
- top: data alone and data + signal;
- middle: the injected signal (whole events) and the expected signal;
- bottom: BumpNet's Z for data + signal and data alone, and the expected per-bin Z (ESTIMATE);
- grey band: the excluded 10%.

![M-500 nominal](plots/fig18_data_M500_pair_nominal.png)

![M-700 nominal](plots/fig18_data_M700_pair_nominal.png)

In the 700 GeV figure, `m0b1` (middle) also passes 5. It is in the same category (2μ 0j 2b) as `m1b0`, so the GAA
keeps only one of them, and the family needs another category.

![M-1000 z5](plots/fig18_data_M1000_pair_z5.png)

![M-2000 z5](plots/fig18_data_M2000_single_z5.png)

Fig.-20 style maps (`plots/fig20_<sample>.png`, 7). Each shows the members of GAA-surviving families over 100
pseudo-experiments, as mass position vs predicted Z, in four panels: data nominal, data z5, MC nominal, MC z5.

![M-500 map](plots/fig20_M500_pair.png)

The data panels show only the LQ, at its mass. The MC panels show the LQ plus a carpet of noise families from
200 GeV to 2.2 TeV.

![summary](plots/summary_detection_false_families.png)

## 5. Package for Ariel, Shikma and Maryna (prepared, nothing sent)

`~/Desktop/BumpNet_CMS_LQ_injection_results_2026-12-16/` (22 files, 2.7 MB) and
`~/Desktop/BumpNet_CMS_LQ_injection_results_2026-12-16.zip` (2.2 MB, SHA-256 `615b1c4a…`):
- `README.md`: every column and term in plain language, the inputs, the network and the caveats. The same text is
  kept here as `package_README.md`.
- `results_summary.csv`: 28 rows = 7 samples × 2 strengths × 2 backgrounds.
- `results_families.csv`: 448 rows: every family at the LQ mass, plus every other family in ≥ 5% of PEs.
- `results_families_all.csv`: all 971 grouped families.
- `plots/`: the summary, 7 maps and 8 Fig.-18-style figures (500/700 both strengths; 1000/1300/1500/2000 at z5).

## 6. Choices to note (not fixed by the request)

1. **Window per pseudo-experiment.** Each pseudo-experiment's sum gets its own peak removal, crop and cuts, as real
   data would. The signal never moved the start; the end can move by a few bins.
2. **"At the LQ mass" = ±20 GeV of the nominal mass,** not of the reconstructed peak. The reconstructed peak sits
   below the mass at high mass (975 for 1000, 1265 for 1300), so 2 LQ families at −25 GeV count as false.
   With ±30 GeV they would count as found. That changes 4% → 5% at M-1000 and M-1300 (z5).
3. **z5 with b = data:** 0-event data bins skipped. Flooring at 1 changes the scale ≤ 10% (table in §3).
4. **The MC side keeps its own histogram set** (153-179 per sample, the 15 Dec build); the data side scans all
   ≈ 289. More histograms give more chances for false families. The data have none anyway.
5. **Family position** = the GAA seed's position; the **lead histogram** in the CSV = the highest-Z kept member.

## 7. Caveats

1. **Wide peaks are underestimated.** The LQ peaks are 6-31 bins wide, against BumpNet's ~1-bin hypothesis.
   - Example: 41.9 expected → 19.9 predicted (500 GeV, nominal).
   - Near threshold the effect is smaller.
   - A wide resonance at the 5σ level can stay below 5, and BumpNet does not report widths.
2. **Weighted-MC fluctuations inflate the MC-based false alarms:** 5-8 false families per PE, with or without
   signal; 1-29% chance of a family at the LQ mass with no signal. This is the same effect as in
   `../realdata_search_20261215` §6. The data-based test is free of it.
3. **Single network.** The paper uses an ensemble on real data.
4. **Local vs global significance.**
   - BumpNet's Z is local, and about 290 histograms × 100-500 bins are scanned.
   - The GAA's ≥ 2-category rule reduces the look-elsewhere effect but does not remove it.
   - No global significance was computed.
5. **z5 is an ESTIMATE and differs between data and MC** (§3, §4.3). At high mass it means hundreds of events in an
   almost empty region, outside the training domain.
6. **One signal model.** LQ → b μ populates mainly the 2-muon, 2-b-jet category. A signal spread over more
   independent categories would form families more easily under the GAA (interpretation).
7. **The single-production samples are LO and approximate.**

## 8. Files

In git (this folder):
- `scripts/`:
  - `control_data.py`, `inject_data.py`, `mc_scan.py`: the job scripts;
  - `analyze_lq_data.py`: the analysis on the Mac;
  - `lq_common.py`: copied from the 15 Dec LQ test;
  - `search_predict_fast.py` and `analyze_search.py`: copied from `realdata_search_20261215` as the sources of the
    network call and the GAA.
- `cluster/pbs_inject_data.sh`.
- `results/`: the 3 CSVs, `results_lq_data.json` and `analysis_stdout.txt`.
- `results/evidence/`:
  - `control_data.json` (job) and `control_data_loginnode.json`;
  - `build_log.json`;
  - input SHA-256 before and after, BumpNet md5, output SHA-256;
  - the job log.
- `plots/` (22 PNG) and `package_README.md`.
- The job's scripts equal these files: SHA-256 checked against `scripts_v2/SHA256SUMS_scripts.txt`.

On the cluster: `/storage/agrp/berkom/lq_injection_data_20261216/` (new; 46 entries, 407 MB):
- `run_5814712/`:
  - `data_alone.npz`;
  - per sample: `scan_*` (compact), `detail_*` (figure data) and `zfull_*` (every predicted Z and injected-signal
    window);
  - `mc_scan_20261215.npz`;
  - SHA files and logs.
- `scripts_v1/` (login-node control) and `scripts_v2/` (job, with SHA256SUMS), `control/`, `logs/`.

Other checks:
- **Copy to the Mac:** the 18 job outputs used here (all except `zfull_*`) were copied, and their SHA-256 matched the
  job's list.
- **Untouched:** BumpNet's code (md5 identical before and after), `$HOME`, and `/storage/agrp/marybo/`.
- **File count** (`lfs quota`, column 6): 134,792 before; **134,838** after (limit 136,000).
- **Cluster access:** wipp-campus answered "No route to host" every time, so wipp-home was used.

## 9. Next (for Matan to decide)

1. **Rebin test for the width effect:** rerun on 20-50 GeV bins, or with a wider BumpNet hypothesis. That would show
   how much of the factor-2 underestimate and of the missing high-mass detections is the 1-bin assumption.
2. **GAA with the LQ signature in mind:** report single-histogram detections next to families, since one-category
   signals cannot form a family. Or discuss with Shikma/Maryna whether same-category histograms with different
   object combinations should count.
3. **Agree on one 5σ definition with Maryna**, e.g. a fit to the whole peak, so that data and MC (and ATLAS) z5
   strengths mean the same signal size.
4. **An ensemble of networks on data + signal,** as in the paper.
