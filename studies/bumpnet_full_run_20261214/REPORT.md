# First full BumpNet training on CMS, set up like Maryna's: 14-15 Dec 2026

**Shape combination: AVAILABLE in our copy of BumpNet, and switched on** with Maryna's values for training, validation
and the two test sets made from training shapes (section 1a). Nothing had to be implemented.

**Status at the time of writing (15 Dec, 00:05):** the three chained jobs are submitted from wipp-ml2.
- **Job 1** (5797326): data, running.
- **Job 2** (5797327): checks, held until job 1 succeeds.
- **Job 3** (5797328): GPU training + prediction, held until job 2 succeeds.

They were not waited for. Every number is labelled **[VERIFIED]** (verified by running or by reading the code, today)
or **[ESTIMATE]**. Ilan's BumpNet code was not changed and is not in this repository. Only our scripts, config,
workflow copy, name lists and small result files are committed. Cluster folder: `/storage/agrp/berkom/bumpnet/work/full_20261214/`
(`ours/` = this folder's scripts/configs/workflow/lists, `run/` = data, `logs/`, `results/`).

**How to check tomorrow** (from the Mac):
```
ssh wipp-home 'export PATH=/opt/pbs/bin:$PATH; for j in 5797326 5797327 5797328; do qstat -xf $j | grep -E "Job_Name|job_state|Exit_status|resources_used.walltime|stime|mtime" | tr -s " "; echo; done; head -1 /storage/agrp/berkom/bumpnet/work/full_20261214/run/checks/checks_result.txt; grep FAIL /storage/agrp/berkom/bumpnet/work/full_20261214/run/checks/checks_result.txt'
```
- `job_state = F` means finished. `Exit_status = 0` means success.
- The checks line must say **"ALL PASSED: training may start"**.
- Full check results: `run/checks/checks_result.txt`.
- Live progress, even while a job runs: `logs/phase1_full_snakemake_5797326.log` (job 1) and `logs/phase2_snakemake_5797328.log` (job 3).
- Training curve: `run/BumpNetModel_152430741/` (BumpNet's `metrics.csv`).

---

## 1. Step 0: code checks [VERIFIED BY READING THE CODE]

Our copy of BumpNet: `/storage/agrp/berkom/bumpnet/BumpNet-main` (cluster) = `~/Research/BumpNet/BumpNet-main` (Mac):
`generate.py`, `analysis.smk`, `smooth.py`, `predict.py` have identical md5 sums on both. Not modified, not committed.

### 1a. Shape combination: AVAILABLE

`sample_generation/generate.py` has a `shape_combination` block with exactly the 8 keys asked for (`enabled, fraction,
weight_range, max_length_ratio, min_range_fraction, min_background, min_first_last_drop, max_attempts`), function
`_combine_shapes()`, and a command-line switch `--shape_combination`. BumpNet's own workflow (`analysis.smk`) passes
that switch to the training/validation generation only. Its `configs/analysis.yaml` has the block with Maryna's
values and `enabled: false`.

**Length of the combined shape C: it stops at B's length.** C keeps B's binning and B's number of bins `n`. Only the
first `n` bins of A are used; A's tail beyond `n` is dropped:

    C = w · B + (1 − w) · A[:n] · ΣB / ΣA[:n]

So C has the same total as B, and there is no edge or step where B ends. This is exactly the method as Maryna's group
describes it. The checks job (job 2) also verifies it in the data: every combined histogram has its source shape's
length. Because C cannot run past B, the step plots were not needed. That is the condition in the task.

What each setting does (in the code's order of use):

| Key | Maryna's value | What it does |
|---|---|---|
| `enabled` | true | Switches combination on. In our config the block says `false`: the workflow switches it on per set (see 3). |
| `fraction` | 0.5 | Each background copy is picked for combination with probability 0.5. It is a random draw per copy, so about half of the copies are picked. Every copy (B) of every shape gets its own partner and its own w. |
| `weight_range` | [0.0, 0.6] | w is drawn uniformly in [0, 0.6]: C is 0-60% B and 40-100% the rescaled head of A. |
| `max_length_ratio` | 2.0 | A must have at least n bins and at most 2n bins. This keeps A's first n bins from being a flat plateau. |
| `min_range_fraction` | 0.7 | C must fall over at least 70% of B's range in log scale: ln(C₁/Cₙ) ≥ 0.7 · ln(B₁/Bₙ). Otherwise it is redrawn. |
| `min_background` | 1.0 | Every bin of C must be ≥ 1 event, or it is redrawn. |
| `min_first_last_drop` | 10 | C's first bin must exceed its last by ≥ 10 events (the smoothing's flatness cut), or it is redrawn. |
| `max_attempts` | 20 | Number of (A, w) draws tried per picked copy. After 20 failures the copy stays nominal (B unchanged). |

Further rules in the code:
- **Strictly falling shapes only.** Only shapes falling bin by bin take part, as B or as A. C must also be strictly falling.
  On the 13 Dec smoothing, 279 of 281 CMS shapes and all 143 functions are strictly falling [VERIFIED].
- **A is never B itself.** A must have a different base name from B.
- **A comes only from the generation's own input folders** (`--input_paths`). This is the basis of the hold-out guarantee (section 5).
- **Random draws.** The combination draws use their own random generator, seeded with the piece seed + 104729.
- **Recorded in each piece's output.** Each generated piece records partner and w (`shape_partner.npy`, `shape_weight.npy`).
- **Not carried by merging.** BumpNet's `merge.py` does **not** carry these two files into the merged set. That is why our
  job 1 saves them in merged order before any piece is deleted (section 6).

**What can be combined in our run:** smoothed CMS MC and analytic functions only, as in Maryna's description. Partners
can be MC+MC, function+function or MC+function. We have no morphed shapes (no systematics morphing).

### 1b. Smoothing raw cuts

All four keys exist and are read by BumpNet's code (`utilities/data_loading.py: apply_histogram_cuts`, and
`smooth_utils/smoother.py` for the second use of `min_first_last_drop`). **Values: identical to what we used on 13 and
14 Dec** (we used the framework defaults, which are Maryna's values): `min_num_bins 25, min_total_events 100,
min_num_events 1.0, min_first_last_drop 10`. No difference.

One wording point (not a difference in values):
- **The tail cut is "more than 1 event", not "at least 1".** The code keeps each histogram up to its last bin with
  **more than** `min_num_events` events: `np.where(bin_content > 1.0)`, a strict ">". So a final bin with exactly 1.0
  event is cut. Our MC bins are weighted (non-integer), so this almost never matters.
- **We kept Maryna's value 1.0 and BumpNet's code as they are.** Maryna runs the same code, so we match her.

How each cut works:
- `min_num_bins` is applied twice: after the tail cut, and again after smoothing (bins above `min_background` = 1).
- `min_first_last_drop` is also applied twice: to the raw histogram and to the smoothed curve.
- `min_total_events` is applied to the kept range.
- Also active, unchanged: `skipped_bins: 0`, and the ATLAS name blacklist. The blacklist contains no CMS names, so it has no effect.
## 2. Settings compared with Maryna's

"Maryna" = the values given in the task as Maryna's (BumpNet co-author). "13-14 Dec" = our earlier test runs. Everything is
in one config file, `configs/cms_full_20261214.yaml`. Its header lists every change against BumpNet's `analysis.yaml`.

| Setting | Maryna | This run | 13-14 Dec tests | Note |
|---|---|---|---|---|
| raw cuts `min_num_bins / min_total_events / min_num_events / min_first_last_drop` | 25 / 100 / 1.0 / 10 | **same** | same | `min_num_events` cuts after the last bin with **more than** 1 event (code: `>`), see 1b |
| smoothing | (BumpNet `smooth.py`) | BumpNet's `smooth_histogram()` through our driver, **R seeded per histogram** | same driver, R not seeded | driver only catches a crashing fit and seeds R; fit code unchanged |
| injected signal | Gaussian, width 1.0 | **same** | same | |
| hypothesis signal | Gaussian, width 1.0 | **same** | same | |
| `seed` | 1 | **1** → 60 distinct piece seeds derived from it (`lists/generation_seeds.txt`) | 101/202/303/404 (scripts), 3 fixed seeds (Snakemake) | needed for 50+5+5 parallel pieces |
| `pool` | 40 | **40** (job 1 has 40 cores) | 8 | |
| `percent_with_signal` | 1.0 | **1.0** (training, validation; test sets 1.0 and 0.0) | 0.5 | **changed** from our tests |
| `inject_at_bin_center` | false | **false** | false | |
| `edge` | [0, 1] | **[0, 1]** | [0, 1] | |
| `z_range` | [1, 10] | **[1, 10]** | [3, 10] (= `analysis.yaml`) | **changed** from our tests and from `analysis.yaml` |
| `optimization_tolerance` | 0.0001 | **0.0001** | same | |
| `shape_combination` enabled / fraction / weight_range / max_length_ratio / min_range_fraction / min_background / min_first_last_drop / max_attempts | true / 0.5 / [0, 0.6] / 2.0 / 0.7 / 1.0 / 10 / 20 | **same values**; on for training, validation and test sets (1)-(2); off for the held-out test sets (3)-(4) | off | see "ambiguities" below |
| training size | 1,500,000 | **1,500,000** requested (30,000 per piece × 50) | 15,000 | `generate.py` rounds to whole copies per shape: ESTIMATE 1,497,300 |
| validation size | 150,000 (10%) | **150,000** requested (5 pieces) | 1,500 | ESTIMATE 149,730 |
| test sets | 4 × 150,000 | **4 × 150,000** requested | 1,500-1,700 | ESTIMATE 149,730 (training shapes), 150,150 (held-out) |
| background shapes | CMS MC + functions, ~2/3 : 1/3 | 212 CMS MC (training pool) + **110 functions** = 65.8% MC | 281-282 MC + 143 functions | function count: section 4 |
| hold-out | 25% of accepted MC, never in training | **70 of 282 held out** (seed 2026) | none | section 4 |
| training | analysis.yaml `train` block | **same**: Znet3, Anscombe, batch 1028, AdamW lr 1e-3, cosine to 1e-6, ≤ 500 epochs, early stopping patience 50 | same | `T_max` 500 written explicitly (= −1 at 500 epochs) |
| GPU / resources | – | 1 GPU (the one PBS assigns, passed to training), 8 cores, 64 GB, 72 h, io=25 | 40 GB, 1 h / 2 h | |

**Ambiguities and choices (flagged):**
1. **Combinations in the test sets.** BumpNet's workflow combines only training/validation. Its test sets stay nominal.
   You asked for the evaluation split by MC / function / combination, so **test sets (1)-(2), made from training
   shapes, are generated exactly like the training data, combinations included**. In them, about half the histograms
   are nominal MC or nominal functions, so the nominal-shape numbers are still available per category. **Held-out
   test sets (3)-(4) are nominal held-out MC only**, as you specified ("held-out MC shapes only").
2. **Validation uses the same 75% of shapes as training**, as asked. BumpNet's optional `split.py` would give validation
   other shapes. We do not use it.
3. **Functions take their dynamic range from the 212 training-pool shapes only.** `function.py` scales its shapes to the
   smoothed MC, so this keeps held-out information out of training. Our tests used all smoothed MC.
4. **The 4 test sets share their 5 piece seeds** (BumpNet's design). So the with-signal and no-signal sets of the same
   shapes have the same background picks and combinations, histogram by histogram. This does not bias the ROC/AUC, but
   the two sets are not statistically independent. Test seeds are distinct from all training/validation seeds.
5. **`min_num_events` is a strict ">"** (1b): we keep Maryna's value and BumpNet's code.

---

## 3. Repeatable smoothing: R seeded per histogram [VERIFIED BY RUNNING]

**Why it was needed.** BumpNet's GPR fit seeds its Python random numbers (seed 42). But it draws samples in R
(`rtmvnorm`, via rpy2), and R's generator is never seeded. So 13 Dec and 14 Dec gave 281 vs 282 accepted shapes.

**What we changed.** Our copy of the driver is `scripts/smooth_robust_seeded.py`. It differs from the 13 Dec
`smooth_robust.py` only in this:
- Right before each histogram's fit, the worker process calls R's `set.seed(s)`, where
  s = sha256(histogram name) mod (2³¹ − 2) + 1.
- So the result depends only on the histogram's name: not on the run, the number of workers, or which worker fits it.
- The seeds used are written next to the output (`lists/rseed_per_histogram_fullrun.txt`).
- BumpNet's code is untouched.

**Test** (job 5796313, `scripts/job_rseed_test.sh`):
- **Input:** the same 10 CMS histograms, all GPR fits (`lists/rseed_test_10_histograms.txt`).
- **Runs:** smoothed 4 times in node-local scratch:

| Comparison | Result |
|---|---|
| A (seeded, 10 workers) vs B (seeded, **3** workers) | **all 7 output files bit-identical (SHA-256); 10 of 10 smoothed shapes identical** |
| C vs D (both NOT seeded, the 13 Dec behaviour; control) | only 2 of 10 identical: 7 differ by up to 1.2% in some bin, 1 keeps a different number of bins (146 vs 147) |
| A vs C (information) | 2 of 10 identical |

So the seed works, and the test can see R's randomness. Results: `results/rseed_test/` (JSON with all hashes, filtered log).

## 4. Accepted shapes, hold-out and function count [VERIFIED BY RUNNING]

Pre-launch job 5796324 (`MODE=prep` of `scripts/job_full_phase1_cpu.sh`, 40 cores) ran the first two workflow steps:
- smoothing with the seeded driver: 13 min 24 s wall, 8.3 CPU-h;
- the new hold-out step.

Job 1 found both up to date and did not redo them (dry run: they are not in its plan).

**Smoothing: 282 of 331 accepted, 49 rejected** (`lists/accepted_rejected_fullrun.txt`):
- Rejected: 43 with fewer than 25 bins up to the last bin with more than 1 event; 4 with fewer than 25 bins above 1 event after smoothing; 2 too flat.
- These are the 281 accepted on 13 Dec plus `mass_m0j0j1_cat_0ex_1mx_3jx_0bx`, the histogram whose fit crashed on 13 Dec. This is the same set as 14 Dec.
- Fit methods: GPR 218, Gaussian form 33, polynomials 31.
- Kept range: 25-356 bins (median 107).
- 280 of 282 shapes are strictly falling. Only strictly falling shapes can take part in combinations.

**Hold-out** (`scripts/holdout_split.py`; numpy `default_rng(2026).permutation(282)`; the first round(0.25 × 282) = **70
are held out**, 24.8%):
- **Copied, not moved:** the shapes went into `run/holdout/heldout/NOSYS` (70) and `run/holdout/train_pool/NOSYS` (212). The smoothing output was only read.
- **Name lists, committed:** `lists/heldout_names.txt` and `lists/train_pool_names.txt`.
- **Checked before launch:** the run's folders contain exactly these lists (cmp).
- **Caveat:** a held-out histogram can share events with training histograms, e.g. another observable of the same final
  state. That is inherent to holding out histograms rather than events, as in the paper.

**Function count:**
- 2/3 MC : 1/3 functions with 212 training-pool MC shapes needs about 106 functions.
- `function.number_of_samples: 106`; `function.py` makes ceil(106/11) = 10 per function type × 11 types = **110 functions**.
- Mix before combination: **212 MC : 110 functions = 65.8% : 34.2%**. Measured in the rehearsal: 65.8% of the histograms come from an MC shape (section 5).
- Functions take their dynamic range from the 212 training-pool shapes only (workflow change 6).

## 5. Rehearsal at 2% size, before the launch [VERIFIED BY RUNNING]

Job 5797297 (`scripts/job_rehearsal_mini.sh`).
- **What ran:** the real workflow copy, config and scripts on the run's real smoothed shapes, at 2% size (train 30,000 requested, 10 pieces).
- **Where:** all in node-local scratch; nothing added to storage except `results/mini_rehearsal/`.
- **Time:** 7 min 23 s for all 23 Snakemake steps, i.e. about 44,000 histograms on 16 cores.

| Step | Result |
|---|---|
| hold-out rule | identical to the committed lists |
| generation with combination | per piece of 2,898: ~1,460 copies picked (50%); ~1,400 combined, 3-5 with no partner, ~56-63 kept nominal after 20 failed draws; "all combined shapes smoothly falling" |
| provenance + verification + pruning | all 6 merged sets **verified identical** to their pieces, histogram by histogram; 176 piece entries then deleted |
| checks script | **46 of 52 checks passed**. The 6 failures were all C6 (piece seeds), as expected at this size: 10 pieces draw a different seed sequence from the committed 50-piece list. The check job exited with an error, as it must. The real dry run (below) shows the full-size seeds match. |
| mix (training) | pure MC 33.4%, pure function 18.8%, MC+MC 27.5%, function+function 5.5%, MC+function 14.9%; 47.8% combined; 65.8% from an MC source shape |
| hold-out in data | 0 held-out names as source shape or as partner; every nominal background bit-identical to its source shape; every combined background has its source shape's length |
| dry run of job 3 after pruning | plans exactly **train 1 + predict 4**, nothing regenerated |
| prediction (14 Dec network) + evaluation | works with the provenance categories (next section) |

## 6. Evaluation script: `scripts/evaluate_bumpnet.py` [VERIFIED BY RUNNING]

It computes the paper's measures (arXiv:2501.05603 §3.1), with the first 10% of bins excluded:
- **ΔZmax** = predicted − true max Z on the signal sets: mean, median, std, 68% width (half of the 16-84% interval), and the 2.5/97.5% points.
- **Signal position:** predicted max-Z bin − injected bin (and − true max-Z bin): median, 68% width, fraction within 0/±1/±2 bins.
- **False-alarm rate:** share of no-signal histograms with predicted max Z > 5.
- **ROC curves and AUC** from predicted max Z, with the true max Z as a reference.

All of it is split by training / held-out shapes and by category (MC / function / combination). Categories come from
job 1's provenance files `run/provenance/*.npz`. Outputs: `evaluation.json`, `evaluation.txt`, `roc.png`. Command for
the real network (after job 3; ~10 min on a queue-N node or the login node, common env):
```
P=/storage/agrp/berkom/bumpnet/work/full_20261214/run; N=$P/prediction_152430741/test
python evaluate_bumpnet.py --out <new folder> --label "full run 14 Dec, network 152430741" \
  --set trainshapes_sig:$P/merged/test/trainshapes/percent_with_signal_1.0:$N/trainshapes/percent_with_signal_1.0:sig:train:$P/provenance/test_trainshapes_sig.npz \
  --set trainshapes_bkg:$P/merged/test/trainshapes/percent_with_signal_0.0:$N/trainshapes/percent_with_signal_0.0:bkg:train:$P/provenance/test_trainshapes_nosig.npz \
  --set heldout_sig:$P/merged/test/heldout/percent_with_signal_1.0:$N/heldout/percent_with_signal_1.0:sig:heldout:$P/provenance/test_heldout_sig.npz \
  --set heldout_bkg:$P/merged/test/heldout/percent_with_signal_0.0:$N/heldout/percent_with_signal_0.0:bkg:heldout:$P/provenance/test_heldout_nosig.npz
```

**Test 1, on the 14 Dec small network and its test sets (read-only): INDICATIVE ONLY.** The network is tiny
(14,840 training histograms) and is tested on its own training shapes; no hold-out; Z 3-10.

| | value |
|---|---|
| ΔZmax, signal set (1,696) | median **−0.09**, mean −0.14, 68% width 0.55, std 0.80 |
| signal position | median 0 bins; **95.5%** within ±1 bin |
| false alarms, no-signal set (1,696) | **0.06%** (1) |
| AUC from predicted max Z | **0.923** (true max Z reference 0.942); MC 0.932, functions 0.903 |

ΔZmax and the false-alarm rate reproduce `GPU_TIMING_20261214.md` C6 exactly (median −0.09, width 0.55, std 0.80,
1 of 1,696). That cross-checks the script. Files: `results/eval_test_20261214_small_network/`.

**Test 2, the rehearsal: the 14 Dec network on the 2% rehearsal test sets. REHEARSAL ONLY.** This exercises the
held-out and combination split. The network never saw combinations, held-out shapes or Z < 3.

| Test set | ΔZmax median / 68% width | false alarms (pred. max Z > 5) | AUC (true-Z reference) |
|---|---|---|---|
| held-out MC (3,010 + 3,010) | −0.11 / 0.49 | 0.17% | 0.867 (0.886) |
| training shapes, MC only | −0.13 / 0.55 | 0.11% | 0.866 (0.892) |
| training shapes, functions only | −0.18 / 0.51 | 0.91% | 0.831 (0.866) |
| training shapes, **combinations** | +0.24 / 1.31 | **27.0%** | 0.745 (0.881) |

Only as a test of the script. It does suggest that a network trained **without** combinations misreads combined
shapes. That is the point of training with them. Files: `results/mini_rehearsal/eval/`.

## 7. The three jobs [VERIFIED: submitted; times ESTIMATE]

Submitted at 00:02:43 on 15 Dec, from **wipp-ml2**, in one short session, by `scripts/launch_full_wipp.sh` (ids also in
`logs/job_ids_20261215_000243.txt`). Login: wipp-campus gave "no route to host", so wipp-home was used.

| Job | PBS id | Queue / resources | Does | Expected finish [ESTIMATE] |
|---|---|---|---|---|
| 1 | **5797326** | N (normE), 40 cores, 96 GB, 12 h, io=25, `-m n` | functions, 75 generation pieces (55 with combination), merge; then `provenance_and_prune.py`: provenance, verification of all 6 merged sets, deletion of the per-piece folders only if all verified. Started at once. | **~02:30-04:00** on 15 Dec: ~100 CPU-h generation at the rehearsal rate (0.16 CPU-s per histogram) on 40 cores ≈ 2.5 h, plus merge/verify ~20 min |
| 2 | **5797327** | N, 4 cores, 64 GB, 4 h, io=25, `-m n`, afterok 1 | `check_full_run.py` (C1-C7 below); **exits with an error if any check fails** | ~15-30 min after job 1: **~03:00-04:30** |
| 3 | **5797328** | gpu, 1 GPU (the one PBS assigns, written into a run copy of the config), 8 cores, 64 GB, **72 h**, io=25, `-m n`, afterok 2 | training of 1 network (500 epochs max, patience 50), then prediction on the 4 test sets (CPU, ~25 min). Refuses to start unless `checks_result.txt` says ALL PASSED. | queue wait 0-1 h. Training time: 1.5 M histograms = half the 3 M epoch measured on 14 Dec, ~1-1.5 min per epoch depending on the GPU type, × 150-500 epochs = **3-12 h**. So **between ~08:00 and ~17:00 on 15 Dec**, most likely early afternoon. |

Checks in job 2, each PASS/FAIL, all must pass:
- **C1 sizes:** every set within 1% of 1,500,000 / 150,000. ESTIMATE: 1,497,300 training; 149,730 validation and training-shape test sets; 150,150 held-out test sets.
- **C2 signal share:** 100% / 0% with an injected signal.
- **C3 background mix:** pure MC / pure function / MC+MC / function+function / MC+function. MC source share 60-72%; combined 30-55%; all 3 combination kinds present; held-out sets 100% MC and not combined.
- **C4 hold-out**, from the data:
  - committed lists = run lists;
  - no held-out name as source shape or partner in training, validation or the training-shape test sets;
  - every non-combined background bit-identical to its source shape;
  - every combined background has its source shape's length.
  - Plus the guarantee from the code: generation, and every combination partner, uses only the `--input_paths` folders, and these never contain held-out shapes.
- **C5 bin counts:** ≥ 25, and only lengths that the input shapes have.
- **C6 seeds:** the piece seeds equal `lists/generation_seeds.txt`. The real dry run already showed the 60 seeds the cluster derives equal the list.
- **C7 sanity:** no NaN/inf, no negative counts.

Plots of combined shapes are not made: combinations stop at B's length (section 1a), and C4 checks that in the data.

**Dry run before launch** (job 5797324; `results/dryrun_full_5797324.log`):
- 87 steps: function 1, generate 55, generate_test 20, merge 2, merge_test 4, train 1, predict 4.
- Smoothing and hold-out are not redone.
- `--shape_combination` is on 65 generation steps: 55 training/validation + 10 training-shape test pieces.

**Nothing left running:** after the launch, `ps -u berkom` on wipp-ml2 and on the login node showed only the per-login
`systemd --user` session managers. The `qsub` helper on wipp-ml2 had ended by itself.

**If something fails:**
- Launching `launch_full_wipp.sh` again redoes only what is missing. Training resumes from `last.ckpt`.
- If job 1 or 2 fails, the later jobs cannot start; delete them with `qdel` before relaunching.
- If the checks fail, read `run/checks/checks_result.txt` before anything else. **Do not** start training by hand.

## 8. File counts [VERIFIED, `lfs quota`, column 6]

| When | Files in `/storage/agrp/berkom` |
|---|---|
| Start of this session | **133,937** |
| After the R-seed test (5 result files) and the smoothing + hold-out (prep job) | 134,035 |
| After rehearsal (11 result files) and dry run | 134,056 |
| 4 min into job 1 | 134,079 |
| ESTIMATE, job 1 peak (75 pieces × ~12 entries + 6 merged sets + Snakemake bookkeeping) | ~135,100 |
| ESTIMATE, after job 1 deletes the verified per-piece folders (~880 entries) | ~134,250 |
| ESTIMATE, after job 3 (model folder up to ~550 entries, mostly BumpNet's empty checkpoint folders, + predictions) | **~134,800** |

Below the 136,000 STOP line at every point [ESTIMATE]. Each job also refuses to start above its own limit: job 1 above
134,700, job 3 above 135,300. The only deletions are the per-piece generation folders, after verification, as allowed.
Disk [ESTIMATE]: ~9 GB merged data (3.9 MB per 1,000 histograms × 2.25 M). The pieces are deleted.

## 9. Files in this folder

- `REPORT.md` (this file)
- `configs/cms_full_20261214.yaml`: the one config file
- `workflow/analysis_wipp_full.smk`: our workflow copy; changes 1-10 are listed in its header
- `scripts/`:
  - the full run: `launch_full_wipp.sh`, `job_full_phase1_cpu.sh` (prep / job 1), `job_full_checks.sh` (job 2), `job_full_phase2_gpu.sh` (job 3), `job_full_dryrun.sh`, `smk_env.sh` (copy of the 14 Dec one, unchanged)
  - smoothing: `smooth_robust_seeded.py`, `smooth_snakemake_seeded.py`
  - data steps: `holdout_split.py`, `provenance_and_prune.py`, `check_full_run.py`
  - evaluation: `evaluate_bumpnet.py`
  - tests: `job_rseed_test.sh`, `compare_smoothing_runs.py`, `job_rehearsal_mini.sh`, `rehearsal_pred_eval.sh`
- `lists/`:
  - hold-out: `heldout_names.txt` (70), `train_pool_names.txt` (212)
  - smoothing: `accepted_rejected_fullrun.txt`, `rseed_per_histogram_fullrun.txt`
  - seeds and tests: `generation_seeds.txt`, `rseed_test_10_histograms.txt`
- `results/`: `rseed_test/`, `eval_test_20261214_small_network/`, `mini_rehearsal/`, `dryrun_full_5797324.log`
- Not in git: BumpNet code, generated data, checkpoints, predictions, `.snakemake/`.

## 10. Next step

1. Tomorrow: run the check command at the top. If job 3 finished, run `evaluate_bumpnet.py` with the command in section 6.
2. Compare with Maryna's numbers: ΔZmax width, false-alarm rate, AUC, held-out vs training shapes.
3. Points for Ilan, added to the 7 in the 14 Dec report:
   - `merge.py` drops `shape_partner.npy` / `shape_weight.npy`, so merged sets lose the combination record;
   - the R seed fix in our driver could go into `smooth.py`.
