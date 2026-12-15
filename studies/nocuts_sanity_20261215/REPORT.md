# "No cuts" sanity build: CMS 2016 G+H data and MC with the Z cut and the peak removal OFF (15 Dec 2026)

**Request (Matan, 15 Dec 2026):** histograms in which known resonances are visible, for a later check that BumpNet
finds them in real CMS data: the Z (91 GeV) in two-lepton masses and the Higgs (125 GeV) in four-lepton masses.
Data (16.393 fb⁻¹) and MC (σ×L at 16.393 fb⁻¹) were built exactly as in `CMS_delivary_13_Dec`, with BOTH of these
switched off:
1. the left-side peak removal;
2. the Z cut (`Z_PEAK_CUTOFF`, 110 GeV).

Everything else is unchanged. For our own use: nothing was delivered to OneDrive or copied to the Desktop.

Every number is **VERIFIED BY RUNNING** unless marked UNVERIFIED.

## Results in brief

- **Checks 1–4 all pass.**
  - Control (both cuts on): the data and all 78 MC files equal `CMS_delivary_13_Dec` in every histogram number.
  - Z cut on, peak removal off: the MC equals the 14 Dec nopeakcut MC exactly.
  - Turning the Z cut off changes nothing at or above 110 GeV. Below 110 GeV, only histograms with a same-flavour
    lepton pair change.
- **The Z is clearly visible** in μμ and ee, in data and MC. Both peak in the 90–100 GeV bin. Data/MC in 80–100 GeV
  is 1.045 (μμ) and 0.976 (ee).
- **The Higgs is not visible in this data.** Our four-lepton histograms expect only **0.55 Higgs events** in the
  120–130 GeV bin, summed over 4e, 4μ and 2e2μ. Of these, 0.24 are in 2e2μ, the only four-lepton histogram in the
  data file. The data has 0 events there.
  - Rough expected significance: about 1.5 σ if all three channels were in the data; about 1.0 σ for 2e2μ alone.
  - BumpNet cannot be expected to find the Higgs in these histograms.
- **BumpNet folder** (your 15 Dec first-positive rule): BumpNet's own loader reads all files without error.
  - Its raw cuts pass **148 of 313 data** and **118 of 331 MC** histograms (13 Dec: 289 and 286).
  - Most rejections come from its "flat histogram" test: without the peak removal, histograms now start on the
    rising low-mass edge, where the first bin is small.
  - μμ passes in both data and MC. ee passes in data only. 2e2μ, 4e and 4μ fail (too few events).
  - 5 names do not start positive in both files under the rule as given (listed below).

## How it was built

Folder `studies/nocuts_sanity_20261215/`. No existing repository file was changed. The builder code was imported
from the same clean checkouts as on 13 and 14 Dec, and functions were replaced only in memory:

| script | what |
|---|---|
| `nocuts_build_data.py` | The 13 Dec data driver (`tails_build_data.py`, builder at 75b399e, tails kept) plus `--z-cut on\|off` and `--peak-removal on\|off`, both defaulting to `on` (= 13 Dec). Off means: `_apply_z_peak_cut` returns the array unchanged; `_find_rightmost_highest_peak` returns None (the builder's own "no peak" path). It refuses inputs on `/storage`: the 25 Oct per-file outputs must be a node-local copy (see Inputs below). |
| `nocuts_build_mc.py` | The 14 Dec MC driver (`nopeakcut_build_mc.py`, builder at 6de9d3e) plus `--z-cut on\|off`, both switches defaulting to `on`. Z off: the builder's `z_peak_keep_mask` keeps every entry. Several settings can be built from one read (`--also`). It STOPs unless the Z-on combined cuts equal the 29 Nov report, the on:on setting equals the 13 Dec files, and the on:off setting equals the 14 Dec nopeakcut files. |
| `checks_nocuts.py` | Checks 1–4. |
| `physics_sanity.py` | Check 5: tables, Z peak, Higgs bin, plots. |
| `crop_bumpnet_firstpositive.py` | The BumpNet folder with the first-positive rule (check 6). |
| `make_bumpnet_nocuts.py` | The 2 Dec / 13 Dec method (`crop_mc_bumpnet.py` unchanged), kept as the reference for "start moved". |
| `bumpnet_loader_check.py` | BumpNet's own `load_ATLAS` and `apply_histogram_cuts`, in the BumpNet environment of the 13 Dec training test. |
| `cluster/*.sh` | PBS jobs. All jobs ran on queue N with `-m n`, `io=25`, `HOME` and caches on node-local disk, and `PYTHONDONTWRITEBYTECODE=1`. |

What stays unchanged: the event selection, the weights, the 10 TeV cap, `exclude_outliers` false (tails kept), the
min-events rules and the 0–10 TeV grid of 10 GeV bins.

The ≥ 100-events-per-final-state rule acts **before** any mass cut, so switching the cuts off does not change which
final states exist. In particular, the data still has **no 4e and no 4μ histogram**: those final states have fewer
than 100 data events. Only 2e2μ exists among the four-lepton histograms in the data, as on 13 Dec.

**Inputs.** Only the last stage was rerun; nothing new was produced:
- data: the 25 Oct per-file outputs (`work/fullrun_20261025/data/runs`, 6,924 files, 7.1 GB) used by the 12–13 Dec
  tails rebuild;
- MC: the 29 Nov kept scratch (`work/mcexp_20261103/full/scratch_20261129`) used on 14 Dec.

Every input was copied to node-local disk and verified by SHA-256 before use. The data shards were copied as a
whole folder, because the data builder opens shards in place, which on 12 Dec rewrote 1,566 side files. The MC
shards were copied record by record. **The SHA-256 of every input is identical before and after each job**:
- 7,089 files for job 1;
- 5,787 for job 2;
- 2 for job 4.

Summary: `evidence/input_hashes_summary.txt`.

The cluster's 13 Dec reference files are byte-identical to `~/Desktop/CMS_delivary_13_Dec`: 2 data and 78 MC files,
compared by SHA-256 with the delivery's `SHA256SUMS.txt`. The three code checkouts are still clean after the run.

**Jobs** (`evidence/jobids.txt`):

| job | what | node, time, exit |
|---|---|---|
| 5803414 | data, 3 settings, plus a smoke test of the later scripts | wn010, 46 min, exit 0 |
| 5803488 | MC, 3 settings from one read, plus checks 1–5 | wn010, 57 min (build 48 min, 18.8 GB), exit 8 |
| 5803494 | first-positive BumpNet folder | wn016, 12 min, exit 1 |
| 5803495 | BumpNet loader check | wn018, 1 min, exit 0 |

- Exit 8 means only the old-rule BumpNet step failed its check d, which was expected (see check 6).
- Exit 1 means the 5 exceptions of the first-positive rule.
- Job 5803489 (loader on the old-rule folder) was cancelled before it ran, after the first-positive decision.
- The MC job runs `pbs_nocuts_mc_v2.sh`. It differs from `pbs_nocuts_mc.sh` in one point: the two control MC
  settings would be copied to storage only if checks 1–4 failed. They passed, so the controls were not kept.

## Checks

| # | check | result |
|---|---|---|
| 1 | Control (both switches ON) vs `CMS_delivary_13_Dec` | **PASS.** Data: 2 files (uncropped and cropped), 626 histograms, 394,525 bins. MC: 78 files, 21,849 histograms, 21,892,698 bins. Names, class, title, edges, contents with under/overflow, fSumw2, fEntries, fTsumw, fTsumw2, fTsumwx and fTsumwx2 are all exactly equal. |
| 2 | Z cut ON, peak removal OFF vs the 14 Dec nopeakcut MC | **PASS.** 78 files, 22,069 histograms, 22,113,138 bins, everything exactly equal. |
| 3 | Both OFF vs peak removal OFF | **PASS.** Every bin at or above 110 GeV, and the overflow, is identical: data 309,870 bins; MC 21,848,310 + 327,690 bins. **Histograms changed below 110 GeV:** data **75** (of the 81 with a same-flavour pair); summed MC **95** (of 95); per-process MC **3,962**. **Every** changed histogram has an ee or μμ pair in its mass combination. No histogram without such a pair changed anywhere. List: `evidence/check3_changed_below_110.csv`. |
| 4a | 77 per-process MC files summed vs the summed MC | **PASS.** 331/331 histograms bit for bit (max difference 0, contents and variances). |
| 4b | NaN, inf, negative variance | **PASS.** None in data or MC. Negative-content bins from negative-weight MC events: summed MC 4,815 (13 Dec 4,768); all MC files 60,895. Data 0. |
| 4c | Histogram names vs 13 Dec | Data: 313 = 313. Summed MC: 331 = 331. No name added or missing in either. Per process: 0 missing, **461 added in 54 files**: 220 because on 13 Dec the peak removal emptied that (sample, histogram) pair (the same 220 as on 14 Dec), and 241 because the Z cut emptied it (all its entries were below 110 GeV; every one has a same-flavour pair). |

**File bytes, check 1.** As on 14 Dec, the files are not byte-identical: ROOT stores the write time and a random file
ID. The differing bytes were classified (checks 1 and 2 together):
- data: 5,325 write-date bytes, 20 file-ID bytes, 20 top-directory bytes;
- MC, check 1: 150,579 write-date bytes, 780 file-ID bytes, 779 top-directory bytes, and 9 "other" bytes in 7 files;
- MC, check 2: 27 "other" bytes in 13 files.

All 36 "other" bytes sit directly before a key header. I located them against every record ROOT reads (file header,
top directory, streamer info, free segments, key list, every histogram record): **all 36 lie outside every record**.
They are leftover copies of a write date, as found on 14 Dec. File sizes are equal.

## Check 5: physics sanity (what BumpNet should see)

Histograms used: two leptons with no other objects (μμ and ee), and four leptons with no other objects (4e, 4μ,
2e2μ). There is no combined four-lepton histogram in the files. "4ℓ" below is the sum of the three, made here. Its
data part is 2e2μ only, because 4e and 4μ are not in the data file.

Higgs (125) = all 31 MC samples whose name contains M125 / M-125:

37432 GluGluHToMuMu, 37446 GluGluHToTauTau, 37474 GluGluHToWWTo2L2Nu, 37604 GluGluHToZG_ZToLL, 37616
GluGluHToZZTo2L2Nu, 37728 GluGluHToZZTo4L, 40062 GluGluToZH_HToZZTo4L, 40095 GluGluZH_HToWW_ZTo2L, 41873
HWminusJ_HToWW, 41877 HWplusJ_HToWW, 41914 HZJ_HToWW, 67645 ttHTobb, 67691 ttHToNonbb, 68571 VBFHToMuMu, 68591
VBFHToTauTau, 68601 VBFHToWWTo2L2Nu, 68731 VBFHToZG_ZToLL, 68741 VBF_HToZZTo2L2Nu, 68847 VBF_HToZZTo4L, 70301
WminusH_HToZG, 70383 WminusH_HToZZTo4L, 70451 WminusHToMuMu, 70453 WminusHToTauTau, 71145 WplusH_HToZG, 71227
WplusH_HToZZTo4L, 71295 WplusHToMuMu, 71297 WplusHToTauTau, 74292 ZH_HToZG, 74314 ZH_HToZZ_4LFilter, 74682
ZHToMuMu, 74684 ZHToTauTau.

In the 120–130 GeV four-lepton bins, the Higgs content comes almost entirely from H→ZZ→4ℓ: gluon fusion (37728),
then VBF (68847), then WH and ZH. Per-sample numbers are in `evidence/physics_sanity.json`.

### Z peak

The peak bin is the highest 10 GeV bin in 60–120 GeV. The Z mass, 91.2 GeV, lies in the 90–100 GeV bin.

| histogram | data peak bin | data height | MC peak bin | MC height | data, 80–100 GeV | MC, 80–100 GeV (± stat) | data/MC, 80–100 GeV |
|---|---|---:|---|---:|---:|---:|---:|
| mumu | 90-100 | 4,758,752 | 90-100 | 4,650,190 | 7,659,757 | 7,332,748 ± 4,212 | 1.045 |
| ee | 90-100 | 2,979,041 | 90-100 | 3,074,279 | 5,407,633 | 5,539,471 ± 3,672 | 0.976 |
| 2e2mu | 90-100 | 1 | 90-100 | 2.10 | 1 | 2.18 ± 1.92 | 0.459 |
| 4e | – | – | 90-100 | 0.07 | – | 0.10 ± 0.01 | – |
| 4mu | – | – | 90-100 | 3.94 | – | 4.02 ± 2.67 | – |
| 4l | 90-100 | 1 | 90-100 | 6.11 | 1 | 6.30 ± 3.29 | 0.159 |


- **μμ and ee: a clean Z.** Data and MC agree to about 4 % (μμ) and 2 % (ee) in 80–100 GeV. The MC statistical
  error there is 0.06 %, so these are real data/MC differences of a few percent. My judgement (UNVERIFIED): this is
  the usual size of efficiency and luminosity differences, and not a problem for a bump search.
- **Four leptons.** The Z bin (90–100 GeV) holds about 2–4 MC events per channel (single Z→4ℓ, plus heavy-weight
  Drell-Yan events with large statistical errors). The data has 1 event in 2e2μ.

### Higgs bin, 120–130 GeV

s = expected Higgs (31 samples), b = expected other MC, both from the MC. Z = sqrt(2[(s+b) ln(1+s/b) − s]).

**This is a rough expectation from s and b, not a measurement.** It ignores systematic uncertainties and uses one
fixed 10 GeV bin.

| histogram | expected Higgs s | expected other b | total MC (± stat) | observed data | rough expected Z |
|---|---:|---:|---:|---:|---:|
| 4e | 0.118 | -0.007 | 0.111 ± 0.012 | – | not defined (b < 0) |
| 4mu | 0.188 | 0.027 | 0.216 ± 0.010 | – | 0.72 |
| 2e2mu | 0.242 | 0.017 | 0.259 ± 0.007 | 0 | 0.96 |
| 4l | 0.548 | 0.038 | 0.585 ± 0.017 | 0 | 1.46 |

**What this means.** Our four-lepton histograms are far too small for a Higgs search:
- **Expected:** about half an event of Higgs in the 120–130 GeV bin, summed over the three channels.
- **Background:** small, about 0.04 events.
- **Rough significance:** about 1.5 σ if all three channels were available in the data. Only 2e2μ is, so about
  1.0 σ.
- **Observed:** the 2e2μ data has 0 events in 110–140 GeV.

**So BumpNet should not be expected to find the Higgs in these histograms.** The Z, by contrast, is a peak of millions
of events and must be found.

The four-lepton yields are much smaller than in a dedicated CMS H→4ℓ analysis. Likely reasons, not investigated
(UNVERIFIED):
- these categories require exactly four leptons and nothing else;
- our lepton selection and triggers are not optimised for four leptons;
- 4e and 4μ are missing from the data altogether (fewer than 100 events per final state).

In 4e, the "other background" in the Higgs bin is slightly negative (−0.007: negative-weight MC events), so Z is
not defined there.

### Per-bin tables, 70–200 GeV (events per 10 GeV)

"Higgs (125)" = the 31 samples above; "other MC" = total MC − Higgs. Full numbers, including the Z-peak and Higgs-bin
details per sample: `evidence/physics_tables_70_200.csv` and `evidence/physics_sanity.json`.


**μμ, no other objects (`m0m1_cat_0ex_2mx_0jx_0bx`)**

| bin (GeV) | data | total MC | ± MC stat | Higgs (125) | other MC |
|---|---:|---:|---:|---:|---:|
| 70-80 | 286,382 | 276,642 | 823 | 32.89 | 276,609 |
| 80-90 | 2,901,005 | 2,682,558 | 2,548 | 46.05 | 2,682,512 |
| 90-100 | 4,758,752 | 4,650,190 | 3,354 | 47.46 | 4,650,143 |
| 100-110 | 213,808 | 202,906 | 706 | 4.66 | 202,902 |
| 110-120 | 71,646 | 66,188 | 408 | 5.79 | 66,182 |
| 120-130 | 37,552 | 34,502 | 297 | 66.50 | 34,436 |
| 130-140 | 23,560 | 21,348 | 236 | 1.57 | 21,347 |
| 140-150 | 16,195 | 14,164 | 195 | 0.68 | 14,163 |
| 150-160 | 11,657 | 10,396 | 171 | 0.55 | 10,396 |
| 160-170 | 8,752 | 7,835 | 149 | 0.46 | 7,834 |
| 170-180 | 6,974 | 6,097 | 132 | 0.35 | 6,096 |
| 180-190 | 5,203 | 4,729 | 116 | 0.31 | 4,729 |
| 190-200 | 4,283 | 4,063 | 109 | 0.21 | 4,062 |

**ee, no other objects (`e0e1_cat_2ex_0mx_0jx_0bx`)**

| bin (GeV) | data | total MC | ± MC stat | Higgs (125) | other MC |
|---|---:|---:|---:|---:|---:|
| 70-80 | 208,153 | 211,843 | 722 | 25.57 | 211,818 |
| 80-90 | 2,428,592 | 2,465,192 | 2,448 | 41.60 | 2,465,151 |
| 90-100 | 2,979,041 | 3,074,279 | 2,737 | 35.25 | 3,074,243 |
| 100-110 | 150,798 | 152,089 | 614 | 4.03 | 152,085 |
| 110-120 | 51,030 | 51,059 | 358 | 1.51 | 51,057 |
| 120-130 | 27,445 | 27,022 | 264 | 0.89 | 27,021 |
| 130-140 | 17,218 | 17,164 | 210 | 0.74 | 17,164 |
| 140-150 | 11,879 | 11,454 | 174 | 0.62 | 11,453 |
| 150-160 | 8,422 | 8,194 | 148 | 0.49 | 8,194 |
| 160-170 | 6,534 | 6,170 | 128 | 0.40 | 6,170 |
| 170-180 | 5,071 | 4,578 | 110 | 0.33 | 4,578 |
| 180-190 | 3,908 | 3,651 | 99 | 0.26 | 3,650 |
| 190-200 | 3,137 | 2,908 | 88 | 0.21 | 2,907 |

**4e (`e0e1e2e3_cat_4ex_0mx_0jx_0bx`): not in the data file**

| bin (GeV) | data | total MC | ± MC stat | Higgs (125) | other MC |
|---|---:|---:|---:|---:|---:|
| 70-80 | – | 0.002 | 0.001 | 0.000 | 0.002 |
| 80-90 | – | 0.031 | 0.004 | 0.000 | 0.031 |
| 90-100 | – | 0.070 | 0.010 | 0.001 | 0.070 |
| 100-110 | – | 0.005 | 0.001 | 0.001 | 0.004 |
| 110-120 | – | 0.014 | 0.002 | 0.008 | 0.006 |
| 120-130 | – | 0.111 | 0.012 | 0.118 | -0.007 |
| 130-140 | – | 0.021 | 0.003 | 0.002 | 0.019 |
| 140-150 | – | 0.038 | 0.019 | 0.003 | 0.035 |
| 150-160 | – | 0.154 | 0.025 | 0.003 | 0.151 |
| 160-170 | – | 0.294 | 0.018 | 0.006 | 0.288 |
| 170-180 | – | 0.900 | 0.029 | 0.008 | 0.892 |
| 180-190 | – | 3.311 | 0.048 | 0.013 | 3.298 |
| 190-200 | – | 4.446 | 0.050 | 0.013 | 4.434 |

**4μ (`m0m1m2m3_cat_0ex_4mx_0jx_0bx`): not in the data file**

| bin (GeV) | data | total MC | ± MC stat | Higgs (125) | other MC |
|---|---:|---:|---:|---:|---:|
| 70-80 | – | 0.036 | 0.032 | 0.000 | 0.036 |
| 80-90 | – | 0.079 | 0.014 | 0.000 | 0.079 |
| 90-100 | – | 3.943 | 2.673 | 0.001 | 3.942 |
| 100-110 | – | -1.914 | 1.929 | 0.001 | -1.915 |
| 110-120 | – | 0.030 | 0.014 | 0.007 | 0.024 |
| 120-130 | – | 0.216 | 0.010 | 0.188 | 0.027 |
| 130-140 | – | 0.040 | 0.014 | 0.002 | 0.038 |
| 140-150 | – | 7.607 | 3.761 | 0.003 | 7.604 |
| 150-160 | – | 0.205 | 0.044 | 0.005 | 0.200 |
| 160-170 | – | 2.279 | 1.900 | 0.005 | 2.274 |
| 170-180 | – | 3.057 | 1.891 | 0.013 | 3.044 |
| 180-190 | – | 6.198 | 1.827 | 0.014 | 6.184 |
| 190-200 | – | 8.440 | 1.931 | 0.013 | 8.427 |

**2e2μ (`e0e1m0m1_cat_2ex_2mx_0jx_0bx`)**

| bin (GeV) | data | total MC | ± MC stat | Higgs (125) | other MC |
|---|---:|---:|---:|---:|---:|
| 70-80 | 0 | 0.005 | 0.002 | 0.000 | 0.005 |
| 80-90 | 0 | 0.078 | 0.006 | 0.000 | 0.077 |
| 90-100 | 1 | 2.100 | 1.917 | 0.001 | 2.100 |
| 100-110 | 0 | 0.016 | 0.003 | 0.001 | 0.015 |
| 110-120 | 0 | 0.024 | 0.003 | 0.012 | 0.012 |
| 120-130 | 0 | 0.259 | 0.007 | 0.242 | 0.017 |
| 130-140 | 0 | 0.038 | 0.004 | 0.004 | 0.034 |
| 140-150 | 1 | 0.130 | 0.020 | 0.008 | 0.121 |
| 150-160 | 0 | 0.292 | 0.026 | 0.008 | 0.284 |
| 160-170 | 0 | 0.706 | 0.056 | 0.013 | 0.693 |
| 170-180 | 2 | 1.990 | 0.049 | 0.020 | 1.970 |
| 180-190 | 10 | 5.662 | 1.941 | 0.021 | 5.641 |
| 190-200 | 8 | 8.873 | 1.906 | 0.025 | 8.848 |

**4ℓ = 4e + 4μ + 2e2μ, summed here (data: 2e2μ only)**

| bin (GeV) | data | total MC | ± MC stat | Higgs (125) | other MC |
|---|---:|---:|---:|---:|---:|
| 70-80 | 0 | 0.043 | 0.032 | 0.000 | 0.043 |
| 80-90 | 0 | 0.187 | 0.016 | 0.001 | 0.186 |
| 90-100 | 1 | 6.113 | 3.289 | 0.002 | 6.111 |
| 100-110 | 0 | -1.894 | 1.929 | 0.003 | -1.897 |
| 110-120 | 0 | 0.068 | 0.014 | 0.026 | 0.042 |
| 120-130 | 0 | 0.585 | 0.017 | 0.548 | 0.038 |
| 130-140 | 0 | 0.099 | 0.015 | 0.007 | 0.092 |
| 140-150 | 1 | 7.774 | 3.761 | 0.014 | 7.760 |
| 150-160 | 0 | 0.652 | 0.056 | 0.016 | 0.636 |
| 160-170 | 0 | 3.279 | 1.901 | 0.024 | 3.255 |
| 170-180 | 2 | 5.947 | 1.892 | 0.041 | 5.906 |
| 180-190 | 10 | 15.171 | 2.666 | 0.048 | 15.123 |
| 190-200 | 8 | 21.759 | 2.714 | 0.050 | 21.709 |


Note on the 4μ and 4ℓ MC: single Drell-Yan or diboson events with large weights make spikes with big errors, for
example 90–100 GeV (3.9 ± 2.7) and 140–150 GeV (7.6 ± 3.8). The 4μ bin at 100–110 GeV is negative
(−1.9 ± 1.9: a negative-weight event).

### Plots (`plots/`)

Each plot shows the data as points and the MC stacked by group, with the Higgs (125) in red on top. The hatching is
the MC statistical error. Where the histogram exists on 13 Dec, the 13 Dec MC (both cuts on) is shown as a dashed
line. Dotted lines mark 91.2 and 125 GeV.

| plot | |
|---|---|
| `overlay_mumu.png`, `overlay_ee.png` | 0–300 GeV, log scale. |
| `overlay_2e2mu.png`, `overlay_4e.png`, `overlay_4mu.png`, `overlay_4l.png` | 50–300 GeV, linear scale. |
| `overlay_*_log.png` | The same, log scale. |

The data in 0–10 GeV is far above the MC: μμ about 40,000 vs 7,000, and ee 65 vs 1. The data contains low-mass
resonances and low-mass Drell-Yan that the MC does not have; its lowest Drell-Yan sample starts at 10 GeV.

The plots in git were drawn by `physics_sanity.py` as committed. They were rerun read-only on the login node from the
same cluster files, and only the legend placement changed (moved outside the frame). The rerun's JSON and CSV are
identical to the job's output. The job's own plots, with the legend inside, are in the cluster folder `physics/`.

![μμ](plots/overlay_mumu.png)
![ee](plots/overlay_ee.png)
![2e2μ](plots/overlay_2e2mu.png)
![4ℓ log](plots/overlay_4l_log.png)

## Check 6: the BumpNet folder

**Rule (Matan's decision, 15 Dec 2026).** Start at the first **positive** bin instead of the first non-zero bin.
- Per histogram name: common start = the later of the data's and the MC's first positive bins. Both files are cut
  there.
- The end is unchanged: the data's last bin > 0, the MC's last bin ≠ 0.
- Names that exist only in the MC (18) start at the MC's own first positive bin.
- Formats as on 13 Dec: data as TH1F (written with the data builder's own `to_writable_th1f`), MC as TH1D with exact
  per-bin variances. Histogram names and 10 GeV bins are unchanged.
- Script: `crop_bumpnet_firstpositive.py`. Output on the cluster: `bumpnet_firstpositive/`.

**Why.** With the 2 Dec rule (first non-zero bin, `crop_mc_bumpnet.py` unchanged), **8 of 331** MC histograms of this
build begin with a negative bin. These are negative-weight MC events at the low-mass edge. That run is kept only as
a reference, in the cluster folder `bumpnet/`; its check d fails for this reason.

**Results** (`evidence/bumpnet_firstpositive_checks.json`):
- Contents equal the source windows exactly: data 313/313, MC 331/331 (with variances).
- Data and MC start at the same edge in all 313 shared names.
- 10 GeV bins everywhere. No NaN, inf or negative variance.
- Integrals from the common start agree with the source to 4e-16.
- 14 MC histograms end in a negative bin, as on 13 Dec where this was allowed.
- The common start is below 110 GeV in 307 of 313 names (2 Dec / 13 Dec table: 120 of 313).
- Table: `evidence/CMS_..._nocuts-firstpositive2026-12-15_common_start_masses.csv`. It lists, per name, the start
  under both rules.

**Starts that moved because of the first-positive rule** (vs the first-non-zero common start;
`evidence/start_moved_vs_first_nonzero_rule.csv`): **3 names, each by +10 GeV**.

| histogram | start, first non-zero rule | start, first positive rule | moved by | MC in the skipped bin | data in the skipped bin |
|---|---:|---:|---:|---:|---:|
| e0j0j1 cat 1ex_0mx_3jx_0bx | 30 GeV | 40 GeV | +10 GeV | −0.04 | 1 |
| e1j0j1 cat 2ex_0mx_2jx_0bx | 30 GeV | 40 GeV | +10 GeV | −9.61 | 16 |
| m0m1j0 cat 0ex_2mx_1jx_0bx | 20 GeV | 30 GeV | +10 GeV | −13.87 | 42 |

**Exceptions: 5 names do not start positive in both files**, with the rule applied exactly as given (the start was
not moved further):

| histogram | common start | data in that bin | MC in that bin | why |
|---|---:|---:|---:|---|
| e0j0j1 cat 1ex_1mx_2jx_0bx | 40 GeV | 2 | −2.57 | the data starts later; the MC is negative there |
| e0m0 cat 1ex_2mx_0jx_1bx | 10 GeV | 4 | −3.85 | the same |
| m1b0 cat 0ex_3mx_0jx_1bx | 20 GeV | 2 | −0.63 | the same |
| m0m1j0b0 cat 0ex_2mx_1jx_1bx | 80 GeV | 0 | 0.08 | the MC starts later; the data is empty there |
| m0m1m2j0 cat 0ex_3mx_1jx_0bx | 50 GeV | 0 | 0.001 | the same |

**Decision for Matan (not changed here).** One option is to start at the first bin where data and MC are both
positive. That would fix these 5, but it can jump a long way in sparse histograms. In a test with a stand-in MC it
moved 2e2μ from 110 to 140 GeV, past the Higgs. None of the 5 is a histogram we need for the Z/Higgs check.

**BumpNet's own loader** (`load_ATLAS`, `apply_histogram_cuts`, unchanged, in the 13 Dec BumpNet environment;
`evidence/bumpnet_loader.json`): **all files are read without error**. Raw cuts: min_num_bins 25,
min_total_events 100, min_num_events 1.0, min_first_last_drop 10.

| file | read | pass raw cuts | flat (first − last < 10) | < 25 bins | < 100 events |
|---|---:|---:|---:|---:|---:|
| nocuts, first-positive, data | 313 | **148** | 159 | 6 | 0 |
| nocuts, first-positive, MC | 331 | **118** | 182 | 23 | 8 |
| nocuts, first-non-zero (reference), data | 313 | 143 | 164 | 6 | 0 |
| nocuts, first-non-zero (reference), MC | 331 | 107 | 193 | 21 | 10 |
| 13 Dec, data | 313 | 289 | 1 | 16 | 7 |
| 13 Dec, MC | 331 | 286 | 2 | 43 | 0 |

- 117 names pass in both data and MC (MC-only names excluded).
- 14 of them have a same-flavour lepton pair, so they show the Z: μμ with 0/1/2 b-jets, 1 or 2 jets, 3 muons, e+μμ;
  ee with 1 or 2 jets; m0m1j0 and m0m1j1.
- **μμ (no other objects) passes in data and MC. ee (no other objects) passes in data but fails in MC.** The MC's
  first bin, 0–10 GeV, has 1.2 events, so the "first bin at least 10 above the last" test fails.
- 2e2μ, 4e and 4μ fail on too few events or bins, as on 13 Dec.

The big drop from 13 Dec comes from BumpNet's flatness test. Without the peak removal, histograms now begin on the
rising low-mass edge, where the first bin is small. The peak removal existed to make histograms start on the falling
side.

## Where the files are (cluster)

Everything is in `/storage/agrp/berkom/cms_nocuts_20261215/` (179 entries, 135 MB). It is a new folder; nothing else
was written.

| folder | contents |
|---|---|
| `data_builds/zcut_off_peak_off/` | **The data, no cuts.** `fullrun_bumpnet.root` (313 histograms, 0–10 TeV) and `fullrun_bumpnet_cropped.root`, plus the builder's JSON and README and `nocuts_driver_log.json`. |
| `data_builds/zcut_on_peak_on/`, `zcut_on_peak_off/` | The two data controls. |
| `mc/` | **The MC, no cuts.** `fullrun_summedSM_mc.root` (331 histograms), 77 `fullrun_record<id>_mc.root` per-process files, and `nocuts_mc_report.json`. The MC controls were not kept, because checks 1 and 2 passed. |
| `bumpnet_firstpositive/` | **The BumpNet folder** (first-positive rule): the cropped data, the cropped summed MC, the common-start table, `start_moved_vs_first_nonzero_rule.csv` and `checks.json`. |
| `bumpnet/` | Reference only: the 2 Dec rule (first non-zero), which BumpNet should not use (8 MC histograms start negative). |
| `start_masses/` | The `start_masses.py` (070a569) table of the no-cuts pair. |
| `checks/` | Checks 1–4. |
| `physics/` | Check 5, the job's own plots. |
| `checks_bumpnet_loader/` | The loader check. |
| `checks_data_smoke/` | Job 1's smoke test: the data parts are real; the MC parts used the 13 and 14 Dec files as stand-ins. |
| `scripts/` | Scripts, with `SHA256SUMS_scripts{,_v2,_v3}.txt`; each job verified its scripts. |
| `logs/` | Job logs. |
| `sha256_*` | Full input hash lists before and after each job, and output hashes. |

File names keep the builder's names (`fullrun_…`). The BumpNet folder uses the 13 Dec names with the tag
`nocuts-firstpositive2026-12-15`.

## File count (`lfs quota`, column 6)

| | files |
|---|---:|
| before (15 Dec, 14:39) | 134,362 |
| after (17:32) | **134,585** (+223) |
| ceiling | 136,000 |

Our folder holds 179 entries. The rest of the increase is from the training run (job 5797328), which was running
the whole time and was not touched.

## Next

1. Matan decides on the 5 first-positive exceptions: keep them as they are, or start at the first bin where both
   are positive.
2. After the training (job 5797328) has finished and been evaluated: run the trained BumpNet on the
   `bumpnet_firstpositive/` data histograms.
   - Expectation: it should flag the Z in μμ and in the other Z-containing histograms that pass its cuts.
   - It should **not** be expected to find the Higgs: about 0.5 expected events, not in a usable histogram.
   - Caveat: the network was trained on histograms that start after the peak, while these start on the rising edge.
3. For a real Higgs check, the four-lepton selection would need investigating: why are the yields so small, and
   could 4e and 4μ data histograms be kept? That is a physics decision.
