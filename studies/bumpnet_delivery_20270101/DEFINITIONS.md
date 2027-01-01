# Definitions, fixed before the network was run (1 Jan 2027)

**Networks** (both are numbered 152430741; identified by the SHA-256 of `best_model.ckpt`)
- DATA network, `data_training_20261229`: `7ec0ab537b2c249153b52eae279e15553ef6a6f23cf1996fe83772a2bab201f2`. Used in part 1 and for all data.
- MC network, `full_20261214`: `35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2`. Used for everything simulated.

**Templates**
- MC: the smooth background of each of the 282 accepted shapes of `full_20261214/run/smoothed` (16.393 fb⁻¹). Window = the window of the smooth shape.
- MC + LQ: smooth background + LQ pair signal (500, 700, 1000 GeV, nominal cross section, 16.393 fb⁻¹) in the same bins. LQ events outside the window are lost and counted.
- Never used as background: raw MC, functions. A signal is never added to data.

**Pseudo-experiment (PE)**: one Poisson draw per bin of the template, `default_rng(SeedSequence(20270101, spawn_key=(s, h)))`,
with s = 0 (MC), 1 (LQ 500), 2 (LQ 700), 3 (LQ 1000), 9 (part 5) and h = position of the histogram in the sorted list of the 282 names.
Each stream gives 100 PEs. **PE number 0 is the one shown in parts 2 and 3.** The 100 PEs of the detection table and of part 4 are the same streams, so the numbers agree between the parts.

**Used bins**: bin floor(0.2 n) to the last. Every maximum is taken there. Z is local. Bins are 10 GeV.

**Z_LR**: BumpNet's `Workspace.hypo_test` at every bin centre (the loop of its `z_scan`), known background, 1-bin Gaussian hypothesis.

**Expected peak** of a histogram at one LQ mass = the used bin with the highest Z_LR of the unfluctuated template. **Expected significance** = that Z_LR.

**Top 10** of each mass = the 10 histograms with the highest expected significance: `tables/top10.csv`, made by `scripts/choose_top10.py` without the network.

**Detected** = the highest BumpNet Z within ±2 bins of the expected peak (used bins only) is ≥ 5. Counted in 100 PEs with signal and, at the same place, in the 100 PEs of the same histogram without signal.
Also given, stricter (as on 15 Dec): the highest Z of the whole histogram is ≥ 5 and lies within ±2 bins.

**Part 4**: 100 PEs for MC and for MC + LQ. Number per PE = highest Z (MC: all used bins; LQ: within ±2 bins of the expected peak). Plot = the PE closest to the median (lowest number if equal). Range = 16th to 84th percentile.

**Part 5**: template = 0.5 × (smooth MC + LQ 700), `mass_m1b0_cat_0ex_2mx_1jx_1bx`, 100 PEs. Plot = the PE whose BumpNet highest Z within ±2 bins of the expected peak is closest to the median. Nothing is tuned.
