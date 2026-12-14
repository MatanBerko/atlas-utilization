# BumpNet GPU timing test on the WIPP cluster: 14 Dec 2026

Follow-up to `REPORT.md` (13 Dec, commit 7be2d8d), decision 6 there: one GPU job, at most 1 h, training ONE network on the
13 Dec 1% CMS sample, to measure what the full training run will cost. Every number is labelled
**[VERIFIED]** = verified by running (measured on the cluster today), or **[ESTIMATE]** = projected or assumed.
The BumpNet code (Ilan's) was not changed and is not in this repository. No generated data and no checkpoints are committed.

All outputs are on the cluster in the new folder `/storage/agrp/berkom/bumpnet/work/cms_20261214/`
(`testsets/`, `gpu_train/`, `logs/`). The 13 Dec inputs (`work/cms/smoothed`, `functions`, `generated/`) were only read.

---

## A. Cleanup (approved by Matan in the task prompt)

Deleted exactly these 5 items, after checking each one matches the 13 Dec description and is not used by any
committed script or config (`git grep` over the branch, and grep over `ours/` on the cluster):

| Deleted | What it was | Check |
|---|---|---|
| `/tmp/berkom_bn_build` on the login node wipp-an1 (137 MB) | build folder of the environment add-on (venv, pip cache, R libraries) | the add-on itself is the tarball in `env/`; `scripts/build_addon.sh` only uses this folder as scratch (it wipes and recreates it). No process was using it. |
| `/storage/agrp/berkom/bumpnet/build_addon.sh` | early draft of `ours/scripts/build_addon.sh` | not referenced anywhere |
| `/storage/agrp/berkom/bumpnet/check_env.py` | early copy, identical to `ours/scripts/check_env.py` | not referenced anywhere |
| `/storage/agrp/berkom/bumpnet/check_lcg.sh` | one-off LCG check | not referenced anywhere |
| `/storage/agrp/berkom/bumpnet/inspect_cms_input.py` | early copy, identical to `ours/scripts/inspect_cms_input.py` | not referenced anywhere |

Not deleted (not on the approved list): `/tmp/berkom_mpl` on the login node (68 KB, a Matplotlib cache from 13 Dec).
Temporary folders made today on the login node (`/tmp/berkom_tmphome`, `/tmp/berkom_evaltest`, `/tmp/berkom_plot`)
were removed right after use.

## B. Test sets (CPU job 5791038, queue N, 8 cores) [VERIFIED]

`scripts/job_cms_testsets_20261214.sh`: `configs/cms_generate.yaml` used **unchanged** (same smoothed CMS MC + function
shapes, Gaussian 1-bin signals, Z uniformly 3-10), new seeds 303 / 404 (13 Dec: 101 / 202).

| Set | Histograms | With signal | MC / functions | True max Z (first 10% of bins ignored) | CPU | Disk |
|---|---|---|---|---|---|---|
| `testsets/percent_with_signal_1.0` | 1,696 | 100% | 66.3% / 33.7% | median 6.17; 65.7% above 5 | 97 CPU-s | 8 files, 7.6 MB |
| `testsets/percent_with_signal_0.0` | 1,696 | 0% | 66.3% / 33.7% | median 2.33; none above 5 | 89 CPU-s | 8 files, 7.6 MB |

1,500 were requested; `generate.py` makes a whole number of copies of each of the 424 shapes (round(1500/424) = 4),
so it gives 1,696, the same rounding as the 13 Dec validation set.

## C. The GPU job (job 5791046) [VERIFIED]

`scripts/job_gpu_train_20261214.sh`, config `configs/cms_train_20261214.yaml`, submitted from wipp-ml2:
queue `gpu`, 1 GPU, 8 CPUs, 40 GB memory, walltime 1 h, `io=25`. Environment: the shared `common` env (PyTorch 2.6,
pytorch_lightning 2.3.3), exactly as in `job_ci_gpu.sh`, with HOME and caches redirected to node-local scratch.

| | Value |
|---|---|
| Queue wait | **0 s** (submitted and started 08:25:48; at submission gpuE had 11 running, 10 waiting, 4 held) |
| Node / GPU | gwn246, **NVIDIA RTX 6000 Ada Generation, 48 GB** (driver 615.71) |
| Job wall time | **25 min 56 s** in total (08:25:49 to 08:51:44), exit 0. CPU time 31.5 min. |

### C1. Training settings

The `train` block is copied from BumpNet's `configs/analysis.yaml`, i.e. the full-run settings:
- model: Znet3, 943 k parameters, Anscombe input transform;
- batch size: 1,028;
- optimizer and learning rate: AdamW, lr 1e-3, CosineAnnealingLR down to 1e-6;
- early stopping on `val/loss`: patience 50, min_delta 1e-6;
- loss: z-loss only (`b_loss_wt: 0`);
- 4 loader workers and a CSV logger;
- data: the 13 Dec 1% sample, train 14,840 / validation 1,696 (50% with signal, 66% CMS MC).

**Setting meant to be limited: `num_epochs`.** In practice no limit was needed:
- **Part 1** (3 epochs) measured **3 s per epoch**. So the job continued in part 2 with the full-run value, `num_epochs: 500`, resuming from `last.ckpt` with BumpNet's own resume mechanism.
- **Result:** the network trained with the complete full-run settings until early stopping stopped it.
- **Bonus:** this also verified the resume-from-`last.ckpt` path the full run may need. The resume printed "auto-resuming from .../last.ckpt" and "metrics: carried 19 rows over".

Two technical entries were also written explicitly; neither changes the training:
- `lr_scheduler.CosineAnnealingLR.T_max: 500` instead of `-1`. In BumpNet, -1 means "use num_epochs", so this is identical when num_epochs is 500. It is there so a shorter run would keep the full-run learning-rate schedule.
- `cuda_visible_devices` is set to the GPU that PBS assigned. PBS gives a GPU UUID; `train.py` overwrites `CUDA_VISIBLE_DEVICES` with the config value, and the default `'0'` could point to another job's GPU.

### C2. Time [VERIFIED]

| | Value |
|---|---|
| Time per epoch (227 training batches + 227 validation batches + checkpoint) | **3.0 s** (median and mean of 494 epochs; epoch ends timed from `last.ckpt` writes, 1 s resolution) |
| Start-up before the first epoch (imports, loading 14,840 + 1,696 histograms, 2 sanity-check batches) | **~12 s**. Loading the 14,840 training histograms alone: **0.12 s**. |
| Epochs until early stopping | **494** (best validation loss at epoch **444**; stopped 50 epochs later, as `patience: 50` says) |
| Training wall time (both parts) | 21 s + 24 min 57 s |
| Prediction on both test sets (2 × 1,696 histograms) | **8 s**. Note: BumpNet's `predict.py` runs on the CPU (the model is never moved to the GPU). |

Why the 1% epoch time cannot simply be multiplied by 200: BumpNet groups histograms into batches with the same number
of bins. In the 1% sample the 227 different lengths give 227 **small** batches (median 70 histograms). At 3 M the same
lengths give **2,741 full batches of 1,029-1,180 histograms** (285 for 300 k validation). So in the same job,
`scripts/bench_fullbatch.py` timed training steps on 145 batches with exactly the 3 M batch structure. It uses BumpNet's own
dataset class, collate function, model, loss, AdamW and the deterministic mode the Trainer uses:

| Full-size batch (3 M structure) | Value |
|---|---|
| Training step | **0.043 s mean, 0.036 s median** per batch, about **25,000 histograms per second** |
| Validation step | 0.019 s per batch |
| → one full epoch (2,741 training + 285 validation batches) | **124 s** (ESTIMATE from these VERIFIED step times) |
| Cross-check: the same timing loop on the real 1% batch structure | 5.5 s per epoch, against 3.0 s for the real Lightning epoch. Lightning adds no extra overhead compared with this loop; the loop's figure includes starting the loader workers twice. |

### C3. Memory [VERIFIED]

| | Value |
|---|---|
| Peak CPU memory, whole job (PBS `resources_used.mem`) | **2.36 GB** (of 40 GB requested) |
| Peak CPU memory, all job processes (sampled every 5 s) | **2.25 GB proportional** (PSS); the plain sum of RSS is 13.6 GB only because the 4 forked loader workers share the parent's memory and are counted 5 times |
| Largest single process (`/usr/bin/time -v`) | 1.95 GB |
| Memory taken by the loaded data | **3.96 MB per 1,000 training histograms** (mean 150 bins each) |
| Peak GPU memory, from PyTorch's own counter, for the **largest full-size batch** of a 3 M epoch (356 bins × 1,180 histograms, training step) | **4.05 GB allocated, 4.58 GB reserved** (+ ~0.5 GB CUDA context, ESTIMATE) out of 48 GB |
| GPU memory from `nvidia-smi` sampling | **not measured**: the two background `nvidia-smi -l 2` samplers left empty files (most likely their output was still buffered when the job stopped them). The PyTorch counter above is a direct measurement of the same thing for the largest batch. |

### C4. Loss per epoch [VERIFIED] (`figures/loss_curve_20261214.png`)

![loss curve](figures/loss_curve_20261214.png)

| Epoch | 1 | 10 | 20 | 50 | 100 | 200 | 300 | 400 | **444 (best)** | 494 (stop) |
|---|---|---|---|---|---|---|---|---|---|---|
| training loss | 2.19 | 1.71 | 0.88 | 0.49 | 0.38 | 0.31 | 0.28 | 0.25 | 0.24 | 0.24 |
| validation loss | 1.73 | 1.71 | 0.86 | 0.47 | 0.48 | 0.33 | 0.30 | 0.29 | **0.281** | 0.282 |

(Loss = mean squared error of the predicted Z per bin.)
- **Epochs 1-15:** flat; the network first learns "no bump". The real learning starts around epoch 15.
- **Up to ~epoch 250:** the losses fall steadily, with spikes.
- **After ~epoch 250:** the training loss keeps falling and the validation loss levels off. That is mild over-fitting, expected with only 14,840 training histograms.
- **End:** early stopping ended the run once the validation loss had not improved for 50 epochs.

### C5. Files written [VERIFIED]

| | Files | Size |
|---|---|---|
| Model folder (`gpu_train/model/BumpNetModel/`) | **7 files**: 4 checkpoints of **11.4 MB** each (3 best + `last.ckpt`), `metrics.csv` (269 KB), `hparams.yaml`, `config.yaml`, plus the `best_model.ckpt` link | 46.5 MB |
| ... but | **170 entries**: BumpNet's checkpoint name `{epoch}-{val/loss:.4f}` contains a "/", so every checkpoint is written as a **folder** `epoch=N-val/` holding a file `loss=....ckpt`. When an older checkpoint drops out of the best 3, the file is deleted but **its folder stays, empty**: 154 empty folders here (one per improvement of the best loss). | |
| Predictions (2 test sets) | 6 files (`pred_z`, `pred_b`, `config.yaml` for each) | 4.3 MB |
| Logs, 2 run configs, benchmark and indicative JSON | 16 files | 2.2 MB |
| Whole `gpu_train/` folder | 197 entries | 53 MB |

## C6. Indicative numbers: INDICATIVE ONLY, NOT A PERFORMANCE RESULT [VERIFIED]

This is a **tiny training sample** (14,840 histograms, 0.5% of the planned 3 M) and **one** network, evaluated on test
sets made from **the same shapes** it was trained on. The numbers only show that the chain works and gives sensible
output. They say nothing about BumpNet's real performance on CMS. Script: `scripts/eval_indicative.py`.
Max Z is taken over each histogram's bins, ignoring the first 10% of bins, as in arXiv:2501.05603 §3.1.

| Test set (1,696 histograms each) | Number |
|---|---|
| With signal: predicted max Z − true max Z | **median −0.09**; central 68%: −0.68 to +0.43 (half-width 0.55); standard deviation 0.80; central 95%: −1.52 to +1.18. Median true max Z 6.17, median predicted 6.13. |
| Background only: fraction with predicted max Z > 5 | **0.06%** (1 of 1,696). The true max Z is above 5 in none. Median predicted max Z 2.19, true 2.33. |

## D. Projection to the full run (3,000,000 training + 300,000 validation histograms, ≤ 500 epochs, patience 50) [ESTIMATE]

Assumptions:
1. The full sample has the same shapes and length distribution as the 1% sample (it is made the same way, 200× more copies), so it has 2,741 + 285 full batches per epoch.
2. Time per batch as measured on the same GPU type (RTX 6000 Ada). gpuE also has other nodes, which may hold different GPUs; not checked.
3. Number of epochs: **150 to 500**. Today's 1% run needed 494. With 200× more data per epoch, each epoch does far more learning, so it may stop earlier. But the cosine learning rate keeps falling until epoch 500, so it can also run to the limit, and 500 is the most cautious assumption.

| | Low | Central | High | Basis |
|---|---|---|---|---|
| Time per epoch | 1.7 min (104 s, median batch time) | **2.1 min** (124 s, mean batch time) | 3 min (+40% for logging, node load, slower reading) | full-size batch timing, C2 |
| Loading 3.3 M histograms before the first epoch | ~1 min | a few minutes | ~10 min | 0.12 s for 14,840 (files cached), × 200, plus the min/max scan over all bins |
| **Training time per network** | 150 × 104 s = **4.3 h** | 500 × 124 s = **17 h** | 500 × 180 s = **25 h** | |
| Fits the gpu queue's **72 h** limit? | yes | **yes** | yes | 0 resubmissions expected. Even at 3× the high case, 1 resubmission from `last.ckpt` would finish it (resume verified today, C1). |
| 5 networks (the workflow's `n_BN: 5`) | 1 day if 5 GPUs are free at once (the queue had 5-6 free GPUs today) | 3.5 days one after another | 5 days one after another | |
| CPU memory | **~20 GB** | ~25 GB | ~40 GB | data 3.3 M × 3.96 MB/1,000 = **13 GB**; + ~7 GB temporary while BumpNet computes the input scaling (it concatenates all bins and makes an Anscombe copy, 2 × 3.6 GB); + ~2 GB Python/PyTorch. The high case allows for the 4 forked loader workers slowly copying shared memory, which did not happen today. **Request `mem=64gb`**; the 20 GB of `submit_pbs.py` is too little. |
| GPU memory | **~5 GB** | ~5 GB | ~6 GB | does not grow with the number of histograms (data stay in CPU memory); measured for the largest full batch (C3). Fits any of the 48 GB cards easily. |
| Disk per network | ~50 MB | ~50 MB | ~60 MB | 4 checkpoints × 11.4 MB + `metrics.csv` (~3 MB at 3 M: 12× more logged steps) |
| Files per network | ~20 | ~300 | ~550 | 7 files + **one empty folder per improvement of the best loss** (C5): 154 today; up to ~500 in 500 epochs |

**Effect on our file limit:**

| | Files |
|---|---|
| Now, in `/storage/agrp/berkom` | **133,624** |
| 13 Dec estimate for the complete full run (generation + 5 models + predictions + logs) | + ~900 |
| Empty checkpoint folders, 5 networks | + up to ~2,500 |
| Total | **~135,000-137,000** |

That is still below 140,000, but **can cross our 136,000 STOP line for this work**. So before the full training:
- **Either:** after each training, delete the empty folders inside that network's `checkpoints/` folder (this needs Matan's OK each time, as a deletion).
- **Or:** ask Ilan to change the checkpoint file name, e.g. `val_loss` instead of `val/loss`. This is his code, so we do not change it.

**GPU queue now** (10:38): gpuE has 11 running, 10 waiting, 4 held; **18 of 24 GPUs are assigned** (6 free).
Today our job started at once. On 13 Dec one job waited 51.5 min and the next 1 s. **Waiting is short compared with a 17-25 h training.**

## E. What this means and the logical next step

- One network on the full 3 M + 300 k sample needs **~0.5-1 day of one GPU** (ESTIMATE), well inside the 72 h limit, with
  **~5 GB GPU memory** and **64 GB requested CPU memory**. The 1% run already gives sensible output (C6, indicative only).
- Logical next step:
  1. Decide the open points from `REPORT.md` §6 (size 3 M, D1 mix, 50% with signal, tails).
  2. Generate the full training set: ~110 CPU-h on queue N, ~18 GB.
  3. Train **one** network with these job scripts (walltime ~48 h, `mem=64gb`, 1 GPU).
  4. Check it, then train the other 4.

## Files (this folder)

- `GPU_TIMING_20261214.md` (this report), `figures/loss_curve_20261214.png`
- `configs/cms_train_20261214.yaml` (training and prediction config)
- Scripts:
  - `scripts/job_cms_testsets_20261214.sh`: Task B, CPU job
  - `scripts/job_gpu_train_20261214.sh`: Task C, GPU job
  - `scripts/bench_fullbatch.py`: full-batch timing and memory
  - `scripts/eval_indicative.py`: the indicative numbers
  - `scripts/plot_loss_20261214.py`: the loss plot
- Not in git: test sets, checkpoints, predictions and logs, all in `/storage/agrp/berkom/bumpnet/work/cms_20261214/`
