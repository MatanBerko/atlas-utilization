# BumpNet on real CMS 2016 data: the corrected leptoquark test and new final states

Real CMS 2016 data (runs G+H, 16.4 fb⁻¹). BumpNet is our trained network that looks for bumps in mass histograms;
below each histogram it shows the significance it gives each bin, in standard deviations ("sigma").

**The real data contains no injected signal. The injected bμ signal in μμ+b shows what a leptoquark would look like;
the other final states are the real data, to check whether a signal is present.**

What was injected: only a simulated leptoquark that decays to a **b-quark and a muon** (pair production, mass 500 or
700 GeV, at the standard theory rate: about 8,400 produced pairs at 500 GeV and 1,060 at 700 GeV in this data set).
It was injected only in the final states with two muons and b-jets (`mumu_bb` and `mumu_b`). The leptoquark that decays to a
b-quark and an electron, used in an earlier version, is not used here.

## Folders

One folder per final state. Each has `data_alone/`; only `mumu_bb/` and `mumu_b/` also have `data_plus_LQbmu500/`
and `data_plus_LQbmu700/` (the bμ leptoquark added at 500 or 700 GeV).

- `ee_bb/`: 2 electrons + 2 b-jets: m(e1, b1), m(e2, b2), m(e1, b2), m(e2, b1) (`1D_l1b1` ... `1D_l2b1`, l = e) and
  the 2D map of both pairings (`2D_both_pairings`). Data alone.
- `emu_bb/`: 1 electron + 1 muon + 2 b-jets: m(e, b1), m(e, b2), m(μ, b1), m(μ, b2). Data alone.
- `mumu_bb/`: 2 muons + 2 b-jets, all its pictures together: m(μ1, b1), m(μ2, b2), m(μ1, b2), m(μ2, b1)
  (`1D_l1b1` ... `1D_l2b1`, l = μ), the 2D map of both pairings (`2D_both_pairings`), and m(μ1, μ2) (`1D_mumu`),
  m(b1, b2) (`1D_bb`), m(μ1, μ2, b1, b2) (`1D_mumubb`). Data alone and data + leptoquark.
- `mumu_bj/`: 2 muons + 1 b-jet + 1 ordinary jet: m(μ1, b), m(μ2, b), m(μ1, j), m(μ2, j). Data alone.
- `mumu_jj/`: 2 muons + 2 ordinary jets (no b-jet): m(μ1, j1), m(μ1, j2), m(μ2, j1), m(μ2, j2). Data alone.
- `mumu_bbjj/`: 2 muons + 2 b-jets + at least 2 ordinary jets: m(μ1, b1, j1, j2), m(μ1, b2, j1, j2),
  m(μ2, b1, j1, j2), m(μ2, b2, j1, j2). Data alone.
- `mumu_b/`: 2 muons + 1 b-jet: m(μ1, b), m(μ2, b). Data alone and data + leptoquark.
- `results.csv`: one row per 1D picture (explained at the end).
- `lq_bmu_counts_by_final_state.csv`: where the bμ leptoquark events would land (for reference only, see below).

The `ee_bb/` and the four μ + b-jet and 2D pictures in `mumu_bb/` are the 22 December pictures. In `mumu_bb/` the
leptoquark pictures with μ + b-jet masses and the 2D map show whole-event random draws (22 December); the m(μ1, μ2),
m(b1, b2) and m(μ1, μ2, b1, b2) pictures show their own random draws.

"1" is the object with the higher transverse momentum, "2" the other one. The electric charge is not used.

## How the final states are made

Each event goes into exactly one final state, by its numbers of electrons, muons, b-jets and ordinary jets. Our
pipeline keeps at most 4 objects per event: leptons and b-jets first, ordinary jets only in the slots that are left.
So "2 muons + 2 b-jets" also holds events with extra ordinary jets, and "2 muons + 1 b-jet + 1 jet" also holds events
with more jets. Histogram names in the pipeline:

| folder | pipeline final state | histograms (pipeline names, ROI_mass_<x>_cat_<final state>_width_10.0) -> picture |
|---|---|---|
| ee_bb | 2ex_0mx_0jx_2bx | e0b0, e1b1, e0b1, e1b0 -> 1D_l1b1, 1D_l2b2, 1D_l1b2, 1D_l2b1 |
| emu_bb | 1ex_1mx_0jx_2bx | e0b0, e0b1, m0b0, m0b1 -> 1D_e_b1, 1D_e_b2, 1D_mu_b1, 1D_mu_b2 |
| mumu_bb | 0ex_2mx_0jx_2bx | m0b0, m1b1, m0b1, m1b0 -> 1D_l1b1, 1D_l2b2, 1D_l1b2, 1D_l2b1; m0m1, b0b1, m0m1b0b1 -> 1D_mumu, 1D_bb, 1D_mumubb |
| mumu_bj | 0ex_2mx_1jx_1bx | m0b0, m1b0, m0j0, m1j0 -> 1D_mu1_b, 1D_mu2_b, 1D_mu1_j, 1D_mu2_j |
| mumu_jj | 0ex_2mx_2jx_0bx | m0j0, m0j1, m1j0, m1j1 -> 1D_mu1_j1, 1D_mu1_j2, 1D_mu2_j1, 1D_mu2_j2 |
| mumu_bbjj | not a pipeline final state (see below) | m0j0j1b0, m0j0j1b1, m1j0j1b0, m1j0j1b1 -> 1D_mu1_b1_jj, 1D_mu1_b2_jj, 1D_mu2_b1_jj, 1D_mu2_b2_jj |
| mumu_b | 0ex_2mx_0jx_1bx | m0b0, m1b0 -> 1D_mu1_b, 1D_mu2_b |

**`mumu_bbjj` (Ariel's item 4: 2 muons + 2 b-jets + 2 jets).** Because of the 4-object rule this is not one of the pipeline's final
states. But the stored per-file results of the data production still hold these masses for events with 2 muons, 2
b-jets and at least 2 ordinary jets (the two leading ordinary jets are used). We read them from those stored results;
no new production was needed. The same reading reproduces the delivered 2-muon + 2-b-jet histogram exactly.

**Z cut.** As in all our deliveries, masses that contain two muons (here m(μ1, μ2) and m(μ1, μ2, b1, b2)) start at
110 GeV: everything below is removed, to keep out the large Z-boson peak.

## Where the bμ leptoquark events would land (for reference only)

From the simulated leptoquark (same object selection and final states as the data). "Share" is the share of all
leptoquark events expected in the data set.

| final state | 500 GeV: expected events (share) | 700 GeV: expected events (share) |
|---|---|---|
| 2 muons + 2 b-jets | 3,463 (41%) | 450 (42%) |
| ... of which with at least 2 more ordinary jets (`mumu_bbjj`) | 1,385 (16%) | 201 (19%) |
| 2 muons + 1 b-jet + 1 jet | 2,299 (27%) | 293 (28%) |
| 2 muons + 2 jets, no b-jet | 366 (4.3%) | 46 (4.4%) |
| 2 muons + 1 b-jet | 118 (1.4%) | 10 (1.0%) |
| 1 electron + 1 muon + 2 b-jets | 2.3 (0.03%) | 0.3 (0.02%) |
| 2 electrons + 2 b-jets | 0 | 0 |

The raw numbers of simulated events and the data counts are in `lq_bmu_counts_by_final_state.csv`. About 10% of
the leptoquark events fall in none of the final states with histograms (for example, a muon was not found).

**Why a bμ leptoquark also shows up with ordinary jets.** A jet counts as a b-jet only if it passes the b-tagging
test (the official CMS "medium" setting, DeepJet score above 0.2489). A real b-jet fails it about a quarter of the
time. That b-jet is then counted as an ordinary jet. So a leptoquark that decays only to a b-quark and a muon puts
many of its events into "2 muons + 1 b-jet + 1 jet", some into "2 muons + 2 jets", and can make a muon + jet bump. A
muon + jet excess alone therefore does not prove that the leptoquark couples to the strange quark (sμ); the
μ + b-jet channels must be checked too.

## How to read the pictures

- Top: the histogram in 10 GeV bins (dots with error bars). In the leptoquark folders, the grey line is the data
  alone and the dashed orange line marks the leptoquark mass (on the muon + b-jet pictures).
- Bottom: BumpNet's significance per bin (blue). The grey band was not scanned (before BumpNet's window or in its
  first 10%). The dotted line is 5 sigma, the usual "discovery" level. The circle marks the largest value.
- Leptoquark folders: the signal was added 100 times at random ("pseudo-experiments"); each time the count in every
  bin is random, as in a real experiment. The picture shows the draw whose significance in the signal region is
  closest to the median (the middle value of the 100). Its title says, for example, "Median over 100 draws: 1.9
  sigma (range 1.6–2.6); >5 sigma in the signal region (450–520 GeV) in 0/100". The range holds the middle 68 of the
  100 draws. The **signal region** (orange band) is every bin where the added leptoquark signal is expected to be at
  least half as high as at its own maximum, as one connected range.

## Results in short

- **Data alone:** no picture reaches 5 sigma. The largest values are 3.7 sigma (m(μ2, b1, j1, j2) at 1,075 GeV),
  3.2 sigma (m(μ, b1) in e μ b b, at 335 GeV) and 3.1 sigma (m(μ1, b) in μμbj, at 765 GeV).
- **bμ leptoquark in μμbb, lepton + b-jet masses (22 December):** clearly found at 500 GeV; at 700 GeV in the crossed
  pairings, borderline in the straight ones.
- **bμ leptoquark in μμb:** only about 118 events at 500 GeV and 10 at 700 GeV; BumpNet does not find it (median
  1.8–1.9 sigma at 500 GeV, 1.0–1.1 at 700 GeV, never above 5 in 100 draws).
- **bμ leptoquark in μμbb, m(μ1, μ2), m(b1, b2), m(μ1, μ2, b1, b2):** no narrow peak at the leptoquark mass in these
  masses; BumpNet stays at 1.8–2.9 sigma (median), never above 5. In m(μ1, μ2, b1, b2) the added events form a large
  but broad excess that is visible by eye; BumpNet looks for narrow bumps and does not flag it.

## `results.csv`

One row per picture. Data alone: `data_alone_maxZ` and `data_alone_maxZ_position_gev` (BumpNet's largest
significance in the scanned bins and where). Leptoquark pictures: `expected_LQ_events`, `signal_region_gev`,
`maxZ_signal_region_median`, `_p16`, `_p84` (the 68% range), `_min`, `_max`, `maxZ_signal_region_frac_gt5` (share of
draws above 5 sigma), `data_alone_maxZ_signal_region` (the same with no leptoquark), `shown_draw` and `shown_seed`.
