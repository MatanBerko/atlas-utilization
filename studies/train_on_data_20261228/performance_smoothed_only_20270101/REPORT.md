# Performance on smoothed shapes only, and the held-out panel: results (1 Jan 2027)
Definitions: `README.md` (committed before any job, 2c65970; additions after the rehearsal, before the full sets, 7f2e37f). VERIFIED BY RUNNING unless marked.
Test sets: smoothed shapes only; the background of every histogram is bit-identical to its smoothed shape. First 20% of bins left out.

## A. Performance
| | DATA, all | used in training | held out | MC, all | used in training | held out |
|---|---|---|---|---|---|---|
| Shapes | 283 | 212 | 71 | 282 | 212 | 70 |
| Histograms with signal (same number without) | 149,990 | 112,360 | 37,630 | 149,460 | 112,360 | 37,100 |
| Zmax difference, mean | -0.070 +- 0.005 | -0.078 +- 0.005 | -0.049 +- 0.013 | -0.125 +- 0.005 | -0.129 +- 0.006 | -0.115 +- 0.011 |
| Zmax difference, spread | 0.398 +- 0.007 | 0.383 +- 0.004 | 0.438 +- 0.021 | 0.533 +- 0.006 | 0.533 +- 0.008 | 0.531 +- 0.014 |
| AUC | 0.833 +- 0.001 | 0.833 +- 0.001 | 0.831 +- 0.002 | 0.826 +- 0.001 | 0.827 +- 0.001 | 0.825 +- 0.002 |
| AUC of the ideal answer | 0.844 | 0.845 | 0.843 | 0.846 | 0.847 | 0.845 |
| False alarms above 5 | 16 (0.011%) | 11 (0.010%) | 5 (0.013%) | 56 (0.037%) | 42 (0.037%) | 14 (0.038%) |
| Outliers > 3 (> 4) | 1 (0) | 0 (0) | 1 (0) | 19 (2) | 13 (2) | 6 (0) |

- **The large outliers are gone for the DATA network:** 1 left in 149,990 (e1b1 / 2ex_0mx_0jx_2bx, true Z 10.8, BumpNet 7.5, bin 12 of 49). Last 5% of bins: 0 of 7,842.
- **MC network:** 19 with signal, lowest -4.2, all in short histograms (25 to 59 bins), 15 of them in the last 15% of the range. 2 more without signal. Cause not studied.
- Each network is tested on its own shapes, so the two halves of the table have different backgrounds. Like for like (added check): on the 71 held-out data shapes, which neither network saw,
  and on the same histograms, the average spread per shape is 0.41 for the DATA and 0.50 for the MC network.

## B. Why is the held-out panel peaky and wavy?
**Answer: not the seeds and not the smoothing. Three separate things:**
1. **Stripes: where bins can lie.** A peak sits at bin/n, so some columns get more entries. Happens with any shapes.
2. **Ragged edges and spikes: a few difficult short shapes.** e1b1 is the largest, but not alone.
3. **The wave of the mean: specific to these 71 shapes with this network.** Most likely because it never saw them. That reason is not proven.

| Check | Result |
|---|---|
| 1. Seeds | No repeated histogram within any set or between pieces. All seeds differ. Fluctuations, position, position in the bin and strength follow their distributions (p > 0.03 for every full set). No correlation between pieces |
| 2. New seeds | Same stripes (correlation 0.88, p = 0.67) and same wave (0.99, p = 0.20) at the same places. **Seeds excluded** |
| Stripes | Positions spread evenly inside their bins: stripes fall from 8.2% to 2.4% (ends of the range left out). Random training shapes have as many (62% of draws have more) |
| 3. Without e1b1 | Ragged outline 0.45 to 0.33; wave unchanged (0.071) |
| 3. Without the 5 worst | Ragged outline 0.45 to 0.22; wave only 0.071 to 0.062 |
| 4. 71 random training shapes, 200 draws | Wave 0.018-0.046 (95%), held out 0.068: **above every draw**. Outline 0.20-0.29, held out 0.40: above every draw; without the 5 worst 0.26, normal |
| 5. Curves | No curve rises or is peaky; waviness as in the training curves. All 71 looked at: two (m0m1 / 0ex_3mx_0jx_0bx, e0m0m1j0 / 1ex_2mx_1jx_0bx) have a slight bend |

- **5 worst shapes** (bins; mean, spread in the old set): e1b1 / 2ex_0mx_0jx_2bx (49; -0.52, 0.88), m0m1 / 0ex_3mx_0jx_0bx (43; +0.19, 0.87), m0m1m2 / 0ex_3mx_0jx_0bx (51; +0.11, 0.79),
  m0b0 / 1ex_2mx_0jx_1bx (35; -0.59, 0.39), m0b0 / 0ex_3mx_0jx_1bx (30; +0.21, 0.59). The first three give 67% of all entries beyond +-1.5. All 71: `results/heldout_71_shapes.csv`.
  In general fewer bins mean a larger difference (rank correlation -0.87).
- **The wave is small:** the mean runs from -0.16 to +0.05, while single histograms scatter by 0.44. It is not one shape: no single one changes it by more than 8%.
- **Why "never seen" is likely** (added checks): for the MC network, which saw none of the data shapes, the same 71 are only slightly unusual (wave 0.046; 2% of draws are higher).
  Bin numbers do not explain it (training shapes with the same bin numbers: 0.017-0.042).
- **Why it is not proven:** the MC network has no larger wave on its own held-out shapes (0.041, 43% of draws are higher). Only other trainings or another choice of held-out shapes could decide.
- **Part of the bend is general:** towards the end of the range the mean also drops for the training shapes (-0.05 to -0.14) and for the MC network.

## Where the fixed rules did not fit
- **Stripes rule, not met as written:** 90% was left, not under a third, because the measure includes the pile-up in the first used column. Without the ends (added after the rehearsal) 30% is left.
- **Smoothing rule:** 14 of 71 curves fail the data-against-curve test (training: 31 of 212). In the re-test 13 fail, always because of bins in the first 20%, which are not used; inside the used range 0 of 71 fail.
  Leaving them out does not change the wave (0.071 to 0.070). The test sets are also made from the curve itself, so a poor match with the data cannot cause the difference.
- **"One bad shape" rule:** e1b1 removes 31% of the excess raggedness, less than the half asked for. So it is not one bad shape.

## Found on the way
- Until now the sets with and without signal shared their seeds: their fluctuations are 90% correlated, and 107 weak-signal histograms of the old held-out set are identical to their partner without signal.
  This does not touch the panel (signal only). AUC hardly changes with independent seeds (held out 0.829 before, 0.831 now). New sets: no correlation.
- Left open: why the MC network has outliers near the end of short histograms; whether the drop of the mean near 0.8 comes from the network's design.

## State
- Jobs: 6018308-6018312 and 6018318, all exit 0; about 25 CPU-hours with the rehearsal. First try (6018290-94) stopped at once: a setup script overwrote a variable of ours.
- Old predictions reproduced to 0.00001 before use. Seeds: `lists/seeds.txt`.
- Cluster: `/storage/agrp/berkom/bumpnet/work/performance_20270101/`; 127,155 files in total. The pieces were only in the jobs' scratch space. The small `rehearsal/` folder is still there.
- No training. The step of BumpNet's standard plots that uses the smoothed histograms without toys was not repeated, as the new test sets do not change it.
- Delivery: `~/Research/CMS_deliveries/BumpNet_CMS2016_performance_smoothed_only_2027-01-01/` and `.zip`. Not sent.
