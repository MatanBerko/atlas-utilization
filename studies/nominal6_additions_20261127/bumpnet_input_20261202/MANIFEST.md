# MANIFEST: CMS BumpNet input folder (2 Dec 2026)

Folder on Matan's Mac: `~/Desktop/CMS_BumpNet_input_2026-12-02/`. Nothing in it was uploaded or sent.
Everything below is VERIFIED BY RUNNING (2 Dec 2026), unless labelled otherwise.

## Inputs (read-only; sha256 checked)

| input | sha256 | from |
|---|---|---|
| data, cropped (copied unchanged into this folder) | `08b0be76feb4e60f0427ef4d0e03c3e8ff601c4a61aa4f1b9c3cc4fda11a9136` | 25 Oct data delivery; equals its `SHA256SUMS.txt` |
| data, uncropped (used only for the checks) | `fc9545191df7ceeb6fc7d00c80d7968012b803fd63bdf5d5e8a0677b249bdbaf` | 25 Oct data delivery; equals its `SHA256SUMS.txt` |
| summed MC, full axis | `0d23b8c45fd0781e04869ec32246c72fd35a72d9881f34b02998583f096027d3` | 29 Nov MC delivery; equals its `SHA256SUMS.txt` |
| start-mass table | `b0622107dbb3a48ccab6755b2f471f723648ca642346d9f2b4120e14cb4e6fcd` | 29 Nov MC delivery; equals its `SHA256SUMS.txt` |

## Outputs

| file | sha256 | how |
|---|---|---|
| `CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc_bumpnet_cropped.root` | `9dec1746c5b136243a6478dd3e0f9090f758fa3046106823d7925635f7d10a6d` | `crop_mc_bumpnet.py` |
| `CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_common_start_masses.csv` | `c35a0a00eb8392ad9c8919560dacb1006d519cda8009303a7bbac0cebbe32075` | the 29 Nov table plus 2 columns |
| `CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet_cropped.root` | `08b0be76feb4e60f0427ef4d0e03c3e8ff601c4a61aa4f1b9c3cc4fda11a9136` | `cp -p` of the 25 Oct file (not re-cropped) |

**Script.** `studies/nominal6_additions_20261127/bumpnet_input_20261202/crop_mc_bumpnet.py`:
- committed f105a00 on branch `feature/nominal6-additions-20261128`;
- run from a clean checkout at that commit in conda env hep (uproot, numpy, matplotlib, ROOT 6.40.04).

**Crop rule.**
- MC (Matan's decision of 2 Dec 2026, option B): first to last bin with content ≠ 0, on the unchanged 10 GeV grid.
- Data (VERIFIED BY READING): the 25 Oct rule is `crop_arrays` in `studies/cms_coverage/deliver/crop_bumpnet_root.py`
  (content > 0, pin 6de9d3e), applied at build time by
  `studies/cms_datasets/deliver/build_four_dataset_delivery.py:126-130,452` → `build_dataset_delivery.py:249-269`
  (`write_cropped_root_file`). Data counts are never negative, so the two rules
  select the same bins. The check below confirms the 25 Oct cropped data equals that window of the uncropped data in
  all 313 histograms.
- Why "≠ 0" for the MC: it is the start-mass table's definition of filled (`start_masses.py:37-38`, content != 0 at
  070a569). With "> 0", 26 MC histograms that end in negative-weight bins would have ended earlier than the table
  says.

**Writer.** The MC is written as TH1D with `fSumw2` copied from the source; under/overflow are 0. The 25 Oct helper
`to_writable_th1f` writes TH1F without variances, so it is not used.

## Checks (all pass; `checks.json`)

| check | result |
|---|---|
| a. MC contents and variances bit-identical to the source in the kept range (also edges, class TH1D, flows 0) | 331 histograms, 0 differ |
| b. content / variance removed by cropping | 0.0 / 0.0 in total (260,697 bins removed, all with content exactly 0); histograms with removed content ≠ 0: 0; source under/overflow ≠ 0: 0 |
| data: 25 Oct cropped = first..last filled window of the 25 Oct uncropped file | 313 histograms, 0 differ |
| table vs cropped files (cropped first edge = `*_first_filled_gev`, cropped last edge = `*_last_filled_gev`, `common_start_gev` on a bin edge of both, names/status) | 331 rows, 0 mismatches |
| c. integrals from `common_start_gev` from the cropped files: vs the table's own method on the source files | max relative difference 4.0e-16 (< 1e-9) |
| c. the same integrals vs the CSV text (printed with 6 significant figures, `fmt '.6g'` in `start_masses.py`) | max relative difference 4.4e-06 (< 1e-5, the printed precision) |
| d. structure | data 313 (TH1F), MC 331 (TH1D) = MC source; names equal the source; 313 shared + 18 MC-only; 10 GeV bins with edges on the 10 GeV grid everywhere; no NaN/inf; no empty histogram; bin 1 positive in 313/313 data and 331/331 MC; 26 MC histograms end in a negative bin (kept) |
| e. plain ROOT reader (ROOT 6.40.04: TFile, GetNbinsX, GetBinLowEdge, GetBinContent, GetBinError, GetSumw2N) agrees with uproot | pass on 3 examples (below) |
| f. plots | `example_dilepton.png`, `example_lepton_jets.png` (committed in git; not in the folder) |

**Check (c), note.** The task asked for < 1e-9 against the table. The CSV text is rounded to 6 significant figures,
so that comparison is made to the printed precision. The exact comparison uses the table's method (the sum of the bins
from the common start) on the uncropped source files.

ROOT read-back examples:

| histogram | MC (cropped) | data (cropped) |
|---|---|---|
| ROI_mass_m0m1j0_cat_0ex_2mx_1jx_0bx_width_10.0 | TH1D 284 bins from 140 GeV, bin 1 157309 ± 802.6, Sumw2 length 286 | TH1F 152 bins from 140 GeV, bin 1 162881 ± 403.6 |
| ROI_mass_m0j0_cat_0ex_1mx_1jx_0bx_width_10.0 | TH1D 244 bins from 90 GeV, bin 1 2.23392e+06 ± 4623, Sumw2 length 246 | TH1F 183 bins from 70 GeV, bin 1 2951214 ± 1718 |
| ROI_mass_e0e1m0m1_cat_2ex_2mx_0jx_0bx_width_10.0 | TH1D 201 bins from 200 GeV, bin 1 10.1058 ± 0.08186, Sumw2 length 203 | TH1F 15 bins from 180 GeV, bin 1 10 ± 3.162 |

## The package

| file | role |
|---|---|
| `README.txt` | for Maryna |
| `MANIFEST.md` | this file |
| `SHA256SUMS.txt` | covers the other 5 files |

- The README, MANIFEST, checksums, table, `checks.json` and the 2 PNGs are in git under
  `studies/nominal6_additions_20261127/bumpnet_input_20261202/`. The ROOT files are not in git.
- The cropped MC file differs byte-wise from the trial run made just before (ROOT writes a creation time and UUID in
  the header). Its contents passed every check above.
