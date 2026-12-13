# Tidy master: real-file proof, 13 Dec 2026

**Result: every CMS output is bit-identical between OLD and NEW code, for parts a, b, c and d,
and equal to the files delivered on 25 Oct, 29 Nov, 2 Dec, 12 Dec and 13 Dec. VERIFIED BY RUNNING.**

**What was proved:** merging upstream/master `0f4c614` (#45 trim_empty_bins, per-batch
post-processing) into the tidied fork master changes no CMS result.

- **OLD:** `tidy/master-20261213` `f4172a6`. This is origin/master `3054df3` + `delivery/2026-12-13`
  `aefba40` (fast-forward) + a merge of `feature/lq-xsec-prep-20261212` `4d00757`.
- **NEW:** `tidy/master-upstream-20261213` `76e5a9d`. This is OLD + a plain merge of upstream/master
  `0f4c614`, with no conflicts.
  - It changes 7 upstream files only: `config.yaml`, `domain/config.py`,
    `orchestration/handlers/histogram_creation_handler.py`, `pipeline/executor.py`,
    `services/pipelines/histograms_pipeline.py`, `post_processing_pipeline.py`, `submit_data.sh`.
  - No CMS file differs between OLD and NEW.
  - Commit `767a3dc` then adds this study's scripts only.

| side | commit | tarball (`checkouts/tidy_20261213/`) | sha256 |
|---|---|---|---|
| OLD | `f4172a6f869d` | `old_f4172a6.tar` | `9a46455f…` |
| NEW | `76e5a9d2a330` | `new_76e5a9d.tar` | `948f806e…` |

## Method

The method is that of `studies/sync_42_20261023` (commit 8aa6960).

- **Checkouts.** Each commit was exported with `git archive` and unpacked in node-local scratch by
  the job itself. Every log records the commit through `git get-tar-commit-id`: OLD `f4172a6`,
  NEW `76e5a9d` (see `evidence/logs/*.err`).
- **Scripts.** The proof scripts were checked by sha256 against `scripts/SHA256SUMS_scripts.txt`
  at the start of each job.
- **Inputs were copied first.** Every input (data shards, MC scratch shards, LQ record 42293) was
  copied to node-local disk before reading. So no existing output was opened in place.
- **Outputs.** Everything was written only into the new folder `work/tidy_proof_20261213/`.
- **Drivers.** The drivers `proof_data.py` and `proof_mc.py` import the builders from the checkout
  being tested. They edit no repository file. "Tails kept" is made exactly as on 12 Dec:
  - the split `_split_by_first_empty_bin` is wrapped so the tail stays in the histogram;
  - for MC, the outliers are concatenated back into the main part.
- **Comparison.** `compare_proof.py` checks every histogram for:
  - the same names, class and title;
  - `fEntries` equal (`==`);
  - edges, contents with under/overflow, and `fSumw2` all `np.array_equal` on float64.

  CSV tables must be byte-identical. ROOT files are compared by content, not by file hash, because
  ROOT stores the creation time in each file.

**Jobs.** All ran on wipp-home, queue N, `-m n`, io=25, on 13 Dec 2026.

| job | what | wall time | exit |
|---|---|---|---|
| 5786734 / 5786737 | data OLD / NEW (both settings) | 0:38 / 0:38 | 0 / 0 |
| 5786735 / 5786738 | MC OLD / NEW (both settings) | 1:58 / 1:58 | 0 / 0 |
| 5786736 / 5786739 | LQ OLD / NEW | 0:11 / 0:11 | 0 / 0 |
| 5786740 | start masses + BumpNet for both sides, then the comparison | see note | see note |

**Note on job 5786740.**
- It built the start-mass tables and BumpNet folders for both sides (21:05–21:59). It then began
  the comparison step at about 22:00.
- On its node (wn017) that step was extremely slow: about 10 s of CPU in 10 minutes.
- The same comparison script, with the same 19 pairs, was therefore run on the wipp-home login
  node at 22:58. That run finished in a few minutes, and its result is
  `evidence/compare_proof_loginnode.json`.
- One MC pair alone took 2.2 s there. The run is read-only and wrote only the new file
  `work/tidy_proof_20261213/compare_proof_loginnode.json`.
- The job was left running (6 h limit). It will write `compare_proof.json` beside it.

## a. Data (5 datasets, 25 Oct shards, 16.393 fb⁻¹)

| comparison | files | histograms | bins compared | identical | total entries |
|---|---:|---:|---:|---|---:|
| tails cut: OLD vs NEW (uncropped + cropped) | 2/2 | 626 | 346,988 | **yes** | 137,641,202 per file |
| tails kept: OLD vs NEW | 2/2 | 626 | 394,525 | **yes** | 137,660,585 per file |
| tails cut OLD vs delivered 25 Oct, uncropped | 1/1 | 313 | 313,626 | **yes** | 137,641,202 |
| tails cut OLD vs delivered 25 Oct, cropped | 1/1 | 313 | 33,362 | **yes** | 137,641,202 |
| tails kept OLD vs 12 Dec build (`tails_rebuild_20261212/data_build`) | 2/2 | 626 | 394,525 | **yes** | 137,660,585 per file |

**Tail counts.**
- Tails cut: the split wrapper was not called (`n_calls 0`).
- Tails kept: 313 calls and 19,383 tail entries kept, on both sides. This is the 12 Dec number.

## b. MC (77 samples, from the 29 Nov saved intermediate files)

The per-name mass cuts (combined over all samples) equal the 29 Nov build report, on both sides
(`combined_cuts_equal_29nov_report: true`).

| comparison | files | histograms | bins compared | identical | summed-SM weighted total |
|---|---:|---:|---:|---|---:|
| tails cut: OLD vs NEW | 78/78 | 21,843 | 21,886,686 | **yes** | 98,145,811.0999 |
| tails kept: OLD vs NEW | 78/78 | 21,849 | 21,892,698 | **yes** | 98,146,520.2320 |
| tails cut OLD vs 29 Nov build (`full/build_20261129`) | 78/78 | 21,843 | 21,886,686 | **yes** | 98,145,811.0999 |
| tails kept OLD vs 12 Dec build (`tails_rebuild_20261212/mc_build`) | 78/78 | 21,849 | 21,892,698 | **yes** | 98,146,520.2320 |

Each set of 78 files is 77 single samples plus the summed SM. Tails kept has 6 more histograms
than tails cut. These are the 6 per-process names in 3 files that were already found on 12 Dec.

## c. LQ, LQToBMu_M-1000_pair (record 42293)

| comparison | files | histograms | bins compared | identical | total |
|---|---:|---:|---:|---|---:|
| standard + nopeakcut: OLD vs NEW | 2/2 | 322 | 322,644 | **yes** | 10,590.28 |
| standard OLD vs 12 Dec build | 1/1 | 161 | 161,322 | **yes** | 3,704.36 |
| nopeakcut OLD vs 12 Dec build | 1/1 | 161 | 161,322 | **yes** | 6,885.92 |
| normalised (7 files + table): OLD vs NEW | 8/8 | 1,209 | 1,211,418 | **yes** | 90,724.54 |
| normalised OLD vs delivered 13 Dec (`CMS_LQ_signals_normalised_2026-12-13`) | 8/8 | 1,209 | 1,211,418 | **yes** | 90,724.54 |

How the normalised set was made:
- It was built from the proof's own M-1000 nopeakcut file plus the six other 12 Dec nopeakcut
  files.
- On both sides the normalisation printed "ALL CHECKS PASS".

## d. Start masses and BumpNet crops

| comparison | histograms | bins compared | identical |
|---|---:|---:|---|
| start masses, tails cut: OLD vs NEW (csv) | — | — | **yes** (bytes) |
| start masses, tails kept: OLD vs NEW (csv) | — | — | **yes** (bytes) |
| start masses, tails cut OLD vs delivered 29 Nov csv | — | — | **yes** (bytes) |
| start masses, tails kept OLD vs 12 Dec `start_masses_tails.csv` | — | — | **yes** (bytes) |
| BumpNet tails cut: OLD vs NEW (MC crop + common table) | 331 | 70,965 | **yes** |
| BumpNet tails kept: OLD vs NEW (MC crop + common table) | 331 | 143,688 | **yes** |
| BumpNet tails cut OLD vs delivered 2 Dec (`CMS_BumpNet_input_2026-12-02`): MC crop / table | 331 | 70,965 | **yes** / **yes** |
| BumpNet tails kept OLD vs delivered 12 Dec (`CMS_delivery_tails_2026-12-12/BumpNet`): MC crop / table | 331 | 143,688 | **yes** / **yes** |
| BumpNet data crop, tails cut, OLD and NEW vs delivered 2 Dec | 313 | 33,362 | **yes** |
| BumpNet data crop, tails kept, OLD and NEW vs delivered 12 Dec | 313 | 80,899 | **yes** |

**Where these were checked.**
- The comparisons against the Mac delivery folders were run on the Mac with the same script:
  `evidence/compare_proof_mac.json` and `compare_proof_mac_data.json`.
- The 13 Dec combined folder `CMS_delivary_13_Dec` is a byte copy of the 12 Dec tails folder and
  the 13 Dec LQ folder (SHA256SUMS, 95 OK). So it is covered by these comparisons.

**Naming in the proof folder only.** `make_bumpnet_tails.py` always writes the "tailskept" file
names. In `work/tidy_proof_20261213/*/bumpnet_cut` the tails-cut files therefore carry that
name. Their contents are those of the 2 Dec delivery, as shown above. No delivered file is
affected.

## CMS tests

All 19 CMS test files were run on the Mac, on OLD and on NEW, and every one exits 0 with no
failures. Logs: `evidence/tests_old/`, `evidence/tests_new/`.

| test | result (NEW) |
|---|---|
| test_btag_singleelectron | 55 checks, 0 failures |
| test_builder_end_to_end | 24 pass, 0 fail |
| test_cms_shard_pruning_drift | ALL PASSED |
| test_electron_datasets | 110 checks, 0 failures |
| test_exact_jet_labels | ALL CHECKS PASSED |
| test_file_list_complete | 3/3 |
| test_funnel_upstream35 | ALL CHECKS PASSED |
| test_loose_lepton_ids | 17/17 |
| test_lq_build | 28/28 |
| test_mc_singleelectron_flag | 20 checks, 0 failures |
| test_mc_weights_v3 | 47 pass, 0 fail |
| test_multiplicity40 | 35/35 |
| test_peak_scope | 12 pass, 0 fail |
| test_registry_v4 / v5 / v6 | 6/6, 7/7, 8/8 |
| test_upstream_names | ALL CHECKS PASSED |
| test_upstream35_drift | ALL CHECKS PASSED |
| test_width_suffix | ALL CHECKS PASSED |

## Cluster file count

| moment | count (`lfs quota`, files + folders) |
|---|---:|
| before the proof jobs | 132,462 |
| after the proof (13 Dec, 23:00) | 133,326 |

- The proof folder holds 440 entries.
- The rest of the rise is in `/storage/agrp/berkom/bumpnet/`, which this work did not write.
- The count is below the 140,000 ceiling.

## Evidence (`evidence/`)

- `compare_proof_loginnode.json`: the 19 cluster comparisons.
- `compare_proof_mac.json`, `compare_proof_mac_data.json`: the comparisons against the Mac
  delivery folders.
- `logs/`: the six build jobs' stdout and stderr, with commit IDs and `/usr/bin/time` for MC.
- `old/`, `new/`, one set per side:
  - `proof_mc_report.json`;
  - `proof_driver_log_data_{cut,kept}.json`;
  - `lq_norm_report.json`;
  - `start_masses_{cut,kept}.json`;
  - `bumpnet_checks_{cut,kept}.json`.
- `tests_old/`, `tests_new/`: the CMS test logs.
- `jobids.txt`.

## A finding from 12 Dec (no data changed)

The 12 Dec tails data job opened the 25 Oct data shards in place.

- SQLite then rewrote the small `-shm`/`-wal` side files. 1,566 of the 2,050 side files under
  `work/fullrun_20261025/data/runs` now carry a 12 Dec date.
- The `.sqlite` data files themselves are unchanged (dates unchanged), and every `-wal` is 0 bytes.
- The 12 Dec LQ build likewise touched the side files of `lq_signals_20261212/runs/record42293`.
- No histogram changed: this proof reproduces the delivered 25 Oct and 12 Dec files bit for bit.
- The proof jobs copied all inputs to node-local disk, so they touched nothing.
