# Stage 2: one BumpNet network trained on smoothed CMS 2016 data (definitions, 29 Dec 2026, committed before the training)

"Old" = the network of 14 Dec, trained on smoothed simulation. "New" = the network of this run, trained on smoothed data.

## 1. What is the same and what differs from 14 Dec

Same: BumpNet code, workflow file (identical copy), all settings (`configs/`, checked by `compare_config.py`), analytic functions
(110 asked and made the same way), hold-out script and seed 2026, sizes, signals, shape combination, all seeds, one network, at most 500
epochs, best checkpoint. Different:
1. **Input shapes:** the 283 smoothed data histograms of stage 1 instead of 282 smoothed simulation histograms. So 71 are held
   out (not 70) and 212 are used for training (same number); the names in the two groups are not those of 14 Dec.
2. **The functions' range** is taken from the 212 data training shapes, by the same rule, so the functions are not the same curves.
3. **Smoothing with one thread per fit**, as in stage 1 (14 Dec: not set; the effect on a curve is about 2 parts in a million).
4. Guards added to the jobs (`guard.sh`), more checks of the samples (C0), file limits, job 3 stops after 30 h instead of 72 h.
5. A fourth job makes the evaluation, the standard plots and the data scan.

## 2. Jobs (each starts only if the one before succeeded)

1 `job1_cpu.sh` samples, verified merging, removal of this run's per-piece folders; 2 `job2_checks.sh`; 3 `job3_gpu.sh` training and
prediction of the four test sets; 4 `job4_results.sh`. Before them: `MODE=prep` of job 1 (smoothing and hold-out lists), `job_rehearsal.sh`, `job_dryrun.sh`.

## 3. Comparison on the data (`compare_networks.py`)

- **Scan:** the 289 histograms, script and windows of the 26 Dec delivery; bins below floor(0.2 n) are ignored. First the 26 Dec
  predictions must be reproduced with the old network (largest difference in Z below 0.001), otherwise job 4 fails.
- **Bump:** a bin outside the first 20% with old Z >= 2, higher than the bin before it and not lower than the bin after it.
- **Change:** new Z - old Z in the same bin. Second version: highest new Z within +-2 bins (never inside the first 20%) - old Z.
- **Groups:** trained (212 histograms), held out (71). The 6 scanned histograms without an accepted smooth curve are in neither.
- **Result:** median change per group. **68% error:** half the 16-84% range of 10,000 resamplings of whole final states (seed 2026),
  because histograms of one final state share events. The error from resampling histograms is given for information.
- **Main number:** median(trained) - median(held out), same bin, with its 95% interval from the same resamplings.
  - Interval entirely below **-0.05**: the trained ones drop more, a sign that training on data absorbs bumps.
  - Interval below 0 but reaching above -0.05: no conclusion. Reason (rule made stricter after the rehearsal, before the training):
    the rehearsal compared the old network with the small test network of 14 Dec, which was trained on simulation only, so nothing
    can have been absorbed. It still gave -0.047 +- 0.023 (95%: -0.099 to +0.005) in the same bin and -0.052 +- 0.019 (-0.102 to
    -0.011) within +-2 bins. Differences of this size appear without any training on data. It is one control network only.
  - Interval contains 0: no difference seen; we then only say how large a difference could have been missed.
  - Fewer than 20 bumps in a group: too small to conclude.
- **Known limits.** (a) Bumps are chosen with the old network, so the new Z is expected to be lower in both groups; only the
  difference between the groups says something. (b) A held-out histogram shares events with trained ones of the same final state, so
  part of its bump may have been seen in training; this makes the difference smaller. (c) One network of each kind: the random
  difference between two trainings is part of the change.
- **Tables:** the 17 excesses of 26 Dec (old Z, new Z, group); every local maximum with new Z >= 3, marked if the old network
  had one with Z >= 3 within +-2 bins.

## 4. Test sets

`evaluate_bumpnet.py` for both networks, each on its own four test sets, with the first 10% and the first 20% of the bins left out:
false alarms (highest Z above 5 without a signal), AUC, and highest predicted Z - highest true Z. The backgrounds of the two runs differ, so
the two networks are not tested on the same samples. For the old network at 10% the published numbers of 15 Dec must come out exactly.
