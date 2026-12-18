# 2D significance maps for leptoquark pair production (first version, 18 Dec 2026)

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
