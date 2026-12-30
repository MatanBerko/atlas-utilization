# Where the outliers come from: results (30 Dec 2026)

Definitions: `README.md` (committed before the job, 25c2374). Job 6009185: exit 0, 11.5 min, 0.6 CPU-hours. VERIFIED BY RUNNING unless marked.
First 20% of bins excluded; outlier = |Zmax(BumpNet) - Zmax(true)| > 3.

## Answer
**The hypothesis is right for the last bins.** All 218 outliers there contain an analytic function. None of the 12,806 histograms without one is an outlier there.
The functions fall from up to thousands of events to 1 event in the last bin. BumpNet misses a signal placed on that drop.

## 1. BumpNet's plot reproduced
Training shapes: mean -0.074, spread 0.483. Held-out: -0.049, 0.438. BumpNet's plot stops at -5: 86 more training-shape histograms lie below, down to -9.3.

## 2. New network: outliers > 3 (in brackets: > 4)
| Type | Histograms | Last 5% of bins | Share there | Elsewhere |
|---|---|---|---|---|
| Functions | 28,631 | 125 (73) | 7.7% of 1,616 | 0 |
| Combination, host is a function | 22,519 | 84 (61) | 6.7% of 1,261 | 4 (1) |
| Combination, data host + function | 7,399 | 9 (3) | 2.2% of 409 | 0 |
| Data + data | 41,017 | 0 | 0 of 2,214 | 0 |
| Data shapes | 50,164 | 0 | 0 of 2,643 | 0 |
| Held-out data shapes | 150,165 | 0 | 0 of 7,949 | 5 (0) |
| **All** | 299,895 | **218 (137)** | 1.4% | **9 (1)** |

Forms (pure functions, last 5%): one_over_x_squared 23, linear 17, one_over_x_to_nth 17, parabola_half 17, one_over_x 13, one_over_x_to_4th 13, ln_negative 12,
one_over_x_cubed 9, cos_quarter 4, **exponential 0, cosh_half 0** (the two forms without a cliff). Full table, also for combinations: `results/table_outliers.csv`.

## 3. Cause of each of the 227 outliers
- **189: cliff** (background falls by more than x2 per bin in the last 5 bins; median x187) with the peak in the last 5 bins. When the true peak is in the very last bin
  of a cliff, 86 of 248 are outliers; five bins from the end none of 292.
- **30: the same, milder.** Also in the last 5% and with a function, but the fall is only x1.14 to x1.93 per bin, or the peak lies just before the cliff.
  So "to almost zero" is not needed: a steepening end is enough.
- **5: one held-out data shape** (`mass_e1b1_cat_2ex_0mx_0jx_2bx`), peak at 24-41% of the range. It is the steepest held-out curve and the second steepest of all 283.
  On average BumpNet gives 0.52 too little there (spread 0.88), over 2,115 histograms. It is also the shape with most false alarms at the 10% cut.
- **3: single combinations with a function**, peak at 20%, 28% and 89%. No proven cause. In all three the bin holds 45,000 to 150,000 events and is only 1-2% above the
  background. One is at the first used bin.
- Only 4 outliers are positive (BumpNet too high), all at a cliff.

## 4. Old network (14 Dec, own test sets; "data" = simulation)
363 outliers (197 > 4): 261 in the last 5%, 102 elsewhere. In the last 5%: functions 132, combinations with a function 114, simulation + simulation 6, simulation 3,
held-out 6. Same main cause, but this network also has 88 other outliers elsewhere (55 of the 102 elsewhere are pure functions, 31 of them linear). The cause of those was not studied.

## 5. Does it matter for the real data scan?
**The cliffs do not.** The 283 smoothed data curves fall by at most x1.18 per bin at the end (median 1.04); cliff outliers start at x2.
In the raw data no bin among the last 5 of any of the 289 histograms holds more than 4 events. No excess of 26 Dec or of the new scan lies in the last 5% of the bins.
**One caution:** in the e1b1 histogram above a real bump would be underestimated by about 0.5. The scan shows nothing there (highest Z 1.1).
6 scanned histograms have no smooth curve, so only their raw content was checked.

## 6. Why Maryna may not see it
VERIFIED BY READING: the functions are built to end at 1 event in their last bin, and BumpNet's own default settings do the same (`rescale_minimum: 1`), with 980 functions
instead of our 110. So the cliffs should exist there too, unless her function settings differ. Not known: her settings, and whether her test sets contain functions.

## Notes
- BumpNet's saved background output (`pred_b.npy`) is about -11,000 everywhere, so not usable. Figure 3 was redrawn without it (`draw_worst.py`), and the column was removed
  from `all_outliers.csv`; a column `cause` was added there.
- `extract_checks.py` (read-only, 1 min on the login node) gave the arrays of figure 3 and the numbers per held-out shape. "Milder" was named after seeing the results.
- Cluster: `.../data_training_20261229/outliers_20261230/` (14 entries). Files in total 126,985.
