# BumpNet on CMS 2016: data, MC, and leptoquarks (LQ) on MC (1 January 2027)

One plot per mass histogram (10 GeV bins): events on top, Z per bin below. The first 20% of the bins is not scanned. 16.4 fb⁻¹.

- **`1_data`**: the original CMS 2016 data, not smoothed. Nothing is added to it.
- **`2_MC`**: smoothed CMS simulation, Poisson fluctuated once (one pseudo-experiment). 212 of the 282 shapes were used in the training, 70 were not (`INDEX.csv`, column `shape_in_training`).
- **`3_LQ_on_MC`**: LQ pair signal (nominal cross section) added to the smoothed MC, then Poisson fluctuated once.

**Networks.** Both are numbered 152430741. DATA network (trained on smoothed data, 29 Dec): SHA-256 `7ec0ab537b2c249153b52eae279e15553ef6a6f23cf1996fe83772a2bab201f2`. MC network (trained on smoothed MC, 14 Dec): `35bf0175a38d78941a5752509a4c75a91067c9ec0a63ab4ceb457cd4c7d1e5b2`.

| folder | sample | network | histograms | max Z ≥ 3 | ≥ 4 | ≥ 5 | highest |
|---|---|---|---|---|---|---|---|
| `1_data` | data | DATA | 289 | 23 | 0 | 0 | 3.84 |
| `2_MC` | MC | MC | 282 | 21 | 1 | 0 | 4.17 |
| `3_LQ_on_MC/500_GeV` | MC + LQ 500 GeV | MC | 168 | 23 | 8 | 8 | 18.76 |
| `3_LQ_on_MC/700_GeV` | MC + LQ 700 GeV | MC | 162 | 14 | 2 | 0 | 4.47 |
| `3_LQ_on_MC/1000_GeV` | MC + LQ 1000 GeV | MC | 155 | 12 | 0 | 0 | 3.69 |

**Is the LQ found?** For each mass, the 10 histograms with the largest expected significance were chosen before the network was run. Each got 100 pseudo-experiments. "Found" = Z ≥ 5 within 2 bins of the expected peak.

| LQ mass | final state | mass | expected peak | exact Z_LR expected | median BumpNet Z | found, of 100 | same place without LQ |
|---|---|---|---|---|---|---|---|
| 500 GeV | 2 muons + 2 b-jets | m(μ2, b1) | 495 GeV | 85.45 | 20.13 | 100 | 0 |
| 500 GeV | 2 muons + 2 b-jets | m(μ1, b2) | 485 GeV | 66.80 | 14.26 | 100 | 0 |
| 500 GeV | 2 muons + 2 b-jets | m(μ1, b1) | 495 GeV | 39.22 | 12.86 | 100 | 0 |
| 500 GeV | 2 muons + 1 jet + 1 b-jet | m(μ2, b1) | 495 GeV | 34.43 | 12.89 | 100 | 0 |
| 500 GeV | 2 muons + 2 b-jets | m(μ2, b2) | 475 GeV | 52.77 | 4.95 | 49 | 0 |
| 500 GeV | 2 muons + 2 b-jets | m(μ1, μ2, b1, b2) | 1085 GeV | 32.85 | 2.01 | 1 | 0 |
| 500 GeV | the other 4 histograms | | | 25.07–36.91 | | 0 | 0 |
| 700 GeV | 2 muons + 2 b-jets | m(μ1, b1) | 695 GeV | 10.74 | 5.13 | 54 | 0 |
| 700 GeV | 2 muons + 2 b-jets | m(μ1, b2) | 675 GeV | 17.53 | 4.21 | 40 | 0 |
| 700 GeV | 2 muons + 2 b-jets | m(μ2, b1) | 645 GeV | 12.84 | 4.55 | 38 | 0 |
| 700 GeV | 2 muons + 1 jet + 1 b-jet | m(μ2, b1) | 695 GeV | 8.21 | 4.37 | 32 | 0 |
| 700 GeV | 2 muons + 2 b-jets | m(μ1, μ2, b2) | 855 GeV | 8.40 | 1.79 | 2 | 0 |
| 700 GeV | the other 5 histograms | | | 6.13–8.71 | | 0 | 0 |
| 1000 GeV | all 10 histograms | | | 0.41–1.65 | | 0 | 0 |

**Limits**
- Z is local: it does not account for looking at many bins and histograms.
- One network each, so the network's own variation is not measured.
- BumpNet underestimates wide bumps such as the LQ: compare the two lines in the lower panels (black: exact Z_LR with the background known).
- Most MC shapes were also used in the training.
- The smooth curves end where the background falls to about 1 event per bin. For LQ 700 GeV in 2 muons + 2 b-jets this cuts away 21%–72% of the signal.

**Files** in each part: `all_histograms/` by final state (`0e_2mu_0j_2b` = 2 muons + 2 b-jets), `highest_Z_…/`, `INDEX.csv`, `Z_values_per_bin.csv`. Also `1_data/not_scanned.csv` (24 histograms too short, too small or too flat), `3_LQ_on_MC/detection_rate.csv` and `summary.csv`.
