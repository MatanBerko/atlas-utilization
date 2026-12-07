# Per-batch post-processing: test results and fix proposal

7 December 2026 · branch `investigate/per-batch-postproc-20261207`, made from upstream/master at 0f4c614

**Status: proposal only. Nothing has been implemented.** No pipeline file was changed. Everything in this folder is a test, a probe, or a clearly marked **prototype** that wraps the existing functions. The prototype is not the fix.

Labels used below:
- **VERIFIED BY RUNNING:** measured here on synthetic shards on the Mac, using the unmodified code.
- **VERIFIED BY READING:** read from the code at 0f4c614.
- **UNVERIFIED:** an estimate, or a claim about the cluster or about real ATLAS data, which were not used.

---

## 1. Short version

Today, 20 batches do not give the same histograms as one job, and the difference is large.

On the synthetic data with min_events_per_fs = 100 and exclude_outliers = false, the single job puts 50,250 events into the histograms. The 20-batch chain puts in 77,041 (+53%). Six of the nine histograms start at a different mass. VERIFIED BY RUNNING.

There are two independent causes:
- **B1:** eleven of the twenty shards are post-processed twice.
- **B2:** the peak cut and the main/outlier split are computed separately in every batch.

With B1 removed, the total is 48,323 (−3.8%), and five of nine start masses still move, by up to 230 GeV.

**B5 (lost histograms):** I could not reproduce it from the unmodified code alone. In every 20-batch run with 100 events, the histogram list was the same as the single job's. However, I found two mechanisms, both confirmed by running, that do lose histograms in batch mode, and the first one is far more likely at 100 than at 10.

**Recommendation:**
- **Option O1 (two-pass):** a light read-only "scan" job computes the global prune list and the global cut values; the 20 batch jobs then apply them to their own shard and never delete from shared files.
- Fix B1 with an exact shard-name match.

The O1 prototype reproduces the single job exactly on every test run here: the same histogram list, the same values bin by bin, and the same mass values one by one. With O1, min_events_per_fs = 100 should again be safe in batch mode, as far as the mechanisms found here go.

---

## 2. What was tested

**Synthetic shards** (`make_synthetic_shards.py`, fixed seed):
- 20 files `im_batch_{1..20}.sqlite`, written with the repo's own `SqliteArrayShardWriter`, in the layout stage 1 of `submit_data.sh` leaves behind.
- 3 parsed files per batch; one chunk row per (file, final state, combination); one `final_state_counts` row per (file, final state).
- Two copies: "data" (unweighted), and "mc" (the same masses plus `_mcw` weights, about 12% negative).

The final states:

| name | final state | events | what it tests |
|---|---|---|---|
| Z dimuon m0m1 | 0e_2m_0j_0b | 30,000 | same-flavour dilepton, Z cut at 110 GeV |
| e-mu e0m0, e0m0j0 | 1e_1m_1j_0b | 16,000 | smooth falling spectrum, no Z cut |
| gap above peak m0j0 | 0e_1m_2j_0b | 20,000 | an empty region above the peak, then a cluster |
| two peaks j0j1 | 0e_0m_4j_0b | 8,000 | two peaks of equal expected height: batches disagree on which is higher |
| 15/batch e0j0j1j2 | 1e_0m_3j_0b | 300 | total ≥ 100, but only 15 per batch (< 100, ≥ 10) |
| 8/batch e0e1, e0e2 | 3e_0m_0j_0b | 160 | total ≥ 100, but only 8 per batch (< 10) |
| only batch 13 e0e1j0 | 2e_0m_2j_0b | 150 | the reverse: everything in one shard |
| only batch 7 m0m1m2 | 0e_3m_0j_0b | 60 | in one shard, below 100, above 10 |
| only batch 3 e0m0m1 | 1e_2m_0j_0b | 7 | below both thresholds |
| total 95 m0j0j1 | 0e_1m_3j_0b | 95 | 5 per batch in 19 shards; pruned at 100, kept at 10 |

**Runs** (`run_pipeline_modes.py`): the unmodified `main.py`, driven exactly as `submit_data.sh` drives it. Only the post-processing stage differs between modes:
- **(a) single job:** `--tasks post_processing` with no batch index, as `submit_mc.sh` does. This is the reference.
- **(b) per batch, sequential:** 20 jobs with `--batch-job-index 1..20 --total-batch-jobs 20`, one after another.
- **(b) per batch, parallel:** the same 20 jobs started together. Repeated 3 times.
- Then, in every mode: 20 histogram jobs with `--batch-job-index i`, and `--merge-only`, which runs hadd.

Every combination of data/MC × min_events_per_fs 10/100 × exclude_outliers true/false was run. The histogram stage was run separately for each exclude_outliers setting on a copy of the same post-processing output; post-processing does not depend on that setting.

**Extra probes:**
- `probe_shard_selection.py`: which shard each job reads.
- `make_stress_shards.py`: 3,000 extra small final states, about 88,000 rows per shard to prune.
- `lock_injection.py`: a write lock held on one shard for longer than SQLite's 5 s busy timeout.
- `probe_prune_is_destructive.py`: post-processing the same run again with a lower threshold.
- `test_prototype_edges.py`: 208 edge and fuzz cases for the prototype.

**Comparisons:**
- `compare_runs.py`: the merged ROOT histograms, bin by bin.
- `compare_processed.py`: every processed mass value and weight, per FS_IM key and part.
- The tables are in `results/summary_tables.md`; all numbers are in `results/summary.json`.

---

## 3. Findings per suspected problem

### B1: shard selection by substring. CONFIRMED (VERIFIED BY RUNNING)

`f"batch_{batch_idx}" in f` makes:
- **job 1** read 11 shards: `im_batch_1` and `im_batch_10`–`im_batch_19`;
- **job 2** read `im_batch_2` and `im_batch_20`;
- **jobs 3–20** read their own shard only.

So shards 10–20 are each post-processed twice. Evidence: `results/b1_b4_shard_selection.json`, from a spy on the real reads.

Effect on what BumpNet receives:
- double counting, not loss;
- a final state living only in shard 13 comes out exactly ×2 (115 → 230 events);
- the totals over all histograms grow by about half (table in §4).

Job 1 also does about 11 times the work of the others, which matters for memory and walltime on full data (UNVERIFIED).

### B2: per-batch peak cut and main/outlier split. CONFIRMED (VERIFIED BY RUNNING)

To see B2 on its own, the prototype `b1fix` runs the real `_process_im_sqlite` on exactly one shard per job, after one global prune. The merged result still differs from the single job:

- **Data, 100 events, exclude_outliers = false.** Total 48,323 against 50,250 (−3.8%). 5 of 9 histograms start at a different mass:
  - two peaks: 500 → 300 GeV;
  - e-mu: 90 → 80;
  - e-mu-jet: 90 → 70;
  - 8/batch e0e1: 730 → 580;
  - 15/batch e0j0j1j2: 700 → 470.
- **Sparse final states lose most of their content.** 8/batch e0e1 keeps 26 of 116 events, because in every small batch the "peak" is just that batch's last-filled bin.
- **The result depends on the number of batches.** Each batch's cut moves with its own statistics.
- **With exclude_outliers = true the split adds a second effect.** Each batch finds its own "first empty bin", usually much earlier, because a batch has 1/20 of the statistics. The merged main histogram is then cut off at a lower mass. With B1 fixed:
  - Z dimuon ends at 400 instead of 570 GeV;
  - e-mu ends at 390 instead of 530.
- **The reverse also happens.** If the bin right after a batch's peak is empty, the code keeps everything as main (the `first_empty_bin_idx <= 1` rule). Sparse batches then keep their whole tail, and 8/batch e0e2 rises from 10 to 40 events.

This is the same effect as the config.yaml comment that exclude_outliers "doesn't work properly during merging": the split is made per batch, then merged.

### B3: every job prunes all shared shards. PARTLY CONFIRMED

**What did not go wrong (VERIFIED BY RUNNING):**
- In 3 parallel repeats per configuration, plus 3 stress repeats with about 88,000 rows per shard pruned by 20 concurrent jobs, there was no SQLite error, no "database is locked", and no corrupted shard.
- Parallel runs gave the same histograms as sequential runs: bit-identical for data. For MC they agreed to within 2e-15 relative, which is ordinary rounding (see B4).
- The prune list does not depend on job timing. The counts come from `final_state_counts`, which the prune never deletes, and repeating a DELETE is harmless. VERIFIED BY READING and by the repeats.

**What is real:**
- All 20 jobs write to all 20 shared files at the same moment. In the stress set, pruning took about 7 s per job in parallel against 2.7 s for one job.
- There is no retry: Python's `sqlite3` waits at most 5 s for a lock, then raises.
- When a write lock on one shard was held for 10, 12 or 15 s, with job starts staggered 0.5 s apart as PBS does, jobs 1–4, 1–8 and 1–14 crashed with `sqlite3.OperationalError: database is locked`. VERIFIED BY RUNNING.
- Only jobs that still had rows to delete waited. A job that started after the rows were gone was unaffected.
- On the cluster's shared filesystem a DELETE transaction can take much longer than on a laptop SSD, and SQLite's WAL mode is documented as unsuitable for network filesystems. Whether locks there exceed 5 s is UNVERIFIED.

### B4: single-job mode. WORKS, with notes (VERIFIED BY RUNNING unless marked)

- With no batch index, post-processing reads all 20 shards and writes exactly one file, `processed_batch_1.sqlite`; the "1" is parsed from the first file name.
- If `im_batch_1.sqlite` were missing, the file would be named `processed_batch_10.sqlite`. That is harmless. VERIFIED BY READING.
- **MC single-job histograms are not bit-identical from one run to the next.** Differences are up to 2.7e-15 relative in 284 bin values. The signatures of a key are gathered in a Python `set`, whose order changes per process, so the weighted sums are added in a different order. With `PYTHONHASHSEED=0` two runs are bit-identical. Data histograms (integer counts) are always identical.
- The single job queries every signature in every shard file, 20 times more queries than needed. On the stress set at 10 events (VERIFIED BY RUNNING, synthetic, Mac): the unmodified single job took 5,588 s (93 min, 0.72 GB peak memory); the O1 prototype scan over the same 20 shards took 280 s (0.71 GB); the 20 per-batch jobs run in parallel took 1,461.7 s in total. Cluster timings are UNVERIFIED.
- With 20 histogram jobs and one processed file, only job 20 does any work (`files_per_batch = 0`). This is correct, but not parallel.
- The single job writes each FS_IM key as one SQLite row. SQLite's default maximum value size is 1,000,000,000 bytes (about 125 million masses), which is presumably the "blob too big" on full data. UNVERIFIED for actual ATLAS sizes.

### B5: lost histograms with min_events_per_fs = 100. NOT REPRODUCED from the unmodified code alone; two mechanisms found

**What I saw (VERIFIED BY RUNNING):** in every 20-batch run with 100 events, and with 10, the merged file had exactly the same histogram list as the single job. That covers data, MC and the stress set, sequential and parallel, 3 repeats each. The pre-pass skip and the global prune behave as the reading suggested.

**Mechanism 1: a crashed per-batch job.** This is the only path found to lost histograms during a run. VERIFIED BY RUNNING with an injected lock.

- If a post-processing job dies (here from "database is locked"), its `processed_batch_<i>.sqlite` is missing.
- If the histogram stage and merge then run, its share is silently missing. All other jobs, the histogram jobs and the merge exit 0.
- A histogram whose events sit only in failed jobs' shards disappears completely. With a 15 s lock, jobs 1–14 failed, and the "only batch 13" histogram (`mass_e0e1j0_cat_2ex_0mx_2jx_0bx`) vanished from the merged file. Every other histogram kept only 5–40% of the single-job content.
- If all 20 jobs fail, the merge prints "No batch_*.root files found" and still exits 0, with no output file.

Why 100 makes this likelier than 10:
- the threshold decides how much each of the 20 concurrent jobs must delete from each shared file;
- at 10, the synthetic data needs a write on 1 shard; at 100, on 19 shards;
- on full data, with many rare final states, the difference is much larger (UNVERIFIED).

B1 hides some of the damage: job 1 also covers shards 10–19, so a failure of job 13 alone does not lose shard 13.

Caveat: under `submit_data.sh`, PBS `afterok` cancels the histogram stage when any post-processing job exits non-zero. Mechanism 1 matches the symptom only if the histogram/merge stage was run after a failed post-processing job, for example by resubmitting it.

**To check in Maryna's run:**
- `grep -l "database is locked" <run>/logs/postproc_*.out <run>/logs/postproc_*.err`;
- whether all 20 `im_arrays_processed/processed_batch_*.sqlite` exist;
- whether any stage was resubmitted.

**Mechanism 2: pruning is permanent.** VERIFIED BY RUNNING, `results/prune_is_destructive.json`.

- `prune_final_states_below_min_events` deletes rows from the mass-calculation shards (`im_arrays`).
- Post-processing the same run again with a lower threshold cannot bring the pruned final states back.
- First 100 then 10 on the same shards gave 16 processed arrays instead of 20: the two final states with 60 and 95 events are gone.
- So any re-post-processing of a run dir first processed at 100 keeps the 100 losses.

**Not the cause (VERIFIED BY RUNNING):** the per-batch split leaving pieces below a threshold. No threshold is applied after the prune, and a per-batch piece is never dropped for being small. The histogram stage and hadd lost nothing in any run.

**After the recommended fix, is 100 safe again?** Yes, as far as these mechanisms go:
- With O1, the batch jobs never write to shared files, so there is no lock to wait for and nothing deleted.
- The prune list is computed once from the global counts.
- The prototype kept exactly the single-job histogram list at 100 and at 10.

Because B5 was not reproduced without help, I cannot rule out a third cause in Maryna's environment. The acceptance tests in §7 include a 100-event batch-versus-single comparison on real data for that reason.

---

## 4. How big is the difference today? (VERIFIED BY RUNNING, synthetic)

Total content over all histograms. Events for data; sum of weights for MC.

| configuration | single job (a) | 20 batches today (b) | B1 fixed only (B2 left) | O1 prototype |
|---|---:|---:|---:|---:|
| data, 100, outliers kept | 50,250 | 77,041 (+53%) | 48,323 (−3.8%) | 50,250 (identical) |
| data, 100, outliers excluded | 48,899 | 73,346 (+50%) | 45,227 (−7.5%) | 48,899 (identical) |
| data, 10, outliers kept (Maryna's current) | 50,345 | 77,129 (+53%) | 48,382 (−3.9%) | 50,345 (identical) |
| data, 10, outliers excluded | 48,958 | 73,380 (+50%) | 45,256 (−7.6%) | 48,958 (identical) |
| MC, 100, outliers kept | 781.9 | 1,151.0 (+47%) | 744.9 (−4.7%) | 781.9 (rounding only) |
| MC, 10, outliers kept | 783.3 | 1,153.3 (+47%) | 746.7 (−4.7%) | 783.3 (rounding only) |

Histograms whose start mass moved:

| configuration | today | B1 fixed only | O1 prototype |
|---|---:|---:|---:|
| data, 100 | 6 of 9 | 5 of 9 | 0 |
| data, 10 | 6 of 11 | 6 of 11 | 0 |
| MC, 10 | 7 of 11 | 7 of 11 | 0 |

With outliers excluded, the end mass also moved in 4–6 histograms. Per-histogram tables are in `results/summary_tables.md`.

**Does the threshold change the size of the effect?** No, for the histograms both thresholds have: their numbers are identical at 10 and 100, because the prune is global. The threshold only decides which histograms exist.

**Does exclude_outliers change it?** Yes. With true, the per-batch split cuts tails as well (B2), so end masses move too.

"O1: rounding only" means that the processed mass and weight values are identical one by one. The MC histograms then differ by at most 1.7e-15 relative, smaller than the 2.7e-15 by which the single job differs from itself between runs.

---

## 5. Fix options for B2 / B3 / B5

### O1: two-pass, scan then apply (RECOMMENDED)

**How it works:**
- **Scan job:** after all mass-calculation batches, one light job (or a few, split by FS_IM key) reads the shards read-only. It streams them chunk by chunk and never loads a whole key. It writes a small file containing:
  - the global prune list, using the same counting as today, but without deleting;
  - per FS_IM key, the peak mass and the split mass the single job would compute, on the same 10 GeV grid;
  - whether the key is weighted.

  To be exact, the scan reproduces the single job's arithmetic: the same Z and 10 TeV cuts per value, the same edge construction (floor/ceil of min and max, last bin closed), the same "rightmost highest bin", and the same "first empty bin, unless it is bin 0 or 1" rule. It keeps, per key, counts on the absolute 10 GeV grid, the weighted sums, the per-bin minimum, and how many values sit exactly on an edge.
- **Apply jobs:** the 20 batch jobs each read only their own shard (exact name), skip pruned final states, apply the global cuts and write `processed_batch_<i>`. Nobody deletes from shared files.

**Files that would change:**
- `services/pipelines/post_processing_pipeline.py`: new scan and apply functions; the batch path uses them; the single-job path is unchanged.
- `services/storage/sqlite_shards.py`: split the counting out of `prune_final_states_below_min_events` into a read-only function; keep the existing function and its signature.
- `orchestration/handlers/post_processing_handler.py`, `main.py` and maybe `domain/config.py`: a way to run the scan, and to pass `total_batch_jobs` and the cuts file.
- `submit_data.sh`: one scan job between stage 1 and stage 2; stage 2 depends on it.

**Cost on full ATLAS data:** UNVERIFIED.
- The scan reads all mass-calculation data once: the same input volume the single job reads, but streamed.
- Memory: a few arrays of 1,000 bins per key while that key is processed, so well under a GB, instead of whole keys in memory.
- On the stress set (about 1.8 million chunk rows, 36,000 keys, 363 MB) the prototype scan took 280 s and 0.7 GB.
- Time scales with data volume and number of rows. The scan can be split by key over several jobs without changing the result, because keys are independent.
- An implementation that reads each shard once (instead of one query per signature) should be much faster.
- The apply jobs cost about the same as today's per-batch jobs minus the prune.

**Risks:**
- It duplicates the single job's binning arithmetic in a second place; a later change to one must be made in both. Mitigation: share the helper functions, and run the acceptance test that compares both paths.
- Weighted near-ties (open question Q1).
- One more PBS job and dependency.

**Exact?**
- Data: yes. Same histogram list, bit-identical histograms, identical processed values, at 10 and 100, outliers kept and excluded. VERIFIED BY RUNNING, plus 208 edge and fuzz cases (`results/o1_edge_cases.json`).
- MC: identical processed values; histograms to rounding (≤ 1.7e-15).

### O2: no cuts in the batch jobs; cut once on the merged histograms

**How it works:**
- The batch jobs apply only the per-value cuts (Z, 10 TeV) and no peak cut or split. They do not delete; the prune list is computed read-only.
- After hadd, the merge step finds the rightmost highest bin of each merged histogram and zeroes the bins below it. This logic already exists as `_apply_peak_removal_to_histogram`.
- With exclude_outliers it also zeroes the bins from the first empty bin above the peak.

**Files that would change:** `post_processing_pipeline.py` (skip cuts in batch mode), `histograms_pipeline.py`, `pipeline/executor.py` (`merge_outputs`), `sqlite_shards.py` (read-only prune).

**Cost:** UNVERIFIED. No extra job; the processed shards are bigger (nothing below the peak removed), so the histogram stage reads more.

**Risks:**
- **Not exactly the single job:**
  - ROOT assigns values to bins with its own floating-point formula, and the single job uses numpy edges. Values on or next to a 10 GeV edge can land in a different bin.
  - The single job's last bin is closed and ROOT's is not.
  - Data histograms are TH1F: a bin above 16,777,216 entries is no longer an exact count, so a tie between two high bins can break differently.
- The processed arrays no longer carry the peak cut, which changes what anything reading them (including diagnostics) sees.

**Exact?** No: almost always the same, but not guaranteed.

### O3: one streaming single job

**How it works:** keep one post-processing job, as `submit_mc.sh` does, but make it stream each key in two passes (the scan logic of O1, then the apply), and write each output in chunks below SQLite's size limit. This removes "blob too big" without per-batch post-processing.

**Files that would change:** `post_processing_pipeline.py` only, plus `submit_data.sh` going back to one post-processing job.

**Cost:** UNVERIFIED. The full data is read twice by one process, so walltime may be the problem; memory is small.

**Risks:** it only works if the reason ATLAS data "cannot be post-processed as a single job" is the blob size and memory, not walltime. That is for Maryna to say (Q6).

**Exact?** Yes, by construction (it is the single job).

### B1 fix (needed by any option)

Select the job's shard by exact name: match `^im_batch_(\d+)\.sqlite$`, require the number to equal `batch_job_index`, and raise an error if zero or more than one file matches.

How to prove it:
1. Re-run `probe_shard_selection.py`: every job must read exactly one shard, and every shard must be read exactly once.
2. Add a test with shard names 1..120, to catch the 1/10/100 and 2/20 collisions.
3. Have a job with a missing shard fail loudly instead of writing an empty output.

Fixing B1 alone is not enough. It removes the +53% double counting, but B2 remains (−4 to −8%, start masses moved). See Q4.

---

## 6. Recommendation

1. **O1 together with the B1 exact match**, and batch jobs that never write to the shared mass-calculation shards.
2. Write processed arrays in chunks (for example, at most 10 million values per row), so no key can hit SQLite's size limit, in any mode.
3. Make failures visible. The merge should check that all `NUM_JOBS` processed and histogram batch files exist, and exit non-zero otherwise, instead of exiting 0 with missing pieces. This is a design choice (Q7).
4. Keep the single-job path, used by `submit_mc.sh`, untouched, so MC results do not change.

---

## 7. Acceptance tests for the later implementation

All of these can reuse the scripts in this folder:

1. **20 batches == 1 job** on the synthetic shards (`make_synthetic_shards.py`):
   - the same histogram list;
   - data histograms bit-identical bin by bin;
   - MC histograms within 1e-12 relative;
   - processed mass and weight values identical (`compare_processed.py`);
   - for data and MC × min_events 10 and 100 × exclude_outliers true and false × sequential and parallel (3 repeats);
   - also with NUM_JOBS = 3, 7 and 25.
2. **Single-job output unchanged against 0f4c614:**
   - processed values identical;
   - histograms bit-identical when both are run with `PYTHONHASHSEED=0`. The single job is otherwise only reproducible to about 1e-15 for MC. ROOT files also contain timestamps, so compare contents, not file bytes.
3. **CMS imports keep working:** `python check_cms_imports.py verify results/cms_import_signatures_0f4c614.json` must print OK. The five names `studies/cms_mc_weights_v3/deliver/build_mc_delivery.py` and `studies/cms_coverage/cluster/merge_and_count.py` import from `post_processing_pipeline` must keep their names and signatures. Also run both scripts' import lines on the CMS branch.
4. **No writes to shared shards in batch mode:** make `im_arrays/` read-only and run the 20 batch jobs; they must succeed.
5. **Lock robustness:** with `lock_injection.py` holding a 20 s write lock on one shard, no batch job may fail.
6. **Edge cases:** `test_prototype_edges.py` (or its port to the real code) must report all identical, for data and MC.
7. **B1:** the shard-selection probe shows one shard per job, and the 1..120 name test passes.
8. **On real data, once, before production:** one ATLAS data run with min_events_per_fs = 100, 20 batches against a single job on a subset small enough for a single job, comparing the histogram lists and bins. This is the B5 check this investigation could not do.

---

## 8. Open questions for Matan and Maryna (not decided here)

**Q1. Weighted ties.**
- *The issue:* the single job finds the MC peak from numpy's cumulative-sum histogram. A streamed scan adds the same weights in a different order, so two bins whose weighted sums agree to about 1e-15 could be ranked differently. This did not happen in any test here.
- *Options:*
  - (a) accept it and document;
  - (b) define the peak with exact summation in both paths, which changes the single job in rare ties and breaks the byte-identical test;
  - (c) a tie tolerance.
- *Relevance:* it only matters if MC is ever post-processed in batches.

**Q2. Final states present in only some batches.**
- O1 follows the single job: global counts and global cuts, whatever the per-batch numbers.
- Please confirm that "the same as one job" is the intended meaning. It is what this prompt assumed.

**Q3. Keep deleting pruned rows at all?**
- *Options:*
  - (a) never delete (recommended): pruned final states stay in `im_arrays`, using some disk, and re-processing with another threshold stays possible;
  - (b) the scan job deletes once, after success.

**Q4. Ship the B1 exact match now, as a stop-gap, before O1?**
- *For:* it removes the +50% double counting immediately.
- *Against:* histograms would then be −4 to −8% off, with start masses moved, and would change a second time when O1 lands.

**Q5. Existing per-batch productions.**
- *The issue:* Maryna's latest data production (10 events, outliers kept) contains B1 and B2. On the synthetic data that is +53% in total and 6 of 11 start masses moved.
- *To decide:* should it be re-post-processed after the fix? Its `im_arrays` already had final states below 10 deleted, which only matters for a lower threshold.

**Q6. O1 or O3?** That depends on why the single job cannot run on full data: blob size only, or also memory and walltime. Maryna knows.

**Q7. Merge behaviour.** Should the merge fail when batch files are missing? Today it exits 0.

**Q8. The `first_empty_bin_idx <= 1` rule.**
- *The rule:* a gap right after the peak bin means "no split".
- *Proposal:* O1 keeps it, because it is single-job behaviour.
- *To decide:* whether to revisit it, separately.

**Q9. MC run-to-run rounding in the single job.** Should signature order be made deterministic, by sorting? That changes single-job MC histograms by about 1e-15 once, against 0f4c614.

**Q10. Upstream.** Whether and how to share this with Maryna (her repository, her bug) is Matan's decision. Nothing has been posted upstream.
