# CMS_delivary_18_Dec: CMS 2016 G+H background MC, QCD scale variations (muR, muF)

Made 17-18 Dec 2026 for Maryna (BumpNet background training set).
Code: fork branch `feature/cms-scale-variations-20261217`; production commit `e51d938`, ST s-channel
correction commit `338bee4` (report: `studies/cms_scale_variations_20261217/REPORT.md`, sections 7-8).
This folder replaces the earlier draft `CMS_syst_scale_2026-12-17` (never sent), which had the
uncorrected ST s-channel sample.

## What is here

Two versions, each with the four single scale variations as four separate samples:

```
README.md, SHA256SUMS.txt    (this file; checksums of every file below)
with_peakremoval/            nominal counterpart: CMS_delivary_13_Dec   (MC/ and BumpNet/)
    GEN_muR_20_muF_10/       muR x2   (muR up)
    GEN_muR_05_muF_10/       muR x0.5 (muR down)
    GEN_muR_10_muF_20/       muF x2   (muF up)
    GEN_muR_10_muF_05/       muF x0.5 (muF down)
        MC/                  summed SM file + its start_masses.csv + per_sample/ (77 files)
        BumpNet/             cropped MC file, common start-mass table, data cropped file (copy of the 13 Dec one)
        README.txt
    SHA256SUMS.txt
no_peakremoval/              nominal counterpart: CMS_delivary_14_Dec/MC_nopeakcut
    GEN_muR_20_muF_10/ ... GEN_muR_10_muF_05/
        MC_nopeakcut/        summed SM file + per_sample/ (77 files) + README.txt
    SHA256SUMS.txt
```

Inside every variation folder the sub-folders and file names are exactly those of the nominal
counterpart, so only the base path changes. (The 14 Dec no-peak-removal nominal has no BumpNet
file, so neither does `no_peakremoval/`.) Per-sample files are ROOT, like the nominal ones.

Same events, selection, histogram names (331 summed), 10 GeV bins on 0-10 TeV, cut positions and
start masses as the nominal. The only change is the per-event weight, multiplied by the
generator's `LHEScaleWeight` entry for that muR/muF choice (index read per file from the weight
description).

## Normalisation: rate+shape

Each sample is still divided by its NOMINAL sum of weights (as in Yuval's ATLAS PR #46), so a
variation changes both the total and the shape.

## Samples without scale weights

These 3 samples carry no `LHEScaleWeight`; they keep the nominal weight (identical to the nominal
files in every variation, checked):
40062 GluGluToZH_HToZZTo4L_M125, 71145 WplusH_HToZG_WToAll_M-125, 74292 ZH_HToZG_ZToAll_M-125.

## Corrected sample: ST s-channel (record 64635)

**The fault.** In this sample's files every alternative generator weight is stored at about 0.5 of
the central weight: the 8 scale variations (sample averages 0.48-0.52) and also all 100 PDF member
weights (average 0.50005). The central entry itself is correct: `LHEScaleWeight[4]` (muR = muF = 1)
is exactly 1.0 in all 5,471,000 events of its 19 files, and the generator's stored event weight
equals the weight we use. Uncorrected, this sample showed about -50 % in all four variations,
which is a bookkeeping fault of the sample, not physics.

**How the factor was derived.** The mean of the 100 PDF member weights should equal the central
weight (checked on three normal samples: 0.9997, 0.9998, 1.0001). For this sample it is
M = 0.5000525938, computed exactly from the generator-level sums in all 19 files (`Runs` tree:
sum over files of genEventSumw x mean(LHEPdfSumw[1..100]) / sum of genEventSumw; per file
0.50004-0.50011). The factor is 1/M.

**The correction applied.** Only for this sample, and only in the four variation samples, the
varied event weight is multiplied by **1.9997896468949996**. Nothing else changes: the nominal
and all other 76 samples are untouched.

**Before / after** (this sample's total, variation / nominal):

| | muR x2 | muR x0.5 | muF x2 | muF x0.5 |
|---|---:|---:|---:|---:|
| with peak removal, before | 0.484 | 0.520 | 0.501 | 0.498 |
| with peak removal, after | 0.967 (-3.3 %) | 1.040 (+4.0 %) | 1.002 (+0.2 %) | 0.996 (-0.4 %) |
| no peak removal, before | 0.484 | 0.519 | 0.502 | 0.497 |
| no peak removal, after | 0.969 (-3.1 %) | 1.038 (+3.8 %) | 1.005 (+0.5 %) | 0.993 (-0.7 %) |

Like the other single-top samples (t-channel and tW: muR about -5 % / +5 %, muF within ~2 %).
Its effect on the summed files is small (it is 0.04 % of all MC, at most ~1.6 % of a summed
histogram, mainly the two-b-jet ones).

## Checks (all VERIFIED BY RUNNING; result: ALL PASS)

- a/b: every variation, both versions: same file list, histogram names and count, class,
  binning, crop and per-sample file set as the delivered nominal (82 files with, 78 without).
- c: the 3 no-weight samples identical to the nominal (rebuilt and delivered), all 8 folders.
- d: the nominal rebuilt with the corrected code is identical to the delivered nominal, both
  versions (every bin, error and statistic).
- Correction checks, against the earlier draft:
  - 612 of 648 files are byte-identical to it;
  - the 36 that differ are exactly: the ST s-channel per-sample file, the summed file, the
    BumpNet MC cropped file (with peak removal), the two start-mass tables (only their MC-yield
    columns; every start/end/crop position identical) and the README.txt, in each folder;
  - the ST s-channel file equals factor x before in every bin (factor squared for the errors);
  - each summed file changed by exactly (factor - 1) x the ST s-channel contribution, every bin.
- e: sizes on the total MC (with / without peak removal):
  muR x2 -7.7 % / -7.6 %, muR x0.5 +7.8 % / +7.6 %, muF x2 +1.1 % / +1.4 %, muF x0.5 -1.3 % / -1.7 %.
  Up and down move in opposite directions in 98-99 % of bins for both muR and muF; median change
  per bin ~10 % (muR) and ~8-9 % (muF, mostly in low-statistics bins).
  Remaining flag: ZJetsToNuNu HT-2500ToInf (muF -13 % / +16 %, a 0.46-event high-HT sample: plausible).
- f: `SHA256SUMS.txt` in each version folder (332 and 316 files) and `SHA256SUMS.txt` here
  (every file); all verified on the Mac in this folder.

## Config snippet

```
input_syst_paths:
  GEN_muR: {UP: "{base_syst_path}/GEN_muR_20_muF_10", DOWN: "{base_syst_path}/GEN_muR_05_muF_10", TYPE: twosided}
  GEN_muF: {UP: "{base_syst_path}/GEN_muR_10_muF_20", DOWN: "{base_syst_path}/GEN_muR_10_muF_05", TYPE: twosided}
```

with `base_syst_path` = `.../CMS_delivary_18_Dec/with_peakremoval` or `.../CMS_delivary_18_Dec/no_peakremoval`.
