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

**Why the median is shown.** Every leptoquark picture shows one of the 100 draws: the one whose BumpNet significance at
the signal peak is closest to the median, which is the middle value of the 100. It is a typical draw, not a lucky or
an unlucky one. Its draw number is in the picture title. The 2D map shows the draw that is closest to the median in all
four 1D pictures together, so its number can differ from the 1D pictures'.

**How to read the numbers.** The title of each significance panel says, for example, "Median over 100 draws: 7.5 sigma
(range 6.6–8.6); >5 sigma at the signal peak (705 GeV) in 99/100". The median is the typical significance. The range
holds the middle 68 of the 100 draws (from the 16th to the 84th value): it shows how much the result moves from one
draw to another. The last part counts how many of the 100 draws reached more than 5 sigma there. The data-alone
pictures have no random part, so their values are fixed and the same as before.

**Where we look.** We take BumpNet's largest significance within ±20 GeV of a "signal peak":

- **Window B (used in the titles and in the main CSV columns):** ±20 GeV around the place where this plot's added
  leptoquark signal is expected to stand out most above the data. Because of the b-jet energy measurement, this is
  sometimes below the leptoquark mass. The orange band in the significance panel marks it.
- **Window A (extra columns `maxZ_A_...` in the CSV):** ±20 GeV around the leptoquark mass itself (480–520 or
  680–720 GeV). The headline numbers of our 16 December study used this window.

Columns of `results_100draws.csv`: `maxZ_B_median`, `maxZ_B_p16`, `maxZ_B_p84`, `maxZ_B_min`, `maxZ_B_max` are the
median, the 68% range and the lowest and highest of BumpNet's largest significance in window B; `maxZ_B_frac_gt5` is
the share of the 100 draws above 5 sigma there; the `maxZ_A_...` columns are the same for window A.
`maxZ_anywhere_median` is the median of the largest significance anywhere in the scanned range (the number circled
in the pictures). `frac_max_anywhere_outside_B` (or `_A`) is how often that largest value lies outside the window.
`shown_draw` and `shown_seed` identify the draw shown in the picture. The data-alone rows hold the fixed value.
