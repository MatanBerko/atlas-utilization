# Real-data Z check, linear mass axis (15 Dec 2026)

The 6 plots of `studies/realdata_zcheck_20261215/plots/` (branch `feature/realdata-zcheck-20261215`, commit 29e4e89),
remade with a **linear** invariant-mass axis for Maryna; the event axis stays logarithmic. Nothing else changed:
same histograms, same predictions, same shading (first 10% of bins) and 91.2 GeV line.

These are the **no-cuts histograms**: peak removal and the Z cut were switched off for this check only. BumpNet
prediction only; no smoothing involved.

- Input: `/storage/agrp/berkom/realdata_zcheck_20261215/run_5804367/predictions.npz` (job 5804367, read only),
  SHA-256 `e1ab358a891c6255d5742a735da17adfbbe5cd539c65784a9f707df14ebf5911`, identical on the cluster, in the Mac copy and in
  the 15 Dec record. It holds the data and MC histograms of
  `/storage/agrp/berkom/cms_nocuts_20261215/bumpnet_firstpositive/` and both predictions.
- Script: `plot_zcheck_linear.py predictions.npz plots` (Mac, conda env `hep`).
- Plots: `plots/zcheck_linear_<histogram>.png` (6).
