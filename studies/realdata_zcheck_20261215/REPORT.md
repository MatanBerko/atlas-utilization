# First check of our trained BumpNet on real CMS data: does it see the Z? (15 Dec 2026)

**Question.** Our trained network (run `full_20261214`, network 152430741, best checkpoint = epoch 498) was run on
the no-cuts CMS 2016 G+H data histograms: Z cut and left-side peak removal both off, folder `bumpnet_firstpositive/`
of `studies/nocuts_sanity_20261215/`. Does it flag the Z boson (91 GeV)? The same network was also run on the matching
summed MC histograms.

**Every number in this file is VERIFIED BY RUNNING**, unless marked UNVERIFIED. Interpretations are marked
"(interpretation, UNVERIFIED)".

## Verdict in plain words

- **Yes, BumpNet sees the Z, in data and in simulation, and the two agree.**
  - In all 16 histograms whose mass is a two-lepton mass (μμ or ee, with or without extra objects), the 90–100 GeV
    bin gets a predicted significance far above 5, in data and in MC.
    - Range: Z = 13.9 to 224.7 in data.
    - μμ: 224.7 in data, 214.8 in MC. ee: 184.8 in data, 187.7 in MC.
  - Data and MC give nearly the same picture: data/MC ratio of the Z-bin prediction 0.95–1.31.
  - In 14 of the 16, the highest prediction over the whole histogram sits at 80–110 GeV. In the other 2, it sits at
    130–140 GeV, on the artificial second peak described next.
- **The numbers are not significances you can trust.**
  - The network was trained on signals of Z = 1–10. The Z here is millions of events.
  - The outputs (up to ~225) are far outside anything the network saw. The paper shows that BumpNet underestimates
    very strong signals.
  - So this test answers "does it notice the Z?", which it does. It does not answer "is the number right?".
- **A second, artificial peak right after the Z.**
  - In μμ and ee, BumpNet also predicts a very high Z at 120–150 GeV (up to 228 in μμ), where the data fall smoothly.
  - The MC shows the same, though it has no resonance there either (the Higgs adds 66 of 34,502 MC events in
    μμ 120–130).
  - (Interpretation, UNVERIFIED.) This is the network's response to the very steep fall right after a peak far
    stronger than anything in training.
- **The paper's "ignore the first 10%" rule matters here.**
  - In 6 of the 16 two-lepton histograms (μμ, ee, and their 1-jet and 2-jet versions), the Z bin lies **inside the
    first 10% of bins**. That is the region the paper (§3.1) calls unreliable.
  - With those bins excluded, BumpNet's highest point in these 6 moves to 135–145 GeV: the artificial peak, not the
    Z.
  - In the other 10, the Z lies outside the first 10% and is found at 85 or 95 GeV.
- **Other flags: NOT A SEARCH RESULT.**
  - **28 of the 123 histograms without a same-flavour lepton pair** have a predicted max Z above 5 in data, with
    the first 10% excluded (Z 5.1 to 19.0).
  - **All 28 sit just after the excluded 10%**, at a relative position of 0.09–0.16. 26 of them are within 2 bins
    of the cut. That is the rising/turning low-mass edge the network never saw in training.
  - **25 of the 28 are flagged by the MC at the same bin as well.**
  - Not one data flag lies further into a histogram. The only data flags beyond relative position 0.2 are 5 Z peaks
    in short two-lepton histograms.
  - Compare the evaluated false-alarm rate of ~0.12% per histogram: that predicts about 0.15 flags among 123
    histograms. 28 flags is an artifact of the histogram starts, not chance.
- **The MC flags more than the data** (73 of 123 vs 28 of 123).
  - 37 of the 73 are the same start-edge effect.
  - The other 36 sit further out (relative position 0.22–0.89). The data is quiet at those bins: BumpNet gives it
    Z between −1.6 and +1.9 there.
  - Those MC bins have a median MC statistical error of 23%. BumpNet's own spike finder recognises 1 of the 36.
  - (Interpretation, UNVERIFIED.) These are bin-to-bin MC statistical wiggles: the MC is "expected yield" but not
    smooth. The network reads them as excesses because it assumes Poisson-like scatter.

## 1. What was run

**Inputs** (`/storage/agrp/berkom/cms_nocuts_20261215/bumpnet_firstpositive/`, read only; SHA-256 identical before
and after, `results/input_sha256_job5804367.txt`):
- data: `CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_nocuts-firstpositive2026-12-15_data_bumpnet_cropped.root`
- MC: `CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_nocuts-firstpositive2026-12-15_mc_bumpnet_cropped.root`
- network: `/storage/agrp/berkom/bumpnet/work/full_20261214/run/BumpNetModel_152430741/best_model.ckpt`
  (→ `checkpoints/epoch=498-val/loss=0.3155.ckpt`). It loaded with **no missing and no unexpected keys**, the
  Anscombe flag on, and epoch 498.
- raw cuts: the run's own config (`ours/configs/cms_full_20261214.yaml`): min_num_bins 25, min_total_events 100,
  min_num_events 1.0, min_first_last_drop 10, skipped_bins 0.

**Histograms: 148 data histograms**, those passing all four raw cuts, as in the 15 Dec loader check.
- **The 5 names to leave out** (Matan's decision) were passed to the wrapper as an exclusion list.
- **None of the 5 passes the raw cuts anyway**, so none was among the 148 and nothing had to be removed
  (`excluded_present_after_cuts: []` in the log).
- 25 of the 148 have a same-flavour lepton pair in the mass combination (two electrons or two muons among the objects
  before `_cat_`):
  - 16 are a two-lepton mass (`e0e1`, `m0m1`), where the Z appears as a peak at 91 GeV;
  - 9 are a three-object mass containing the pair (`m0m1j0`, `m0m1j1`, `m0m1b0`, `m0m1m2`). The Z does not appear
    as a peak at 91 GeV there; such masses lie above it.
  - The nocuts report's "14 that pass in both data and MC" are marked "MC passes cuts: yes" below. The 11 others
    pass in data only; they are included because the task says "every histogram".

**The prediction path.** BumpNet's `predict.py` can read ROOT files itself, so the wrapper only selects.
`predict_real.py` (ours) does the following:
1. It reads the files with BumpNet's own `load_ATLAS` and all four raw cuts, with `MC=False`.
   - `predict.py`'s own loader call passes only three of the cuts; it omits the flatness test. The flatness test
     only drops histograms, so the bin windows are the same.
   - **Checked: all 148 windows equal those of `predict.py`'s loader call, bins and contents.**
   - The window starts at bin 0 of the cropped file and ends after the last bin with more than 1 event. There is no
     smoothing and no `--nominal_dir` cropping.
2. It loads the network exactly as `predict.py` does: `Znet()`, the `net.` prefix stripped, `strict=False`, eval
   mode.
3. It sends each histogram's raw bin contents (float32) through `net(x)`. The network's own `forward()` does the
   preprocessing: the Anscombe transform and the min/max scaling stored in the checkpoint.
4. It saves the per-bin Z (`pred_z`) and BumpNet's background output (`pred_b`).

BumpNet's data workflow (`data_analysis.smk`) instead crops each histogram to the mass range of the nominal smoothed
MC (`--nominal_dir`). That option was not used: the no-cuts MC was never smoothed, and the task asks for the
smoothing-free path.

**MC, used as given.**
- The summed MC histograms of the same names are run with `MC=False`: BumpNet's heavy-weight spike fix is **not**
  applied, and there is no random fluctuation.
- Main comparison: **the MC is cut to exactly the data's bins** (same window), so data and MC predictions line up
  bin by bin.
- Kept in `predictions.npz` as an extra: MC through the raw cuts on its own (121 of the 148 pass), with its own
  prediction.

**Cross-check against BumpNet's own `predict.py` (unmodified): PASS** (`results/crosscheck_npy.json`).
- **First attempt (in job 5804367): failed.** `predict.py` crashed in the LCG_110 environment (torch 2.11): BumpNet's
  `DdpSampler` calls `Sampler.__init__` with an argument this torch no longer accepts. The wrapper does not use that
  sampler, so its predictions were made; only this cross-check failed, and the job exited 1
  (`results/logs/zcheck.err`).
- **Second attempt: job 5804370, in the environment the run used for its own test predictions** (the run's
  `smk_env.sh gpu` = conda `common`, torch 2.6; on CPU here).
  - That environment has no ROOT, so the identical bin arrays were given to `predict.py` in its `.npy` input format.
  - **Max |ΔZ| between our wrapper and `predict.py`: 0.00023 (data, 148 histograms) and 0.00028 (MC, 148)**, on
    values up to ~225: float rounding between the two torch versions.
  - Background output: relative difference ≤ 1.3e-7.

**Jobs** (queue N, `#PBS -m n`, io=25, CPU, HOME on node-local scratch):

| job | what | node, time | exit |
|---|---|---|---|
| 5804367 | `pbs_zcheck.sh`: `predict_real.py` (data + MC), then the first `predict.py` cross-check | wn048, 4 min 11 s | 1 (only the cross-check failed, see above; `predictions.npz` complete) |
| 5804370 | `pbs_crosscheck_npy.sh`: `predict.py` (.npy input) cross-check | 37 s | 0, PASS |

Analysis on the Mac from a SHA-256-identical copy of `predictions.npz`:
- `analyze_zcheck.py`: tables and plots;
- `spikecheck_mc_flags.py`: the MC-flag spike check, with BumpNet's `find_heavy_weight_bumps` imported read-only.

**Definitions** (paper §3.1; as in our `evaluate_bumpnet.py`):
- the first 10% = bins [0, floor(0.1 n)) of the window;
- flag = predicted max Z > 5 with those bins excluded;
- Z bin = the bin containing 91 GeV (90–100 GeV);
- positions are bin centres.

## 2. (a) Z-containing histograms: BumpNet's prediction, data vs MC

¹ "MC passes cuts" = passes BumpNet's raw cuts in the 15 Dec loader check (the "14 in both"). The MC prediction is
always made in the data's bins, whether or not the MC passes on its own. "@95" = bin centre in GeV.

**Two-lepton masses (16): the Z appears here as a peak at 91 GeV.**

| histogram | MC passes cuts¹ | window (GeV), bins | first 10% (GeV) | Z bin (90–100) in first 10%? | Z in 90–100 GeV: data / MC | max Z, all bins: data / MC | max Z, first 10% excluded: data / MC |
|---|---|---|---|---|---|---|---|
| e0e1 cat 2ex_0mx_1jx_0bx | yes | 0–1280, 128 | below 120 | **YES** | **92.0** / 94.1 | 92.0 @95 / 94.1 @95 | 83.5 @135 / 86.3 @135 |
| e0e1 cat 2ex_0mx_2jx_0bx | yes | 0–1480, 148 | below 140 | **YES** | **61.3** / 61.3 | 61.3 @95 / 61.3 @95 | 44.1 @145 / 43.2 @145 |
| m0m1 cat 0ex_2mx_0jx_0bx | yes | 0–1440, 144 | below 140 | **YES** | **224.7** / 214.8 | 228.5 @135 / 223.9 @135 | 149.0 @145 / 146.9 @145 |
| m0m1 cat 0ex_2mx_0jx_1bx | yes | 0–720, 72 | below 70 | no | **51.6** / 47.5 | 51.6 @95 / 47.5 @95 | 51.6 @95 / 47.5 @95 |
| m0m1 cat 0ex_2mx_0jx_2bx | yes | 0–760, 76 | below 70 | no | **42.3** / 40.3 | 42.3 @95 / 40.3 @95 | 42.3 @95 / 40.3 @95 |
| m0m1 cat 0ex_2mx_1jx_0bx | yes | 0–1040, 104 | below 100 | **YES** | **110.7** / 103.8 | 110.7 @95 / 103.8 @95 | 98.7 @135 / 98.5 @135 |
| m0m1 cat 0ex_2mx_1jx_1bx | yes | 0–970, 97 | below 90 | no | **44.4** / 42.7 | 44.4 @95 / 42.7 @95 | 44.4 @95 / 42.7 @95 |
| m0m1 cat 0ex_2mx_2jx_0bx | yes | 0–1050, 105 | below 100 | **YES** | **73.5** / 65.0 | 73.5 @95 / 65.0 @95 | 54.4 @135 / 52.1 @135 |
| m0m1 cat 0ex_3mx_0jx_0bx | yes | 0–800, 80 | below 80 | no | **48.4** / 41.0 | 48.4 @95 / 41.0 @95 | 48.4 @95 / 41.0 @95 |
| m0m1 cat 0ex_3mx_0jx_1bx | yes | 0–340, 34 | below 30 | no | **15.4** / 12.0 | 15.4 @95 / 12.0 @95 | 15.4 @95 / 12.0 @95 |
| m0m1 cat 0ex_3mx_1jx_0bx | yes | 0–600, 60 | below 60 | no | **29.3** / 22.4 | 29.3 @95 / 22.9 @85 | 29.3 @95 / 22.9 @85 |
| m0m1 cat 1ex_2mx_1jx_0bx | yes | 0–350, 35 | below 30 | no | **26.3** / 27.4 | 27.2 @85 / 28.0 @85 | 27.2 @85 / 28.0 @85 |
| e0e1 cat 2ex_0mx_0jx_0bx | no | 0–1460, 146 | below 140 | **YES** | **184.8** / 187.7 | 201.3 @135 / 205.2 @135 | 124.7 @145 / 128.2 @145 |
| e0e1 cat 2ex_0mx_0jx_1bx | no | 0–860, 86 | below 80 | no | **46.0** / 45.1 | 46.0 @95 / 45.1 @95 | 46.0 @95 / 45.1 @95 |
| m0m1 cat 1ex_2mx_0jx_0bx | no | 0–320, 32 | below 30 | no | **34.5** / 33.8 | 34.5 @95 / 33.8 @95 | 34.5 @95 / 33.8 @95 |
| m0m1 cat 1ex_2mx_0jx_1bx | no | 0–310, 31 | below 30 | no | **13.9** / 14.6 | 14.7 @85 / 14.6 @95 | 14.7 @85 / 14.6 @95 |

- **Z bin inside the first 10% of bins: 6 of 16.** These are μμ and ee with no other objects, μμ and ee with 1 jet,
  and μμ and ee with 2 jets.
  - These long histograms (100–148 bins) start at 0 GeV. Their first 10% reaches 100–140 GeV, past the Z.
  - **There the paper's rule hides the Z.** With the first 10% excluded, the highest point is at 135 or 145 GeV,
    on the artificial peak after the Z (Z = 44–149 in data).
- **Z bin outside the first 10%: 10 of 16.** These are μμ with b-jets or 3 muons, ee with 1 b-jet, and e+μμ. The
  highest point with the first 10% excluded is at 85 or 95 GeV, i.e. the Z itself, in data and MC.
- **Data vs MC.** The Z-bin prediction agrees within data/MC = 0.95–1.31. The position of the highest point is the
  same bin in data and MC in 21 of the 25 Z-containing histograms (all bins), and in 17 of 25 with the first 10%
  excluded.
  - In the 3-muon histograms the data lie above the MC everywhere (plot below). (Interpretation, UNVERIFIED:
    probably fake or non-prompt third muons that the MC does not model.) BumpNet's Z bin is accordingly higher in
    data (48.4 vs 41.0).

**Three-object masses containing the pair (9): the Z is not a peak at 91 GeV here.**

| histogram | MC passes cuts¹ | window (GeV), bins | first 10% (GeV) | Z bin (90–100) in first 10%? | Z in 90–100 GeV: data / MC | max Z, all bins: data / MC | max Z, first 10% excluded: data / MC |
|---|---|---|---|---|---|---|---|
| m0m1j0 cat 0ex_2mx_1jx_0bx | yes | 30–2250, 222 | below 250 | **YES** | **1.0** / 0.9 | 21.5 @115 / 24.9 @125 | 2.7 @1435 / 5.1 @1205 |
| m0m1j1 cat 0ex_2mx_2jx_0bx | yes | 20–2200, 218 | below 230 | **YES** | **-0.7** / -1.8 | 20.2 @145 / 20.5 @145 | 2.6 @815 / 5.8 @335 |
| m0m1b0 cat 0ex_2mx_0jx_1bx | no | 30–1710, 168 | below 190 | **YES** | **-1.7** / -3.6 | 28.9 @135 / 28.9 @145 | 2.8 @215 / 5.4 @235 |
| m0m1b0 cat 0ex_2mx_1jx_1bx | no | 20–1860, 184 | below 200 | **YES** | **-3.6** / -3.7 | 24.6 @135 / 23.3 @135 | 1.8 @1145 / 5.6 @1135 |
| m0m1j0 cat 0ex_2mx_1jx_1bx | no | 20–2130, 211 | below 230 | **YES** | **-3.4** / -3.4 | 23.3 @135 / 26.4 @135 | 3.0 @1085 / 4.4 @1405 |
| m0m1j0 cat 0ex_2mx_2jx_0bx | no | 20–2690, 267 | below 280 | **YES** | **-5.8** / -6.8 | 26.5 @145 / 27.5 @145 | 2.6 @1945 / 5.3 @1215 |
| m0m1m2 cat 0ex_3mx_0jx_0bx | no | 0–750, 75 | below 70 | no | **-2.0** / -1.9 | 41.7 @125 / 27.6 @125 | 41.7 @125 / 27.6 @125 |
| m0m1m2 cat 0ex_3mx_0jx_1bx | no | 0–480, 48 | below 40 | no | **0.3** / 0.5 | 11.1 @125 / 8.6 @125 | 11.1 @125 / 8.6 @125 |
| m0m1m2 cat 0ex_3mx_1jx_0bx | no | 0–850, 85 | below 80 | no | **-1.2** / -2.0 | 22.8 @125 / 15.3 @125 | 22.8 @125 / 15.3 @125 |

- In the 6 masses that add a jet or b-jet, the 90–100 GeV bin is low (−6 to +1) in data and MC. The large values in
  "all bins", Z 20–29 at 115–145 GeV, are at the turn-on of these spectra, inside the first 10%.
  - With the first 10% excluded, the **data never exceed 3.0**.
  - **The MC exceeds 5 in 5 of the 6, far out in the tail** (235–1215 GeV; BumpNet on the data at the same bins: −0.6 to +1.7).
    These are the MC statistical wiggles discussed in the verdict.
- The 3 three-muon masses (`m0m1m2`) peak at 125 GeV (data 11.1–41.7, MC 8.6–27.6). That is the start of the three-muon mass
  spectrum (WZ and Z+μ just above the Z). It is the same start-edge pattern as in the list in (c).

## 3. (b) Plots

Top: data (points) and MC (line), log scale. Bottom: BumpNet's predicted Z per bin on data and on MC; the dashed
line is Z = 5. The grey band is the first 10% of bins. The dotted line is 91.2 GeV. The mass axis is logarithmic, so
the low-mass start is visible.

![μμ](plots/zcheck_m0m1_cat_0ex_2mx_0jx_0bx.png)
![ee](plots/zcheck_e0e1_cat_2ex_0mx_0jx_0bx.png)
![μμ + 1 b-jet](plots/zcheck_m0m1_cat_0ex_2mx_0jx_1bx.png)
![μμ + 1 jet](plots/zcheck_m0m1_cat_0ex_2mx_1jx_0bx.png)
![ee + 1 jet](plots/zcheck_e0e1_cat_2ex_0mx_1jx_0bx.png)
![3 muons, μμ mass](plots/zcheck_m0m1_cat_0ex_3mx_0jx_0bx.png)

What they show:
- **μμ, ee, μμ+1 jet, ee+1 jet** (Z inside the first 10%): there is a huge response at 80–110 GeV, and a second
  one at 120–150 GeV where the data fall smoothly. Data and MC predictions lie almost on top of each other. Beyond
  ~160 GeV the prediction is flat around 0 in data and MC.
- **μμ + 1 b-jet and 3 muons** (Z outside the first 10%): the response is centred on the Z bin. In the b-jet plot a
  smaller echo appears at 130–150 GeV (Z ≈ 29). Elsewhere it is flat.
- In μμ and ee (no other objects), the 0–10 GeV data bin is far above the MC (low-mass resonances that the MC lacks;
  see the nocuts report). This sits inside the excluded 10%.

## 4. (c) Other histograms with predicted max Z > 5 (first 10% excluded): NOT A SEARCH RESULT

**This list is not a search result.**
- These no-cuts histograms start on a rising low-mass edge, which the network never saw in training. Flags near the
  start are expected artifacts.
- On simulated tests we measured a false-alarm rate of ~0.12% per histogram (EVALUATION.md). For 123 histograms
  that predicts about 0.15 flags. The 28 below are far more, and **every one of them sits at relative position
  0.09–0.16, i.e. right after the excluded 10%** (26 of 28 within 2 bins of the cut).

28 of the 123 histograms without a same-flavour pair, sorted by data Z. "MC Z, same bin" is BumpNet on the MC at the
data's flagged bin.

| histogram | window (GeV) | flagged bin centre (GeV) | relative position | bins after the 10% cut | data Z | MC Z, same bin |
|---|---|---|---|---|---|---|
| e0m0 cat 1ex_1mx_0jx_0bx | 0–880 | 85 | 0.09 | 0 | 19.0 | 23.4 |
| m1b1 cat 0ex_2mx_0jx_2bx | 10–650 | 75 | 0.09 | 0 | 17.1 | 17.8 |
| m0b0 cat 1ex_1mx_0jx_1bx | 10–900 | 115 | 0.11 | 2 | 16.1 | 15.8 |
| m0b1 cat 1ex_1mx_0jx_2bx | 10–760 | 85 | 0.09 | 0 | 15.8 | 14.4 |
| e0b0 cat 1ex_1mx_0jx_1bx | 10–980 | 105 | 0.09 | 0 | 15.6 | 15.4 |
| e0b1 cat 1ex_1mx_0jx_2bx | 10–740 | 95 | 0.11 | 1 | 15.4 | 15.2 |
| m0b1 cat 0ex_1mx_0jx_3bx | 10–880 | 105 | 0.10 | 1 | 15.3 | 15.2 |
| e1m0 cat 2ex_1mx_0jx_0bx | 0–500 | 65 | 0.12 | 1 | 15.0 | 10.6 |
| e1b1 cat 2ex_0mx_0jx_2bx | 10–720 | 85 | 0.10 | 0 | 14.9 | 15.9 |
| e0m0 cat 2ex_1mx_0jx_0bx | 0–500 | 85 | 0.16 | 3 | 12.3 | 7.9 |
| m0b0 cat 1ex_1mx_1jx_1bx | 10–1120 | 125 | 0.10 | 0 | 11.7 | 12.9 |
| e0b0 cat 2ex_0mx_0jx_1bx | 10–1100 | 115 | 0.09 | 0 | 11.0 | 10.2 |
| e0b1 cat 1ex_0mx_0jx_2bx | 10–1190 | 125 | 0.09 | 0 | 10.7 | 11.4 |
| e0m0 cat 1ex_1mx_1jx_1bx | 0–860 | 85 | 0.09 | 0 | 10.7 | 11.3 |
| m0b1 cat 0ex_1mx_1jx_2bx | 10–1220 | 135 | 0.10 | 0 | 10.2 | 11.2 |
| m0b0 cat 1ex_1mx_0jx_2bx | 20–1210 | 135 | 0.09 | 0 | 10.2 | 11.1 |
| m0b1 cat 0ex_1mx_0jx_2bx | 10–940 | 125 | 0.12 | 2 | 10.0 | 8.3 |
| e0m1 cat 1ex_2mx_1jx_0bx | 0–430 | 65 | 0.14 | 2 | 9.0 | 10.4 |
| e0m0 cat 1ex_1mx_0jx_2bx | 0–930 | 95 | 0.10 | 0 | 8.6 | 9.3 |
| m0b0 cat 0ex_1mx_1jx_2bx | 10–1640 | 195 | 0.11 | 2 | 8.0 | 8.7 |
| e0m1 cat 1ex_2mx_0jx_0bx | 0–550 | 65 | 0.11 | 1 | 7.6 | 10.3 |
| e0m0 cat 1ex_1mx_0jx_1bx | 0–910 | 95 | 0.10 | 0 | 7.0 | 7.7 |
| m0j0 cat 1ex_1mx_1jx_0bx | 10–1060 | 115 | 0.10 | 0 | 6.9 | 5.6 |
| e0b0 cat 1ex_1mx_1jx_1bx | 10–1280 | 135 | 0.09 | 0 | 6.8 | 8.7 |
| e0b1 cat 1ex_0mx_1jx_2bx | 10–1620 | 195 | 0.11 | 2 | 6.1 | 5.0 |
| e1j0 cat 3ex_0mx_1jx_0bx | 20–600 | 85 | 0.10 | 1 | 5.8 | 4.7 |
| e1b0 cat 2ex_0mx_0jx_1bx | 10–880 | 125 | 0.13 | 3 | 5.5 | -0.0 |
| e0m0 cat 1ex_2mx_1jx_0bx | 0–730 | 95 | 0.12 | 2 | 5.1 | 4.0 |

- **The MC also exceeds 5 at the same bin in 25 of 28.** The 3 data-only cases are:
  - e0m0 1ex_2mx_1jx_0bx: 5.1 vs 4.0;
  - e1b0 2ex_0mx_0jx_1bx: 5.5 vs 0.0;
  - e1j0 3ex_0mx_1jx_0bx: 5.8 vs 4.7.

  All three are near the start, like the rest.
- Several flags are eμ masses at 65–95 GeV (e.g. e0m0 1ex_1mx: Z 19.0, MC 23.4). (Interpretation, UNVERIFIED: the eμ
  spectrum turns over there; Z→ττ→eμ contributes below the Z mass.)
- **MC-only flags** (MC > 5 where the data is not flagged; `results/mc_flag_spikecheck.json`): of the 73 MC flags
  in these 123 histograms,
  - **37** are at relative position < 0.2 (the same start-edge effect);
  - **36** are at 0.22–0.89 (245–3105 GeV), MC Z 5.0–10.6.
    - The data are not flagged there: BumpNet gives the data −1.6 to +1.9 at those bins.
    - The median MC statistical error in those bins is 23%.
    - BumpNet's heavy-weight spike finder (`find_heavy_weight_bumps`, the function behind its `MC=True` option) marks
      only **1 of the 36** within ±1 bin.

## 5. Caveats

1. **Far outside training.**
   - The network was trained with injected signals of Z = 1–10. The Z here is ~10⁶ events per bin, and the predicted
     values reach ~225.
   - The paper (and our evaluation: −0.4 bias already above Z_LR 10) shows BumpNet **underestimates** very strong
     signals.
   - So the size of the prediction means nothing. Only "it fires, at the right place" is tested.
2. **Histogram starts the network never saw.**
   - Training shapes start on the falling side, after the peak removal. These start at 0–30 GeV on a rising edge.
   - That causes the large responses in the first 10%, and the start-edge flags in (c).
3. **The artificial peak after the Z** (120–150 GeV in μμ/ee) is in data and MC alike. Here the paper's 10%
   exclusion would report it instead of the Z.
4. **The MC is not Poisson-smooth.** Used as given, without BumpNet's spike fix, its statistical wiggles produce flags
   the data does not have (36 above).
5. **Single network, no ensemble.** The paper applies an ensemble for real data. One checkpoint was used here.
6. The Higgs is not tested: the nocuts report expects about 0.5 events, and 2e2μ/4ℓ do not pass the raw cuts.

## 6. Files

In git (this folder):
- `predict_real.py`: the wrapper (what it does is in §1 and its header);
- `crosscheck_npy.py`: the passing cross-check;
- `crosscheck_predictpy.py`: the first cross-check, which failed on torch 2.11; kept for the record;
- `analyze_zcheck.py`, `spikecheck_mc_flags.py`;
- `cluster/pbs_zcheck.sh`, `cluster/pbs_crosscheck_npy.sh`;
- `plots/` (6 PNG);
- `results/`:
  - `zcheck_results.json` and `.csv`: all 148 histograms, every number in this report;
  - `zcheck_tables.md`;
  - `crosscheck_npy.json`, `mc_flag_spikecheck.json`;
  - input/output SHA-256 lists, the `predict.py` config used, and the job logs.

On the cluster, `/storage/agrp/berkom/realdata_zcheck_20261215/` (new; 22 entries, 2.3 MB):
- `scripts/`, with `SHA256SUMS_scripts{,_v2}.txt` (each job verified its scripts);
- `run_5804367/predictions.npz`: all predictions, data and MC, with bin contents and edges;
- `crosscheck_5804370/`;
- `logs/`.

Nothing else was written. No ROOT files, data or checkpoints are in git. BumpNet's code was not modified: md5 of
`predict.py`, `dataset.py`, `Znet3.py` and `data_loading.py` is identical on the cluster and on the Mac.

**File count** (`lfs quota`, column 6): 134,646 at the evaluation's end, 134,678 at job 1 start, **134,706**
afterwards. The limit is 136,000. Most of the increase since the evaluation is not from this task; this task's folder
has 22 entries.

## 7. Next

1. **For a meaningful real-data scan, the histograms should start on the falling side, as in training.** Use the
   13 Dec delivery (peak removal on), or start each no-cuts histogram after its peak. With no-cuts starts, every
   histogram has a start-edge flag.
2. To test BumpNet's **numbers** on a known resonance, the Z would have to be brought into the trained range, e.g. a
   strongly prescaled μμ histogram, or the Z injected at Z_LR 5–10 into MC. That is a design decision for Matan.
3. Optionally apply BumpNet's MC spike fix (`MC=True`), or a smoothed MC, before using MC predictions as a
   reference. Used as given, the MC wiggles produce flags that are not in the data.
4. Then the planned leptoquark injection test.
