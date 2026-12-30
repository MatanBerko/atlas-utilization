# Where do the outliers of the data-trained network come from? (30 Dec 2026; definitions, committed before the job)

Question from Maryna: with injected signals, Zmax(BumpNet) - Zmax(true) reaches -4 to -5 in the last few percent of the bins.
Saved predictions only: no training and no new prediction. Script `find_outliers.py` (reading code and definitions from
`studies/bumpnet_full_run_20261214/functions_vs_mc/make_functions_vs_mc.py`), job `job_outliers.sh`.

- **Difference** = Zmax(BumpNet) - Zmax(true); both maxima over the bins from floor(0.2 n) on. **Position** = bin of Zmax(true) / n.
- **Outlier:** |difference| > 3; also counted with > 4. "Last 5%": position >= 0.95.
- **Types:** data shape, function, combination with at least one function (split by which shape is the host), data + data, held-out data shape.
  A combination = w x host + (1-w) x the first bins of an equally long or longer partner, so a partner rarely brings its own end along.
- **Steepness** = largest ratio of neighbouring bins (left / right) of the true background within the last 5 bins.
- **Cliff** = steepness above 2. Chosen from the input shapes only, before looking at outliers: the 283 data curves reach at most 1.18
  (the 282 simulation curves of 14 Dec 1.61); of the 110 functions 87 are above 2, and 85 of them above 10.
- **Explained by the hypothesis:** the background has a cliff AND the bin of the true peak is one of the last 5 (for positive differences: the true or the BumpNet peak). All others are listed one by one.
