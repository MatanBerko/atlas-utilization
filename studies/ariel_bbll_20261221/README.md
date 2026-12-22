# Lepton + b-jet mass plots, real CMS 2016 data, with and without a simulated leptoquark

Real CMS 2016 data (runs G+H, 16.4 fb⁻¹). We use events with exactly two leptons of the same kind and two b-jets
(jets from b-quarks). Any extra light jets are ignored.

- `results_100draws.csv`: the BumpNet numbers for every plot (one row per plot, explained below)
- `ee_bb/`: 2 electrons + 2 b-jets (23,109 events in the data)
- `mumu_bb/`: 2 muons + 2 b-jets (31,433 events in the data)

Each of these has three folders:

- `1_data_only/`: the real data
- `2_data_plus_LQ500/`: the real data plus a simulated leptoquark of mass 500 GeV
- `3_data_plus_LQ700/`: the same with mass 700 GeV

The leptoquark decays to an electron and a b-quark (in `ee_bb`) or to a muon and a b-quark (in `mumu_bb`). It was
added as random samples ("pseudo-experiments", see below): each time, about as many simulated leptoquark events as
expected in this data set, drawn at random with a fixed, recorded seed. About 3,000 events are expected at 500 GeV
and about 400 at 700 GeV. The expected rate uses the
standard theory cross section for producing leptoquark pairs (0.515 pb at 500 GeV, 0.0647 pb at 700 GeV).

## The five pictures in every folder

"1" is the lepton or b-jet with the higher transverse momentum, "2" the other one. `l` stands for the lepton
(e or μ). Each event has two ways to pair its leptons with its b-jets:

- **straight pairing**: (lepton 1 + b-jet 1) and (lepton 2 + b-jet 2), shown in `1D_l1b1.png` and `1D_l2b2.png`
- **crossed pairing**: (lepton 1 + b-jet 2) and (lepton 2 + b-jet 1), shown in `1D_l1b2.png` and `1D_l2b1.png`

Each 1D picture shows the mass of one lepton + b-jet pair in 10 GeV bins. Below it is the significance that our
trained BumpNet network gives each bin, in standard deviations ("sigma"). The grey band was not scanned: it lies
before BumpNet's window or in that window's first 10%. In the leptoquark folders the grey line is the data alone,
for comparison, and the dashed orange line marks the leptoquark mass.

`2D_both_pairings.png` shows both pairings in one map in 50 GeV squares. **Each event appears twice**: once at
(m(l1,b1), m(l2,b2)) and once at (m(l1,b2), m(l2,b1)). In the leptoquark folders an orange ring marks (M, M). One of
the two pairings of a leptoquark event is usually the right one, so the leptoquarks gather near the ring.

## 100 random draws (pseudo-experiments)

**What a pseudo-experiment is.** The real data contain no leptoquark, so we add simulated leptoquark events to them.
How many events land in each bin is random, just as it would be in a real experiment. One random draw can be lucky
or unlucky, so we repeated it 100 times with different random seeds and ran BumpNet on each. The data part stays the
same real data every time; only the added leptoquark events change.

**Why the median is shown.** Every leptoquark picture shows one of the 100 draws: the one whose BumpNet significance in
the signal region is closest to the median, which is the middle value of the 100. It is a typical draw, not a lucky or
an unlucky one. Its draw number is in the picture title. The 2D map shows the draw that is closest to the median in all
four 1D pictures together, so its number can differ from the 1D pictures'.

**How to read the numbers.** The title of each significance panel says, for example, "Median over 100 draws: 7.5 sigma
(range 6.6–8.6); >5 sigma at the signal region (600–730 GeV) in 99/100". The median is the typical significance. The range
holds the middle 68 of the 100 draws (from the 16th to the 84th value): it shows how much the result moves from one
draw to another. The last part counts how many of the 100 draws reached more than 5 sigma there. The data-alone
pictures have no random part, so their values are fixed and the same as before.

**Where we look.** We take BumpNet's largest significance in the scanned bins inside a window:

- **Signal region (used in the titles and in the main CSV columns):** all bins where the added leptoquark signal is
  expected to be at least half as high as at its own maximum, as one connected range. We use it because the signal can
  be broad and shifted below the leptoquark mass by the b-jet energy measurement. For the "lepton 2 + b-jet 2" plots it
  is very wide (e.g. 200–720 GeV), but BumpNet's highest point inside it is always near the leptoquark mass. The orange
  band in the significance panel marks it.
- **`nominal_mass_pm20` (extra CSV columns):** ±20 GeV around the leptoquark mass itself (480–520 or 680–720 GeV); the
  headline numbers of our 16 December study used this window.
- **`expected_peak_pm20` (extra CSV columns):** ±20 GeV around the single point where the added signal is expected to
  stand out most above the data; this narrow box can miss a broad signal.

Columns of `results_100draws.csv`: `signal_region_gev` is the region; `maxZ_signal_region_median`, `_p16`, `_p84`,
`_min`, `_max` are the median, the 68% range and the lowest and highest of BumpNet's largest significance in it;
`maxZ_signal_region_frac_gt5` is the share of the 100 draws above 5 sigma there. The `maxZ_nominal_mass_pm20_...` and
`maxZ_expected_peak_pm20_...` columns are the same for the two other windows. `maxZ_anywhere_median` is the median of
the largest significance anywhere in the scanned range. The `frac_max_anywhere_outside_...` columns say how often that
largest value lies outside each window. `shown_draw` and `shown_seed` identify the draw in the picture, and
`data_alone_maxZ_signal_region` is the value with no leptoquark added. The data-alone rows hold the fixed value.
