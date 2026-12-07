# Investigation: per-batch post-processing (0f4c614), 7 Dec 2026

Test-and-propose only. No pipeline file is changed on this branch. Read **PROPOSAL.md** first.

Synthetic shards are generated into a scratch folder (`WORK`) and are not in git. Only small result summaries are committed, in `results/`.

All commands below were run on the Mac in conda env `hep` (Python 3, ROOT 6.40.04, numpy 2.4.6, uproot 5.7.7, SQLite 3.54.0), from the repo root.

| file | what it does |
|---|---|
| `make_synthetic_shards.py WORK` | builds `WORK/shards/{data,mc}/im_batch_{1..20}.sqlite` with the repo's `SqliteArrayShardWriter` (fixed seed) |
| `run_pipeline_modes.py WORK DATASET MIN MODE TAG [pp_only]` | runs the unmodified `main.py` the way `submit_data.sh` does. Modes: `ref` (single job), `seq`, `par` (20 batch jobs), `b1fix`, `o1` (prototypes). Then 20 histogram jobs and `--merge-only`, once per exclude_outliers setting |
| `probe_shard_selection.py WORK OUT` | B1/B4: which shards each job reads (spy on the real reads) |
| `make_stress_shards.py WORK 3000 30 12` | B3/B5 stress set: about 88,000 extra rows per shard to prune at 100 events |
| `lock_injection.py WORK data 100 5 HOLD TAG par 0` | B3/B5: holds a write lock on `im_batch_5` for HOLD seconds while the 20 jobs start (use `PBPP_STAGGER=0.5` for staggered starts) |
| `probe_prune_is_destructive.py WORK OUT` | B5: re-post-processing the same shards with a lower threshold |
| `prototype_o1.py` | **PROTOTYPE, not the fix.** B1-only variant, and option O1 (scan + apply) |
| `test_prototype_edges.py WORK OUT` | O1 prototype against the real single job on 208 edge and fuzz cases |
| `compare_runs.py WORK OUT` | merged ROOT histograms of every run against the single job |
| `compare_processed.py REF RUN...` | processed mass and weight values, exact |
| `summarize_results.py CMP PROCESSED OUT_DIR` | writes `results/summary.json` and `results/summary_tables.md` |
| `check_cms_imports.py record\|verify JSON` | the five functions CMS imports: names and signatures |

Reproduce everything (about 1 hour on a laptop; the stress run at 10 events is most of it):

```
W=<scratch folder>; D=investigations/per_batch_postproc_20261207
python $D/make_synthetic_shards.py $W
for ds in data mc; do for me in 100 10; do
  for m in ref seq; do python $D/run_pipeline_modes.py $W $ds $me $m $m; done
  for r in 1 2 3; do python $D/run_pipeline_modes.py $W $ds $me par par_r$r; done
  for m in b1fix o1; do python $D/run_pipeline_modes.py $W $ds $me $m $m; done
done; done
python $D/probe_shard_selection.py $W $D/results/b1_b4_shard_selection.json
python $D/make_stress_shards.py $W 3000 30 12
python $D/run_pipeline_modes.py $W stress 100 ref ref
for r in 1 2 3; do python $D/run_pipeline_modes.py $W stress 100 par par_r$r; done
python $D/lock_injection.py $W data 100 5 20 lock5_hold20 par 0
for H in 10 12 15; do PBPP_STAGGER=0.5 python $D/lock_injection.py $W data 100 5 $H lockstag_hold$H par 0; done
python $D/probe_prune_is_destructive.py $W $D/results/prune_is_destructive.json
python $D/test_prototype_edges.py $W $D/results/o1_edge_cases.json
python $D/compare_runs.py $W $W/cmp_all.json
# processed-level: compare_processed.py $W/runs/<key>_ref $W/runs/<key>_*  > processed.jsonl
python $D/summarize_results.py $W/cmp_all.json $W/processed.jsonl $D/results
```
