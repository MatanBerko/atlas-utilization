# 2D significance maps for leptoquark pair production (first version, 18 Dec 2026)

> **Version 2 exists (100 GeV squares, smoothed background, window comparison, combined plot): see the section "VERSION 2" at the end.** Version 1 below is unchanged.

For Ariel's LLM paper, requested by Shikma. This is a first version: every choice is a setting (listed below) and can be changed.
Code: github.com/MatanBerko/atlas-utilization, branch `feature/lq-2d-significance-20261218`, folder `studies/lq_2d_significance_20261218/`.
Numbers are VERIFIED BY RUNNING unless marked otherwise.

## The idea
A leptoquark (LQ) pair decays as pp -> LQ LQbar -> (mu b)(mu b). If you plot only one muon+jet mass (1D), the right and wrong
muon-jet pairings mix and the signal is a broad bump. If you plot the mass of one muon+jet pair against the mass of the other (2D),
events with the right pairing pile up in a compact spot at (M, M): two equal-mass particles, each decaying to a muon and a jet.

## What is in this folder
| file | what it shows |
|---|---|
| `lq2d_M500_grid_12_pairings.png/.pdf`, `lq2d_M700_...` | (a) For one LQ mass, all 12 pairings side by side: x = mass of (muon 0 + jet A), y = mass of (muon 1 + jet B). Colour = expected significance per bin (same colour scale in all 12 panels). Grey = masked bin (see below). Red + = (M, M). Six panels say "no events": see "Why 6 of the 12 pairings are empty". |
| `lq2d_M500_best_b1b0_signal_background_Z.png/.pdf` | (b) The pairing with the highest significance, three panels: signal only (events per bin, log colour), background only (log colour), significance. M = 500: x = m(mu0, b1), y = m(mu1, b0). |
| `lq2d_M700_best_j0b0_signal_background_Z.png/.pdf` | (b) Same for M = 700; the highest single bin is in x = m(mu0, j0), y = m(mu1, b0). |
| `lq2d_M500_best_b1b0_1D_vs_2D.png/.pdf`, `lq2d_M700_best_j0b0_1D_vs_2D.png/.pdf` | (c) 1D vs 2D for the best pairing. Left: signal and background along x only (all y summed). Middle: 1D significance per bin. Right: the 2D significance map. Same events, same bins. |
| `lq2d_arrays_s_b_Z.npz` | Numbers behind the maps (numpy). For each mass M and pairing AB (e.g. `M500_b1b0_`): `s`, `s_w2` (signal yield and sum of squared weights), `b`, `b_w2` (background), `Z`, `Z_with_bkg_mc_unc` (side check), `mask`; plus `edges_gev`. Arrays are [x bin, y bin]. |
| `lq2d_summary.json` | All per-pairing numbers (masking counts, max Z, 1D Z), and the settings used. |
| `inputs/signal_2d_and_1d.npz`, `inputs/background_2d_and_1d.npz` | The 2D sums at the base 50 GeV binning (0-2000 GeV + one overflow bin up to 10 TeV), background per sample. `make_figures.py` rebuilds every figure from these two files in seconds, with any setting below. |
| `side_check_100GeV_bins/` | SIDE CHECK, not the main result: the same figures with 100 GeV bins (see "Main caveat"). |

Truth matching (task item d) was SKIPPED: the intermediate files we reused hold no generator (truth) information, so it
cannot be done without re-reading and re-matching the original simulation files. That is not easy, so it was left out as agreed.

## Settings (defaults; each can be changed)
| setting | default | where to change |
|---|---|---|
| LQ samples | LQToBMu pair M-500 (CERN Open Data record 42411) and M-700 (record 42425) | `make_signal.py` |
| Signal normalisation | the 13 Dec `LQ_signals` delivery exactly: sigma x BR x 16.393 fb^-1 / sum genWeight (scale 0.126782 for M-500, 0.125892 for M-700; NLO+NNLL cross sections 0.51467 pb and 0.064736 pb, BR(b mu) = 1). No extra scaling. | `make_signal.py` |
| Background | the full summed SM simulation, 77 samples, same weights and normalisation as the 13 Dec MC delivery | (fixed input) |
| Luminosity | 16.393 fb^-1 (2016 G+H) | |
| Object selection | the standard CMS object selection of our histogram pipeline (same muons, electrons, jets, b-tagging, overlap removal, at most 4 objects, the same trigger acceptance) | (fixed input) |
| Event selection | exactly 2 muons (mu0, mu1 ordered by pT) and 0 electrons | |
| Jet objects | b0, b1 (b-tagged) and j0, j1 (not b-tagged), as the pipeline defines them | |
| Peak removal | NONE | |
| Z-boson cut | NONE for these plots (in the pipeline it only acts on same-flavour lepton pairs, never on muon+jet masses) | |
| 10 TeV cap | entries above 10 TeV dropped (pipeline rule; the 1D checks below include it) | |
| Pairings | 12 ordered pairs (A, B) of different jet objects from {b0, b1, j0, j1}: x = m(mu0, A), y = m(mu1, B); each plot uses only events where both A and B exist | |
| Bins | 50 GeV, 0-2000 GeV on both axes (40 x 40 = 1,600 bins) | `--bin-width-gev` (a multiple of 50), `--axis-max-gev` |
| Significance | expected, no fluctuations (Asimov): Z = sqrt(2 [ (s+b) ln(1 + s/b) - s ]) per bin | `make_figures.py` |
| Masking | grey bins: background b <= 0, OR background relative MC statistical error sqrt(sum w^2)/b > 50 % | `--mask-rel-err` |
| Side check | Z with the background MC statistical uncertainty included (Cowan's Asimov formula with uncertain background); stored as `Z_with_bkg_mc_unc`, not drawn | |
| Best pairing | the pairing with the highest single-bin Z | |
| "Combined Z" (table) | square root of the sum of Z^2 over the unmasked bins: an approximate total, ESTIMATE-quality (assumes independent bins) | |

## Results (default settings)
| mass | pairing (x, y) | signal events | masked bins (b<=0 / MC error>50%) | signal in masked bins | max Z 2D | max Z 1D along x | max Z 1D along y | combined Z 2D | combined Z 1D (x) |
|---|---|---|---|---|---|---|---|---|---|
| 500 | (b0, b1) | 3452 | 1430 of 1600 (1046 / 384) | 1484 (43%) | 28.7 | 34.0 | 51.1 | 73.6 | 73.4 |
| 500 | (b0, j0) | 2294 | 1377 of 1600 (635 / 742) | 985 (43%) | 15.5 | 20.7 | 22.1 | 37.9 | 32.9 |
| 500 | (b1, b0) | 3463 | 1455 of 1600 (1014 / 441) | 1116 (32%) | 51.2 | 64.3 | 76.9 | 109.5 | 94.3 |
| 500 | (j0, b0) | 2292 | 1396 of 1600 (652 / 744) | 1188 (52%) | 23.6 | 13.3 | 30.6 | 36.7 | 25.7 |
| 500 | (j0, j1) | 364 | 1327 of 1600 (597 / 730) | 69 (19%) | 2.2 | 1.0 | 1.5 | 5.0 | 2.1 |
| 500 | (j1, j0) | 365 | 1343 of 1600 (454 / 889) | 36 (10%) | 4.6 | 1.6 | 2.5 | 7.0 | 2.2 |
| 700 | (b0, b1) | 444 | 1430 of 1600 (1046 / 384) | 311 (70%) | 4.7 | 9.8 | 16.7 | 14.1 | 19.6 |
| 700 | (b0, j0) | 291 | 1377 of 1600 (635 / 742) | 206 (71%) | 6.5 | 5.0 | 5.7 | 12.3 | 7.6 |
| 700 | (b1, b0) | 450 | 1455 of 1600 (1014 / 441) | 350 (78%) | 5.6 | 11.5 | 9.6 | 12.9 | 15.7 |
| 700 | (j0, b0) | 289 | 1396 of 1600 (652 / 744) | 200 (69%) | 7.6 | 2.8 | 6.3 | 14.6 | 5.9 |
| 700 | (j0, j1) | 45 | 1327 of 1600 (597 / 730) | 26 (57%) | 0.5 | 0.2 | 0.3 | 1.3 | 0.4 |
| 700 | (j1, j0) | 46 | 1343 of 1600 (454 / 889) | 26 (57%) | 0.4 | 0.4 | 0.7 | 0.8 | 0.5 |

"masked bins" counts bins of the 40 x 40 map; "(b<=0 / MC error>50%)" splits them into bins with no (or negative) simulated background,
and bins with some background but with a statistical error above 50 %. The 1D columns use the same masking rule on the 1D bins.

### Why 6 of the 12 pairings are empty
The pipeline keeps at most 4 objects per event (muons, electrons and b-jets first; light jets fill the remaining slots). With 2 muons,
only 2 jet objects fit: (b0, b1), (b0, j0) or (j0, j1). So b1 and j0, or any object together with j1 other than j0, never appear in the
same event, and the pairings (b0,j1), (b1,j0), (b1,j1), (j0,b1), (j1,b0), (j1,b1) are empty by construction.

### What we see
- **M = 500 GeV:** a clear compact spot at (500, 500) in the two-b-jet pairings; strongest in x = m(mu0, b1), y = m(mu1, b0):
  max Z = 51.2 per 50 GeV bin. In 1D (x only) the best bin has Z = 64.3.
- **M = 700 GeV:** the spot is visible, but most of it is masked; the highest single bin is in x = m(mu0, j0), y = m(mu1, b0)
  (Z = 7.6, vs 2.8 in 1D along x). In the two-b-jet pairings the bins at (700, 700) themselves are masked.
- The signal at these masses is very large for this luminosity (about 7,800 selected M-500 events in total), so all numbers are big.

### Main caveat: the background simulation runs out near the signal
In 2D the background simulation is spread over 1,600 bins, and around and above the LQ mass many bins have no simulated
background event at all. Those bins are masked (as asked), and they hold a large part of the signal: 32-52 % at M = 500 and
69-78 % at M = 700 in the b-jet pairings. So with the defaults, the highest single 2D bin is often LOWER than the highest 1D bin,
not because the 2D picture is worse but because the purest signal bins are thrown away. Two side checks (same code, one setting changed):

| setting changed | M-500 (b1,b0): max Z 2D / 1D | M-700 (b1,b0): max Z 2D / 1D | M-700 (b1,b0): combined Z 2D / 1D |
|---|---|---|---|
| none (defaults) | 51.2 / 64.3 | 5.6 / 11.5 | 12.9 / 15.7 |
| 100 GeV bins | 76.1 / 68.6 | 27.7 / 20.7 | 41.1 / 23.2 |
| mask only above 100 % MC error | 55.6 / 64.3 | 21.4 / 18.1 | 50.1 / 28.8 |

With 100 GeV bins (signal in masked bins: 11 % at M-500, 34 % at M-700) the 2D map beats 1D for both masses. A decision for
Shikma: the bin size, the mask threshold, or a smooth background model in place of raw simulation in the empty region.

## How it was made (short)
- Nothing was re-read from the original CMS files. The background comes from the kept intermediate files of the 29 Nov 2026 MC
  build (the files every later MC delivery was filled from), read only; the signal from the 12 Dec LQ intermediate files, put
  through the pipeline's own weighting and 4-object steps. These files store, for each event class, all muon+jet masses of every
  event in the same order; that the two masses of a plot belong to the same event was CHECKED for every one of 8,656 background
  and 12 signal pieces (identical per-event weights and trigger flags), never assumed.
- Cluster: one job (PBS 5836467), 3 minutes. File count 125,847 before, 125,858 after.

## Validation (all passed)
- The 1D histograms built from the same events agree **bit for bit** with the delivered histograms: all 16 muon+jet histograms of
  the 2-muon, 0-electron categories, for the background (14 Dec MC nopeakcut summed file) and for M-500 and M-700 (13 Dec normalised
  LQ files).
- Every 2D map summed along one axis reproduces the matching 1D histogram (e.g. m(mu0, b0) in the 2-b-jet category) to within
  3 parts in 10^14 (rounding only: the same numbers added in a different order).
- The background also equals the 13 Dec MC (with peak removal) in every bin above its peak cut.


---

# VERSION 2 (18 Dec 2026, later the same day)

Version 1 (everything above) is kept unchanged for reference. In this repository the v2 PNGs are in `figures/v2/` and `figures/v2/combined/`, the numbers in `evidence/v2/`, the combined inputs in `evidence/inputs_combined/`; the PDFs are in the Desktop delivery folder `v2/`. Code: `make_figures_v2.py`, `lq2d_combined.py`,
`make_signal_combined.py`, `extract_background_combined.py`, `make_figures_combined.py` in `studies/lq_2d_significance_20261218/`
(branch `feature/lq-2d-significance-20261218` on github.com/MatanBerko/atlas-utilization). Numbers are VERIFIED BY RUNNING
unless marked otherwise.

## What changed from version 1
1. Squares of 100 GeV instead of 50 GeV (50 GeV is still an option).
2. **The background is smoothed.** The raw simulation has squares with no simulated event near the LQ mass, simply because the
   simulation is finite, not because nature has no background there. So we spread each simulated square's events over its
   neighbours (smoothing), more where the simulation is sparse and not at all where it is precise. The significance uses the
   smoothed background; the raw-simulation version is kept as a side figure.
3. Axes 0-1500 GeV. 4. White squares = no background (masked) or no signal; one colour scale (light blue = Z near 0).
5. **Window comparison:** signal and background are added up in a 3 x 3 block of squares around (M, M) in 2D (dashed square), and
   in the matching 1D window (the same 300 GeV range of one mass, all events, any value of the other mass). Both Z are reported.
6. Only the 6 pairings that have events are drawn.
7. NEW: a **combined** plot, one point per event (folder `combined/`, explained below).

## Files in this folder
| file | what it shows |
|---|---|
| `v2_M500_grid_6_pairings`, `v2_M700_grid_6_pairings` | The 6 pairings with events, significance per square with the smoothed background, same colour scale in all 6; dashed = the window; titles give the window Z in 2D and the best 1D window Z. |
| `v2_M500_best_b1b0`, `v2_M700_best_b1b0` | The best pairing (highest 2D window Z; it is x = m(mu0, b1), y = m(mu1, b0) for both masses): signal, smoothed background, significance, and a 1D panel (signal, smoothed background, raw-simulation points) with the window shaded and the four window numbers. |
| `v2_M..._best_b1b0_side_raw_background` | SIDE FIGURE: the same with the raw (unsmoothed) simulation and the version-1 mask. |
| `v2_smoothing_check_projections` | The check of the smoothing: for each of the 6 background maps, the smoothed and raw backgrounds projected on each axis. |
| `v2_arrays_s_b_Z.npz`, `v2_summary.json` | All numbers: per mass and pairing `s`, `s_w2`, `b_smooth`, `b_smooth_var`, `b_raw`, `b_raw_w2`, `Z`, `Z_with_bkg_mc_unc`, `Z_raw`, `mask`, `mask_raw` (arrays [x, y], 15 x 15) and every setting. |
| `combined/` | The combined plot (below), its side figures, numbers, and its inputs. |
Each figure is there as PNG (viewing) and PDF (paper).

## Settings (defaults; each can be changed from the command line)
| setting | default |
|---|---|
| squares | 100 GeV (`--bin-width-gev 50` for 50 GeV) |
| axes | 0-1500 GeV on both (`--axis-max-gev`) |
| samples, normalisation, background, selection, pairings | as version 1 (LQ M-500 / M-700 pair normalised as the 13 Dec delivery; 77-sample SM simulation as the 13 Dec MC delivery; exactly 2 muons, 0 electrons; no peak removal, no Z cut) |
| background model | smoothed SM simulation (raw simulation = side figure) |
| smoothing | Gaussian in log(mass) of full width 10 % of the mass (`--smooth-width-rel 0.10`; `--smooth-space lin --smooth-width-gev 75` for a width in GeV); applied per simulated 50 GeV square, scaled by how uncertain that square is: none if its simulation error is <= 20 % (`--smooth-r-min`), full from 100 % (`--smooth-r-full`) and for empty or negative squares. Each square's events are spread with weights adding up to 1, so the total is kept exactly. |
| masking (main maps) | only squares where the smoothed background is <= 0 (white) |
| masking (raw side figures) | as version 1: raw background <= 0 or simulation error > 50 % |
| significance | Asimov, Z = sqrt(2[(s+b) ln(1+s/b) - s]); side value with the background simulation uncertainty (`Z_with_bkg_mc_unc`) |
| window | +-1 square around the square containing M (`--window-half-bins`); when M falls exactly on a square edge (always, with 100 GeV squares) the square just below M is the centre, because the measured LQ peak sits 5-45 GeV below the nominal mass. Windows: 300-600 GeV (M = 500), 500-800 GeV (M = 700). |
| 1D window | the same mass range on one axis, all events of that 1D histogram (any value of the other mass, up to 10 TeV) |
| best pairing | highest 2D window Z (`--best-pairing-by maxbin` for the highest single square) |

## Is the smoothed background faithful to the simulation?
- Same total: smoothed / raw = 1.000000 over 0-2000 GeV for every map; in the 0-1500 GeV display 0.9999-1.0000 (required: within 1 %).
- The 1D projections follow the raw histograms (figure `v2_smoothing_check_projections`). chi2/ndf is computed only over 100 GeV
  bins with at least 10 effective simulated events, where the raw error bar means something:

| background map | total smoothed / raw, 0-2000 GeV | same, 0-1500 GeV | chi2/ndf along x | chi2/ndf along y |
|---|---|---|---|---|
| (b0, b1) | 1.000000 | 1.0000 | 0.07 | 6.11 |
| (b1, b0) | 1.000000 | 1.0000 | 0.02 | 0.11 |
| (b0, j0) | 1.000000 | 1.0000 | 0.04 | 9.60 |
| (j0, b0) | 1.000000 | 0.9999 | 0.42 | 0.02 |
| (j0, j1) | 1.000000 | 1.0000 | 0.07 | 0.06 |
| (j1, j0) | 1.000000 | 1.0000 | 0.04 | 0.06 |
| combined | 1.000000 | 1.0000 | 0.03 | 0.01 |

  The two larger values each come from ONE bin, the last well-filled bin on a steep fall (m(mu1, b1) 600-700 GeV; m(mu1, j0)
  900-1000 GeV), where a single heavy simulated event sits in the next bin and is partly spread into it. There the smoothed
  background is HIGHER than raw, which lowers Z (the cautious direction).
- Above about 800 GeV the raw simulation has only a few events per bin; the smoothed and raw sums there differ by factors
  0.3-3.7, which is the noise of the raw simulation that the smoothing is meant to remove.
- Why "adaptive": a uniform smoothing smears the sharp edge of the muon + b-jet mass from top-quark decays (near 153 GeV), which
  the simulation knows very precisely (chi2/ndf 180-3,300 in a test); keeping precise squares unchanged removes that problem.
- Result check: in the window, Z with the raw background is almost the same as with the smoothed one (table below), so the
  conclusions do not depend on the smoothing.

## Results: the 6 pairings, window comparison (smoothed background)
| mass | pairing (x, y) | window (GeV) | 2D window: s / b / Z | 1D along x: s / b / Z | 1D along y: s / b / Z | 2D window Z, raw bkg | max Z per square | white squares (signal in them) |
|---|---|---|---|---|---|---|---|---|
| 500 | (b0, b1) | 300-600 | 1333 / 146.1 / **64.7** | 1996 / 2781 / 34.3 | 1954 / 287 / 72.8 | 64.5 | 47.0 | 19 of 225 (2.4 %) |
| 500 | (b1, b0) **(best)** | 300-600 | 2445 / 125.3 / **103.2** | 2724 / 673 / 74.5 | 2878 / 689 / 77.3 | 103.0 | 76.0 | 30 of 225 (1.0 %) |
| 500 | (b0, j0) | 300-600 | 1139 / 574.7 / **38.3** | 1549 / 5710 / 19.7 | 1478 / 3517 / 23.4 | 38.4 | 36.0 | 13 of 225 (0.1 %) |
| 500 | (j0, b0) | 300-600 | 1094 / 516.6 / **38.4** | 1384 / 8020 / 15.0 | 1576 / 2004 / 31.7 | 38.3 | 30.3 | 14 of 225 (0.2 %) |
| 500 | (j0, j1) | 300-600 | 120 / 2687.9 / **2.3** | 203 / 51189 / 0.9 | 190 / 10602 / 1.8 | 2.3 | 2.2 | 7 of 225 (0.0 %) |
| 500 | (j1, j0) | 300-600 | 215 / 3702.3 / **3.5** | 252 / 26676 / 1.5 | 287 / 21931 / 1.9 | 3.5 | 4.1 | 23 of 225 (0.2 %) |
| 700 | (b0, b1) | 500-800 | 135 / 4.6 / **26.2** | 239 / 377 / 11.3 | 193 / 27 / 23.2 | 27.5 | 17.7 | 19 of 225 (3.2 %) |
| 700 | (b1, b0) **(best)** | 500-800 | 267 / 5.0 / **40.5** | 309 / 74 / 25.3 | 341 / 86 / 26.2 | 39.8 | 27.2 | 30 of 225 (4.6 %) |
| 700 | (b0, j0) | 500-800 | 124 / 26.9 / **16.5** | 180 / 1097 / 5.3 | 164 / 552 / 6.7 | 16.3 | 12.2 | 13 of 225 (0.7 %) |
| 700 | (j0, b0) | 500-800 | 110 / 40.8 / **13.2** | 153 / 1829 / 3.5 | 168 / 301 / 9.0 | 13.8 | 8.2 | 14 of 225 (0.9 %) |
| 700 | (j0, j1) | 500-800 | 11 / 260.9 / **0.7** | 23 / 11809 / 0.2 | 18 / 1193 / 0.5 | 0.7 | 0.6 | 7 of 225 (0.1 %) |
| 700 | (j1, j0) | 500-800 | 24 / 290.9 / **1.4** | 28 / 4647 / 0.4 | 34 / 3443 / 0.6 | 1.3 | 2.1 | 23 of 225 (0.2 %) |

s and b are expected events in 16.393 fb^-1. "1D along x" uses the x mass only (e.g. m(mu0, b1)), all events of that histogram.

**Does 2D now beat 1D? Yes, for every pairing with b-jets:** for the best pairing, Z = 103 (2D) vs 77 (best 1D) at 500 GeV, and
Z = 40.5 vs 26.2 at 700 GeV. The 2D window keeps 78-90 % of the 1D window's signal but only about 1/5 (M-500) to 1/15 (M-700)
of its background. White squares now hold only 0-5 % of the signal (32-78 % in the b-jet pairings of version 1).

## The COMBINED plot (folder `combined/`)
**What it is.** Every event with 2 muons and 2 jets (2 b-jets, or 1 b-jet + 1 light jet, or 2 light jets) can be paired in two
ways: (muon 0 with jet A, muon 1 with jet B) or (muon 0 with jet B, muon 1 with jet A). We keep only the pairing whose two
muon-jet masses are the most similar (the smaller |m(mu0, jet) - m(mu1, jet)|), the standard choice in LQ pair searches, and
put the event in the plot ONCE, at x = m(mu0, jet), y = m(mu1, jet). (Equal differences: the first pairing.) The same is done
for the background. All other settings are the v2 settings.

**Two things to keep in mind.**
- Each event is counted once: checked: the combined plot's total equals the total of one single-pairing map per jet type, exactly
  (difference 0 for M-500, 4e-16 relative for M-700 and the background).
- Choosing "the most similar masses" pulls background events towards the diagonal x = y, on purpose: of the two pairings, we always
  take the one closer to the diagonal. This is expected and the same for signal and background; it is why the background in the
  combined plot leans along the diagonal.

**Files.** `combined_M500`, `combined_M700` (signal, smoothed background, significance, and the 1D panel with the window numbers);
`combined_M..._side_raw_background` (raw simulation); `combined_M..._side_by_jet_category` (SIDE CHECK: the same combined
choice split into 2 b-jets / 1 b + 1 light / 2 light jets; the main plot is their sum); `combined_smoothing_check_projections`;
`combined_arrays_s_b_Z.npz`, `combined_summary.json`; `inputs/` (the 50 GeV maps, from which `make_figures_combined.py`
redraws everything in seconds).

**Results.**
| mass | plot | 2D window: s / b / Z | best 1D window Z | signal in the 2D window | max Z per square |
|---|---|---|---|---|---|
| 500 | combined (all jet types) | 4919 / 6086 / **56.6** | 35.4 | 80 % of the plot's signal (63 % of all selected LQ events) | 59.0 |
| 500 | combined, 2 b-jets only (side check) | 2915 / 127.0 / **116.2** | - | 84 % | 87.0 |
| 500 | combined, 1 b-jet + 1 light jet only (side check) | 1743 / 809.0 / **48.8** | - | 76 % | 45.0 |
| 500 | combined, 2 light jets only (side check) | 261 / 5150.5 / **3.6** | - | 71 % | 4.4 |
| 500 | best single pairing (b1, b0) (v2) | 2445 / 125.3 / **103.2** | 77.3 | - | 76.0 |
| 700 | combined (all jet types) | 561 / 561 / **20.8** | 11.1 | 71 % of the plot's signal (57 % of all selected LQ events) | 19.0 |
| 700 | combined, 2 b-jets only (side check) | 336 / 5.1 / **46.9** | - | 75 % | 33.2 |
| 700 | combined, 1 b-jet + 1 light jet only (side check) | 196 / 59.9 / **18.8** | - | 67 % | 12.6 |
| 700 | combined, 2 light jets only (side check) | 29 / 499.4 / **1.3** | - | 62 % | 1.6 |
| 700 | best single pairing (b1, b0) (v2) | 267 / 5.0 / **40.5** | 26.2 | - | 27.2 |

**Fraction of signal events within +-1 square of (M, M):** 80 % (M-500) and 71 % (M-700) of the signal events in the combined
plot, which is 63 % and 57 % of all selected LQ events (the rest have fewer than 2 jets or other final states).

**Combined plot vs best single pairing.**
- The combined plot puts more of the signal at (M, M) (80 % / 71 % in the window), and 2D still beats 1D there
  (56.6 vs 35.4 at 500 GeV, 20.8 vs 11.1 at 700 GeV).
- But its window Z is LOWER than the best single pairing's (56.6 vs 103 at 500 GeV; 20.8 vs 40.5 at 700 GeV), because it
  also contains the events with light jets, whose window background is 6-100 times larger than with 2 b-jets (which processes make it up was not checked): in the window the
  background is 6,086 events (M-500) against 125 for the 2-b-jet pairing.
- Restricted to 2 b-jets (side check), the combined choice is the BEST of all: Z = 116 (500 GeV) and 46.9 (700 GeV), above the
  best single pairing (103 and 40.5), because it catches 84 % / 75 % of the 2-b-jet signal in the window with the same small
  background. The 2-light-jet events add almost nothing (Z = 3.6 and 1.3).
- Suggestion for Shikma (a choice, not made here): for the paper, the combined choice with 2 b-jets (or with at least 1 b-jet)
  is likely the clearest figure.

## Cluster and files (version 2)
Two short jobs re-read the same kept files read-only for the combined plot: PBS 5836637 (2 min 11 s) and 5836877 (1 min 25 s,
the same plus the per-jet-type split; its combined maps are bit-identical to the first). File count 125,858 -> 125,878.
