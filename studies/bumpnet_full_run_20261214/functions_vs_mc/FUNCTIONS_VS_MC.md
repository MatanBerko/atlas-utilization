# Functions vs CMS MC: our first full BumpNet network, split by background type (17 Dec 2026)

Network: full run of 14 Dec 2026 (`/storage/agrp/berkom/bumpnet/work/full_20261214/`), seed 152430741,
`best_model.ckpt` (epoch 498). **No retraining and no new prediction:** BumpNet's per-histogram predictions, saved by
the training job on 15 Dec (`run/prediction_152430741/test/`), and the true significances (`true_z.npy` in the test
sets) were reused. One CPU job (**5821912**, queue N, 3 min 11 s, exit 0) read them read-only and wrote this folder's
PNGs and one JSON into the new folder `.../full_20261214/functions_vs_mc_20261217/`. GPU time: **none**.
Files in /storage/agrp/berkom (`lfs quota`, VERIFIED BY RUNNING): **135,173 before, 135,192 after** (one new folder of 18 files; stop line 136,000).
Script: `make_functions_vs_mc.py` (it reuses the code and definitions of `../scripts/make_paper_figures.py` of 15 Dec).
Job script: `job_functions_vs_mc.sh`. All numbers are also in `numbers_functions_vs_mc.json`.

**Labels.** VERIFIED BY RUNNING = printed by job 5821912 (`job_log_5821912.txt`) or in its JSON. BY READING = paper
values as read on 15 Dec (EVALUATION.md, arXiv:2501.05603 §3.1), or read off a figure here. UNVERIFIED / ESTIMATE as said.
Cross-check (VERIFIED BY RUNNING): with the 10% cut, every per-type number below is identical to EVALUATION.md (15 Dec).

## Test data and definitions

- 4 test sets, 150,000 histograms each (seen shapes / held-out shapes × with / without signal). Background types
  (VERIFIED BY RUNNING): **functions** 28,389 · **training CMS MC** 50,017 · **combinations** 71,324 (seen-shape sets);
  **held-out CMS MC** 150,150 (70 MC shapes never used in training). Each type has the same number with and without signal.
- **Functional form is recorded:** BumpNet's `function.py` names every function histogram `<form>_<p0>_<p1>[_<n>]`
  (e.g. `exponential_4.8e+09_0.013`), so form and parameters are known. 110 function shapes, 10 per form for the 11
  forms of paper eq. 2.1 (50 for the five 1/x-type forms together) (VERIFIED BY RUNNING). Only pure functions are split
  by form. Combinations that contain a function stay under "combinations".
- ΔZmax = Zmax(BumpNet) − Zmax(LR), with Zmax taken after excluding the first 10% (or 20%) of bins. Relative position
  is the bin of Zmax(LR) divided by the number of bins. A false alarm is a no-signal histogram with BumpNet Zmax > 5.
  AUC: signal vs no-signal histograms of the same type, with Zmax as the score.
- Each figure exists twice: `cut10_*` (first 10% of bins excluded, as 15 Dec) and `cut20_*` (first 20%, as the group now uses).

## Comparison table: ours per type vs the paper

All "ours" numbers VERIFIED BY RUNNING; paper numbers BY READING.

| | functions | training MC | held-out MC | combinations | paper: functions | paper: Dark Machines |
|---|---|---|---|---|---|---|
| ΔZmax mean, 10% cut | **−0.197** | −0.144 | −0.130 | −0.113 | −0.089 | −0.11 |
| ΔZmax std, 10% cut | **0.771** | 0.586 | 0.595 | 0.676 | 0.53 | 0.75 |
| ΔZmax mean, 20% cut | **−0.190** | −0.129 | −0.117 | −0.088 | – | – |
| ΔZmax std, 20% cut | **0.743** | 0.534 | 0.532 | 0.633 | – | – |
| ΔZmax std, all bins | 0.915 | 0.839 | 0.905 | 0.934 | – | – |
| false alarms, 10% cut | **0.123%** (35) | 0.058% (29) | 0.120% (180) | 0.177% (126) | 0.048% | 0.129% |
| false alarms, 20% cut | **0.113%** (32) | 0.034% (17) | 0.031% (47) | 0.153% (109) | – | – |
| AUC BumpNet / LR, 10% cut | **0.845 / 0.878** | 0.862 / 0.887 | 0.859 / 0.884 | 0.852 / 0.880 | 0.875 / 0.898 | 0.872 / 0.913 |
| AUC BumpNet / LR, 20% cut | 0.809 / 0.837 | 0.826 / 0.846 | 0.824 / 0.844 | 0.818 / 0.841 | – | – |
| position within ±1 bin, 10% cut | 79.9% | 83.8% | 83.0% | 81.5% | "precise" | "precise" |
| same, Zmax(LR) ≥ 2 | 81.2% | 86.1% | 85.1% | 83.2% | – | – |

The paper does not give its numbers with a 20% cut, so that row cannot be compared with it. The AUC values are lower with
the 20% cut for every type, for BumpNet and for the LR alike. Signals injected in bins 10-20% are still counted as
"signal" there, but their bump is cut away. This is a property of the cut, not of the network.

## Figures (each as `cut10_` and `cut20_`)

**a) `cut*_a_dzmax_vs_relpos.png` (paper Fig. 5).** ΔZmax against where the largest true significance sits in the
histogram, one column per type, top row all bins, bottom row with the cut. For all types the first ~10% of bins are bad
(BumpNet underestimates there), which is why the group cuts them. Only the **functions** also go wrong at the far
right end: there the mean falls to about −0.7 and the spread widens. The MC panels stay flat.

**b) `cut*_b_dzmax_vs_zlr.png` (paper Fig. 6).** ΔZmax against the true maximum significance. All types agree for
small signals (Zmax(LR) < 4). For larger signals the functions' band is visibly wider: std 0.84 at Z 4-6 and 1.10 at
Z > 10, against 0.67 and 0.56 for training MC with the 10% cut (VERIFIED BY RUNNING).

**c) `cut*_c_position.png` (paper Fig. 7).** Predicted minus true bump position, all signals (top) and Zmax(LR) ≥ 2
(bottom). BumpNet finds the bump within ±1 bin in 80-85% of all signal histograms and 81-87% when Zmax(LR) ≥ 2. Functions are the
lowest, but only by about 4-5 points. The bump position is not where the functions problem lies.

**d) `cut*_d_maxz_roc.png` (paper Fig. 9).** Maximum significance with and without signal, and ROC curves, per
type. The false-alarm rate (no signal, BumpNet Zmax > 5) is printed above each panel. With the 20% cut, the MC false alarms fall to
0.03% (training and held-out). The functions stay at 0.11%, about 3 times higher, and the combinations stay at 0.15%.
BumpNet's AUC is about 0.02-0.03 below the LR for every type, as in the paper. For functions it is lowest (0.845 vs 0.862 for MC).

**e) `cut*_e_function_forms.png` (functions only).** Bar charts and a table per functional form, sorted by ΔZmax
spread. **linear** is clearly the worst form (std 0.95, mean −0.28, 0.20% false alarms with the 10% cut). It is followed by
one_over_x_to_nth, ln_negative, parabola_half and exponential (0.79-0.82). cosh_half (0.60) and cos_quarter (0.66)
are as good as the MC (0.59). Every form is worse than the MC in spread, though. The false-alarm counts per form are only 1-7
(about 2,500 no-signal histograms each), so differences between forms in that column are not meaningful (ESTIMATE:
the statistical uncertainty on a count of 4 is about ±2).

**f) `cut*_f_function_worst_examples.png` (functions only, style of paper Fig. 4).** Top: the 4 signal histograms
with the largest |ΔZmax|. Bottom: the 4 no-signal histograms with the highest BumpNet Zmax (false alarms). All 4 top
cases (linear, ln_negative) are shapes that **drop by orders of magnitude in the last few bins** (a "cliff" at the right
edge). The signal was injected on that cliff, and BumpNet gives Z ≈ 2.1-2.6 where the true Z is 11-13 (BY READING
the figure). Three of the 4 false alarms are ordinary fluctuations with true Z 3.5-5.3 that BumpNet rates 5.6-6.3. The
fourth (one_over_x_to_4th) has its false peak at the right-edge cliff (BumpNet 8.4, true 4.5).

**g) `cut*_g_where_profiles.png` (summary of "where").** Mean and spread of ΔZmax by position and by significance, one
line per type. This shows the answer at a glance. Between 20% and 85% of the histogram the functions are only a little worse than the MC.
At the right edge the functions' spread rises to 1.6, while the MC stays at 0.53. At high significance the
functions' spread keeps rising, while the MC's falls.

## Verdict: are we seeing the "functions problem"?

**Yes. Our network is worse on the analytic functions than on CMS MC, and the problem is concentrated in a few places.**
(All numbers VERIFIED BY RUNNING, 10% cut unless said.)

1. **How much.** ΔZmax spread 0.77 for functions vs 0.59 for training and held-out MC (+31%). Mean −0.20 vs −0.14/−0.13.
   False alarms are 2× the training-MC rate (0.123% vs 0.058%), and 3-4× the MC rate with the 20% cut (0.113% vs 0.034% / 0.031%). AUC
   0.845 vs 0.862. Our functions are also worse than the paper's functions (0.53 spread, 0.048% false alarms).
   Our MC (0.59, 20% cut 0.53) is about as good as the paper's functions and better than its Dark Machines (0.75).
2. **Where in the histogram.** Mainly at the **right end (last ~10-15% of bins)**. For signals whose true maximum is at
   relative position 0.9-1.0, the functions have mean −0.54 and std 1.40 (2,944 histograms). The MC has −0.18 / 0.54 (4,988)
   and the held-out MC −0.17 / 0.53. Between 0.2 and 0.9 the functions have std 0.59-0.65 vs 0.51-0.61 for the MC, so they are only
   slightly worse there. The 20% cut does **not** remove the functions problem (std 0.743), because the problem is at the other end.
3. **Which significance range.** Signals with Zmax(LR) ≥ 4. Functions std 0.84 / 0.81 / 0.86 / 1.10 for Z 4-6 / 6-8 /
   8-10 / >10, against 0.67 / 0.60 / 0.55 / 0.56 for training MC. Below Z = 4 the types agree (std ~0.4-0.57).
4. **Which functional forms.** Worst: **linear** (std 0.95), then one_over_x_to_nth (0.82), ln_negative (0.82),
   parabola_half (0.80) and exponential (0.79). Best: cosh_half (0.60) and cos_quarter (0.66). The two worst single shapes are both
   linear (std 1.34 each).
5. **Likely reason (UNVERIFIED interpretation).** The worst examples are functions that plunge to almost zero events
   in the last bins. In such bins a small signal is hugely significant for the exact likelihood ratio, but BumpNet
   underestimates it badly. CMS MC shapes in our set do not have such cliffs, and the network did not learn them well.
   Checking this properly would need the background slope in the last bins per histogram, which this study did not compute.

## Setup differences from the paper (why the numbers need not match)

- **Backgrounds:** CMS open-data MC shapes (282 accepted, 25% held out) instead of Dark Machines. Only 110 function
  shapes (about 1/3 of the training shapes); BumpNet's default config makes 980 (BY READING); the paper's own count was not checked (UNVERIFIED).
- **Shape combinations on** (BumpNet's `shape_combination`: sums of two shapes) in training and in the seen-shape test sets.
- **Signal Z range 1-10** in training and testing (BumpNet's default analysis config uses 3-10, BY READING; the paper's range was not checked, UNVERIFIED).
- **100% of training histograms contain a signal** (`percent_with_signal` 1.0).
- **One network**, not an ensemble.
- The relative position on the x-axis of figure a is that of Zmax(LR), as in our 15 Dec figures, not of the injected signal.
  For signal histograms with a clear signal these should mostly be the same bin (UNVERIFIED for this run).

## Files

`cut10_a…g_*.png`, `cut20_a…g_*.png` (14 figures), `numbers_functions_vs_mc.json` (all numbers, also the 15 worst single
function shapes and the shapes with the most false alarms), `job_log_5821912.txt`, `make_functions_vs_mc.py`,
`job_functions_vs_mc.sh`. No data files.
