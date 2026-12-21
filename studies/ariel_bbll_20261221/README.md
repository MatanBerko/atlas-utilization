# Lepton + b-jet mass plots, real CMS 2016 data, with and without a simulated leptoquark

Real CMS 2016 data (runs G+H, 16.4 fb⁻¹). We use events with exactly two leptons of the same kind and two b-jets
(jets from b-quarks). Any extra light jets are ignored.

- `ee_bb/`: 2 electrons + 2 b-jets (23,109 events in the data)
- `mumu_bb/`: 2 muons + 2 b-jets (31,433 events in the data)

Each of these has three folders:

- `1_data_only/`: the real data
- `2_data_plus_LQ500/`: the real data plus a simulated leptoquark of mass 500 GeV
- `3_data_plus_LQ700/`: the same with mass 700 GeV

The leptoquark decays to an electron and a b-quark (in `ee_bb`) or to a muon and a b-quark (in `mumu_bb`). It was
added as one random sample: about as many simulated leptoquark events as expected in this data set, drawn at random
once with a fixed seed. About 3,000 events were added at 500 GeV and about 400 at 700 GeV. The expected rate uses the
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
