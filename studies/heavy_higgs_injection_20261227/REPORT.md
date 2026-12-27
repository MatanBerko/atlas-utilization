# REPORT: A -> mu mu injected into the real CMS 2016 data (27 Dec 2026)

Plain-language summary: `README.md`. All numbers VERIFIED BY RUNNING unless marked. The expected-significance comparison of
the original task was dropped by Matan during the work; it was never calculated.

## Samples
Records 43165 (M_A 500, 2 files) and 43225 (M_A 800, 1 file), 4,600 events each, RunIISummer20UL16NanoAODv9, not APV.
- Cards (BY READING, `evidence/cards/`): POWHEG gg_H_MSSM, pseudoscalar; `powheg-fh.in` (from the CVMFS gridpacks) MA0 500 / 800,
  TB 10. The two `powheg.input` are identical: mass and width come from FeynHiggs (`FHdecaywidth 1`), so `hwidth 10d0` is
  not the width. FeynHiggs widths 0.825 / 1.272 GeV. Pythia: only 36 -> 13 -13.
- Files (`evidence/gen_check.json`): adler32 and sizes as on the portal; exactly one A -> mu mu in all events; generated mass
  68% range 499-501 / 798-800 GeV (stored rounded to about 1-2 GeV), so not a 10 GeV width; 0 negative weights.

## Step 1 (jobs 5948192[1-3], 5948193[1-3], 5948194)
Chain of 21 Dec: unchanged `pbs_mc_pilot.sh` at 6de9d3e, 12 Dec event sums, unchanged `lq_build.py`, nopeakcut version.
Numbers in `evidence/step1_signal.json`. Selected 4,456 / 4,476 events. Checkpoint passed.

| events (share of selected, unweighted) | 500 | 800 |
|---|---|---|
| 2 muons + 0 jets | 33.1% | 30.9% |
| 2 muons + 1 jet | 28.0% | 29.3% |
| 2 muons + 2 or more jets (4-object rule) | 19.1% | 23.1% |
| 1 muon + 0 / 1 / 2 / 3 jets | 5.1 / 6.0 / 3.0 / 2.0% | 2.5 / 4.2 / 3.4 / 2.3% |

Main histogram: 1,473 / 1,382 simulated events; highest bin 490-500 / 790-800 GeV; narrowest 68% range 28.9 / 52.0 GeV; FWHM 3 / 5
bins. At 500 GeV the bins 490-500 and 500-510 are equal within the sample size (27.9% and 27.6%).
Same measures for LQToBMu m(mu2,b1), 2mu 2b: M-500 143 GeV, FWHM 6 bins; M-700 199 GeV, FWHM 7 bins (all LQ: FWHM 6-31 bins).

## Step 2 (job 5948213; timing test 5948212)
`inject_hh.py`, adapted from the 16 Dec `inject_data.py`. Changes: first 20% of bins excluded (`lq_common.EXCL`), N scan, new seeds.
- Scale k = N / (signal integral of the main histogram, full 0-10 TeV grid), the same k for every histogram (110 / 105 with signal).
- Seeds: `default_rng(SeedSequence(20261227, spawn_key=(M_A, N, histogram index in the 313 sorted data names, try)))`.
- Controls: data alone = 13 Dec data 313/313; N = 0 through the full chain vs the direct run, 289 histograms, max |dZ| 0; direct
  run vs 16 Dec 3.6e-5 and vs 26 Dec 9.5e-7; batched vs single max |dZ| 9.4e-5. Inputs SHA-256 and BumpNet md5 unchanged.
- The search range of the main histogram is 370-1440 GeV (2 muons + 1 jet: 290-1040 GeV).
- The drawn signal moved the peak-removal start 101 times, all at M_A 800 and all in two low-count 1e 2mu histograms (m(e,mu1), m(e,mu2));
  never in the histograms reported here.

## Step 3
Definitions at the top of `scripts/analyze_hh.py`; `results/results.csv`, `results/summary.json`.

| N for found (68% bootstrap range) | 50% | 90% |
|---|---|---|
| 500, 2mu 0j | 86.8 (85.9-87.7) | 111.5 (100-119) |
| 800, 2mu 0j | 67.9 (66.4-69.5) | 92.6 (91.4-93.6) |
| 500, 2mu 1j | 128 (127-129) | 158 (149-167) |
| 800, 2mu 1j | 63.7 (62.7-64.8) | 90 (88-92) |

The ranges cover only the 100 tries, not the interpolation or the single data set. sigma x BR = N50 / (efficiency x 16,393 pb^-1), efficiency
0.312 / 0.293 = weighted signal in the main histogram / sum of all generator weights.

Other histograms: only m(mu1,mu2) goes above 5, always near M_A. In 2 muons + 2 jets the 800 GeV particle is seen EARLIER than in the
main histogram: 21% at N = 20, 60% at N = 30, 94% at N = 50. Data there are 0-6 events per bin, so this is a low-count region; not studied further.
At 500 GeV: 1%, 25%, 99% at N = 75, 100, 150.

## Resources
About 2.1 CPU-hours in total. Files under /storage/agrp/berkom: 126,238 before the first submit, 126,382 after. Delivery zip: `evidence/delivery_zip_sha256.txt`.
Raw outputs (not in git): cluster `run_full_5948213/`, Mac `~/Research/heavy_higgs_raw_20261227/`.
