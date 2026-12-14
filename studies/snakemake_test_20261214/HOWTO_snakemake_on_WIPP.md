# How to run the BumpNet chain with Snakemake on WIPP

**DRAFT for Matan's review, 14 Dec 2026. Not sent to anyone.**

For group members who know the WIPP cluster (PBS queues, `/storage`, wipp-ml2) but have not used Snakemake.
Everything here was tested on 14 Dec 2026 with BumpNet's own workflow (`snakemake/workflow/analysis.smk`) at 1% of the
full size: smoothing, analytic functions, generation, merging, training of one network, prediction. Details and
measurements are in `REPORT.md` in the same folder.

---

## 1. What Snakemake does for you

BumpNet's chain is a list of steps (Snakemake calls them *rules*). Each step reads some folders and writes one new
folder: smooth → functions → generate (many pieces) → merge → train → predict → merge the networks' predictions.
`analysis.smk` writes this list down once. You then ask Snakemake for the final outputs you want, and it:

- works out which steps are needed and in which order;
- **skips every step whose output already exists and is up to date**: if a job dies, you simply start it again and it
  continues where it stopped;
- redoes only what a change affects: when an input is newer than an output, it redoes that step and the steps after it,
  nothing else (to force a step: section 9);
- keeps its own bookkeeping in a hidden folder `.snakemake/` in the working directory.

You never call `smooth.py`, `generate.py`, `train.py`, ... by hand: Snakemake writes those commands for you
(it prints each one).

## 2. The setup on WIPP in one picture

```
 your Mac ──ssh (jump host)──► wipp-ml2 ──► bash launch_wipp.sh  (2 x qsub, returns at once, nothing keeps running)
                                               │
              ┌────────────────────────────────┴──────────────────────────────────┐
              ▼                                                                   ▼
  PHASE 1: queue N job (16 cores)                         PHASE 2: queue gpu job (1 GPU, 8 cores)
  Snakemake runs INSIDE the job:                          starts only if phase 1 succeeded (afterok)
  smooth, functions, generate, merge                      Snakemake runs INSIDE the job:
  (LCG_110_cuda + BumpNet add-on)                         train, predict, merge predictions
                                                          (shared 'common' env, PyTorch 2.6)
```

**Why this layout** (each point tested on 14 Dec):

| Question | Answer |
|---|---|
| Can a PBS job submit other PBS jobs? | **No.** `qsub` on a compute node fails: `cannot connect to server pbs (errno=15008)`. So Snakemake cannot run in a job and send each step out as its own job. |
| Can wipp-ml2 submit to queue N? | **Yes** (a test job ran normally). So both phases can be submitted from wipp-ml2 in one go. |
| Where can GPU jobs be submitted from? | Only wipp-ml2 (group rule). wipp-ml2 accepts logins only from your Mac through the jump host, not from the login node. |
| Why not leave Snakemake running on wipp-ml2 and let it submit every step as a separate job? | That is Snakemake's usual cluster mode (it needs the `cluster-generic` executor plugin, which is in our add-on). But the controller must stay alive for the whole run (hours to days) on a shared machine. We did not do this. See section 10. |

So Snakemake runs **inside** two ordinary PBS jobs and uses the cores of that job. The second job waits for the first
through PBS (`-W depend=afterok:<job id>`), so nobody has to watch it.

## 3. One-time installation (already done; repeat only for a new Snakemake version)

Snakemake is **not** in the shared `common` env and **not** in LCG_110_cuda. We do not create conda environments on
`/storage` (file count) and never install into `$HOME`. Instead Snakemake lives in **one packed file**, unpacked into
the job's local scratch (`$TMPDIR`) at the start of each job and deleted at its end:

- file: `/storage/agrp/berkom/bumpnet/work/snakemake_test_20261214/env/snakemake_addon_py313_py311.tar.gz` (40 MB, 1 file)
- contents: Snakemake 9.27.2 + `snakemake-executor-plugin-cluster-generic` 1.0.9, built twice, for LCG's Python 3.13 (`addon/py313`)
  and for `common`'s Python 3.11 (`addon/py311`); only the packages each environment lacks.
- built with `scripts/build_snakemake_addon.sh` on the login node, in `/tmp` (deleted afterwards):
  ```
  bash build_snakemake_addon.sh /storage/.../env/snakemake_addon_<date>.tar.gz
  ```
  It takes ~1 minute and needs internet (pip), which the login node has.

The environment for each job is set by `scripts/smk_env.sh cpu|gpu` (sourced by the job scripts; it also redirects
`$HOME` and all caches to the job's scratch, so nothing is written to your home).

## 4. Files you need (our folder `ours/` on the cluster = `studies/snakemake_test_20261214/` in git)

| File | What it is |
|---|---|
| `workflow/analysis_wipp.smk` | **our copy** of BumpNet's `analysis.smk`. Same rules, same seeds, same layout. Only these changes: settings come from our config file; absolute path to the BumpNet code; smoothing uses our crash-tolerant driver. The header lists every change. |
| `configs/cms_snakemake_1pct.yaml` | **the only config file.** Part 1: workflow settings (output folder, sizes, number of networks). Part 2: BumpNet settings (copy of `analysis.yaml` with our D1 function count etc.). |
| `scripts/launch_wipp.sh` | run on wipp-ml2: submits phase 1 and phase 2. |
| `scripts/job_smk_phase1_cpu.sh`, `job_smk_phase2_gpu.sh` | the two job scripts. |
| `scripts/job_smk_check.sh` | a dry run ("what would Snakemake do?"), as a small queue-N job. |
| `scripts/smk_env.sh`, `smooth_snakemake.py` | environment, smoothing front end. |

The BumpNet code itself is used read-only from `/storage/agrp/berkom/bumpnet/BumpNet-main`.

## 5. Configure a run

Edit (a copy of) `configs/cms_snakemake_1pct.yaml`. The keys you normally touch:

| Key | 1% test | Full run | Meaning |
|---|---|---|---|
| `directory` | `.../snakemake_test_20261214/run` | a NEW folder | where all outputs go |
| `train_size` | 15,000 | 3,000,000 | training histograms requested |
| `n_parallel` | 10 | 50 | number of generation pieces. Each makes `train_size/n_parallel`; validation and each test set get `n_parallel/10` pieces |
| `n_BN` | 1 | 1 (later 5) | number of networks (ensemble size) |
| `train_percent_with_signal` | 0.5 | 0.5 | share of training/validation histograms with a signal |
| `bn_config` | path of this same file | same | the BumpNet scripts read Part 2 of this file |
| `function.number_of_samples` | 141 | 141 | number of analytic shapes (D1: ~1/3 of all shapes) |
| `generate.pool` | 8 | 8 | worker processes per generation piece |

**Note:** `generate.py` makes a whole number of copies of every input shape, so it rounds: with 425 shapes and
1,500 requested per piece it makes 4 × 425 = 1,700. At full size the rounding is negligible.

In the job scripts, the start-of-job file-count guard (`FILE_LIMIT`) and the resources in `launch_wipp.sh` (walltime,
memory) are the other things to adapt.

## 6. Launch

```
# on your Mac:
ssh -J sshproxy@wipp-jump.weizmann.ac.il berkom@wipp-ml2.weizmann.ac.il
# on wipp-ml2:
bash /storage/agrp/berkom/bumpnet/work/snakemake_test_20261214/ours/scripts/launch_wipp.sh 03:00:00 02:00:00 40gb
#      arguments: phase-1 walltime, phase-2 walltime, phase-2 memory
exit
```

It prints the two job ids and returns. Nothing is left running on wipp-ml2 except, possibly, a small background
helper of PBS's `qsub` (see pitfalls).

**Before a big run, do a dry run first** (it only prints the plan; from the login node is fine):
```
qsub -q N -l select=1:ncpus=1:mem=4gb -l walltime=00:30:00 -l io=25 -m n -j oe -o <logfile> ours/scripts/job_smk_check.sh
```
The log shows a table "Job stats" (how many steps of each kind will run) and for every step the reason
("Missing output files", "Input files updated by another job", ...). A finished run shows `Nothing to be done`.

## 7. Watch it

- `qstat -u $USER`: phase 2 shows `H` (held) until phase 1 has finished successfully.
- PBS writes each job's log (`logs/smk_p1_cpu_<time>.log`, ...) only **when the job ends**.
- Live progress is in Snakemake's own log: `ls -t <working dir>/.snakemake/log/` → newest file. It shows each step
  with a time stamp, and lines like `12 of 23 steps (52%) done`.
- `scripts/smk_log_times.py <log>` turns a Snakemake log into a table of wall times per step.

## 8. After a failure: resume

Just **launch again**. Snakemake skips everything that is finished and redoes the rest:
- the job scripts use `--rerun-incomplete`: a step that was cut off in the middle is started again from scratch
  (its half-written output is removed first);
- **training** additionally continues from its last checkpoint: BumpNet's `train.py` resumes from `last.ckpt` in the
  model folder (Snakemake only removes `best_model.ckpt`, the declared output). The rule also has `retries: 3`;
- if a job was **killed** (walltime, node failure), Snakemake may have left a lock. The next start then fails with
  `LockException ... Directory cannot be locked`. Make sure no other Snakemake runs in that folder, then unlock once
  (Snakemake's standard command; **not needed and so not tested in our test**):
  ```
  # in a small queue-N job with the environment of smk_env.sh cpu, in the working directory:
  python -m snakemake -s ours/workflow/analysis_wipp.smk --configfile ours/configs/<config>.yaml --unlock
  ```
- if phase 1 failed, phase 2 cannot start (its `afterok` condition can no longer be met; PBS should delete it, but we
  did not test this): check with `qstat -u $USER`, delete it with `qdel <id>` if it is still there, and launch both again.

## 9. Changing something and redoing part of the chain

- Snakemake decides from the **files**: a missing output, an input newer than the output, or a changed rule command or
  parameter. **It does not notice changes inside the BumpNet config file** (Part 2: e.g. a new learning rate):
  the commands stay the same text, so Snakemake thinks everything is up to date. After such a change, either use a new
  `directory`, or force the affected step and everything after it, e.g. `-R train` (add to `SMK_EXTRA`).
- **Deleting an intermediate output does NOT make Snakemake redo anything** as long as the outputs built from it are
  still there and up to date (tested: we deleted one generated test set; Snakemake said "Nothing to be done"). Handy:
  the per-piece generation folders can be removed after merging to save files and disk.
- **To redo a step and everything after it, force it with `-R`** (`--forcerun`) and the output folder or the rule name.
  Tested: forcing that test set redid exactly 4 steps (its generation, its merge, its prediction, the merge of
  predictions) and nothing else; it did not retrain. From wipp-ml2:
  ```
  P1_EXTRA="-R <full path of the output folder>" bash .../launch_wipp.sh 00:30:00 00:30:00 40gb
  ```
  (phase 1 redoes the CPU part; phase 2 sees newer inputs and redoes what depends on them.)
- To see what a change would redo without running anything: dry run with `SMK_EXTRA="-R <output or rule>"`
  (`qsub -v SMK_EXTRA="..." ... job_smk_check.sh`). Tested: forcing one training piece would redo 13 steps, including
  the training.

## 10. Pitfalls we found

1. **`qsub` from inside a job does not work** on WIPP, so Snakemake's normal "submit every step as a job" mode needs
   a controller on wipp-ml2 (or the login node, for CPU only) for the whole run. We use "Snakemake inside the job" instead.
2. **`analysis.smk` reads `BumpNet/configs/analysis.yaml` and `BumpNet/configs/snakemake.yaml` by relative paths**:
   it only works when started from the folder that contains `BumpNet/`, and with Ilan's settings. Our copy takes both
   from our config file.
3. **BumpNet's `smooth.py` stops the whole run if one histogram's fit fails** (it did on 13 Dec, after 64 min, saving
   nothing); our driver records such a histogram as rejected instead.
4. **The smoothing is not exactly repeatable**: the GPR fit draws random samples in R (`rtmvnorm`) without a fixed R
   seed. Running the same smoothing twice gives slightly different shapes; on 14 Dec the histogram that crashed on
   13 Dec fitted fine (282 accepted instead of 281). Do not expect bit-identical training data from a rerun of smoothing.
5. **Two Python environments**: smoothing needs ROOT and R (LCG_110_cuda + our add-on); training needs PyTorch 2.6 from
   `common` (LCG's PyTorch 2.11 rejects BumpNet's `verbose=` option for the learning-rate scheduler). Hence two phases
   with two environments.
6. **The add-on must not shadow the environment's own packages**: pip put newer `pydantic`/`wrapt`/... into the
   Python 3.11 part; first on `PYTHONPATH` they would also change what the training imports. They are left out.
7. **GPU choice**: BumpNet's `train.py` sets `CUDA_VISIBLE_DEVICES` from its config (`'0'` by default), which can point
   to another job's GPU. The phase-2 job writes a run copy of the config with the GPU that PBS assigned.
8. **`set -u` in job scripts** breaks `source` of the LCG/conda setup scripts (they read unset variables) and the job
   dies silently; switch it off around the setup (`set +u ... set -u`).
9. **Loading from CVMFS can be slow**: importing Snakemake from LCG on the login node took ~4 minutes once (cold cache);
   in jobs the environment was ready in 20-60 s.
10. **`qsub` may leave a background helper process** (`qsub ...` with parent 1) on the machine you submitted from
    (seen on wipp-ml2); it ended by itself after being idle. If you must leave nothing behind, check with
    `ps -u $USER` and stop it: `kill <pid>` (your own process only).
11. **Queues need `-l io=...`** (N and gpu), and N jobs must have `-m n` (no mail). Both are in the scripts.
12. **Files**: every Snakemake run adds one log file in `.snakemake/log/`; each step adds a small metadata file, and
    every folder output gets a hidden `.snakemake_timestamp` file (1% test: 85 bookkeeping entries for 34 steps).
    BumpNet's checkpoint name contains a `/` and leaves one empty folder per improvement of the best loss (175 in the
    1% test). Count files before a big run.
13. **`-R` (force) takes several values**: written before the target list it swallows the targets, and Snakemake then
    runs the workflow's default `rule all`, which includes BumpNet's plotting (hundreds of plot files). Our scripts put
    extra options after the targets.
14. **The gpu queue mixes GPU types** (we got RTX 6000 Ada, RTX A5000 and RTX 3090 on 14 Dec), so training times vary.
15. **Training progress bars make big logs**: 54 MB for the 1% training; much more at full size. Filter them out for
    long runs.
16. **The default target `all` includes plots** (`plot_generated`, `validate_mergeBN_generated`, `plot_raw`): with
    `n_examples: 100` they write hundreds of PNG files. Our jobs ask for the prediction outputs only.

## 11. Full-size run: what changes

See `REPORT.md` section "Recommendation". In short: new `directory`; `train_size: 3000000`, `n_parallel: 50`,
`n_BN: 1`; phase 1 with more memory for merging 3 M histograms; phase 2 with `mem=64gb` and walltime 72 h.
