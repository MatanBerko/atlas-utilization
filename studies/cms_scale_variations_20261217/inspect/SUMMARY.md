# Scale-weight inspection of the 77 CMS MC samples (17 Dec 2026)

VERIFIED BY RUNNING: PBS job 5821960 opened one file per sample (the lowest file index used in the
29 Nov 2026 build), read-only over XRootD. Full table: `scale_weights_table.csv` (one row per sample,
with all doc strings). Index of each variation = the driver's own parser on that file's doc string.

## Counts
| scale weights | samples |
|---|---:|
| 9 entries (standard order, nominal at [4]) | 63 |
| 8 entries (nominal left out; later entries shift down by one) | 11 |
| none (branch exists but is EMPTY in every event) | 3 |
| other / unreadable | 0 |
| **total** | **77** |

Every non-empty sample uses the standard order; there is no non-standard order. Two doc-string spellings
occur: `MUF="1.0" MUR="0.5"` (MadGraph / aMC@NLO) and `renscfact=0.5d0 facscfact=1d0` (Powheg).
Indices used: 9 entries -> muR x2 = [7], muR x0.5 = [1], muF x2 = [5], muF x0.5 = [3];
8 entries -> muR x2 = [6], muR x0.5 = [1], muF x2 = [4], muF x0.5 = [3].

## Samples without scale weights
| record | sample | files | share of total weighted MC yield (%) |
|---|---|---:|---:|
| 40062 | GluGluToZH_HToZZTo4L_M125-jhugenv723-pythia8 | 21 | 4.38e-06 |
| 71145 | WplusH_HToZG_WToAll_M-125-powheg-pythia8 | 1 | 8.18e-06 |
| 74292 | ZH_HToZG_ZToAll_M-125-powheg-pythia8 | 8 | 6.8e-06 |

All three are small Higgs signals (JHUGen gg->ZH, and the two Powheg VH->Zgamma samples); no
important background lacks the weights. The ZZ / QCD-type pure-Pythia samples mentioned in the task are
not among our 77 (ZZTo4L 75589 is Powheg and has 9 entries).

## Samples with 8 entries (flagged)
| record | sample | files | share (%) |
|---|---|---:|---:|
| 35631 | DYJetsToLL_M-10to50_amcatnloFXFX | 25 | 1.55 |
| 64873 | ST_tWll_5f-madgraph-pythia8 | 2 | 0.000736 |
| 68185 | TTZToLL_M-1to10-amcatnlo-pythia8 | 9 | 0.00134 |
| 71636 | WpWpJJ_EWKnotop-madgraph-pythia8 | 22 | 0.000787 |
| 71640 | WpWpJJ_QCDnotop-madgraph-pythia8 | 22 | 0.000775 |
| 72648 | WWJJToLNuLNu_EWK_noTop-madgraph-pythia8 | 5 | 0.00224 |
| 72658 | WWTo1L1Nu2Q_4f-amcatnloFXFX-pythia8 | 30 | 0.412 |
| 72738 | WZTo1L1Nu2Q_4f-amcatnloFXFX-pythia8 | 23 | 0.0967 |
| 72740 | WZTo1L3Nu_4f-amcatnloFXFX-pythia8 | 21 | 0.012 |
| 72742 | WZTo2Q2L_mllmin4p0-amcatnloFXFX-pythia8 | 39 | 0.109 |
| 75573 | ZZTo2Q2L_mllmin4p0-amcatnloFXFX-pythia8 | 14 | 0.0741 |

## Other weights
- LHEPdfWeight: present in every file; lengths seen ['0', '101', '103'] (0 = the three samples above).
- PSWeight (parton shower ISR/FSR, 4 entries: ISR x2, FSR x2, ISR x0.5, FSR x0.5): present in all 77, length ['4'].
  (Its doc string has a typo in every file - a missing ";" before [2] - harmless.)

## Runs tree check
`Runs.LHEScaleSumw[i]` was compared, over the whole inspected file, with
sum(genWeight x LHEScaleWeight[i]) / sum(genWeight): largest relative difference over all samples and
indices = 3.0e-05. So LHEScaleSumw is exactly "the varied total divided by the nominal total" (the
tiny Powheg differences, <= 3e-5, come from the stored float precision).
