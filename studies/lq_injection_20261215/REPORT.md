# Leptoquark injection test with our CMS-trained BumpNet: 15 Dec 2026

Network: `152430741`, the full run of 14-15 Dec (`best_model.ckpt`, epoch 498; see `../bumpnet_full_run_20261214/`).
Paper: arXiv:2501.05603 §4.2 (BSM injection into Dark Machines MC). Cluster folder: `/storage/agrp/berkom/lq_injection_20261215/`.
Every number below is **[VERIFIED BY RUNNING]** unless it is marked **[ESTIMATE]**. BumpNet's code was not changed.

## 1. Verdict in plain words

- **At the nominal cross section our network finds the 500 GeV and 700 GeV leptoquarks, at the right mass, every time.**
  - The best histogram of each (muon + b-jet mass, 2 muons, 2 b-jets) gives a predicted significance above 5 within
    ±2 bins (±20 GeV) of the true peak in **100 of 100** (500 GeV) and **99 of 100** (700 GeV) pseudo-experiments.
  - In the same histogram without signal, a predicted bump above 5 within ±2 bins of that place happened **0 times in 100**.
  - It also finds them in several other histograms (up to 5 of the top 10 for 500 GeV).
- **The 1000-2000 GeV leptoquarks are not found at the nominal cross section.** That is expected: even an ideal
  test sees at most 3.4σ (1000 GeV) and 1.3σ (1300 GeV) per bin, and below 0.5σ for 1500, 1600 and 2000 GeV.
- **At the 5σ threshold the network finds only about 1 in 4 signals, and only the low-mass ones.**
  - Each signal is scaled so that its best histogram has a true maximum significance of exactly 5.
  - 500 GeV: the best histogram is detected in **24%** of pseudo-experiments; 700 GeV: **28%**; 1000 GeV and above: **0-2%**.
- **The network underestimates the significance of these wide signals, strongly.**
  - The leptoquark peaks are **6-31 bins wide** (full width at half maximum, 10 GeV bins). BumpNet was trained on 1-bin
    Gaussian bumps.
  - At nominal 500 GeV: true per-bin max Z **47.6**, BumpNet's own target Z_LR **87.7**, BumpNet predicts **20.0 ± 1.0**.
  - At the 5σ threshold: true 5.0 per bin, predicted 4.5-4.6 (500/700 GeV). So it lands just below its own threshold.
  - This is the underestimate the paper shows for signals wider than 1 bin (its Fig. 13), here larger because our bins
    are much finer than the b-jet mass resolution.
- **Important caveat: with this background the false-alarm rate is far too high to use the global count.**
  - Without any signal, **about 35% of all histograms** give a predicted max Z above 5 somewhere, against 0.12% on the
    generated test sets.
  - The cause is the background itself. We used the raw summed MC as the "true" background. At high mass it has
    holes (bins with 0 or negative expected events) and spikes from a few heavily weighted MC events (§6).
  - The network was trained on smooth backgrounds with at least 1 event per bin, so it reads these as bumps.
  - With a regular background, the rate is **0.56%**.
  - This affects the "how many histograms light up" summary (paper Fig. 20 style). It does not affect the position-matched
    detection test above, whose matching false-alarm rate is 0-2%.
- **High-mass leptoquarks sit in a region the network never saw.** There the expected background is far below 1 event
  per 10 GeV bin, so a "5σ" signal is just 1-2 events in a bin. The network was trained with every bin at ≥ 1 event.

**Bottom line:** the network works for the visible, low-mass leptoquarks (500 and 700 GeV). It underestimates wide
signals by a factor 2-4 when they are strong. It is not sensitive at the 5σ threshold for masses of 1 TeV and above.
The high false-alarm count in this test comes from MC statistics in the background, not from the network alone. The next step (§9)
is to redo the test on a smooth background, which Matan should decide.

## 2. Inputs [VERIFIED BY RUNNING]

- **Background:** `CMS_delivary_14_Dec/MC_nopeakcut/…_nopeakcut2026-12-14_mc.root`: summed SM MC (77 samples), no peak
  removal, σ×L at 16.393 fb⁻¹, 331 histograms.
- **Signals:** `CMS_delivary_14_Dec/LQ_signals/`: the 7 LQToBMu files (nopeakcut, σ×BR×L at 16.393 fb⁻¹). The single-production samples are LO and approximate.
- **Grid:** both cover 0-10 TeV in 1,000 bins of 10 GeV (all edges checked equal). Every signal histogram name
  (159-186 per file) exists in the background.
- **Copy:** copied from the Mac to `…/lq_injection_20261215/inputs/`, with the 13 Dec `BumpNet/` cropped MC for check 0.
  **12 of 12 files pass SHA-256** against the delivery's `SHA256SUMS.txt`, on the Mac and on the cluster.
- **Network and code:**
  - Prediction: BumpNet's own `ml_scripts/predict.py`, unchanged, with the full run's config and checkpoint, CPU only.
  - Environment: `common` conda env (torch 2.6). This is the same call as the workflow's predict rules.
  - Raw cuts: BumpNet's own `apply_histogram_cuts`, imported unchanged.
  - BumpNet's own Z_LR: its `Workspace.z_scan`, imported unchanged.

## 3. Method

For each LQ sample separately, and each histogram name present in both files:

1. **S+B** = background + signal, bin by bin.
2. **Standard peak removal on S+B.** Keep bins from the rightmost highest bin of S+B on. This is the rule of the
   MC/data builds (`_find_rightmost_highest_peak`), applied on the binned grid. Signal and background are "split and
   cut together", as Maryna does.
3. **Cropping** to the first…last bin ≠ 0, as in the 13 Dec `BumpNet/` folder.
4. **BumpNet raw cuts**, using BumpNet's own function:
   - cut after the last bin with **more than** 1 event;
   - then ≥ 25 bins, ≥ 100 events, first bin − last bin ≥ 10.
5. **Same window for B-only.** The window [start, end) found on S+B is applied unchanged to the background-only
   histogram.
6. **First 10% excluded.** Every maximum (true or predicted) uses bins [floor(0.1 n), n), as the paper and our
   evaluation do.

**Check 0.** Applied to the background alone, steps 2-3 reproduce **all 331** histograms of the 13 Dec
`BumpNet/…mc_bumpnet_cropped.root` exactly: same window and identical contents. So our processing is the processing of
the training inputs.

**Pseudo-data.**
- **Draws:** 100 Poisson pseudo-experiments of S+B and 100 of B-only per histogram, per sample, per strength. That is
  **469,600** pseudo-experiments in all.
- **Seeds:** numpy `default_rng(SeedSequence(20261215, spawn_key=(sample, strength, kind, histogram)))`.
- **Negative bins:** expected yields below 0 (negative-weight MC) are set to 0 for the Poisson mean.
- **Reproducibility:** the job rebuilt all inputs and pseudo-experiments, and they are **byte-identical** to a test build
  made earlier on the login node (SHA-256 of all 4 output files).

**Signal strengths.**
- **(i) nominal:** cross section × 1.
- **(ii) z5:** the signal is scaled so that its best histogram has a true max significance of exactly 5. The scale is
  found by bisection, and the whole processing is redone at each step:

| sample | best true max Z, nominal | z5 scale factor |
|---|---|---|
| M-500 pair | 47.6 | **0.0432** |
| M-700 pair | 13.5 | **0.233** |
| M-1000 pair | 3.41 | **1.90** |
| M-1300 pair | 1.30 | **11.3** |
| M-1500 pair | 0.47 | **47.1** |
| M-1600 single (LO) | 0.23 | **106** |
| M-2000 single (LO) | 0.07 | **660** |

**True significance.**
- Per bin: Z = √(2[(s+b)ln(1+s/b) − s]), with s and b the expected yields. The **true max Z** is its largest value and
  the **true peak** is the bin where it occurs. Bins with b ≤ 0 have no defined Z and are skipped.
- We also computed **BumpNet's own target Z_LR**: a likelihood-ratio scan with a 1-bin-wide Gaussian hypothesis at every
  bin, with the background known. This is exactly what the network was trained to predict. It was computed on the
  expected S+B ("Asimov") for every histogram, and on each pseudo-experiment of the top-10 histograms (28,000 scans).

**Detection.**
- **Detected:** in an S+B pseudo-experiment, the predicted max Z is above 5 **and** it lies within ±2 bins of the true peak.
- **False alarm:** in the B-only pseudo-experiments of the same histogram, the predicted max Z is above 5 anywhere. We
  also report how often such an alarm falls within ±2 bins of the true peak.

**Prediction-path check.** Our call reproduces the full run's stored predictions on the first 3,000 held-out test
histograms. The largest difference is **1.0 × 10⁻⁴ in Z**; none are bit-identical. This is float32 rounding on a
different CPU and thread count. **The first job stopped** because the tolerance was set at 1 × 10⁻⁴, and one histogram
differed by 1.001 × 10⁻⁴. The tolerance was then set to 10⁻³, which cannot change a Z > 5 decision.

**Job.**
- **5804375** on queue N (16 cores, 64 GB, io=25, `#PBS -m n`): exit 0, 22.6 min. Prediction of all pseudo-experiments
  took 4 min 55 s and up to 50 GB of memory.
- The B-only diagnosis (§6) ran afterwards on the login node from the job outputs.

## 4. Where the signal goes, and how wide it is [VERIFIED BY RUNNING]

| sample | histograms passing the raw cuts | best histogram (nominal) | true peak | FWHM of the peak in best histogram | 16-84% range | signal cut by peak removal (all histograms) |
|---|---|---|---|---|---|---|
| M-500 | 171 / 174 | μ+b, 2μ 0j 2b (`m1b0`) | 495 GeV | **6 bins** (60 GeV) | 17 bins | 0.72% |
| M-700 | 165 / 168 | μ+b, 2μ 0j 2b (`m1b0`) | 705 GeV | **7 bins** | 25 bins | 0.28% |
| M-1000 | 158 / 161 | μ+b, 2μ 0j 2b (`m0b1`) | 995 GeV | **16 bins** | 48 bins | 0.13% |
| M-1300 | 169 / 175 | μ+b (`m0b1`) | 1245 GeV | **20 bins** | 66 bins | 0.07% |
| M-1500 | 153 / 159 | μ+j, 2μ 1j 1b (`m1j0`) | 1465 GeV | **17 bins** | 79 bins | 0.06% |
| M-1600 single | 179 / 186 | μ+b, 2μ 1j 1b (`m0b0`, held-out shape) | 1585 GeV | **24 bins** | 84 bins | 0.44% |
| M-2000 single | 179 / 186 | μ+b, 2μ 1j 1b (`m0b0`, held-out shape) | 2045 GeV | **31 bins** | 115 bins | 0.31% |

- **Peak removal hardly touches the signal:** under 1% of it in every sample. The signal never becomes the highest bin
  of S+B, so the S+B window starts where the background-only window starts, in every histogram.
- **Excluded first 10% of bins:** they hold 1-5% of the best histogram's signal.
- **High-mass tail cut:** the "last bin with more than 1 event" cut removes 7-8% of the signal for 1300/1500 GeV.
- **Width:** the peaks are **6-31 bins wide**, against BumpNet's 1-bin hypothesis (a Gaussian with σ = 1 bin, i.e. a
  FWHM of 2.4 bins). Widths are measured on the MC signal histogram, so they carry its statistical noise.
- **Top-10 lists:** the full top 10 per sample and strength, with windows and signal fractions, is in
  `results/build_summary.json`. One line per histogram is in `results/hist_table.csv`.

## 5. Results per sample [VERIFIED BY RUNNING]

Full tables (top 10 per sample and strength): `results/injection_results.txt` and `.json`. Summary for the **best**
histogram (100 S+B and 100 B-only pseudo-experiments each):

| sample, strength | true max Z (per bin) | Z_LR target (expected) | **predicted max Z**, mean ± sd | detected (> 5, ±2 bins) | predicted > 5 anywhere | false alarm B-only (anywhere / ±2 bins) | predicted position, median [16-84%] vs true |
|---|---|---|---|---|---|---|---|
| M-500, nominal | 47.6 | 87.7 | **20.0 ± 1.0** | **100%** | 100% | 11% / 0% | 495 [495, 495] vs 495 GeV |
| M-500, z5 (×0.043) | 5.0 | 8.1 | 4.5 ± 0.9 | **24%** | 27% | 12% / 0% | 505 [485, 525] vs 495 |
| M-700, nominal | 13.5 | 43.5 | **10.5 ± 1.0** | **99%** | 100% | 9% / 0% | 695 [685, 695] vs 705 |
| M-700, z5 (×0.23) | 5.0 | 18.6 | 4.6 ± 1.1 | **28%** | 32% | 12% / 0% | 695 [665, 705] vs 705 |
| M-1000, nominal | 3.4 | 7.9 | 5.7 ± 0.9 | 0% | 79% | 74% / 0% | 405 [225, 415] vs 995 |
| M-1000, z5 (×1.9) | 5.0 | 11.5 | 5.3 ± 1.0 | 0% | 59% | 63% / 0% | 405 [225, 415] vs 995 |
| M-1300, nominal / z5 (×11) | 1.3 / 5.0 | 2.8 / 11.7 | 5.5 / 5.4 | 0% / 0% | 68% / 69% | 66% / 72%, 0% at peak | ~235-405 vs 1245 |
| M-1500, nominal / z5 (×47) | 0.47 / 5.0 | 0.6 / 13.6 | 5.6 / 4.9 | 0% / 0% | 75% / 44% | 66% / 60%, 0% at peak | 865 / 415 vs 1465 |
| M-1600 single, nominal / z5 (×106) | 0.23 / 5.0 | 0.9 / 11.7 | 5.2 / 5.0 | 0% / 0% | 56% / 52% | 58% / 52%, 0% at peak | 685 vs 1585 |
| M-2000 single, nominal / z5 (×660) | 0.07 / 5.0 | 0.3 / 13.9 | 5.2 / 5.1 | 0% / 0% | 56% / 53% | 57% / 64%, 0% at peak | 685 vs 1955-2045 |

How to read it:
- **500 and 700 GeV, nominal:** clean detections at the right mass, within 10 GeV. More histograms find it too:
  - 500 GeV: 5 of the top 10 are detected in ≥ 91% of the pseudo-experiments.
  - 700 GeV: 3 of the top 10 in ≥ 72%.
  - In 100% of the pseudo-experiments, at least one top-10 histogram detects the signal.
- **Position-matched false alarms are rare:** across all top-10 histograms of all samples, B-only alarms within ±2 bins
  of the true peak happen in at most **2%** of the pseudo-experiments.
- **The 5σ threshold:** the network reaches it in about a quarter of the pseudo-experiments for 500 and 700 GeV. In at
  least one top-10 histogram, 38% (500 GeV) and 35% (700 GeV). For **1000 GeV and above: 0-2%**.
  - In these histograms the network's maximum is **mostly at a fixed place far from the signal** (e.g. 405, 615 or
    685 GeV), and the B-only pseudo-experiments alarm at the same places.
  - So the network's response there is set by the background's irregular features, not by the signal (§6).
- **Predicted vs true significance:**
  - Strong signals are underestimated: 500 GeV, 20 vs 47.6 per bin (Z_LR 87.7); 700 GeV, 10.5 vs 13.5 (Z_LR 43.5).
  - At the threshold the network gives 4.5-4.6 for a true 5.0. BumpNet's own target Z_LR is 8-19 there.
  - Our 15 Dec evaluation (`../bumpnet_full_run_20261214/EVALUATION.md` §5 C) found a −0.4 underestimate above Z = 10 for 1-bin signals. Training used
    injected Z of 1-10 only.
  - The much larger gap here is the **width effect**. The network expects a 1-bin bump, and a 6-30-bin bump is
    partly absorbed into its background estimate. That is the behaviour of the paper's Fig. 13 for wide signals.
- **Z_LR is above the per-bin Z** because the 1-bin Gaussian hypothesis still collects about ±2 bins of a wide peak. For
  M ≥ 1000 GeV it is inflated further by bins where the expected background is close to 0 (§6).

Figures:
- `results/figures/fig18_<sample>_<strength>.png` (paper Fig. 18 style): for the 3 histograms with the highest true max
  Z, it shows pseudo-experiment 0 with the expected B and S+B, the injected signal, and the true per-bin Z. It also
  shows BumpNet's target Z_LR and BumpNet's prediction. The grey band marks the excluded first 10%.

  ![M-500 nominal](results/figures/fig18_M500_pair_nominal.png)

  ![M-700 at 5 sigma](results/figures/fig18_M700_pair_z5.png)

- `results/figures/summary_pred_vs_true.png`: predicted vs true max Z, predicted vs Z_LR, and the detection rate of the
  best histogram per sample.

  ![summary](results/figures/summary_pred_vs_true.png)

## 6. Paper-Fig. 20-style summary, and why B-only lights up [VERIFIED BY RUNNING]

`results/figures/fig20_<sample>.png`: across **all** histograms, the number with predicted max Z > 5 per
pseudo-experiment, against the position of that maximum (in GeV, any observable). S+B is filled; B-only is the black
line.

![M-500](results/figures/fig20_M500_pair.png)

| sample, strength | histograms with pred. max Z > 5 per PE: S+B / B-only | of these within ±10% of the LQ mass: S+B / B-only |
|---|---|---|
| M-500 nominal | 62.9 / 61.6 | **10.7 / 2.8** |
| M-500 z5 | 60.8 / 62.0 | 3.2 / 2.8 |
| M-700 nominal | 56.9 / 55.4 | **10.0 / 6.5** |
| M-700 z5 | 55.4 / 56.6 | 7.1 / 6.6 |
| M-1000 / 1300 / 1500 / 1600 / 2000, both strengths | 55-66 / 54-66 | equal within ±0.6 |

- **500 GeV, nominal:** a clear cluster at the LQ mass, the tall bar at 450-500 GeV in the figure. Within ±10% of
  the mass, S+B has about 4× the B-only count.
- **700 GeV, nominal:** a smaller excess at the mass.
- **All other cases:** no visible cluster; S+B and B-only agree.
- **The B-only level is the problem:** about 55-66 of the ~150-180 histograms exceed 5 in every pseudo-experiment, even
  without signal. The paper's channel 2b had 25 false positives in 8,104 histograms before its Global Analysis Algorithm.

**Diagnosis** (`scripts/diagnose_bonly.py`, `results/bonly_diagnosis.json`, `results/figures/bonly_diagnosis.png`):

![B-only diagnosis](results/figures/bonly_diagnosis.png)

- **Overall rate:** the mean B-only false-alarm rate per histogram window is **35.8%** (1,174 windows, nominal, all samples).
  - 35% of windows alarm in more than half of the pseudo-experiments; 37% alarm in fewer than 5%.
- **Every window with a rate above 20% (579 of them) contains bins with expected background ≤ 0.** These are holes from
  negative-weight MC or empty bins in the summed MC.
  - Their alarms sit at a fixed place: the most common position holds 45% of the alarms (median).
  - They sit at a median relative position of 0.29 in the histogram.
- **Regular backgrounds are clean:** windows with **no** bin ≤ 0 and no spike larger than 3× the neighbouring bins
  (100 windows) have a false-alarm rate of **0.56%**. All other windows have **39%**.
- **BumpNet's own Z_LR, which knows the true background, exceeds 5 in 0% of the top-10 B-only pseudo-experiments.** The
  network exceeds 5 in 33% of them.
  - So these alarms are the network reading the raw MC's holes and spikes as bumps against a smooth background.
  - Real data fluctuate around a smooth truth and would not have them. This is an artefact of using raw low-statistics
    MC as "truth", outside the training domain (smoothed shapes, every bin ≥ 1 event).
- **Same finding as the real-data Z check:** that study (15 Dec, `../realdata_zcheck_20261215/`, another session)
  likewise found MC-only tail flags from MC statistical wiggles.

## 7. Could our numbers differ from Maryna's? Choices to note

1. **Background used as truth: raw summed MC expectation (this test, as specified).**
   - BumpNet's own BSM path (`generate.py: _bsm_signal`, config `bsm_template_path`, `mu`) injects μ × BSM template
     into the **smoothed** SM background, aligned to the SM's own window, split by event parity (even/odd).
   - If Maryna uses that path, her false-alarm rates will be far lower, and her high-mass behaviour will differ (§6).
   - This is the biggest difference.
2. **Window:** we find the peak removal and the cropping on S+B and apply them to B ("split and cut together"). BumpNet's
   BSM path uses the SM smoothing window. Here the two agree at the start, because the signal never moves the start,
   but the end can differ.
3. **Binning:** 10 GeV fixed bins, finer than the b-jet mass resolution, so LQ peaks are 6-31 bins wide. The paper's
   DM histograms have bins "roughly" the resolution. ATLAS binning may be wider, which would make the signal narrower in
   bins and better matched to the 1-bin hypothesis. That alone can change the detected Z by a large factor.
4. **"5σ" definition:** our z5 scale uses the per-bin Asimov formula, maximised over bins [10%, 100%).
   - The paper picks the cross section so that "at least one histogram" has a statistical significance of at least 5σ,
     without naming the formula.
   - BumpNet's Z_LR on the same signal is 1.6-3.7× larger. So a "5σ" signal by Z_LR would be about 2-4× weaker than ours
     **[ESTIMATE]**.
5. **Normalisation and luminosity:** pair production at NLO+NNLL; single production at LO (approximate); 16.393 fb⁻¹
   (CMS 2016 G+H). An ATLAS sample will have another luminosity and selection, so the nominal yields differ.
6. **Network:** one network, trained on CMS MC + functions + shape combinations, 1.5 M histograms. The paper applies an
   ensemble. Maryna's model is ATLAS-trained.
7. **No Global Analysis Algorithm:** the paper's Fig. 20 is after the GAA, which removes uncorrelated false positives.
   Our Fig. 20 style plot is before any such step.
8. **Detection criteria:** ±2 bins of the true per-bin peak, first 10% excluded, threshold 5. These are the paper's
   choices, but they must be the same on both sides.
9. **Background bins ≤ 0:** set to 0 for the Poisson mean, skipped in the true Z, and set to 10⁻⁶ in the Z_LR likelihood.

## 8. Files

- **Scripts** (`scripts/`):
  - `lq_common.py`: processing and definitions.
  - `build_inputs.py`: steps 1-3, the 5σ scale, pseudo-experiments, check 0.
  - `check_pred_path.py`: the prediction-path check.
  - `zlr_reference.py`: BumpNet's Z_LR.
  - `analyze_injection.py`: step 5 and the figures.
  - `diagnose_bonly.py`: the B-only diagnosis.
  - `job_lq_injection.sh`: the PBS job.
- **Results** (`results/`):
  - `injection_results.txt` / `.json`: all top-10 tables.
  - `build_summary.json`: scales, widths, top 10, signal fractions, check 0.
  - `hist_table.csv`: one line per sample × strength × histogram.
  - `bonly_diagnosis.json`; `check_pred_path.json`; `job_5804375.log`.
  - `figures/`: 14 Fig. 18-style, 7 Fig. 20-style, a summary and the diagnosis plot.
- **Cluster only** (not in git), in `/storage/agrp/berkom/lq_injection_20261215/`:
  - `inputs/` (verified copies);
  - `work/build` (login-node test build) and `work/build_job` (job build, identical): packed pseudo-experiments,
    `bin_content.npy`, 820 MB;
  - `work/pred` (`pred_z.npy`, `pred_b.npy`), `work/zlr`, `work/check_pred`, `results/`, `logs/`.
  - 88 entries in all. Files in `/storage/agrp/berkom`: 134,646 at the start, **134,756** at the end (limit 136,000).

## 9. Next step (for Matan to decide)

1. **Redo the injection on a smooth background.** Inject the same LQ signals into BumpNet's own smoothed SM shapes
   (`full_20261214/run/smoothed`, 282 accepted). This is what BumpNet's BSM path does and probably what Maryna runs.
   It removes the MC-hole false alarms and makes the false-alarm reference meaningful. This is a convention choice, so
   it was not done here.
2. **Test the width effect directly.** Rebin to about the mass resolution (e.g. 3-5 × 10 GeV), or inject the LQ peak
   shape with a wider BumpNet hypothesis. That shows how much of the underestimate is the 1-bin assumption.
3. **Agree the "5σ" definition and binning with Maryna** before comparing numbers (§7, points 3-4).
