# CMS 2016 G+H background MC: QCD scale variations (muR, muF)

Made 17-18 Dec 2026 for Maryna (BumpNet background training set).
Code: fork branch `feature/cms-scale-variations-20261217`, production commit `e51d938`
(report: `studies/cms_scale_variations_20261217/REPORT.md`, Stage 2 section).

## What is here

Two versions, each with the four single scale variations as four separate samples:

```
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

## Known issue: ST s-channel (record 64635)

In this one sample the generator stored every alternative weight (all 8 scale variations and also
all 100 PDF members) at about 0.5 of the central weight. So its per-sample file shows about -50 %
in all four variations, which is a bookkeeping fault of the sample, not physics. Impact on the
summed files: the sample is 0.04 % of all MC and at most 1.6 % of any summed histogram (above 1 %
only in 8 of 331, the two-b-jet ones), so the summed variations there are off by at most ~0.8 %.
Not corrected in this delivery; can be fixed on request.

## Checks (all VERIFIED BY RUNNING on the cluster, 18 Dec; result: ALL PASS)

- a/b: every variation, both versions: same file list, histogram names and count, class,
  binning, crop and per-sample file set as the delivered nominal (82 files with, 78 without).
- c: the 3 no-weight samples identical to the nominal (rebuilt and delivered), all 8 folders.
- d: the nominal rebuilt with the new code is identical to the delivered nominal, both versions
  (every bin, errors and statistics).
- e: sizes on the total MC (with / without peak removal):
  muR x2 -7.7 % / -7.6 %, muR x0.5 +7.7 % / +7.6 %, muF x2 +1.1 % / +1.4 %, muF x0.5 -1.3 % / -1.7 %.
  Up and down move in opposite directions in 98 % of bins for both muR and muF; median change
  per bin ~10 % (muR) and ~8-9 % (muF, mostly in low-statistics bins).
  Flagged outliers: ST s-channel (above) and ZJetsToNuNu HT-2500ToInf (muF -13 % / +16 %,
  a 0.46-event high-HT sample: plausible).
- f: `SHA256SUMS.txt` in each version folder (332 and 316 files) and `SHA256SUMS.txt` here
  (every file); all verified on the Mac after unpacking.

## Config snippet

```
input_syst_paths:
  GEN_muR: {UP: "{base_syst_path}/GEN_muR_20_muF_10", DOWN: "{base_syst_path}/GEN_muR_05_muF_10", TYPE: twosided}
  GEN_muF: {UP: "{base_syst_path}/GEN_muR_10_muF_20", DOWN: "{base_syst_path}/GEN_muR_10_muF_05", TYPE: twosided}
```

with `base_syst_path` = `.../with_peakremoval` or `.../no_peakremoval`.
