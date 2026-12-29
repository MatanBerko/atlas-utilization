# Stage 1 of training on data: results (29 Dec 2026)

**The spike procedure was used in our 14 Dec MC training and it worked, with a few leftovers. No retraining is needed because
of a missing procedure.** Its rule in the code is not the one described to us, and it can never change anything in data.

All numbers are VERIFIED BY RUNNING (cluster job 5961254) unless marked otherwise. Definitions were committed first (e9cc3bc,
`README.md`). No training was done and no decision on how to train is made here.

## 0. The spike procedure

**Where** (VERIFIED BY READING): `BumpNet-main/utilities/data_loading.py`, `find_heavy_weight_bumps()`, called through
`smooth_MC_bumps_neighbor()` inside `load_ATLAS(..., MC=True)`. Yes, `MC=True` is what switches it on. BumpNet's own `smooth.py`
always uses `MC=True` for ROOT files, so the data was smoothed with `MC=True` too.

**The exact rule.** It looks at the *event weight* of a bin (error² / content), not at its number of events. A bin is replaced when
all three hold:
1. its weight is > 5 x the **median** weight of its neighbours (up to 3 on each side, only bins with positive content, at least 2);
2. its content is above the median content of those neighbours;
3. its excess is more than 3 sigma above a line (in log scale) between the nearest normal bins on both sides.

It is then set to that line, not averaged with its neighbours. The description we had ("more than 5 times the average of three
neighbouring bins, averaged with its neighbours") is different: **worth asking Maryna** whether another version exists.

**Our MC training input** (331 histograms, 143,026 bins):

| | all bins | bins used in the training (282 accepted shapes) |
|---|---|---|
| Bins changed | 7,489 in 331 histograms (mostly near-empty tails) | **523 in 176 histograms** |
| Bins > 5 x the neighbours' mean, before / after | 3,494 / **921** | 85 / **64** |
| The same, neighbours' mean > 1 event, before / after | 59 / **39** | 42 / **36** |

- **Was it used?** Yes. The input saved by the 14 Dec smoothing equals the "with procedure" version bit by bit in 282 of 282
  histograms. The "without" version matches in only 106, the ones where nothing changed in the range used.
- **Did it work?** Yes for what its rule targets. The 36 leftovers (33 histograms) fail condition 1: their neighbours have
  heavy weights too. The training curves mostly ignore them: at these bins the curve has a median 21% (at most 48%) of the spike's
  height, and is 1.25 x the neighbours' mean (median).

Largest changes in the bins used (all-bins list, changes per histogram and leftovers: `results/step0.json`):

| Histogram | mass [GeV] | before | after |
|---|---|---|---|
| e0m0, 1e 1mu 0j 0b | 655 | 16.9 | 1.3 |
| e0m0b0, 1e 1mu 0j 1b | 565 | 43.1 | 29.5 |
| m1j0, 2mu 2j 0b | 1365 | 10.1 | 0.05 |
| e0m0, 1e 1mu 0j 1b | 385 | 49.4 | 39.9 |
| e0j0, 1e 1j 2b | 1165 | 21.8 | 12.4 |
| b0b1, 1e 1j 2b | 955 | 27.6 | 18.5 |
| m0b0, 1e 1mu 0j 1b | 405 | 37.9 | 28.8 |
| e0m0, 1e 1mu 0j 1b | 335 | 84.8 | 76.2 |
| m0b0, 3mu 0j 1b | 315 | 9.9 | 1.4 |
| e0m0b0, 1e 1mu 0j 1b | 835 | 11.1 | 2.6 |

## 1. Smoothing the data

| | Data | 14 Dec MC |
|---|---|---|
| Histograms | 313 | 331 |
| **Accepted** | **283** | 282 |
| Rejected | 30 | 49 |
| Fit methods | GPR 281, polynomial 1, Gaussian 1 | GPR 218, polynomials 31, Gaussian 33 |
| Strictly falling | **283 of 283** | 280 of 282 |
| Bins kept (min / median / max) | 28 / 117 / 390 | 25 / 107 / 356 |

- 281 histograms are accepted in both. Only in data: `e0b0` 2e 1mu 0j 1b and `m1b0` 3mu 0j 1b. Only in MC: `e0m0` 2e 1mu 0j 1b.
- Rejected: 16 with fewer than 25 bins, 7 with fewer than 100 events and 1 too flat (together the 24 not scanned on 26 Dec), plus 6
  scanned ones, all three leptons + 1 b-jet, with fewer than 25 bins above 1 event after smoothing. List: `results/accepted_rejected_data.csv`.
- **Data bins changed by the spike procedure: none** (0 of 80,273), so none in the 17 excesses, and no histogram needed a second
  smoothing. Each data event has weight 1, so condition 1 can never hold.
- For information: the rule *as described to us* would match one data bin, `m0m1m2j0` 3mu 1j 0b at 915 GeV (7 events, neighbours'
  mean 1.2). It is not one of the 17 excesses. It was not changed.
- Check: 10 MC histograms smoothed again agree with 14 Dec to 2 parts in a million, but not bit by bit. The likely reason (not
  tested) is that this job used one thread per fit.

## 2. The 17 excesses: `results/excesses_17.png`

The curves pass below all 17 excesses. BumpNet's likelihood-ratio Z of the data against the curve is 2.6-3.8 (median 3.1), and
13 of 17 stay at 3 or more; the network gave 3.0-4.0 (median 3.2). So the smoothing does not absorb them completely. How much it
absorbs cannot be read from real data, because the true background is unknown; that is what step 3 measures.

## 3. How much of an injected bump the smooth curve keeps: `results/kept_fraction.png`

0 = the bump is removed, 1 = it stays fully in the curve, and so would be taught as background.

| Signal | Values | **Median kept** (68% error) | 16-84% range | Kept > 0.5 | Failed fits | Spike changes |
|---|---|---|---|---|---|---|
| sigma 1 bin, Z = 3 | 39 | **0.13** ± 0.01 | 0.08-0.32 | 1 | 1 of 40 | 0 |
| sigma 1 bin, Z = 5 | 39 | **0.12** ± 0.01 | 0.08-0.37 | 2 | 1 of 40 | 0 |
| sigma 3 bins, Z = 3 | 36 | **0.41** ± 0.02 | 0.24-0.80 | 12 | 0 of 40 | 0 |
| sigma 3 bins, Z = 5 | 36 | **0.41** ± 0.02 | 0.23-0.79 | 13 | 1 of 40 | 0 |

- Width matters, strength does not: about 1/8 of a narrow bump and 2/5 of a wide one stays in the curve.
- Not in the table: 1 curve (3mu 0j 1b, 246 events), where a fit failed in every pair, also once for the no-signal version
  itself; and 3 curves for the wide signal, where the window reaches past the end of a curve.
- The wide signals are stronger than their label: Z = 3 and 5 are BumpNet's Z with a 1-bin hypothesis. With a matching 3-bin
  hypothesis they are 3.9 and 6.4.
- The spike procedure changed 0 of 240 pseudo-experiments. The rule as described would not have touched an injected signal either.

**Too noisy to use**
- The four medians above are usable. The smoothing's own random noise is at most 2% of the signal in every histogram.
- **Low / high statistics split: do not quote as results.** All eight halves but two (high statistics, 1 bin) have 17-19 values, below
  the minimum of 20 fixed beforehand; each half has only 20 curves, so any failure breaks the rule. As an indication only:

| | low statistics | high statistics |
|---|---|---|
| sigma 1 bin (Z 3 / 5) | 0.14 / 0.16 (too few) | 0.10 / 0.10 (usable) |
| sigma 3 bins (Z 3 / 5) | 0.48 / 0.54 (too few; error 0.13 / 0.15) | 0.29 / 0.28 (too few) |

- Single histograms are not reliable guides: with few events the kept fraction reaches 0.9 (narrow) and 1.5 (wide).

## Files, cost, state

- Cluster: `/storage/agrp/berkom/bumpnet/work/data_smoothing_20261228/run_5961254/` (`data_smoothed.npz`, `toys_truth.npz`,
  `toys_smoothed.npz`). Mac copy: `~/Research/train_on_data_raw_20261229/`.
- Cost: 0.5 CPU-hours used, 1.5 core-hours reserved. Files in `/storage/agrp/berkom`: 126,400 before, 126,418 after.
- Inputs and BumpNet code: checksums identical before and after. After the 29 Dec permission change our inputs are readable, our
  folders writable, and nothing of ours is writable by everyone.
- Code: `scripts/`, `cluster/job_smoothing.sh`. Extra numbers: `results/numbers.json`, `results/followup.txt`.
