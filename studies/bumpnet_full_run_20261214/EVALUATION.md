# Evaluation of the first full BumpNet training on CMS (network 152430741), 15 Dec 2026

Run: `/storage/agrp/berkom/bumpnet/work/full_20261214/` (set-up in `REPORT.md`, commit e751f21). The run's outputs were
read read-only. The evaluation wrote only to the new folder `.../full_20261214/eval_20261215/` (CPU job **5804198**,
queue N, io=25, `#PBS -m n`, exit 0, 31 s). Small copies of its outputs are in `results/eval_full_20261215/`.
**Every number in this file is VERIFIED BY RUNNING**, unless marked otherwise. Nothing was run on real CMS data.

Paper: arXiv:2501.05603, §3.1, Figs. 4-9. Read from the arXiv HTML; the figure images themselves were not opened.

## 1. The three jobs

| Job | ID | State | Exit | Run time |
|---|---|---|---|---|
| 1 data (generation, merge, provenance, pruning) | 5797326 | finished | 0 | 1 h 52 min 40 s |
| 2 checks (52 checks) | 5797327 | finished | 0 | 6 min 22 s; "52 checks, 0 FAILED -> ALL PASSED" |
| 3 GPU training + prediction | 5797328 | finished | 0 | 14 h 01 min 56 s (04:23:18 → 18:25 on 15 Dec) |

Files in /storage/agrp/berkom (`lfs quota`): 134,620 before the evaluation, **134,646** after it (limit 136,000).

## 2. Training

| | value |
|---|---|
| epochs run | **500 of 500** (`Trainer.fit stopped: max_epochs=500 reached`) |
| early stopping | **did not trigger**: patience 50, and the best epoch is 498, so the loss was still improving at the end |
| best validation loss (`val/loss`, the monitored value) | **0.3155** at epoch 498 (training loss there 0.3150) |
| loss at epochs 0 / 9 / 49 / 99 / 199 / 299 / 399 / 499 (val.) | 2.106 / 0.674 / 0.412 / 0.405 / 0.403 / 0.345 / 0.325 / 0.316 |
| GPU time for training | **13 h 50 min 46 s** (04:23:24 → 18:14:10), 1 GPU, ~99.7 s per epoch, 1,387 steps per epoch |
| prediction of the 4 test sets (4 × ~150k histograms) | 11 min (18:14 → 18:25) |
| CPU memory used by job 3 | 43.8 GB of 64 GB |

The best checkpoint `best_model.ckpt` (epoch 498) made all predictions. `val/avg_loss` is BumpNet's own unweighted
mean of the batch losses; it reaches 0.3040, also at epoch 498. Our 1% test on 14 Dec reached 0.262. That number
cannot be compared: that run had easier data, with signal Z 3-10 and no combinations.

![training curve](results/eval_full_20261215/training/training_curve.png)

**What it shows:** training and validation loss per epoch, from Lightning's `metrics.csv`, and the learning rate,
which follows a cosine curve from 1e-3 to 1e-6. The two loss curves lie on top of each other for all 500 epochs, so
the network is **not overfitting**. The loss falls fastest in the first ~10 epochs. It then improves slowly, mostly
in the second half, as the learning rate drops. The paper shows no loss curve. It trains "over 300 epochs" with the
same cosine schedule. The best value at epoch 498 means a longer schedule might still gain a little, but the curve is
nearly flat at the end.

## 3. Test sets and definitions

| Test set | histograms | background groups |
|---|---|---|
| training shapes, with signal | 149,730 | MC 50,017 · combination 71,324 · function 28,389 |
| training shapes, no signal | 149,730 | same backgrounds |
| held-out MC, with signal | 150,150 | held-out MC 150,150 (70 shapes never used in training/validation) |
| held-out MC, no signal | 150,150 | same backgrounds |

Signals: one Gaussian, 1 bin wide, injected Z uniform in 1-10. Definitions are as in the paper:
- `Z_LR` is the true per-bin significance (`true_z.npy`); `Z_pred` is BumpNet's output.
- `ΔZmax = Z_max^pred − Z_max^LR`, with maxima taken **after excluding the first 10% of bins**.
- The false-alarm rate is the share of no-signal histograms with `Z_max^pred > 5`.
- ROC curves use `Z_max^pred` as the score (BumpNet) or `Z_max^LR` (the ideal likelihood ratio), signal vs no-signal
  histograms of the same group.

Scripts: `scripts/evaluate_bumpnet.py` (run exactly as in REPORT.md §6), `scripts/make_paper_figures.py`,
`scripts/plot_training_curve.py`, `scripts/position_by_wanted_z.py`, `scripts/job_eval_full.sh`.
`evaluate_bumpnet.py` and `make_paper_figures.py` compute the numbers independently; they agree on all shared numbers.

## 4. Summary table: ours vs the paper

| | **ours: all** | ours: function | ours: MC (training shapes) | ours: combination | **ours: held-out MC** | paper: functions | paper: Dark Machines |
|---|---|---|---|---|---|---|---|
| signal histograms | 299,880 | 28,389 | 50,017 | 71,324 | 150,150 | 500,000 | 1,000,000 |
| ΔZmax mean | **−0.135** | −0.197 | −0.144 | −0.113 | **−0.130** | "close to zero" | "close to zero" |
| ΔZmax std | **0.63** | 0.77 | 0.59 | 0.68 | **0.59** | **0.53** | **0.75** |
| ΔZmax 68% half-width | 0.55 | 0.61 | 0.53 | 0.58 | 0.53 | – | – |
| false alarms (Z_max^pred > 5) | **0.123%** (370 / 299,880) | 0.123% (35) | 0.058% (29) | 0.177% (126) | **0.120%** (180) | **0.048%** | **0.129%** |
| same with true Z_LR (reference) | 0.005% | 0.007% | 0% | 0.007% | 0.005% | – | – |
| AUC BumpNet | **0.857** | 0.845 | 0.862 | 0.852 | **0.859** | **0.875** | **0.872** |
| AUC ideal likelihood ratio | 0.883 | 0.878 | 0.887 | 0.880 | 0.884 | **0.898** | **0.913** |
| gap LR − BumpNet | 0.026 | 0.033 | 0.025 | 0.028 | 0.025 | 0.023 | 0.041 |
| position within ±1 bin (all signals) | 82.5% | 79.9% | 83.8% | 81.5% | 83.0% | "precise" | "precise" |
| position within ±1 bin, injected Z ≥ 5 | ≥ 98.6% (§5 D) | | | | ≥ 99.0% | – | – |

Notes on the paper column:
- The ΔZmax spreads (0.53 / 0.75) and the false-alarm rates (0.048% / 0.129%) are quoted from the §3.1 text.
- The AUC values 0.875 / 0.872 and 0.898 / 0.913 are the values given in the task. They were **not found in the
  §3.1 text** that was read; presumably they are in the Fig. 9 legends, which were not opened.
- The paper gives no ΔZmax mean and no position resolution as numbers.

**Where our setup differs from the paper's.** Read every difference in the numbers with these in mind:
1. **Backgrounds:** ours are smoothed CMS MC shapes (282 accepted; 212 for training, 70 held out) plus analytic
   functions, about 2/3 to 1/3. The paper uses Dark Machines (DM) MC and analytic functions. Our "MC" column is
   the analogue of the paper's DM column, and our "function" column of its functions column.
2. **One network for all.** We train one network on the mixture and test it on every group. As the paper's Fig. 9
   caption was read, its panels (a)/(b) are "function-trained" and "DM-trained", i.e. possibly separate networks.
   If so, our function numbers compare a mixed-trained network with a function-only one.
3. **Shape combinations:** 47.6% of our training-shape test histograms are mixtures of two shapes, a harder
   category. The paper's §3.1 evaluation has no combinations.
4. **Signal range:** our injected Z is uniform in 1-10. The paper's §3.1 does not state its test signal range.
   **AUC depends strongly on this range**, because weak signals (Z 1-3) look like no signal for any method. So AUCs
   compare only roughly; the **gap to the likelihood ratio** is the fairer comparison.
5. **Size:** 1.5 M training histograms (paper ~3 M), 500 epochs (paper "over 300"), batch size 1,028 (Maryna's
   setting; the paper says 5,000). Test sets: 4 × ~150k (paper 500k + 1 M).
6. **Hold-out:** the paper does not test on held-out MC shapes. Our held-out column is an extra test.

## 5. Figures, each next to the paper's

### A. Example histograms (paper Fig. 4)

![examples](results/eval_full_20261215/figures/figA_examples.png)

**What it shows:** six signal test histograms, chosen at random with seed 7 among those with Z_max^LR between 2.5 and
8: two training MC shapes, one combination, one analytic function and two **held-out** MC shapes. Each has three
panels: the pseudo-data with the true background, the injected signal events, and the true Z_LR per bin (blue)
against BumpNet's prediction (orange, dashed).

**The paper's version** shows DM histograms the same way, with the prediction closely following the true significance.

**Ours:** BumpNet follows Z_LR bin by bin very closely, also on the held-out shapes: Z_max^LR / Z_max^pred are
4.89 / 4.82 and 5.27 / 5.76. In five of the six, the predicted bump is in the injected bin or next to it. The
function example shows the typical failure for a weak signal. Its injected bump (bin 112) is not the highest
point; BumpNet picks a background fluctuation at bin 39 (3.53 vs a true max of 3.03).

### B. ΔZmax vs relative position (paper Fig. 5)

![dzmax vs position](results/eval_full_20261215/figures/figB_dzmax_vs_relpos.png)

**What it shows:** ΔZmax against the relative position of Z_max^LR in the histogram, for all 299,880 signal
histograms. Panel (a) includes all bins; panel (b) excludes the first 10%. The orange lines are the mean and ±1 std
per position bin.

**The paper's version** shows a large negative tail in the first 10% (BumpNet confuses bumps with slope changes at
the start of the histogram). Removing those bins makes the distribution narrow and centred. The paper also notes a
slight worsening at the high end.

**Ours** behaves the same way. With all bins, the std is 0.90 and the mean in the first 10% is −1.06 (std 1.85).
Excluding them gives a std of 0.63. In the middle of the histogram (relative position 0.4-0.8), the mean is about
−0.10 and the std 0.53. In the last 10%, the std grows to 0.81: the same high-end worsening as in the paper.

### C. ΔZmax vs true maximum significance (paper Fig. 6)

![dzmax vs zlr](results/eval_full_20261215/figures/figC_dzmax_vs_zlr.png)

**What it shows:** ΔZmax against Z_max^LR, for function, training-MC, combination and held-out-MC backgrounds. The
paper has two panels, functions and DM.

**The paper's version** is centred near zero over the whole range, with std 0.53 (functions) and 0.75 (DM).

**Ours** has the same shape in all four groups, with a small, Z-dependent bias. The network slightly overestimates
below Z_LR = 2 (mean +0.10) and underestimates around Z_LR 2-4 (−0.22). It is unbiased at 6-8 (−0.01) and
underestimates more above 10 (−0.41, 14,085 histograms). The high-Z underestimate does not matter for finding bumps:
those signals are still far above 5. Held-out MC (std 0.59) is **as good as training MC** (0.59). Functions are the
widest (0.77, wider than the paper's 0.53); combinations are in between (0.68).

### D. Bump position (paper Fig. 7)

![position](results/eval_full_20261215/figures/figD_position.png)

**What it shows:** predicted bump position (bin of Z_max^pred) minus the injected bin, against the injected bin.
Panel (a) is all signals; panel (b) only Z_max^LR ≥ 2. Signals injected inside the first 10% are left out.

**The paper's version** is a narrow band at 0, with a few misplacements mostly at Z_LR ≤ 2.

**Ours:**
- The band at 0 is the same, and the median offset is 0 bins.
- Within ±1 bin: 82.5% of all signals, 84.4% for Z_LR ≥ 2.
- The rest form the visible off-diagonal triangle: the predicted maximum is elsewhere in the histogram.

The Z_LR ≥ 2 cut does not remove these cases for our signal range. Without any signal, the typical largest
fluctuation in a histogram is already Z_max ≈ 2.3 (median of the no-signal sets). Split by injected Z
(`results/eval_full_20261215/position_by_wanted_z.txt`), training / held-out shapes:

| injected Z | 1-2 | 2-3 | 3-5 | 5-7 | 7-10 |
|---|---|---|---|---|---|
| within ±1 bin, training shapes | 24.0% | 50.2% | 83.7% | 98.6% | 99.7% |
| within ±1 bin, held-out MC | 26.3% | 53.0% | 85.1% | 99.0% | 100.0% |

So **from injected Z ≈ 5 up, the bump is found in the right place 99-100% of the time.** Misplacements are confined
to weak signals, as in the paper. Relative to the bin of the true Z_LR maximum (instead of the injected bin), 86.5%
are within ±1 bin.

### E. Maximum-significance distributions and ROC curves (paper Fig. 9)

![maxz and roc](results/eval_full_20261215/figures/figE_maxz_roc.png)

**What it shows:**
- **Top:** distributions of the maximum significance per histogram, true Z_LR (solid) and BumpNet (dotted), for
  signal (orange) and no-signal (blue) histograms.
- **Bottom:** ROC curves from these, BumpNet (solid) vs the ideal likelihood ratio (dashed).

There are four groups; the paper has functions and DM.

**The paper's version:** the predicted and true distributions nearly coincide. The BumpNet ROC lies just below the
likelihood-ratio ROC.

**Ours:**
- Predicted and true distributions coincide for signals.
- For no-signal histograms, BumpNet's distribution has a **longer high tail than the true one**. That tail is where
  the false alarms come from: 0.12% above 5, against 0.005% for the true Z_LR.
- The ROC gap to the likelihood ratio is 0.025-0.033 in AUC. That lies between the paper's 0.023 (functions) and
  0.041 (DM).
- Our absolute AUCs (0.845-0.862) are lower than the paper's (0.872-0.875). Our likelihood-ratio AUCs (0.878-0.887)
  are lower than the paper's (0.898-0.913) as well. That points to a weaker test-signal mix (difference 4 in §4),
  not to a worse network.

### F. Key numbers by group (our split)

![by group](results/eval_full_20261215/figures/figF_by_group.png)

**What it shows:** ΔZmax mean, std and 68% half-width, false-alarm rate, AUC (dashed: likelihood ratio) and position
accuracy, for function / MC / combination / held-out-MC backgrounds. The paper has no equivalent, because it has no
held-out shapes and no combinations.

**Ours:**
- **Held-out MC matches training MC**: within 0.015 on ΔZmax and AUC, and within 1 point on position. The
  exception is false alarms (0.120% vs 0.058%).
- **Combinations** are somewhat worse than pure MC: std 0.68, false alarms 0.18%.
- **Functions** are the weakest: std 0.77, AUC 0.845, 0.12% false alarms, against 0.048% in the paper.

The extra ROC plot from `evaluate_bumpnet.py` is in `results/eval_full_20261215/evaluate/roc.png`.

## 6. Verdict

**Did the training go well by the paper's standards? Yes.**
- It ran to its 500-epoch limit with no overfitting.
- On CMS MC backgrounds, the closest analogue of the paper's DM test, ΔZmax is nearly unbiased (−0.14) with std 0.59.
  That is better than the paper's DM value of 0.75, and close to its functions value of 0.53.
- The false-alarm rate on CMS MC (0.06% training shapes, 0.12% held-out) is at or below the paper's DM 0.129%.
- The gap to the ideal likelihood ratio (0.025 AUC) is smaller than the paper's DM gap (0.041).
- Bumps from injected Z ≈ 5 up are located within ±1 bin 99-100% of the time.

**Is anything clearly worse?**
- **Held-out shapes: no** for ΔZmax, AUC and position; the network generalises to CMS shapes it never saw. One
  exception: false alarms are 2× higher than on training MC (0.120% vs 0.058%), but still at the paper's DM level.
- **Combinations:** slightly worse (std 0.68, false alarms 0.18%), as expected for a harder category. Much better
  than the 27% false alarms of the network trained without combinations (rehearsal, REPORT §6).
- **Analytic functions:** worse than in the paper (std 0.77 vs 0.53; false alarms 0.12% vs 0.048%). That is likely
  because our single network shares its capacity with MC and combinations (§4, difference 2). It matters little for
  the CMS search, whose backgrounds are MC-like.
- **Low Z:** weak signals (Z < 3) are often misplaced, as in the paper, because fluctuations are as large. There is
  a −0.2 underestimate around Z_LR 2-4.
- **High Z:** an underestimate of −0.4 above Z_LR 10, which does not affect detection.
- **Start of histogram:** large errors in the first 10% of bins, as in the paper. They are excluded, as the paper
  does. The **real-data scan must also ignore the first 10% of bins**.

**Good enough to move on? Yes, to the leptoquark injection test.** One point to carry into the real-data check:
- A false-alarm rate of ~0.12% per histogram, over the ~330 CMS histograms, means about **0.4 false 5σ alarms are
  expected in the whole real-data scan**. (This is an ESTIMATE, a product of verified numbers.)
- So a single 5σ hit on real data needs a cross-check, with its location and Z_LR from a direct fit, before anyone
  calls it a signal. An ensemble of networks, as the paper uses for application, would also reduce this.
