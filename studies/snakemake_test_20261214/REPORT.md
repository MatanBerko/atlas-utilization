# Can BumpNet's own Snakemake workflow run the whole chain on WIPP? Test at 1% size, 14 Dec 2026

**Answer: yes.** BumpNet's `analysis.smk` ran the complete chain on our cluster, end to end and without manual steps:
smoothing, analytic functions, generation of training / validation / 4 test sets, merging, training of one network,
prediction, and the ensemble merging of the predictions. Snakemake reported the workflow complete (23 of 23 CPU steps,
11 of 11 GPU steps). It took one command on wipp-ml2 and 62.5 minutes from submission to the last output.

Every number below is labelled **[VERIFIED]** = verified by running (measured on the cluster today), or **[ESTIMATE]**.
Ilan's BumpNet code was not changed and is not in this repository. Our copy of the workflow file differs from the
original in exactly 4 documented points (section 3). Outputs on the cluster: `/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214/`.
How-to for the group (draft): `HOWTO_snakemake_on_WIPP.md`.

---

## 1. What was run

| Setting | Value |
|---|---|
| Input | the 13 Dec delivery's summed, cropped CMS MC (331 histograms), read-only, via a link `run/rebinned/NOSYS/rebinned.root` |
| Smoothing | framework defaults (as `cms_smooth.yaml`), through **our robust driver** `smooth_robust.py` (13 Dec, unchanged) instead of BumpNet's `smooth.py` |
| Functions | 11 function types, `number_of_samples: 141` → 143 shapes (D1: ~1/3 functions, ~2/3 MC) |
| Signals | Gaussian, 1 bin wide (injected and hypothesis), Z uniformly 3-10 |
| Sizes (requested) | `train_size` 15,000 with `n_parallel` 10 → 10 training pieces of 1,500; validation 1 piece of 1,500; 4 test sets of 1,500 (MC-only and functions-only, each with and without signal: the workflow's design) |
| With signal | 50% of training and validation histograms (`train_percent_with_signal: 0.5`) |
| Networks | **1** (`n_BN: 1`) |
| Training | the full-run settings, as in `GPU_TIMING_20261214.md` C1: Znet3, Anscombe, batch 1,028, AdamW lr 1e-3, cosine schedule to 1e-6 (T_max 500), up to 500 epochs, early stopping patience 50 |

All settings are in **one config file**, `configs/cms_snakemake_1pct.yaml`. Part 1 holds the workflow settings, read by
Snakemake. Part 2 is a copy of BumpNet's `analysis.yaml` with only the 13/14 Dec changes, read by every BumpNet script.

## 2. Installation [VERIFIED]

- **Snakemake is not on the cluster**: neither in the shared `common` env (only `snakeviz`, an unrelated profiler)
  nor in LCG_110_cuda.
- **Added the way we did the BumpNet add-on:** Snakemake 9.27.2 + `snakemake-executor-plugin-cluster-generic` 1.0.9, for
  LCG's Python 3.13 and for `common`'s Python 3.11.
  - **1 file** on `/storage` (`env/snakemake_addon_py313_py311.tar.gz`, 40 MB; 1,973 files unpacked).
  - Unpacked into each job's local scratch and deleted at job end.
  - Built in `/tmp` on the login node (`scripts/build_snakemake_addon.sh`, ~1 min), and the build folder deleted.
  - No conda environment, nothing in `$HOME`.
- **One adjustment:** for `common`, pip had added newer copies of `pydantic`, `wrapt`, `typing_extensions` (+ the venv's
  `setuptools`). Placed first on `PYTHONPATH`, they would also change what the BumpNet training imports (`comet_ml`
  uses `wrapt`).
  - They are left out when unpacking (`smk_env.sh`), and the build script now drops them too.
  - Tested: Snakemake runs with common's own versions, and `comet_ml` keeps `wrapt` 1.14.1 / `pydantic` 2.8.2.

## 3. What had to change, and why

### 3a. Where Snakemake runs: inside two PBS jobs [VERIFIED]

| Test (14 Dec) | Result |
|---|---|
| T1: a queue-N job runs `qsub` | **fails**: `qsub: cannot connect to server pbs (errno=15008)`. A PBS job cannot submit jobs on WIPP. |
| T2: `qsub -q N` from wipp-ml2 | **works** (the job ran on wn033). |

So Snakemake's usual cluster mode (a controller that submits every step as its own job) would need the controller
to run on wipp-ml2 for the whole run (hours to days). For CPU steps only, the login node would also work. The brief
asks to describe that and ask first; **it was not used.** The layout that works without any long-running process:

- **Phase 1**, one queue-N job (16 cores, 32 GB, `-m n`, `io=25`). Snakemake runs *inside* the job and executes all CPU
  steps on the job's cores: smoothing, functions, generation, merging. Environment: LCG_110_cuda + BumpNet add-on, as 13 Dec.
- **Phase 2**, one GPU job (queue gpu, 1 GPU, 8 cores, 40 GB, `io=25`), submitted with `-W depend=afterok:<phase 1>`.
  Snakemake runs inside it: training, prediction, merging of predictions. Environment: shared `common` (PyTorch 2.6), as 14 Dec.
- Both are submitted by `scripts/launch_wipp.sh` in **one short session on wipp-ml2**, which then ends.
  - Phase 2 started **2 s** after phase 1 finished.
  - After the test, no process of ours was running on wipp-ml2 or on the login node (checked).
  - Note: `qsub` on wipp-ml2 briefly leaves a helper process (`qsub` with parent 1) that ends by itself when idle; it was gone at the end.

### 3b. Our copy of the workflow: `workflow/analysis_wipp.smk`

`analysis.smk` could not be used as it is. The changes (`diff` against the original shows exactly these):

1. **Removed `configfile: "BumpNet/configs/snakemake.yaml"`.** Settings come only from our config (`--configfile`),
   so none of the group's settings leak in.
2. **`--config BumpNet/configs/analysis.yaml` → `--config {BN_CONFIG}`** in every rule. The original hard-codes Ilan's
   `analysis.yaml` by relative path; our D1 function count, generation and training settings must come from our file.
3. **`python[3] BumpNet/<script>` → `python[3] {BN_CODE}/<script>`**: an absolute path to the read-only code. The
   original works only if started from a folder that contains `BumpNet/`.
4. **Rule `smooth` runs our robust driver.** It goes through `scripts/smooth_snakemake.py`, which accepts `smooth.py`'s
   command line and runs the 13 Dec `smooth_robust.py` unchanged. Reason: `smooth.py` stops the whole run when one
   histogram's fit fails (13 Dec: crash after 64 min, nothing saved).

Rules, seeds, wildcards and the folder layout are unchanged. The header of the copy lists the changes.

### 3c. Other adjustments (in our job scripts, not in the workflow)

- **GPU choice:** BumpNet's `train.py` sets `CUDA_VISIBLE_DEVICES` from its config (default `'0'`, which can be another
  job's GPU). The GPU job writes a run copy of the config with the GPU that PBS assigned and passes it as `bn_config`.
  Snakemake does not treat this as a change, because it compares the rules' command templates, not the filled-in
  paths. Read in Snakemake's source, and confirmed by running: R1a, R1b.
- **Targets:** the workflow's default target (`rule all`) includes BumpNet's plotting rules, which write hundreds of
  example plots. The chain we were asked to test ends at prediction, so our jobs ask for the prediction outputs
  explicitly (4 test sets + smoothed MC, after the ensemble merge). The plotting rules were not run.
- `set -u` around the LCG/conda setup scripts killed the first dry-run job silently; it is switched off around them.
- Extra Snakemake options (e.g. `-R`) are placed *after* the targets: `-R` takes several values and otherwise
  swallows the targets, so Snakemake falls back to `rule all` (found in a dry run, fixed before any real use).

## 4. Run and timeline [VERIFIED]

| | Phase 1 (job 5794735, queue N → normE, wn044) | Phase 2 (job 5794736, gpuE, gwn243) |
|---|---|---|
| Submitted / started / ended | 17:39:53 / 17:39:53 / 18:10:47 | 17:39:53 / 18:10:46 / 18:42:25 |
| Queue wait | 0 s | 2 s after phase 1 ended |
| Environment ready | 20 s | 4 s |
| Steps | 23: smooth 1, function 1, generate 11, generate_test 4, merge 2, merge_test 4 | 11: train 1, predict 5, merge predictions 5 |
| Wall time (PBS) | **30 min 51 s** | **31 min 38 s** |
| CPU time (PBS) | 7 h 11 min 36 s | 38 min 22 s |
| Peak memory (PBS) | 5.9 GB of 32 | 3.4 GB of 40 |
| Exit | 0, "23 of 23 steps (100%) done" | 0, "11 of 11 steps (100%) done" |
| GPU | | NVIDIA **RTX A5000** (14 Dec: RTX 6000 Ada; a later job got an RTX 3090: the gpu queue mixes types) |

Per step, from Snakemake's own log (`scripts/smk_log_times.py`):

| Step | Wall time |
|---|---|
| smoothing (16 cores) | 1,627 s = 27.1 min |
| functions | 1 s |
| each generation piece of 1,700 histograms (8 workers; 2 pieces at a time) | 19-26 s; all 15 pieces + 6 merges: 3 min 11 s |
| merge of the training set (10 pieces) | 14 s |
| training | 1,879 s = 31.3 min (500 epochs, ~3.7 s per epoch) |
| prediction (4 test sets of 1,410-1,430 + the 282 smoothed MC shapes) | 6-11 s each, run in parallel: 12 s |
| merge of predictions over networks | 0-1 s each |

## 5. Checks [VERIFIED BY RUNNING]

### 5a. Workflow complete
Both phases exit 0 with 100% of steps done. A dry run over the whole chain afterwards says
**"Nothing to be done (all requested files are present and up to date)"**, with all 34 outputs "ok, no update".

### 5b. Sets: histograms, share with signal, MC share

| Set | Snakemake | 13-14 Dec scripts |
|---|---|---|
| training | **17,000**, 50.2% with signal, 66.35% MC | 14,840, 49.8%, 66.27% |
| validation | **1,700**, 51.1% with signal, 66.35% MC | 1,696, 47.8%, 66.27% |
| test, MC-only, with signal | **1,410**, 100%, 100% MC | (14 Dec: mixed sets) 1,696, 100%, 66.27% |
| test, MC-only, no signal | **1,410**, 0% | 1,696, 0%, 66.27% |
| test, functions-only, with signal | **1,430**, 100%, 0% MC | |
| test, functions-only, no signal | **1,430**, 0% | |

Why the counts differ from the requested 15,000 / 1,500:
- `generate.py` makes a whole number of copies of every input shape.
  - The workflow generates in pieces of 1,500. With 425 shapes (282 MC + 143 functions), round(1,500/425) = 4 copies
    → 1,700 per piece → 17,000 for training (+13% over 15,000).
  - The 13 Dec script generated 15,000 in one go → 35 copies of 424 shapes = 14,840.
  - At full size (pieces of 60,000) the rounding is below 0.2% [ESTIMATE].
- The workflow's **test sets are split by source** (MC-only, functions-only), unlike our 14 Dec mixed test sets. That
  is the group's design. The MC test sets have 5 × 282 = 1,410, the function sets 10 × 143 = 1,430.

The MC share is 66.35% (D1: ~2/3) and the signal shares are 50% within statistics.

### 5c. Smoothing: 282 of 331 accepted, not 281. BumpNet's smoothing is not exactly repeatable

- **Accepted 282, rejected 49** (13 Dec: 281 / 50). The 50 rejected on 13 Dec minus one: the histogram whose GPR fit
  crashed on 13 Dec (`mass_m0j0j1_cat_0ex_1mx_3jx_0bx`, numpy LinAlgError) **fitted without error today** (GPR).
- Same input, same code, same driver, same environment, yet of the 281 histograms accepted both times:
  - **108 smoothed shapes are bit-identical**;
  - **133 differ** by a median 0.6% at most per histogram (90% of them ≤1.7%, worst 5.1%);
  - **40 keep a different number of bins**;
  - all differences are in GPR fits; the polynomial and Gaussian fits are identical, and the fit method chosen is the
    same for all 281.
- **Cause, from the code:** the GPR fit seeds its Python random numbers (seed 42), but it also draws samples in **R**
  (`rtmvnorm`, truncated multivariate normal, through rpy2), and **R's random generator is never seeded**. So every run
  draws different samples. The 13 Dec crash was a matter of chance.
- **This is not caused by Snakemake** (it only runs the same command). It is a fifth point for Ilan, together with the
  four in the 13 Dec report.
- The function shapes then also differ slightly, because `function.py` scales its shapes to the smoothed MC. Run on the
  13 Dec smoothing, `function.py` reproduces the 13 Dec functions **bit-identically**, so the function step itself is
  repeatable.

### 5d. Training

| | Snakemake (14 Dec, evening) | 14 Dec script (morning) |
|---|---|---|
| Ended by | **the 500-epoch limit** ("`max_epochs=500` reached") | early stopping after epoch 494 |
| Best validation loss | **0.262** (epoch 456) | 0.281 (epoch 444) |
| Validation loss at the end | 0.262 | 0.282 |
| Training loss at the best epoch | 0.229 | 0.245 |

**The check "the training reaches early stopping" is not met.** The validation loss was still improving slightly
(last improvement at epoch 456, 44 epochs before the limit, and patience is 50). So the run ended at the limit of 500
epochs, which is itself the full-run setting. On 14 Dec, early stopping also came only 6 epochs before the limit. Both
runs used the complete 500-epoch schedule (the cosine learning rate reaches its minimum at epoch 500).

The best loss is lower than on 14 Dec. Expected contributors: 15% more training histograms (17,000 vs 14,840), a
different seed (the workflow's 152430741 vs 42), and slightly different smoothed shapes. They are not separated here.
The curves agree closely (`figures/loss_curve_snakemake_vs_20261214_final.png`):

![loss curves](figures/loss_curve_snakemake_vs_20261214_final.png)

The model folder again has many empty folders: **190 entries, 175 of them empty** (14 Dec: 154). This is the `/` in
BumpNet's checkpoint name (GPU_TIMING C5).

### 5e. Indicative numbers: INDICATIVE ONLY, NOT A PERFORMANCE RESULT

These come from one network trained on a 1% sample, tested on sets made from the same shapes; same definitions as
GPU_TIMING_20261214.md C6 (max Z per histogram, first 10% of bins ignored). To compare like with like, the
Snakemake-trained network was also run on the **14 Dec test sets** (an extra prediction outside the workflow, 14 s).

| Test set | Signal sets: predicted − true max Z: median; central 68% (half-width); std; central 95% | Background sets: predicted max Z > 5 |
|---|---|---|
| **14 Dec test sets (1,696 each), 14 Dec network** (= C6) | −0.09; −0.68 to +0.43 (0.55); 0.80; −1.52 to +1.18 | 0.06% (1 of 1,696) |
| **14 Dec test sets, Snakemake network** | −0.07; −0.60 to +0.42 (0.51); 0.81; −1.46 to +1.13 | 0.06% (1 of 1,696) |
| workflow test sets, MC-only (1,410) | −0.04; −0.57 to +0.43 (0.50); 0.56; −1.31 to +1.01 | 0.14% (2 of 1,410) |
| workflow test sets, functions-only (1,430) | −0.10; −0.67 to +0.43 (0.55); 0.92; −2.09 to +1.06 | 0.14% (2 of 1,430) |
| workflow test sets, MC + functions pooled (2,840) | −0.07; −0.61 to +0.43 (0.52); 0.77; −1.57 to +1.04 | 0.14% (4 of 2,840) |

In none of the background sets is the true max Z above 5. On identical test histograms the two networks give very
similar numbers. The ensemble merge with one network returns exactly that network's prediction (checked).

### 5f. Robustness

| Check | Result |
|---|---|
| **R1a** dry run of the whole chain, nothing changed | "Nothing to be done", all 34 outputs up to date |
| **R1b** real relaunch of both phases from wipp-ml2, nothing changed | both jobs: "Nothing to be done"; phase 1 job 15 s, phase 2 job 5 s (on another GPU type, i.e. a different run copy of the config: still no rerun) |
| **R2a** deleted one generated output (`run/generated/test/functions/percent_with_signal_0.0/seed_290228749`: 8 data files + Snakemake's marker) and ran again | **"Nothing to be done".** Snakemake 9 does not regenerate an intermediate output that nothing needs: the merged test set built from it, and everything after it, were still present and up to date. |
| **R2b** same output, forced (`-R <that folder>`), through the normal launch | **exactly that step and the steps after it, 4 in total**: phase 1 redid that generation (1) and its merge (1); phase 2 redid that prediction (1) and its ensemble merge (1). Nothing else ran (no training; other sets untouched). Phase 1 job 29 s, phase 2 job 20 s. |
| R2b, contents | the regenerated test set is **bit-identical** to before (same seed). The redone prediction differs from the earlier one by at most **2.3 × 10⁻⁵ in Z** (mean 8 × 10⁻⁷); repeated twice on one node it is bit-identical. So this is floating-point rounding on different nodes. Derived numbers are unchanged (2 of 1,430 above 5; median max Z 2.3649). |
| **R3** (dry run) forcing one *training* piece | would redo 13 steps: that piece, the training merge, **the training**, 5 predictions, 5 prediction merges |

What this means in practice:
- A rerun after any failure redoes only what is missing.
- The per-piece generation folders can be deleted after merging without causing any rerun (useful for the file count).
- To redo a step and everything after it, force it with `-R`.
- Snakemake does **not** notice edits inside Part 2 of the config (BumpNet settings such as a learning rate). The
  rule commands are unchanged text, and R1b shows that even a different config file triggered nothing. After such an
  edit, force the affected steps with `-R` or use a new output folder.

## 6. Time compared with our scripts [VERIFIED]

| | Scripts (13-14 Dec) | Snakemake (14 Dec) |
|---|---|---|
| Smoothing | 26 min 44 s wall, 6.80 CPU-h (16 cores) | 27 min 7 s wall; 6.52 CPU-h summed over histograms (16 cores) |
| Functions | 1.4 s | 1 s |
| Generation | 19,928 histograms (14,840 + 1,696 + 2 × 1,696) in 3 separate runs: 5 min 11 s wall, 0.45 CPU-h | 24,380 histograms in 15 pieces + 6 merges: 3 min 11 s wall; ~0.7 CPU-h (phase total minus smoothing; approximate) |
| CPU job(s) in total | 3 jobs, submitted by hand | 1 job: 30 min 51 s wall, 7.19 CPU-h (all of the above) |
| Training | 25 min 18 s, 494 epochs, 3.0 s/epoch (RTX 6000 Ada, 14,840 histograms) | 31 min 19 s, 500 epochs, 3.7 s/epoch (RTX A5000, 17,000 histograms); not a like-for-like timing: other GPU type, 15% more data |
| Prediction | 8 s (2 sets) | 12 s wall (5 predictions in parallel) |
| GPU job | 25 min 56 s wall (incl. 1 min benchmark), 31.5 min CPU | 31 min 38 s wall, 38.4 min CPU |
| Snakemake's own overhead | none | environment 20 s / 4 s per phase; DAG built in seconds; a rerun with nothing to do: 15 s / 5 s jobs |
| Human steps | 4 submissions on 2 days, checking in between | 1 command; 62.5 min from submission to the last output |

So Snakemake costs no measurable extra time. The computing is the same programs on the same resources.

## 7. Files [VERIFIED] (`lfs quota`, column 6)

| | Files in `/storage/agrp/berkom` |
|---|---|
| Before (17:22) | **133,715** |
| After everything (18:51) | **134,433** (+718; the other session's job 5794244 was running and adding files too) |
| Highest seen | 134,433, well below the 136,000 STOP line; each phase job also checks the count before starting |

Our test folder: **634 entries, 661 MB**:

| Part | Entries |
|---|---|
| `run/` (all data, model, predictions) | 516 |
| of which the model folder | 190 (175 empty checkpoint folders) |
| of which `.snakemake_timestamp` markers (one per folder output) | 33 |
| **`.snakemake/`** (Snakemake's bookkeeping) | **52** (34 metadata files, 8 run logs, 10 folders) |
| `logs/` | 28 |
| `env/` (the add-on) | 2 |
| `ours/` (scripts, config, workflow) | 17 |
| layout tests, results, extra prediction | 18 |

**Snakemake's own bookkeeping: 85 entries in total** (52 + 33 markers), for 34 steps and 8 Snakemake runs. Per step
it adds about 1 metadata file + 1 marker, plus 1 log per run.

Disk note: the GPU job's PBS log is **54 MB**, almost all training progress bars.

## 8. Recommendation

**Yes: use Snakemake for the full run**, with this two-phase layout. The reasons:

- It is the group's own workflow, with only 4 documented changes.
- Same results and cost as our scripts.
- No manual steps between jobs.
- A failed or killed job is resumed by launching again (verified that only missing work is redone; training also
  resumes from `last.ckpt`, verified on 14 Dec).
- Nothing keeps running on shared machines.

**Full-run settings** (a copy of the config with these changes; everything else as tested):

| Key | Value |
|---|---|
| `directory` | a NEW dated folder, e.g. `.../work/full_<date>/run`. The job scripts' working folder `T` points to the test folder and must point to the new folder too. |
| `train_size` | 3,000,000 |
| `n_parallel` | 50 → 50 training pieces of 60,000; validation 5 pieces (300,000); each of the 4 test sets 5 pieces (300,000) |
| `n_BN` | 1 (ensemble size 1) |
| `train_percent_with_signal`, `function.number_of_samples`, signals, training block | unchanged (0.5; 141; Gaussian 1-bin, Z 3-10; full-run training settings, 500 epochs, patience 50) |
| Expected counts [ESTIMATE, if smoothing again accepts 282] | training 50 × 141 copies × 425 shapes = 2,996,250; validation 299,625; test MC 5 × 213 × 282 = 300,330; test functions 5 × 420 × 143 = 300,300 |
| **Phase 1 job** (queue N) [ESTIMATE] | 4.5 M histograms ≈ 110 CPU-h of generation (13 Dec rate, 88 CPU-s per 1,000; matches today's ~0.7 CPU-h for 24,380) + 27 min smoothing. Recommended: **32 cores** (`--cores 32`, 4 pieces at a time), **64 GB** (merging 3 M histograms holds them all in memory, ~12 GB of data plus copies), walltime **24 h** (longE); expected ~4 h. |
| **Phase 2 job** (queue gpu, from wipp-ml2) | 1 GPU, 8 cores, **`mem=64gb`, walltime 72 h** (as requested). Training ~0.5-1 day per network on an RTX 6000 Ada (GPU_TIMING D) [ESTIMATE]; on an RTX A5000 ~25% slower by today's epoch time [ESTIMATE], still well inside 72 h. Prediction of 4 × 300 k + smoothed MC runs on the CPU (BumpNet's `predict.py`): ~1 h [ESTIMATE from 2.4 ms per histogram]. |
| Launch | `bash launch_wipp.sh 24:00:00 72:00:00 64gb` on wipp-ml2, after changing phase 1's request to 32 cores / 64 GB (or making them arguments). |

Before the full run:
1. **File budget [ESTIMATE].** The full run adds about 75 generation pieces × 9 + 6 merged sets × 9 + ~200-550 model
   entries (empty checkpoint folders) + ~50 prediction files + ~150 Snakemake bookkeeping ≈ **1,150-1,500 entries**.
   From today's 134,433 that is ~135,600-135,950, close to the 136,000 STOP line (and the other job adds files).
   Options, each needing Matan's OK as a deletion:
   - delete this test's `run/` folder (516 entries) once the report is accepted;
   - delete the full run's per-piece generation folders after merging (verified today: Snakemake does not redo them).
2. **Progress-bar log:** the GPU job's log would grow to several hundred MB at full size [ESTIMATE: 54 MB × ~14× more
   batches per epoch]. Filter the progress lines out in `job_smk_phase2_gpu.sh`, as our 14 Dec job script did (`stamp`).
   That is a small change, not yet tested.
3. Decisions still open from 13 Dec (`REPORT.md` §6: size 3 M, D1, 50% signal, the high-mass tails). Unchanged by this test.

**Points for Ilan** (his code, not changed by us): the four from 13 Dec (GPR crash not caught in `smooth.py`,
`bin_content_bsm` plot error for ROOT input, equal-length-input `np.log` error, `verbose=` vs new PyTorch), plus:
5. the R sampler in the GPR smoothing is not seeded, so smoothing is not repeatable;
6. `analysis.smk` reads `BumpNet/configs/analysis.yaml` and `snakemake.yaml` by relative path, so it cannot take
   another config without editing the workflow (e.g. a `bn_config` key, as in our copy);
7. the checkpoint name with `/` leaves one empty folder per improvement (14 Dec).

## 9. Files in this folder

- `REPORT.md` (this file), `HOWTO_snakemake_on_WIPP.md` (draft for review)
- `workflow/analysis_wipp.smk`: our copy of `analysis.smk` (4 changes, listed in its header)
- `configs/cms_snakemake_1pct.yaml`: the one config file of the test
- `scripts/`:
  - `build_snakemake_addon.sh`, `smk_env.sh`: installation and environment
  - `launch_wipp.sh`, `job_smk_phase1_cpu.sh`, `job_smk_phase2_gpu.sh`: run
  - `job_smk_check.sh`: dry run / status
  - `smooth_snakemake.py`: front end of our smoothing driver
  - `job_smk_results.sh`, `check_results_smk.py`, `smk_log_times.py`, `plot_loss_smk.py`, `job_predict_repeat_check.sh`: checks
  - `layout_test_parent.sh`, `layout_test_child.sh`: layout tests T1/T2
- `figures/loss_curve_snakemake_vs_20261214_final.png`
- `results/check_results_20261214.json`: all numbers of section 5, as computed
- Not in git (on the cluster in `work/snakemake_test_20261214/`): generated data, model and checkpoints, predictions,
  `.snakemake/`, logs, the add-on file.
