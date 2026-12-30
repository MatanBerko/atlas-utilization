# Stage 2: training on smoothed CMS 2016 data. Final report (30 Dec 2026)

Definitions: `README.md`, fixed before the training and not changed. All numbers VERIFIED BY RUNNING unless marked otherwise.
"Old" = network of 14 Dec, trained on simulation. "New" = network of this run, trained on data. Files: `results/final_5962367/`.

## 1. In short
- **Training worked.** On its own test sets the new network is somewhat closer to the ideal answer than the old one was on its own.
- **No sign that training on data weakens bumps:** no difference seen between trained and held-out histograms by the fixed rule.
- **17 excesses of 26 Dec:** 11 stay at 3 sigma or more, 6 fall below. The highest goes from 4.04 to 3.41.
- **11 new places at 3 sigma or more,** none above 3.74. The total number of excesses is what chance alone gives.

## 2. The jobs
| Job | id | ended | exit code |
|---|---|---|---|
| 1 samples | 5962364 | 29 Dec 18:47 | 0 |
| 2 checks | 5962365 | 29 Dec 18:54 | 0 (56 of 56 checks passed) |
| 3 training + prediction | 5962366 | 30 Dec 04:11 | 0 (9 h 16 min, RTX 6000 Ada) |
| 4 results | 5962367 | 30 Dec 04:34 | 0 (all parts OK, 11 of 11 plot steps) |

49.5 CPU-hours for the four jobs; one training. 500 of 500 epochs; best epoch 498, validation loss 0.2159, training loss there 0.2153
(no overtraining seen). The 14 Dec value was 0.3155, on other validation samples, so the two are not directly comparable.
Reproduced exactly before use: the 26 Dec predictions (289 of 289) and the 15 Dec evaluation of the old network.

## 3. Test sets (new; old of 14 Dec in brackets)
| | training shapes, 10% cut | training shapes, 20% cut | held-out, 10% cut | held-out, 20% cut |
|---|---|---|---|---|
| False alarms above 5 sigma | 0.045% (0.127%) | 0.033% (0.106%) | **0.153% (0.120%)** | 0.013% (0.031%) |
| AUC | 0.862 (0.854) | 0.826 (0.819) | 0.864 (0.859) | 0.829 (0.824) |
| AUC of the ideal answer | 0.879 (0.882) | 0.840 (0.842) | 0.882 (0.884) | 0.843 (0.844) |
| Highest Z - true highest Z, mean | -0.089 (-0.139) | -0.074 (-0.121) | -0.053 (-0.130) | -0.049 (-0.117) |
| same, 68% width | 0.43 (0.57) | 0.40 (0.54) | 0.42 (0.53) | 0.38 (0.50) |

- **The one worse number:** false alarms in the held-out set at the 10% cut. One shape gives 181 of the 229 (`mass_e1b1_cat_2ex_0mx_0jx_2bx`),
  at the very start of its range. The old network also had most trouble with it (54 of 180). At the 20% cut, used in the data scan, it gives 1.
- **Limit:** each network has its own test sets with its own backgrounds. Part of the improvement could come from easier backgrounds.
- In `evaluation/*.txt` "MC" means "histogram shape, not a function"; for the new network these are data shapes.

## 4. Does training on data absorb bumps?
| | trained | held out | trained - held out | 95% interval |
|---|---|---|---|---|
| Bumps (histograms) | 198 (106) | 64 (41) | | |
| Median change, same bin | -0.028 +- 0.015 | -0.076 +- 0.007 | **+0.048 +- 0.019** | -0.001 to +0.096 |
| Median change, within +-2 bins | -0.014 +- 0.012 | -0.076 +- 0.009 | +0.061 +- 0.021 | -0.006 to +0.105 |

- Absorption would make the trained ones drop more (negative difference). The interval contains 0: **no difference seen**.
- The value leans the other way. It is as large as the -0.047 of the control network that never saw data, so it has no meaning by itself.
- What could be missed: an effect of about 0.05 in Z, since two trainings differ by that much anyway. Bumps shared between
  final-state neighbours could also hide part of an effect. Single bumps move much more, about +-0.3 in both groups.
- These are almost all small bumps (mean old Z 2.4). Above 3 there are only 14 trained and 5 held-out ones: too few to conclude for strong bumps.

## 5. The 17 excesses of 26 Dec
Names: histogram without `mass_` and `_width_10.0`. "New Z" = same bin; none changes by more than 0.01 within +-2 bins.

| # | Histogram | Mass (GeV) | Old Z | New Z | Group |
|---|---|---|---|---|---|
| 1 | e1b0 / 2ex_0mx_1jx_1bx | 665 | 4.04 | 3.41 | trained |
| 2 | e0j0j1j2 / 1ex_0mx_3jx_0bx | 2645 | 3.79 | 3.69 | trained |
| 3 | e0b0 / 1ex_0mx_2jx_1bx | 1455 | 3.73 | 3.67 | trained |
| 4 | j0b0 / 0ex_1mx_1jx_2bx | 855 | 3.72 | 3.84 | trained |
| 5 | e0b0 / 1ex_0mx_1jx_2bx | 635 | 3.57 | 3.48 | trained |
| 6 | e0j0 / 1ex_1mx_1jx_1bx | 925 | 3.50 | 3.09 | held out |
| 7 | b0b1 / 0ex_1mx_0jx_3bx | 1405 | 3.38 | 2.83 | trained |
| 8 | e0e1b1 / 2ex_0mx_0jx_2bx | 365 | 3.23 | 3.29 | trained |
| 9 | m0b0 / 1ex_1mx_0jx_2bx | 335 | 3.18 | 2.95 | trained |
| 10 | j0j1j2 / 0ex_1mx_3jx_0bx | 1405 | 3.18 | 2.73 | held out |
| 11 | j0j1 / 0ex_1mx_3jx_0bx | 2485 | 3.16 | 3.07 | trained |
| 12 | j0b0 / 1ex_0mx_1jx_1bx | 1985 | 3.15 | 2.78 | trained |
| 13 | e1j0 / 2ex_0mx_1jx_1bx | 535 | 3.15 | 3.04 | held out |
| 14 | m0j0b1 / 0ex_1mx_1jx_2bx | 735 | 3.14 | 3.60 | trained |
| 15 | m0b0 / 0ex_2mx_1jx_1bx | 765 | 3.13 | 2.99 | held out |
| 16 | m0j0b0 / 0ex_1mx_1jx_2bx | 1105 | 3.11 | 2.62 | trained |
| 17 | e0m0j0b0 / 1ex_1mx_1jx_1bx | 1755 | 3.05 | 2.60 | held out |

11 of 17 stay at 3 or more (number 15 with 3.0 in the next bin). In number 16 the highest place is now 1725 GeV (Z 3.28, old 3.00).
All 5 held-out ones drop (by 0.11 to 0.45), the 12 trained ones move both ways. A drop is expected, because these were chosen as the
highest of the old network.

## 6. All new places at 3 sigma or more
The new network has 23 places in 23 histograms; 12 were already at 3 with the old one. The 11 new ones:

| Histogram | Mass (GeV) | New Z | Old Z | Group |
|---|---|---|---|---|
| m1b1 / 0ex_2mx_0jx_2bx | 195 | 3.74 | 2.59 | trained |
| e1j0 / 2ex_0mx_1jx_0bx | 335 | 3.69 | 1.76 | held out |
| m0m1j1 / 0ex_2mx_2jx_0bx | 815 | 3.37 | 2.57 | trained |
| e0j0b0 / 1ex_0mx_1jx_2bx | 1085 | 3.29 | 2.83 | trained |
| m0j0 / 0ex_1mx_2jx_0bx | 1495 | 3.25 | 2.85 | trained |
| j0j1 / 1ex_0mx_3jx_0bx | 2815 | 3.22 | 2.84 | trained |
| m0j0b0 / 0ex_1mx_1jx_1bx | 1655 | 3.22 | 2.77 | held out |
| j0b1 / 0ex_1mx_1jx_2bx | 1315 | 3.15 | 2.88 | trained |
| m1j0 / 0ex_2mx_2jx_0bx | 925 | 3.11 | 2.77 | held out |
| e0b0 / 1ex_0mx_0jx_2bx | 1235 | 3.05 | 2.95 | trained |
| m0j0 / 1ex_1mx_1jx_1bx | 575 | 3.01 | 2.86 | trained |

- **The two that rise most** (e1j0 at 335 GeV, m1b1 at 195 GeV) lie 1-2 bins after the start of the used range (the 20% cut), where both
  networks are least reliable. The other nine were already at 2.6 to 2.95.
- **Chance:** in the held-out test set without a signal, 9.3% of the histograms have Z above 3 with the new network (7.9% with the old).
  For 289 histograms that is about 27 (23); seen are 23 (17). ESTIMATE: the histograms share events and the test shapes are not all 289.
- Highest Z with the new network: 3.84 (j0b0 / 0ex_1mx_1jx_2bx at 855 GeV; old 3.72). Nothing above 4.

## 7. Every difference from 14 Dec
Input shapes: 283 smoothed data histograms (14 Dec: 282 simulation), 71 held out (70), 212 used in both. The names in the groups differ.
The range of the 110 functions follows from the data shapes by the same rule. Smoothing with one thread per fit (about 2 parts in a million).
Extra guards and checks, 30 h limit instead of 72 h, a fourth job. Settings, seeds and sizes are the same (checked by `compare_config.py`,
the dry run and check C6).

## 8. State
- Cluster: `/storage/agrp/berkom/bumpnet/work/data_training_20261229/`; 126,971 files in total. Inputs unchanged (guard before each job).
- All standard plots: `~/Research/CMS_deliveries/BumpNet_CMS2016_trained_on_data_performance_2026-12-30/` and `.zip` on the Mac. Not sent.
- In git only small results and the main plots; no checkpoint, no generated data.

## 9. Proposed next step (Matan decides)
Run each network on the other one's test sets. Then both face the same backgrounds and "better" is a fair statement. No new training needed.
Later: a second training of each kind would show how much two trainings differ by chance.

## 10. Before the launch (29 Dec)
Smoothing repeated: 283 of 283 curves bit-identical to stage 1. Dry run: 87 planned commands identical to 14 Dec apart from folder names.
Rehearsal at 2% size: chain OK, without the training. The control network gave -0.047 +- 0.023, so the rule was made stricter before the training.
