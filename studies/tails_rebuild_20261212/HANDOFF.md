# HANDOFF — tails rebuild (exclude_outliers = false), 12–13 Dec 2026

Request: Maryna, 12 Dec 2026. Rebuild the CMS data and MC with the high-mass tail after the first empty bin KEPT in the
same histogram. No other change. Every number below is VERIFIED BY RUNNING (evidence in `evidence/`).

## How
- **Data:** `tails_build_data.py` imports the 25 Oct builder (`build_four_dataset_delivery.py`) from the clean checkout
  `checkouts/fullrun_20261025/repo_75b399e`. It replaces only `merge_and_count._split_by_first_empty_bin` with "keep
  everything". Then it runs the builder's `main()` with the 25 Oct arguments on the same 541 shards
  (`work/fullrun_20261025/data/runs`). PBS 5779247: 2 min, exit 0, 313 histograms, 311 with a tail, +19,383 entries.
- **MC:** `tails_build_mc.py` (6de9d3e builder functions, clean checkout) reads the 29 Nov build's kept scratch
  (`full/scratch_20261129`, 1,867 shards). Each record is copied to node-local disk first, because the shards are in
  WAL mode. It recomputes the combined cuts and fills main + tail. It also refills main only and compares that with
  the 29 Nov files. PBS 5779248: 1 h 58 min, 18.8 GB, exit 0. **Proof:** 78/78 files, 0 differing bins; combined
  cuts equal to the 29 Nov report for all 331 names.
- **Checks:** PBS 5779249 (`compare_old_new.py` + `start_masses.py` at 070a569): all_pass; exit 0.
- **BumpNet:** `make_bumpnet_tails.py` = the 2 Dec `crop_mc_bumpnet.py` unchanged, run with tails-kept output names.
  all_pass; common-start columns identical to 2 Dec (331 rows).
- No repository file outside this folder was edited.
- Cluster outputs: `work/tails_rebuild_20261212/{data_build,mc_build,post,checks,logs}`. The SHA-256 of the old
  inputs is the same before and after (the cropped 25 Oct data file was re-hashed separately: 08b0be76…, unchanged).

## Results
See `delivery/README.txt` (a–d, BumpNet). Six names were added in three per-process files (72648, 74900, 74906): all
entries of those samples lie in the tail. The summed-MC names are unchanged. Plots: `plots/old_vs_new_*.png`
(dimuon, e+mu, mu+jet, e+2 jets, 2e+mu).

## Delivery
`~/Desktop/CMS_delivery_tails_2026-12-12/` (86 files, 89 MB): `data/` (2), `MC/` (summed, start-masses CSV,
`per_sample/` 77), `BumpNet/` (3), README.txt, SHA256SUMS.txt (85/85 OK). File names = earlier names +
`_tailskept2026-12-12`. The earlier Mac folders verify unchanged (5/5, 158/158, 5/5).

## Cluster file count
132,346 before the jobs → 132,451 after (ceiling 140,000).

## Next
1. The technical lead reviews branch `feature/tails-rebuild-20261212` on the fork.
2. Matan uploads `~/Desktop/CMS_delivery_tails_2026-12-12/` to Maryna's OneDrive and tells her.
