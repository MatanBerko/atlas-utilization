# First real-data BumpNet scan of the CMS 2016 data, with the paper's Global Analysis Algorithm (15 Dec 2026)

**What this is.** Our trained network (run `full_20261214`, network 152430741, `best_model.ckpt` = epoch 498) is run
on the standard CMS 2016 G+H BumpNet histograms of the 13 Dec delivery. The procedure follows arXiv:2501.05603 §4.2
(Figs. 19-20), including its Global Analysis Algorithm (GAA). This is a first look for our own understanding, **not a
result to publish**. Nothing here is a signal or a discovery.

**Labels.** Every number is **VERIFIED BY RUNNING** unless marked **ESTIMATE**. Interpretations are marked
"(interpretation)".

## 1. Verdict in plain words

- **286 data histograms were scanned.** BumpNet predicted **no** local excess above 5 in any of them (first 10% of
  bins excluded).
  - So there are **0 flagged histograms and 0 families, before and after the GAA.**
  - The largest data value is **4.68**, at 145 GeV in the eμ mass (1 electron, 1 muon, no jets). That bin is the
    first one after the excluded 10%, on the turnover of the eμ spectrum, where the MC (Z = 7.3 there) and 96% of
    the pseudo-experiments also exceed 5.
  - The next largest are 4.04 and 3.79; 20 of 286 exceed 3.
- **The background expectation built from the raw MC is far higher than the data: about 110 flags and 16 surviving
  families per pseudo-experiment.**
  - Flagged histograms per pseudo-experiment, before the GAA: **109.6 ± 4.9** (range 96-122).
  - After the GAA: **15.9 ± 2.2 families** (range 10-22), holding **42.1 ± 5.0 histograms**.
  - Every one of the 100 pseudo-experiments has more flags and more families than the data.
  - The MC expectation itself, with no fluctuation, gives 69 flags and 8 families.
- **That number is not a meaningful background level. It measures the MC's own statistical noise.**
  - The summed MC is built from weighted events, so its bin-to-bin wiggles are larger than plain counting noise.
    The pseudo-experiments add counting noise on top. BumpNet, trained on smooth backgrounds, reads the wiggles as
    bumps.
  - **87%** of the pseudo-experiment flags sit within ±2 bins of a bin where BumpNet already sees Z > 3 in the
    unfluctuated MC.
  - Share of pseudo-experiments that light up, per histogram:
    - 10% where the MC's effective weight per event is below 1.5 (153 histograms);
    - 69% for weights 1.5-5 (128 histograms);
    - 99% for weights of 5 or more (5 histograms).
  - **In the 21 histograms whose MC passes the LQ report's "regular background" test, the share is 0.19% per
    histogram**, close to the 0.12% false-alarm rate from the network's evaluation.
  - The real data fluctuate around a smooth truth and do not carry the MC's wiggles. That is why the data are
    quiet while the MC-based pseudo-data are not (interpretation).
- **The bin-level "smooth MC" restriction, as asked, removes only a little of this:** 109.6 → 97.6 flags and
  15.9 → 14.5 families per pseudo-experiment.
  - The LQ spike test only catches holes (bins ≤ 0) and spikes larger than 3× the neighbours. Most wiggles here are
    smaller, ~10-30% bin-to-bin.
- **The honest comparison is with a smooth-background expectation.** At the evaluated false-alarm rate of ~0.12% per
  histogram, 286 histograms give about **0.34** expected flags (**ESTIMATE**: rate taken from simulated tests, not
  measured on this background). **The data's 0 flags are consistent with that.**
- **What the data result does and does not say.**
  - It says: on these 286 histograms, with this single network, nothing reaches 5 in the scanned range.
  - It does not say there is no new physics here. The network underestimates wide resonances (LQ test, 6-7-bin-wide
    peaks: true per-bin max Z 47.6 predicted as 20.0; 13.5 as 10.5; a true 5.0 as 4.5-4.6). See also the look-elsewhere
    caveat (§7).

## 2. Inputs and selection

**Files.** Read only; SHA-256 equal to the 13 Dec delivery's `SHA256SUMS.txt` before and after the job
(`results/input_sha256_job5808427.txt`).
- data: cluster copy `/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root`
  = delivery `BumpNet/CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_tailskept2026-12-12_data_bumpnet_cropped.root`
  (`372f325b…`).
- MC: `/storage/agrp/berkom/bumpnet/input/CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc_bumpnet_cropped.root`
  (`d6839fbe…`): summed SM MC, 77 samples, with peak removal and the Z cut on, as for the training input.
- Network: `/storage/agrp/berkom/bumpnet/work/full_20261214/run/BumpNetModel_152430741/best_model.ckpt`, epoch 498.
  No missing or unexpected keys; Anscombe on.

**Window: "common start" (Matan's decision, 15 Dec).**
- In the 13 Dec folder, data and MC were each cropped at their own highest peak. Their first edges differ in 165
  of 313 histograms.
- In 111 histograms the MC starts 1-5 bins after the data, so it has no prediction for the data's first bins.
  The first job (5804890) stopped on exactly this.
- Each histogram now starts at the **later of the two starts** (the delivery's `common_start_masses.csv` rule).
  BumpNet's own `apply_histogram_cuts` is then applied to the data from there. The window ends after the last data
  bin with > 1 event.
- The MC (and so every pseudo-experiment) uses exactly the same bins. No MC bin had to be padded at the high end.
- The start moved in 101 of the 286 histograms, by 1-5 bins (10-50 GeV).
- Check: for the 185 histograms whose start did not move, window and contents are identical to BumpNet's
  `load_ATLAS(cuts=raw_cuts)`.

**Raw cuts** (BumpNet's, from the run's config): min_num_bins 25, min_total_events 100, min_num_events 1.0,
min_first_last_drop 10.

| | histograms |
|---|---|
| in the data file | 313 |
| pass the raw cuts as delivered (data's own start) | 289 |
| **pass the raw cuts with the common start: scanned** | **286** |
| fail with the common start | 27: < 100 events 8, < 25 bins 17, flat 2 |
| pass as delivered but not with the common start | 3: `e0e1e2 3ex_0mx_0jx_1bx`, `e0m0b0 2ex_1mx_0jx_1bx`, `e0m1 1ex_2mx_0jx_1bx` |
| MC passes the raw cuts on its own (for reference) | 291 of 331 |

**Definitions** (paper §3.1/§4.2, as in our evaluation):
- first 10% excluded = bins [0, floor(0.1 n)) of the window;
- max Z and its position: over the remaining bins (bin centre, 10 GeV bins);
- local excess: each run of consecutive bins with Z > 5, at its highest bin;
- flag: max Z > 5.

## 3. What was run (step 1)

- **Job 5808427**, queue N, `#PBS -m n`, io=25, 4 CPUs, node wn009: exit 0, 19 min 50 s.
  - Script `search_predict_fast.py` (with `cluster/pbs_search_fast.sh`), which:
    - loads with BumpNet's own `load_ATLAS` and `apply_histogram_cuts`;
    - loads and calls the network exactly as the validated wrapper `../realdata_zcheck_20261215/predict_real.py`
      does (checked there against `predict.py` to 3e-4).
  - Runs on (a) the data, (b) the summed MC as is (no spike fix, no fluctuation), and (c) 100 Poisson
    pseudo-experiments of (b).
- **Pseudo-experiments.**
  - Poisson mean = max(MC, 0) per bin; 2,359 MC bins with a negative expectation were set to 0.
  - Seed for pseudo-experiment p, histogram i (in the sorted name list):
    `numpy default_rng(SeedSequence(20261215, spawn_key=(p, i)))`.
  - All 100 × 286 pseudo-experiments are kept, in the one output file.
- **Batching.** The 100 pseudo-experiments of a histogram go through the network as one batch.
  - Check: the first 3 were also run one at a time. Largest difference **4.2e-4 in Z** (float rounding; required
    < 1e-3).
- **Three jobs in all:**
  - 5804890: data's own window; stopped at the start mismatch (§2).
  - 5804893: the same as 5808427, but one histogram at a time. Too slow; stopped by me after 2 h 28 min, once
    5808427 had finished.
  - 5808427: batched, submitted in parallel with Matan's OK. Its results are used here.
- **Copy to the Mac.** `search_predictions.npz` (43 MB): SHA-256 `1306fa73…` identical on the cluster and the Mac.
- **Analysis.** `analyze_search.py` runs on the Mac and writes everything in `results/` and `plots/`.

## 4. The GAA (step 2), exactly as the paper's §4.2, and our choices

The paper's text: seeds are histograms with predicted max Z > 5. A family is the other histograms with max Z > 5 in
the same mass region, with a tolerance of two bins. Histograms whose mass is not built from the family's majority
object-type combination are rejected, with electron = muon and b-jet = jet. Of statistically correlated
histograms only one is kept. A family needs ≥ 2 histograms.

Our implementation (`analyze_search.py`):
1. **Seeds** in decreasing max Z. A histogram already in an earlier family is not used again. *(Choice: the paper
   does not say how overlapping families are resolved.)*
2. **Family:** all other flagged histograms whose max-Z position is within **±2 bins = ±20 GeV** of the seed's.
3. **Object type:** in the mass name, e/m → lepton `l` and j/b → jet `j`, as a sorted multiset ('e0b0' → `jl`,
   'm0m1' → `ll`, 'e0j0j1' → `jjl`). Members that differ from the family's majority are dropped. *(Choice: a tie
   goes to the seed's type. It occurred only in MC families that then had 1 member left.)*
4. **Correlation.**
   - Our names are `ROI_mass_<objects>_cat_<N>ex_<N>mx_<N>jx_<N>bx`. The category fixes the exact number of
     electrons, muons, jets and b-jets ("x" = exactly), so **different categories share no events**.
   - Histograms of the **same category** are different mass combinations of the same events, so they **are
     correlated**.
   - There are no inclusive selections among our names.
   - So: keep the highest-Z histogram per category within a family.
5. **Survives** with ≥ 2 histograms left.

The logic was tested on a made-up input: the type filter, the same-category drop and the ≥ 2 rule each fired as
intended.

## 5. Results (VERIFIED BY RUNNING; `results/search_tables.md`, `results/search_results.json`)

| | data | MC as is | 100 pseudo-exp.: mean ± sd [min-max] | data, smooth bins | MC, smooth bins | pseudo-exp., smooth bins |
|---|---|---|---|---|---|---|
| flagged histograms, before GAA | **0** | 69 | **109.6 ± 4.9** [96-122] | **0** | 61 | 97.6 ± 5.1 [85-111] |
| local excesses above 5 (all histograms) | 0 | 134 | 251.1 ± 11.5 | 0 | 113 | 202.5 ± 11.0 |
| candidate families (any size) | 0 | 38 | 45.7 ± 2.7 | 0 | 33 | 39.0 ± 2.7 |
| candidate families with ≥ 2 members | 0 | 16 | 26.1 ± 2.5 | 0 | 13 | 23.4 ± 2.4 |
| **families surviving the GAA** | **0** | 8 | **15.9 ± 2.2** [10-22] | **0** | 7 | 14.5 ± 2.0 [9-20] |
| histograms in surviving families | 0 | 20 | 42.1 ± 5.0 [29-58] | 0 | 18 | 38.8 ± 4.7 [27-51] |

- **The GAA reduces the pseudo-experiment flags from 110 to 42 histograms in 16 families.** That is a factor ~2.6,
  similar to the paper's factor 1.4-3 on DM background (25 → 18 and 28 → 9).
- **The 100 pseudo-experiments are a poor background reference** (§6). All 100 have ≥ 1 surviving family; the data
  have none.
- **Where the pseudo-experiment families sit:**
  - 1,586 families over the 100 pseudo-experiments;
  - mass position: 10/50/90% quantiles 235 / 665 / 1355 GeV;
  - relative position of the seed in its histogram: 0.12 / 0.29 / 0.53.
  - So they are **not** mainly at the histogram start. Only 24% of pseudo-experiment flags lie at relative position
    < 0.2, and 6% within 2 bins of the 10% cut.
- **MC as is: the 8 surviving families** are all lepton+jet (`jl`) except one `jll`. The largest:
  - 625 GeV: `e0b0` 1e1b (Z 10.6), `e0b0` 2e1b, `m0b0` 2μ1b, `e0j1` 1e2j;
  - 865 GeV: `m0j0` 1μ1j (9.2), `m0b0` 1μ1b, `e1j0` 2e2j.

  The data at the same places: BumpNet gives at most 3.46 within ±2 bins of any of these 20 MC family members
  (e.g. 1.96 is the max over the whole `e0b0` 1e1b histogram).
  Full list in `results/search_tables.md`.

**Maps in the style of paper Fig. 19** (number of histograms vs max predicted Z vs mass position; before and after
the GAA; rows: data, MC as is, average of the 100 pseudo-experiments):

![maps, all scan bins](plots/fig19_maps_all_bins.png)

The data rows are empty: no data histogram reaches 5. The MC and pseudo-experiment rows spread over 150 GeV to
4 TeV at Z 5-12. The GAA thins them but does not empty them. Same with only the smooth-MC bins:
`plots/fig19_maps_smooth_bins.png`.

![counts per pseudo-experiment vs data](plots/pe_counts_vs_data.png)

The flag and family counts per pseudo-experiment (solid) against the data (dashed): the data sit at 0, far below
every pseudo-experiment.

### 5.1 Data families and single flags (step 3)

- **Surviving data families: none.** So there are no family plots or tables.
- **Single flagged data histograms: none.**
- In place of these, the 15 data histograms with the highest predicted max Z, all below 5:

| histogram | type | window (GeV) | position (GeV) | rel. pos. | data Z | MC Z, same bin | data/MC ±2 bins | MC rel. err ±2 bins | pseudo-exp. flag rate (anywhere / ±2 bins) |
|---|---|---|---|---|---|---|---|---|---|
| e0m0 1ex_1mx_0jx_0bx | ll | 60-880 | 145 | 0.10 | **4.68** | 7.29 | 1.35 | 0.023 | 0.98 / 0.96 |
| e1b0 2ex_0mx_1jx_1bx | jl | 80-1360 | 665 | 0.45 | 4.04 | 0.00 | 1.51 | 0.31 | 0.39 / 0.00 |
| e0j0j1j2 1ex_0mx_3jx_0bx | jjjl | 300-5120 | 2645 | 0.48 | 3.79 | -0.75 | 2.63 | 0.22 | 1.00 / 0.00 |
| e0b0 1ex_0mx_2jx_1bx | jl | 100-2730 | 1455 | 0.51 | 3.73 | 0.62 | 2.71 | 0.31 | 0.83 / 0.02 |
| j0b0 0ex_1mx_1jx_2bx | jj | 120-3070 | 855 | 0.25 | 3.72 | 0.27 | 1.03 | 0.022 | 0.02 / 0.00 |
| e0b0 1ex_0mx_1jx_2bx | jl | 110-2130 | 635 | 0.26 | 3.57 | -0.94 | 1.45 | 0.036 | 0.00 / 0.00 |
| e0j0 1ex_1mx_1jx_1bx | jl | 90-1610 | 925 | 0.55 | 3.50 | 0.01 | 1.17 | 0.074 | 0.00 / 0.00 |
| m0b1 0ex_1mx_1jx_2bx | jl | 90-1220 | 205 | 0.10 | 3.46 | 5.99 | 0.97 | 0.004 | 0.83 / 0.82 |
| b0b1 0ex_1mx_0jx_3bx | jj | 130-1940 | 1405 | 0.70 | 3.38 | -0.29 | 2.26 | 0.08 | 0.00 / 0.00 |
| e0e1b1 2ex_0mx_0jx_2bx | jll | 150-1000 | 365 | 0.25 | 3.23 | 0.64 | 0.97 | 0.032 | 0.02 / 0.00 |

(Rows 11-15, all with Z 3.15-3.18, are in `results/search_tables.md`.)

- The top one is an **early-histogram** case like the paper's false positives:
  - it sits in the first bin after the 10% cut, at the turnover of the eμ spectrum;
  - the MC is higher there (7.3), and 96% of the pseudo-experiments exceed 5 at the same place;
  - the 15 Dec no-cuts study found the same eμ turnover flag.
- Data/MC is far from 1 in several electron histograms (1.5-2.7). (Interpretation: probably fake electrons
  from multijet events, which the summed MC lacks.) BumpNet does not react to a normalisation offset, only to local
  shape.
- One histogram per column of the diagnosis:

![examples](plots/examples_top_data_and_top_pe.png)

Left: the top data histogram. The data (blue) are smooth; the network's response is at the start, in data and MC
alike. Right: the histogram with the highest pseudo-experiment flag rate (`e0b0` 1e0μ1b, 100%). The MC expectation
(orange squares, with its own statistical error) jumps between neighbouring bins. BumpNet responds to the jumps in
the MC and in the pseudo-experiment (grey), and not on the data (blue, flat around 0). The data are ~2.5× the MC
here.

## 6. Why the pseudo-experiments light up: the MC-noise diagnosis

![max Z distributions and MC weight](plots/maxz_distributions_and_mc_weight.png)

- **Left:** the max predicted Z per histogram. Data: median 2.1, 99% quantile 3.7, max 4.68. MC as is: median 3.2,
  max 10.6. Pseudo-experiments: median 4.3, max 12.8. The data are clearly the quietest.
- **Right:** each point is one histogram. x = the MC's effective weight per event, the median over scan bins of
  (stat. error)² / content. A value of 1 behaves like plain counting; 4 means the MC noise is 2× the counting
  noise. y = how often its pseudo-experiments have max Z > 5. Almost all histograms with high flag rates have an
  effective weight above ~1.

| | value |
|---|---|
| pseudo-exp. flags within ±2 bins of a bin where the **unfluctuated MC** has Z > 3 | **87%** |
| MC effective weight per event: 10/50/90% quantiles over histograms | 0.04 / 1.37 / 3.9 |
| histograms with effective weight > 2 | 90 of 286 |
| pseudo-exp. flag rate per histogram, weight < 1.5 / 1.5-5 / ≥ 5 | **10% / 69% / 99%** (153 / 128 / 5 histograms) |
| LQ "regular background" histograms (no MC bin ≤ 0, no spike ≥ 3×): number | 21 |
| their pseudo-exp. flag rate per histogram | **0.19%** |
| data flags / MC flags in those 21 | 0 / 0 |
| expected flags at the evaluation's 0.12% per histogram × 286 | **0.34** (ESTIMATE) |
| share of scan bins that are "smooth" (no bin ≤ 0 or ≥ 3× spike within ±3 bins) | 59% |

- **How much the MC spikes inflate the background estimate:**
  - Removing only the bins near holes and ≥ 3× spikes (the LQ diagnostic at bin level, as asked) lowers the flags
    from 109.6 to 97.6 (−11%) and the families from 15.9 to 14.5 (−9%).
  - Restricting to the 21 histograms the LQ diagnostic calls regular brings the rate per histogram down to 0.19%,
    from 38% over all histograms.
  - So **almost all of the pseudo-experiment background comes from MC noise.** The spike diagnostic catches only
    the extreme part of it. The rest is ~10-30% bin-to-bin MC statistical scatter, which it does not test.
- (Interpretation.) A usable background expectation needs a smooth MC, for example BumpNet's own smoothed SM
  shapes, or a fit. With such a reference, the expected count would be near the 0.34 estimate above, and the data's
  0 flags would be compared with that.

## 7. Caveats

1. **MC spikes and wiggles.** The raw summed MC is not a smooth expectation (§6). Every MC-based number here (69 MC
   flags, ~110 per pseudo-experiment, ~16 families) is inflated by it and is **not** the background level for the
   data. This is the same effect found in the LQ test (raw-MC B-only alarms 36% per histogram) and in the no-cuts
   Z check (36 MC-only tail flags).
2. **Wide peaks are underestimated.** The network assumes a 1-bin-wide bump. In the LQ test a 6-31-bin-wide peak
   with a true per-bin Z of 47.6 was predicted at 20, and a true 5 at ~4.5. A wide resonance at the 5σ level in
   these data could stay below the threshold.
3. **Early-histogram false positives** (paper §4.2): the paper's surviving background families "all feature excesses
   early in the mass histogram". Our largest data value (4.68) is exactly such a case: the first bin after the 10%
   cut, with the same response in the MC.
4. **Look-elsewhere effect.** 286 histograms, each with ~100-500 bins, were scanned. A local 5 in one bin of one
   histogram is not 5σ globally: the chance that somewhere a local 5 appears from fluctuations is much larger than
   for one fixed bin. The GAA's ≥ 2-histogram rule reduces this but does not remove it. Here nothing reached 5
   locally, so the point is moot for this result, but it applies to any future flag.
5. **One network, no ensemble.** The paper uses an ensemble on real data.
6. **Window convention.** The common start (§2) shifts 101 data histograms by 1-5 bins (10-50 GeV) compared with the
   delivered cropping. The first 10% exclusion moves with it.
7. **GAA details not fixed by the paper:** overlapping families, the tie rule, and correlation decided from our
   category names (§4). The data result (0 flags) does not depend on any of them.
8. **The Z and the low-mass resonances are cut away** by peak removal and the Z cut in these standard histograms,
   as in training. This scan does not test them.

## 8. Files

In git (this folder):
- scripts:
  - `search_predict.py` (one-at-a-time version, job 5804893, stopped);
  - `search_predict_fast.py` (batched, the one used);
  - `analyze_search.py`;
  - `cluster/pbs_search.sh` and `cluster/pbs_search_fast.sh`;
- `plots/` (5 PNG);
- `results/`:
  - `search_results.json`: every number above;
  - `search_tables.md`;
  - `per_histogram.csv`: one row per histogram, with data/MC/pseudo-experiment details;
  - input, output and BumpNet md5 lists;
  - `logs/`.

On the cluster: `/storage/agrp/berkom/realdata_search_20261215/` (new; 33 entries):
- `scripts/`: first attempt;
- `scripts_v2/`, `scripts_v3/`, each with SHA256SUMS (each job verified its scripts);
- `run_5808427/search_predictions.npz`: all predictions, the pseudo-experiment counts and the seeds rule, packed in
  one file;
- `run_5804890/`, `run_5804893/`: check files only;
- `logs/`.

Other checks:
- **Nothing else was written.** Nothing to `$HOME`; `/storage/agrp/marybo/` was not touched.
- **BumpNet's code was not modified:** the md5 of `predict.py`, `dataset.py`, `Znet3.py` and `data_loading.py` is
  identical to the 15 Dec values.
- No ROOT files, data or checkpoints are in git.

**File count** (`lfs quota`, column 6): 134,759 before this task, **134,792** after it (limit 136,000).

## 9. Next (for Matan to decide)

1. **Build a smooth background expectation** and redo step 1 (c) with it. For example, BumpNet's own smoothed SM
   shapes (`full_20261214/run/smoothed`), as also proposed in the LQ report. That gives a meaningful expected count
   to set against the data's 0 flags.
2. Optionally, **run an ensemble** of networks on the data, as the paper does, before reading anything into values
   around 4.
3. **Sensitivity check on data-like conditions:** inject the 500/700 GeV leptoquarks into the data histograms (data
   + signal) and run this exact scan and GAA. That shows whether a family would form at all.
