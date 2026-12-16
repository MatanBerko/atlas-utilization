# BumpNet on CMS 2016 data: leptoquark injection test (16 Dec 2026)

**What this is.** A proof-of-concept test. We added a simulated new particle, a leptoquark (LQ), to the real CMS
2016 data, then asked whether BumpNet finds it. BumpNet is a neural network trained only on CMS simulation (MC). The
same test with simulated background (MC) instead of real data is included for comparison.

**Nothing here is a discovery.** Every signal in these files was put in by us. The real data alone give **no**
BumpNet signal (0 flagged histograms, 0 families).

Numbers come from running the code (VERIFIED BY RUNNING), except where a column name or a note says **ESTIMATE**.
Prepared by the CMS side of the BumpNet project (Matan Berko). Analysis code and the full report are in the
`atlas-utilization` fork (MatanBerko), folder `studies/lq_injection_data_20261216/`.

## 1. Results in brief

- **The real data alone:** BumpNet flags nothing. It scanned 289 histograms, and the largest value was 4.68, below
  the threshold of 5.
- **Data + LQ at its predicted cross section ("nominal"):**
  - **LQ 500 GeV** forms a family at the right mass in **100 of 100** pseudo-experiments.
    - The family holds 2 histograms, both "muon 2 + b-jet 1" mass combinations. One comes from events with
      2 muons and 2 b-jets, the other from events with 2 muons, 1 jet and 1 b-jet.
    - Mass 495 GeV; predicted max Z about 20.
  - **LQ 700 GeV** forms a family in **29 of 100**.
    - The best single histogram detects it in 99 of 100. The family usually fails only because no second event
      category reaches 5.
  - **LQ 1000-2000 GeV**: no family. The signal is too small at its predicted cross section.
- **Data + LQ scaled to an expected 5σ in its best histogram ("z5"):**
  - No family at 500 or 700 GeV.
  - 4% at 1000 and 1300 GeV, 1% at 1500 GeV, 0% at 1600 and 2000 GeV.
  - The best single histogram alone does better: 52% (500), 87% (700) and 72% (1000 GeV).
  - A family needs a second, statistically independent event category above 5, and at the 5σ scale the second
    category is too weak.
- **False families in the data-based test:** **none** in 1,400 pseudo-experiments (7 samples × 2 strengths × 100).
  - Only 2 families sit outside ±20 GeV of the LQ mass. Both are the LQ itself, 25 GeV below the nominal mass, at
    1000 and 1300 GeV (z5).
  - The data alone have 0 families.
- **MC-based test (the same GAA on the 15 Dec MC-based pseudo-experiments):**
  - Families at the LQ mass: 100% (500), 92% (700), 46% (500, z5) and 22% (700, z5).
  - But **5-8 false families per pseudo-experiment**, with or without signal.
  - Even with no signal, a family happens to sit at the LQ mass in 1-29% of pseudo-experiments.
  - This is noise from the weighted MC (see the caveats), not physics. The data-based test does not have it.

## 2. Files

| file | content |
|---|---|
| `results_summary.csv` | one row per LQ sample × strength × background type: how often the LQ is found, how many false families |
| `results_families.csv` | one row per family (grouped over the 100 pseudo-experiments): where, what, how strong, how often. Holds every family at the LQ mass, and every other family seen in ≥ 5% of pseudo-experiments |
| `results_families_all.csv` | the same, with every family (also those seen once) |
| `plots/summary_detection_false_families.png` | detection rate and false families, data vs MC, all samples |
| `plots/fig20_<sample>.png` | maps in the style of the BumpNet paper's Fig. 20, one per sample (§5) |
| `plots/fig18_data_<sample>_<strength>.png` | the 3 best histograms of a sample, in the style of the paper's Fig. 18 (§5) |
| `README.md` | this file |

## 3. Terms in plain language

- **Histogram.** A count of collision events versus an invariant mass in GeV, in bins of 10 GeV. Example name:
  `ROI_mass_m1b0_cat_0ex_2mx_0jx_2bx_width_10.0`.
  - `mass_m1b0`: the mass is built from **muon 2 and b-jet 1**. Objects are numbered from 0 by decreasing
    transverse momentum, so `m0` is the leading muon, `m1` the second muon and `b0` the leading b-jet.
    The letters are e = electron, m = muon, j = jet (not b-tagged), b = b-jet.
  - `cat_0ex_2mx_0jx_2bx`: the event category. The event has **exactly** 0 electrons, 2 muons, 0 jets and
    2 b-jets ("x" = exactly). Categories never overlap, so two different categories share no events.
  - `width_10.0`: 10 GeV bins.
- **Final-state category.** The `cat_…` part, written out, e.g. "0 electrons, 2 muons, 0 jets, 2 b-jets".
- **Object combination.** The objects whose combined mass is histogrammed, e.g. "muon 2 + b-jet 1".
- **Object combination type.** The same, with electrons and muons both counted as "lepton", and jets and
  b-jets both counted as "jet". For example, "muon 2 + b-jet 1" → "lepton + jet". The family rule (GAA) compares
  this type.
- **Predicted Z (BumpNet's output).** For every bin, BumpNet predicts the local significance of a bump: how many
  standard deviations the data in that bin stand above a smooth background. The network estimates that background
  itself. **Max Z** is the largest value in a histogram, **ignoring the first 10% of its bins**, where the falling
  spectrum often fakes bumps. A histogram is **flagged** if its max Z is above 5.
- **Mass position.** The bin centre (GeV) where the max Z sits.
- **GAA (Global Analysis Algorithm),** from the BumpNet paper (arXiv:2501.05603, §4.2). It turns single flags into
  **families** in five steps:
  1. Take the flagged histogram with the highest max Z as a seed.
  2. Collect all other flagged histograms whose max Z sits within ±20 GeV (±2 bins) of it.
  3. Keep only those with the family's most common object combination type.
  4. Keep at most one histogram per final-state category, the one with the highest Z. Histograms of the same
     category reuse the same events, so they are not independent evidence.
  5. A family survives if ≥ 2 histograms remain.

  Repeat with the next unused flagged histogram as seed. A surviving family is evidence that the same excess appears
  in independent event samples.
- **Family at the LQ mass.** A surviving family whose mass position is within ±20 GeV of the LQ's nominal mass
  (500, 700, … GeV).
- **False family.** Any other surviving family.
- **Pseudo-experiment (PE).** One simulated repetition of the experiment, 100 per case. In each one, the injected
  LQ signal is drawn as whole numbers of events with Poisson statistics, around the expected signal, bin by bin.
  - **Data-based:** the real data counts, unchanged, plus the drawn signal.
  - **MC-based:** the whole histogram (SM simulation + signal) is drawn with Poisson statistics.
- **Nominal.** The LQ at its predicted cross section times branching ratio, for 16.393 fb⁻¹:
  - pair production at NLO+NNLL;
  - the 1600 and 2000 GeV single-production samples at LO (approximate).
- **z5 (scaled).** The signal multiplied by a factor, separately per sample, so that its best histogram reaches
  an **expected significance of exactly 5** (**ESTIMATE**).
  - Expected significance per bin: Z = √(2[(s+b)·ln(1+s/b) − s]). Here s is the expected signal; b is the real
    data count (data-based) or the MC prediction (MC-based). Bins with b = 0 are skipped.
  - The best value is taken over the histogram, ignoring its first 10%.
  - The scale factors are in `results_summary.csv`. They differ between data and MC, because b and the histogram
    ranges differ.
- **Best histogram.** The histogram of a sample with the highest expected significance. **Best-histogram
  detection:** BumpNet's max Z > 5 within ±20 GeV of that histogram's expected peak.
- **No-signal reference.**
  - Data: the data alone, which have 0 families.
  - MC: the 15 Dec MC pseudo-experiments without any signal, on the same histograms.

## 4. Column definitions

### `results_summary.csv`

| column | meaning |
|---|---|
| `sample` | LQ sample: mass and production (`pair` or `single`); LQ → b + muon |
| `lq_mass_GeV`, `production` | nominal LQ mass; pair or single production |
| `strength` | `nominal` or `z5` (§3) |
| `signal_scale_factor` | factor applied to the nominal signal (1 for nominal) |
| `background` | `data` = real CMS 2016 data + signal; `MC` = SM simulation + signal (15 Dec test) |
| `n_pseudo_experiments` | 100 |
| `detection_fraction_family_at_LQ_mass` | share of the 100 PEs with ≥ 1 family at the LQ mass (±20 GeV) |
| `mean_false_families_per_pe`, `sd_false_families_per_pe` | false families per PE: mean and standard deviation |
| `mean_flagged_histograms_per_pe` | flagged histograms (max Z > 5) per PE, before the GAA |
| `reference_family_at_LQ_mass_without_signal` | the same detection measure without any signal (data alone: 0 or 1; MC: share of the no-signal PEs) |
| `reference_false_families_without_signal` | families per PE without any signal (data alone: 0) |
| `best_histogram`, `best_histogram_final_state`, `best_histogram_objects` | the best histogram (§3) and its name in words |
| `best_expected_peak_GeV` | where its expected significance peaks |
| `best_expected_maxZ_ESTIMATE` | its expected max significance (ESTIMATE; exactly 5 for z5) |
| `best_predicted_maxZ_mean`, `best_predicted_maxZ_sd` | BumpNet's max Z in that histogram over the 100 PEs |
| `best_histogram_detection_fraction` | share of PEs where BumpNet's max Z > 5 within ±20 GeV of the expected peak |

### `results_families.csv` (and `results_families_all.csv`)

Families from the 100 pseudo-experiments are grouped into one row when they have the same object combination type
and sit within ±20 GeV of each other.

| column | meaning |
|---|---|
| `sample`, `lq_mass_GeV`, `strength`, `background` | as above |
| `at_LQ_mass` | `yes` if the row's median mass position is within ±20 GeV of the LQ mass |
| `n_families_outside_pm20GeV_of_LQ_mass` | families in this row that individually sit just outside ±20 GeV. They count as "false" in the summary |
| `fraction_of_pseudo_experiments` | share of the 100 PEs in which this family appears |
| `mass_position_GeV_median`, `_min`, `_max` | mass position of the family (GeV) |
| `object_combination_type` | e.g. "lepton + jet" (§3) |
| `lead_histogram` | the histogram that most often has the highest Z in the family |
| `lead_final_state_category`, `lead_object_combination` | its name in words |
| `predicted_maxZ_median`, `_min`, `_max` | BumpNet's max Z of that leading histogram, over the PEs where the family appears |
| `n_histograms_median`, `n_histograms_max` | number of histograms in the family, after the GAA |
| `members_with_fraction_of_PEs` | every histogram that was ever a member, written `objects category (share of the 100 PEs)` |

## 5. Plots

- **Fig.-18 style** (`fig18_data_<sample>_<strength>.png`): the 3 best histograms of a sample, using
  pseudo-experiment 0.
  - Top: data alone (blue) and data + injected signal (orange), log scale.
  - Middle: the injected signal (orange, whole events) and the expected signal (black).
  - Bottom: BumpNet's predicted Z for data + signal (orange) and data alone (blue), and the expected per-bin
    significance (black dashed, ESTIMATE).
  - Grey band: the excluded first 10% of bins. Dotted line: LQ mass. Horizontal line: Z = 5.
- **Fig.-20 style** (`fig20_<sample>.png`): every histogram that ends up in a surviving family, after the GAA, over
  the 100 PEs.
  - x: mass position; y: BumpNet's max Z; colour: histograms per PE.
  - Panels: data-based nominal and z5 (top); MC-based nominal and z5 (bottom). The panel titles give the detection
    rate and the false families.

## 6. Inputs and network

- **Data:**
  - Content: CMS 2016 runs G+H, 16.393 fb⁻¹, the standard CMS selection of this project.
  - Version: rebuilt with the peak removal switched off and the Z cut (110 GeV) on.
  - Control, passed: with the standard peak removal applied, the data alone equal the standard BumpNet data
    histograms (delivery of 13 Dec 2026) in all 313 histograms, bin for bin.
- **Processing of data + signal**, applied to the sum, as for real data:
  - the standard peak removal: start at the highest bin;
  - cropping;
  - BumpNet's own histogram cuts: ≥ 25 bins, ≥ 100 events, end after the last bin with > 1 event, first bin ≥ 10
    above the last.
- **Signals:** 7 LQ → b μ samples, 500-2000 GeV, pair and single production, normalised to σ × BR × 16.393 fb⁻¹.
  Delivery of 14 Dec 2026.
- **MC background (comparison only):** the summed SM simulation, 77 samples, from the 15 Dec test.
- **Network:**
  - One BumpNet network (run `full_20261214`, network 152430741, best checkpoint, epoch 498).
  - Trained on CMS simulation and on generated functions.
  - Evaluated false-alarm rate: 0.12% per histogram on generated tests.
  - BumpNet's own code was not changed.

## 7. Caveats: please read before using these numbers

1. **The network underestimates wide peaks.**
   - BumpNet was trained on bumps about 1 bin wide. These LQ peaks are **6-31 bins wide** (60-310 GeV at half
     maximum), because the b-jet mass resolution is much wider than our 10 GeV bins.
   - Example: an expected significance of 41.9 (500 GeV, nominal) is predicted as about 20.
   - A real wide resonance at the 5σ level could stay below the threshold.
   - The width of a flagged excess is not given by BumpNet.
2. **The MC-based false families are inflated by MC weight fluctuations.**
   - The summed simulation is built from weighted events. Its bin-to-bin wiggles and holes are larger than real
     counting noise, and BumpNet reads them as bumps. That is why the MC-based test shows 5-8 false families per PE.
   - The data-based test does not have this problem. The data alone show 0 families.
   - The MC-based detection rates should be read against their no-signal reference
     (`reference_family_at_LQ_mass_without_signal`).
3. **Single network.** The paper uses an ensemble of networks on real data. Here one network was used, so the
   results carry that network's individual quirks.
4. **Local vs global significance.**
   - BumpNet's Z is a **local** significance: one bin of one histogram.
   - About 290 histograms, each with 100-500 bins, are scanned. So a local 5 somewhere is much more likely than in
     one fixed bin (the "look-elsewhere effect").
   - The GAA's need for ≥ 2 independent categories reduces this but does not remove it. No global significance
     was computed here.
5. **The "z5" strength is an ESTIMATE and is defined per background.**
   - It uses a simple per-bin formula with the data (or MC) counts as background.
   - For the high-mass samples, the real-data histograms end earlier than the MC ones. The data are near zero
     there, and those bins are skipped. So much larger factors are needed, e.g. ×2975 for 2000 GeV vs ×660 with
     MC. That is hundreds of injected events in a region with almost no data, which the network was not trained on.
   - A different 5σ definition, such as a likelihood fit to the whole peak, would give other factors.
6. **Event categories matter for the GAA.**
   - The LQ signal is concentrated in one category: 2 muons and 2 b-jets. Several of its histograms (`m1b0`,
     `m0b1`, `m1b1`) share those events, so they count only once.
   - A family therefore needs a second category, e.g. 2 muons + 1 jet + 1 b-jet, to pass 5 as well.
7. **These are injection tests, not a search result.** The real data alone show no family.
