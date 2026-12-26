# BumpNet on real CMS 2016 data (289 mass histograms)

**What is shown.** One plot per histogram. Each histogram uses collisions with a fixed number of electrons, muons, jets
and b-jets (jets and b-jets are counted separately), and shows the combined mass of some of those objects in 10 GeV
bins. Top: the data, with √N error bars. Bottom: BumpNet's Z in each bin, which says how strongly a bump at that mass
stands out above a smooth background. The dotted line is Z = 5. The circle marks the highest Z; any other separate
peak with Z of 3 or more is circled too.

**Dataset.** CMS Open Data, proton-proton collisions of 2016, runs G and H, 16.4 fb⁻¹. The Z boson and the low-mass
resonances were removed from these histograms beforehand.

**Network.** BumpNet (arXiv:2501.05603), our training of 14 December 2026 (network 152430741, epoch 498), run on the
data on 26 December 2026 (cluster job 5929435).

**Window.** Each histogram runs from its first bin to its last bin with more than 1 event. The window comes from the
data alone; simulation was not used in this run or in these plots. 24 of the 313 histograms fail
BumpNet's minimum requirements and were not scanned (16: fewer than 25 bins up to the last bin with more than 1 event; 7: fewer than 100 events; 1: too flat: the first bin is less than 10 events above the last bin); see `data/not_scanned.csv`.

**The first 20% is not scanned.** BumpNet is unreliable at the start of a falling spectrum and gives false alarms
there. The first 20% of the bins of each histogram is therefore shaded grey and ignored. The data points are still
shown; the maximum Z is taken from the rest.

**Z is local.** It describes one bin in one histogram. It does not account for having looked at many bins in 289
histograms, and a search this wide is expected to produce some high values by chance.

## Results

Highest Z of 3 or more: 17 histograms. 4 or more: 1. 5 or more: 0. No histogram reaches 5, the level at which BumpNet would flag a bump.

| # | max Z | at | final state | mass of |
|---|---|---|---|---|
| 1 | 4.04 | 665 GeV | 2 electrons + 1 jet + 1 b-jet | electron 2 and b-jet 1 |
| 2 | 3.79 | 2645 GeV | 1 electron + 3 jets | electron 1, jet 1, jet 2 and jet 3 |
| 3 | 3.73 | 1455 GeV | 1 electron + 2 jets + 1 b-jet | electron 1 and b-jet 1 |
| 4 | 3.72 | 855 GeV | 1 muon + 1 jet + 2 b-jets | jet 1 and b-jet 1 |
| 5 | 3.57 | 635 GeV | 1 electron + 1 jet + 2 b-jets | electron 1 and b-jet 1 |
| 6 | 3.50 | 925 GeV | 1 electron + 1 muon + 1 jet + 1 b-jet | electron 1 and jet 1 |
| 7 | 3.38 | 1405 GeV | 1 muon + 3 b-jets | b-jet 1 and b-jet 2 |
| 8 | 3.23 | 365 GeV | 2 electrons + 2 b-jets | electron 1, electron 2 and b-jet 2 |
| 9 | 3.18 | 335 GeV | 1 electron + 1 muon + 2 b-jets | muon 1 and b-jet 1 |
| 10 | 3.18 | 1405 GeV | 1 muon + 3 jets | jet 1, jet 2 and jet 3 |
| 11 | 3.16 | 2485 GeV | 1 muon + 3 jets | jet 1 and jet 2 |
| 12 | 3.15 | 1985 GeV | 1 electron + 1 jet + 1 b-jet | jet 1 and b-jet 1 |
| 13 | 3.15 | 535 GeV | 2 electrons + 1 jet + 1 b-jet | electron 2 and jet 1 |
| 14 | 3.14 | 735 GeV | 1 muon + 1 jet + 2 b-jets | muon 1, jet 1 and b-jet 2 |
| 15 | 3.13 | 765 GeV | 2 muons + 1 jet + 1 b-jet | muon 1 and b-jet 1 |
| 16 | 3.11 | 1105 GeV | 1 muon + 1 jet + 2 b-jets | muon 1, jet 1 and b-jet 1 |
| 17 | 3.05 | 1755 GeV | 1 electron + 1 muon + 1 jet + 1 b-jet | electron 1, muon 1, jet 1 and b-jet 1 |

These plots are collected in `highest_local_excesses/`. The name means "largest fluctuations to look at". It does
**not** mean evidence of a signal. Several of them can come from the same collisions, because one final state gives
several mass histograms.

## Limits

- One network, no ensemble, so the network's own variation is not measured.
- BumpNet underestimates wide bumps.

## Files

- `all_histograms/`: all 289 plots, one subfolder for each of the 48 final states. `2e_0mu_1j_1b` = 2 electrons,
  0 muons, 1 jet, 1 b-jet; `mass_e2_b1` = mass of electron 2 and b-jet 1 (1 = highest momentum).
- `highest_local_excesses/`: copies of the 17 plots above, named by rank and Z, with their own `INDEX.csv`.
- `INDEX.csv`, `INDEX.md`: all 289 histograms, highest Z first.
- `data/bumpnet_values_per_bin.csv`: data count and BumpNet's Z for every bin (`excluded` = in the first 20%).
- `data/not_scanned.csv`: the 24 histograms that were not scanned, and why.

This folder replaces `BumpNet_CMS2016_realdata_all_histograms_2026-12-21`. In that version, 101 histograms were missing
1 to 5 good bins at the start and 3 histograms were missing altogether.
