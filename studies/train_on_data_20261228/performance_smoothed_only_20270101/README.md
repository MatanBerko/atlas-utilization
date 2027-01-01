# Performance on smoothed shapes only, and the peaky held-out panel (1 Jan 2027)
Definitions, written and committed before any job of this task ran. Results: `REPORT.md`.

**Group rule (Maryna, 1 Jan):** test samples hold smoothed shapes only: no analytic functions, no shape combinations.

## Networks (both numbered 152430741)
| Name here | Folder | SHA-256 of `best_model.ckpt` | Shapes | Used in training / held out |
|---|---|---|---|---|
| DATA | `data_training_20261229` | `7ec0ab53...b201f2` | 283 smoothed data shapes | 212 / 71 |
| MC | `full_20261214` | `35bf0175...d1e5b2` | 282 smoothed MC shapes | 212 / 70 |

## A. New test sets
- BumpNet's own `generate.py`, `merge.py`, `predict.py`, `plot.py`, unchanged, with the run's own config. Input: `smoothed/NOSYS` (all accepted shapes).
  Signal as before: Gaussian, 1 bin wide, Z from 1 to 10, any bin. No combination, no amplitude change.
- 4 sets (DATA/MC, with/without signal) x 5 pieces of 30,000: 106 histograms per shape and piece, 530 per shape, about 150,000 per set.
- 20 new seeds (`lists/seeds.txt`), all different. Until now the sets with and without signal shared their seeds; here they do not.
- Each merged set is checked value by value against its pieces, and every name must be a smoothed shape.
- Bins from floor(0.2 n). Difference = Zmax(BumpNet) - Zmax(true). Spread = standard deviation. Outlier: |difference| > 3 (> 4). False alarm: no signal, Zmax(BumpNet) > 5.
  AUC from Zmax, with against without signal. Errors: shapes drawn again with replacement (200 times).

## B. Why is the held-out panel peaky and wavy?
Panel = `DeltaZmax_vs_bin_ratio_signal.png`: difference against position (bin of true Zmax / number of bins), 100 x 100 cells.
"Old" = held-out set of 29 Dec (2,115 per shape); "new" = held-out part of the new set (530 per shape).

**Four measures**
- **Stripes:** relative scatter of the number of histograms per column (0.20-0.99, 1% wide), beyond counting noise.
- **Wave:** scatter of the mean difference over 20 columns of 4%, beyond its statistical error.
- **Width wave:** scatter of the spread over the same 20 columns.
- **Ragged outline:** mean jump of the highest and of the lowest entry between neighbouring 1% columns. Depends on the number of histograms, so only equal numbers are compared.

**Checks and rules, fixed now**
1. **Seeds.** Repeated histograms (same content) within and between all sets; all seeds different; Poisson fluctuations, signal position, position inside the bin and signal
   strength against their intended distributions (KS test, p > 0.001); no correlation between pieces.
   Panel old against new: stripes and wave agree if chi2 has p > 0.001 and the patterns correlate positively. *Seeds are excluded if all this holds.*
2. **Geometry.** A peak can only lie at bin/n. Expected count per column from the bin numbers alone, compared with the stripes; and the panel with positions spread evenly inside
   their bin. *Stripes are geometry if they vanish (less than a third left).*
3. **Shapes.** Table of the 71 shapes. Worst = largest root-mean-square difference in the old set. Each measure without `e1b1 / 2ex_0mx_0jx_2bx`, without the 5 worst, and leaving out each shape in turn.
4. **Few shapes.** The same panel for 71 random training shapes, new set, equal numbers, three draws (`random.Random(20270102)`), and the measures for 200 draws.
   *Typical for any 71 shapes if the held-out value lies within the central 95% of the 200 draws. One bad shape if leaving out e1b1 removes at least half of the excess over their median.*
5. **Curves.** For all 283: any rise after the maximum; waviness = back-and-forth of the logarithmic slope, total variation minus net change; data against curve (chi2 with toys, correlation of
   neighbouring pulls). *Bad smoothing if p < 0.001, or if waviness is above the 99% point of the training curves.* All 71 are also looked at by eye.

What is not covered: whether another network trained in the same way would give the same waves (no training here).

## Added later (after the rehearsal at 2% size, before the full new sets were seen)
The rules above are unchanged. The rehearsal showed (1) the stripes measure is dominated by the first used column, a pile-up of signals just below the 20% edge;
(2) 107 repeats between sets; (3) a wave larger than in all 200 draws. `scripts/extra_checks.py` therefore adds, as explanation and not as a fixed test:
repeats by pair of sets; stripes without the end columns (0.22-0.98); the wave of held-out against other shapes for the MC network too, on its own shapes and on the DATA shapes
(prediction only; that network has seen none of them); draws of training shapes with the same bin numbers; data against curve inside the used range; the step near 0.8.
