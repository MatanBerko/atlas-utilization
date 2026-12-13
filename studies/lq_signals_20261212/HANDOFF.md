# HANDOFF — CMS LQ signal samples (12 Dec 2026)

Maryna's request (12 Dec 2026): 7 LQToBMu signal samples, one histogram file each, `min_events_per_fs = 1`,
`exclude_outliers = false`, the background MC chain unchanged. Decisions D1–D4 are in Matan's prompt of 12 Dec:
- plain variants only;
- no normalisation;
- two versions, standard and nopeakcut;
- no cropping, TH1D with exact Sumw2.

Branch `feature/lq-signals-20261212` (fork only), from `origin/feature/nominal6-additions-20261128` (cde4fba).
No existing file was changed. Every number below is VERIFIED BY RUNNING.

## Records (portal API, `make_samples.py` → `samples.json`)
42411 M-500_pair, 42425 M-700_pair, 42293 M-1000_pair, 42311 M-1300_pair, 42319 M-1500_pair,
42331 M-1600_single, 42347 M-2000_single. Each has 1 file with 50,000 events. There is no cross section in the
record metadata or in the files.

## Code
- `lq_build.py` calls `build_mc_delivery.py`'s own functions:
  - normalisation factor 1.0;
  - main part and tail merged;
  - `standard` = `combined_cuts` on the one sample; `nopeakcut` = `peak_mass None`.
- `lq_event_sums.py` re-runs the unchanged driver with `mc_sibling_arrays` wrapped, plus a direct read of
  all events. "Selected" means the five-flag union.
- `cross_check_background.py` runs `build_mc_delivery.py` unchanged with a throwaway registry
  (σ = 1, CROSS-CHECK ONLY) and compares main parts / norm.
- `compare_shards.py`: production vs audit shards.
- `lq_checks.py`: checks a–e, table, PNGs.
- `test_lq_build.py`: 28/28 on synthetic jobs.

## Cluster (wipp-home; wipp-campus "No route to host")
Work dir `/storage/agrp/berkom/atlas-utilization/work/lq_signals_20261212/`. Code checkout
`checkouts/lq_signals_20261212/repo_f228095…`.

| job | id | result |
|---|---|---|
| production, `pbs_mc_pilot.sh` unchanged, pin 6de9d3e | 5775636[] | 7/7 exit 0 |
| event sums | 5775637[] | 7/7 exit 0 |
| build + cross-check | 5775638 | 14 ROOT files written; cross-check all pass; then exit 1 in `compare_shards.py` (wrong audit path, fixed in cdae544) |
| shard comparison, fixed script | 5775895 | exit 0, 7/7 identical |

- `tmp_build/samples.tsv` and an empty `scratch/` are left over from the stopped job; they were not deleted.
- File count (`lfs quota`): 130,013 before, 131,987 after the checkout clone, 132,335 at the end.

## Results (`delivery_20261212/checks.json`, all pass)
- a: 50,000 read = portal = Runs tree, every sample.
- b: 96.6–97.2 % of events selected; Σ genWeight from 66,546.9 (M-500) down to 2.709 (M-2000).
- c: 159–186 TH1D per file, 1000 bins, no NaN/inf, no negative content or variance.
- d: same names; nopeakcut ≥ standard everywhere and equal where standard is filled; peak removal removes
  35–46 % of each sample's weight.
- e: the summed m0b0 peak lies 5–45 GeV below the nominal mass. 75–91 % of the selected weight has an m0b0
  entry.
- Cross-check against `build_mc_delivery.py`: ≤ 3.0e-15.

## Delivery
`~/Desktop/CMS_LQ_signals_2026-12-12/`: 14 ROOT files + README + CSV + 2 PNGs + SHA256SUMS
(`shasum -c` 18/18 OK; ROOT sha256 equal to the cluster's). Not uploaded.

## Next
1. The technical lead reviews the branch.
2. Matan uploads the folder to Maryna's OneDrive and tells her.
