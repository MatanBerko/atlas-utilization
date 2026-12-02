# Nominal-6 MC build, 29 Nov – 2 Dec 2026

## Summary

- **Hand check recorded.** Matan confirmed all 7 new or changed values on 28 Nov at 23:16.
  - Registry v6 now marks them "VERIFIED BY MATAN 2026-11-28". The separate commit 871b2a5 changed flags and notes
    only; a test proves no number changed.
  - For 74314 the McM request lists two efficiencies, 0.151500269022 (older) and 0.150882730885 (current). The current
    one is used (0.1509). Both are recorded.
- **Production finished; audit passed.**
  - All 82 new subjobs ended with exit 0; each wrote its 9 files and passed the Σw self-check.
  - The audit verdict is OK (82/82).
  - The 1,289 earlier subjobs and the 13 samples reused from 25 Oct are unchanged since their audits (same file
    counts, sizes and modification times).
  - 72720's real event count is 1,149,069. That is exactly the portal number, and exactly 75561's count, although the
    two samples have different files with different per-file counts. It is a coincidence (VERIFIED BY RUNNING).
- **Build.**
  - Registry v6 was passed explicitly, and its checksum was checked before the build started.
  - Exactly the 77 samples marked for the full run were built: none missing, none extra. 69771 and the 8 Higgs Dalitz
    records are absent.
  - Code: the pin 6de9d3e, unchanged.
- **Every check passes.**
  - R1–R7 pass for the 4 samples checked on 14 Nov plus 72648.
  - NaN/inf/negative variance: 0. The 500,000-entry cap was never reached.
  - σ_eff and the normalisation equal the registry exactly for all 77 samples.
  - The per-sample files add up to the summed file.
  - Z peaks are unchanged: μμ 1.0439, ee 0.9757.
- **What changed versus 14 Nov.**
  - The 6 new samples add 1,292 weighted events in total, 0.003 % of the MC. They matter only in multi-lepton
    final states:
    - 3 leptons + 1 jet: 0.6–1.0 % of the MC;
    - eμ + 2 jets: 0.6 %;
    - 4 leptons: 0.8 %.
  - There, data/MC moves down by about 0.005–0.014. Elsewhere it moves by at most 0.004 (eμ + 1 jet, 3 leptons with
    0 jets), and in the single-lepton states and in μμ / ee with 0–2 jets by less than 0.001.
  - 40062 rises ×1.4902, as expected.
- **Surprises (none blocking).**
  1. No start mass changed: the histogram names, the axis and every first filled bin are as on 14 Nov. But in 234 of
     the 331 histograms the MC now reaches further into the high-mass tail. The new samples fill some previously
     empty bins, and the tail is split off at the first empty bin.
  2. As a result, the single-event-dominance count rises from 14,431 to 19,198 bins. 2,259 of the added bins come from
     5 of the new samples, the rest from those longer tails. The worst 20 bins are all Drell–Yan 35631, as on 14 Nov.
  3. The 72720 event count, above.
- **Delivery draft.** The draft is in `work/mcexp_20261103/full/deliver_20261129/` on the cluster: 158 files, 88.8 MB,
  checksums verified. Nothing was uploaded or sent.
- **Open decisions.**
  - QCD multijet and photons are still not in the MC.
  - No 3–4 lepton + 2-jet histogram exists. The rule of at most 4 objects per final state forbids it, so the extra
    plot shows 3ℓ + 1 jet and eμ + 2 jets instead.

Every number below is VERIFIED BY RUNNING unless labelled.

## 1. Hand check (step 1)

| record | value [pb] | checked on |
|---|---:|---|
| 75561 ZZJJTo4L_EWKnotop | 0.0009928 | portal MiniAOD 75560 total_value |
| 72648 WWJJToLNuLNu_EWK_noTop | 0.09219 | portal MiniAOD 72647 |
| 71636 WpWpJJ_EWKnotop | 0.02694 | portal MiniAOD 71635 |
| 71640 WpWpJJ_QCDnotop | 0.02037 | portal MiniAOD 71639 |
| 72720 WZ2JetsTo3LNu_MJJ-100toInf_EWKnotop | 0.01370 | portal MiniAOD 72719 (no longer a proposal) |
| 74314 ZH_HToZZ_4LFilter | 5.769380e-4 | YR4 ZH 0.8839 and gg→ZH 0.1227 (row 125.00); BR(H→ZZ) 0.02619; McM 00239 match_efficiency, last of two entries (0.1509) |
| 40062 GluGluToZH_HToZZTo4L | 9.275177e-5 | gg→ZH 0.1227; BR(H→ZZ) 0.02619; McM 00294 filter_efficiency, last entry 0.1505 |

- Decision record: `studies/cms_mc_weights_v3/sources/v10_hand_check_2026-11-28.json`.
- Builder: `build_registry_v6.py` `apply_hand_check()`; `--check` OK.
- Tests: `tests/test_registry_v6.py` 8/8 pass, including the live portal values and the new `test_e`, which compares
  against b4164c4 and allows only flag and note fields to differ.
- Registry blob sha256 `ba67941a…04e63ee`.

## 2. Production status (step 2; read-only, 29 Nov 22:57)

| record | job | subjobs OK | events read | longest wall (limit) | max memory (of 6 GB) |
|---|---|---:|---:|---|---|
| 75561 | 5670109[] | 9/9 | 1,149,069 | 1,538 s (7.1 % of 6 h) | 2.53 GB (42 %) |
| 72648 | 5670110[] | 5/5 | 500,000 | 406 s (5.6 % of 2 h) | 1.04 GB (17 %) |
| 71636 | 5670112[] | 22/22 | 1,498,134 | 518 s (2.4 % of 6 h) | 1.74 GB (29 %) |
| 71640 | 5670113[] | 22/22 | 463,652 | 368 s (1.7 % of 6 h) | 0.51 GB (9 %) |
| 74314 | 5670114[] | 4/4 | 486,281 (Σw 387,353.5) | 962 s (1.1 % of 24 h) | 1.04 GB (17 %) |
| 72720 | 5670115[] | 20/20 | 1,149,069 | 940 s (0.5 % of 48 h) | 1.58 GB (26 %) |

Every subjob has PBS exit 0, a log exit 0, the "finished at" line, 9 files and a passing Σw self-check, at the pin.
Evidence: `production_20261128/status_20261129.{py,json}`.

## 3. Audit (step 3; PBS 5677826)

- Pinned `audit_production.py`, run with `--expected-sw-failures ""`.
  - Verdict OK: 82/82, no problems, no Σw failures.
  - 5,246,205 events read; 7.0 CPU hours.
  - Evidence: `build_20261129/production_audit_nominal6_20261129.json`.
- `unchanged_check.py` (3cdeb3d) compared each folder against the audit written for it then:

  | folder | audit | records | subjobs | files | verdict |
  |---|---|---:|---:|---:|---|
  | `full/runs` | 14 Nov | 58 | 1,289 | 11,601 | UNCHANGED |
  | `fullrun_20261025/mc/runs` | 25 Oct | 13 | 497 | 4,473 | UNCHANGED |

  Folders, file counts and bytes equal the audits, and no file was modified after its audit.
  Evidence: `build_20261129/unchanged_check_20261129.json`.

## 4. Build (step 4; PBS 5677827, 1 h 21 min, 33 GB, exit 0)

- Command: `build_20261129/pbs_build_20261129.sh`. It is the 14 Nov command with these changes:
  - `--registry full/registry/cms_mc_normalisation_v6.json` (sha256 ba67941a…04e63ee, checked by the job);
  - an added `--extra-runs-dir nominal6_runs_20261128/runs`;
  - output `full/build_20261129/` and scratch `full/scratch_20261129/`.
- Build report (`evidence/build_20261129/build_summary_20261129.json`):
  - commit 6de9d3e;
  - registry v6;
  - 77 = exactly the v6 `full_run_records`: missing [], extra [], 69771 and the Dalitz records absent;
  - 1,867 files (14 Nov: 1,785, plus 82);
  - 1 file excluded (75589:98, as before);
  - capped signatures 0;
  - 331 histograms;
  - read-back assertions pass on 78 files.

## 5. Checks (step 5; PBS 5677828 rules, 5677833 checks, 5677834 packaging; all exit 0)

The comparison scripts were reused where possible:
- `checks_v4.py` (pin): unchanged.
- `checks_final.py`: replaced by `build_20261129/checks_n6.py`, a copy of it changed only where the 6 new samples
  need it:
  - 3 runs folders and 3 audits instead of 2;
  - the 14 Nov build as the comparison build;
  - one more colour group, for the new samples;
  - a few more categories and plots.
- The diff against d7fc115 shows every change.

**a. R1–R7:** all pass for 67801, 69715, 67841, 64759 and 72648 (14 Nov: all pass for the first four).

**b. Numerical checks:** NaN/inf and negative variances 0 (14 Nov 0). The 500,000-entry cap was reached 0 times (0).

**c. Normalisation:**
- σ_eff in the build equals the registry for all 77 samples, and the normalisation equals σ × 1000 × L / Σw.
  Largest relative difference 0 in both.
- Total weighted MC yield 41,640,568 (14 Nov 41,639,048, ×1.0000365).

| record | σ_eff [pb] | Σw | weighted yield | share of the MC |
|---|---:|---:|---:|---:|
| 72648 WWJJ EW | 0.09219 | 500,000 | 739.8 | 0.0018 % |
| 71636 W±W±JJ EW | 0.02694 | 1,498,134 | 226.9 | 0.00054 % |
| 71640 W±W±JJ QCD | 0.02037 | 463,652 | 164.6 | 0.00040 % |
| 72720 WZJJ EW | 0.01370 | 1,149,069 | 145.3 | 0.00035 % |
| 75561 ZZJJ EW | 0.0009928 | 1,149,069 | 11.80 | 0.000028 % |
| 74314 ZH→ZZ 4ℓ filter | 5.769e-4 | 387,353.5 | 3.785 | 0.0000091 % |
| 40062 gg→ZH→ZZ→4ℓ | 9.275e-5 (was 6.224e-5) | 999,739 | 0.866 (was 0.581, ×1.4903) | 0.0000021 % |

- The yields of the other 70 samples move by at most 1.8e-4 relative (the longer tails, section 5g).
- Full table: `checks_n6.json` `samples`.

**d. Z peaks** (76–106 GeV, 0 jets, before peak removal):

| | data/MC | 14 Nov |
|---|---:|---:|
| μμ | 1.0439 | 1.0439 |
| ee | 0.9757 | 0.9757 |

The new samples are 8 × 10⁻⁷ of the MC in these windows.

**e. Data/MC per final state** (integral over each file's own range; the share of the new EW VV+2j group):

| final state | 29 Nov | 14 Nov | new EW share |
|---|---:|---:|---:|
| μμ 0j / ee 0j | 1.0990 / 1.0348 | 1.0991 / 1.0351 | 0.01 % |
| eμ 0j | 1.2884 | 1.2896 | 0.09 % |
| μμ + 1j / ee + 1j / eμ + 1j | 1.044 / 0.932 / 1.221 | 1.044 / 0.932 / 1.224 | ≤ 0.27 % |
| e + 1j / μ + 1j | 1.731 / 1.604 | 1.731 / 1.604 | 0.00 % |
| e + 2j / μ + 2j | 1.641 / 1.185 | 1.641 / 1.185 | 0.00 % |
| e + 3j / μ + 3j | 1.869 / 1.407 | 1.869 / 1.407 | 0.01 % |
| μμ + 2j / ee + 2j / eμ + 2j | 1.169 / 1.021 / 1.299 | 1.169 / 1.021 / 1.307 | 0.02 / 0.02 / 0.64 % |
| 3ℓ e + μμ + 1j | 0.781 | 0.786 | 0.59 % |
| 3ℓ ee + μ + 1j | 1.182 | 1.195 | 1.03 % |
| 3ℓ μμμ + 1j / eee + 1j | 2.048 / 1.023 | 2.062 / 1.034 | 0.63 / 0.93 % |
| 3ℓ 0j (ee + μ, e + μμ, μμμ, eee) | 1.686 / 0.932 / 1.705 / 1.051 | 1.690 / 0.933 / 1.706 / 1.052 | ≤ 0.25 % |
| 4ℓ ee + μμ | 0.979 | 0.989 | 0.84 % |

In plain words: the new samples change nothing visible except the multi-lepton + jets categories. There they add up to
about 1 % of the MC, which lowers data/MC by at most 0.014.

**f. Single-event dominance (D3)** (a bin is flagged where one MC event may carry more than 50 % of its MC content;
the count is an upper bound):
- 19,198 bins in 331 of 331 histograms (14 Nov: 14,431). 3,593 of them have MC ≤ 0 (14 Nov: 3,184).
- New samples:

  | record | bins | histograms |
  |---|---:|---:|
  | 72720 | 763 | 180 |
  | 72648 | 755 | 136 |
  | 71636 | 399 | 119 |
  | 75561 | 253 | 115 |
  | 71640 | 89 | 55 |
  | 74314 | 0 | 0 |

- None of the new samples is in the worst 20, which are all 35631 (as on 14 Nov).
- The remaining increase comes from old samples in the longer tails (72752 +444, 67801 +329, 69719 +309, …), see g.
- W+jets 1 jet (69717) is unchanged: 112 bins in 33 histograms.

**g. Names, binning, start masses:**
- Names: 313 in both files, 18 MC-only, 0 data-only, the same as 14 Nov (no name added or removed). The axis is
  identical in all 313.
- The first filled bin equals the data's in 148 of 313, as on 14 Nov. The MC first filled bin moved in 0 histograms.
- Peak-removal (start) masses are identical to the 14 Nov build in all 331 histograms.
- The tail split mass lies later in 234 of 331 histograms and earlier in none. Example: `mass_e0b0_cat_1ex_1mx_0jx_1bx`
  1,110 → 1,430 GeV. Evidence: `evidence/build_20261129/cuts_14nov_vs_29nov.json`.
- `start_masses.py` (the 14 Nov script at 070a569, unchanged) wrote the new CSV. Rows that differ from the 14 Nov CSV
  (`start_masses_diff_20261129.json`):
  - data first, MC first and common start: 0 rows;
  - MC last filled bin: 234 rows, all later;
  - MC integral columns: 328 rows, by at most 1.1 %.

  The full list of the 234 rows is in the JSON.

## 6. Plots (`plots_20261129/`)

All plots come from the checks job:

| plots | count | made by |
|---|---:|---|
| the 14 Nov stacks (μμ 0j, ee 0j, eμ 0j, μμ 1j, e 1j, μ 2j, μ 1j1b, 3ℓ e + μμ + 1j) | 8 | `checks_n6.py` |
| the 5 worst dominance examples | 5 | `checks_n6.py` |
| Z peaks μμ and ee | 2 | `zpeak_plots_n6.py` |
| extra stacks: `stack_3l_eem_1j.png` and `stack_emu_2j.png` | 2 | `checks_n6.py` |

- The Z-peak plots use the same pinned `zpeak()` function. Their colour groups now cover all 77 samples; the 14 Nov
  groups drew neither the rare top nor the new samples, though both were in the ratio. Their "missing" note is now
  correct: the 14 Nov note still listed the rare top as missing.
- The two extra stacks are the 3ℓ + 1 jet and 2ℓ + 2 jet categories where the new EW VV+2j group is largest
  (1.0 % and 0.6 %), in red.
- Every stack states "MC missing: QCD multijet, photon processes".
- I looked at the 3ℓ + 1j stack and the μμ Z peak.

## 7. Delivery draft (step 7; NOT uploaded, NOT sent)

Folder: cluster `work/mcexp_20261103/full/deliver_20261129/`, 158 files, 88,845,939 bytes. It contains:

| file | detail |
|---|---|
| `CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc.root` | sha256 0d23b8c4…27d3; a `cmp`-identical copy of the build |
| its `.README.txt` | |
| its `.start_masses.csv` | |
| `MANIFEST.md` | |
| `per_sample/` | 77 ROOT files (copies, `cmp` OK) + 77 READMEs |
| `SHA256SUMS.txt` | covers the other 157 files; `sha256sum -c`: 0 failures |

- The README starts from the 14 Nov README and changes only these parts:
  - the header, with "supersedes the 14 Nov MC delivery; use with the SAME 25 Oct data delivery (unchanged)";
  - "What changed" (the 6 samples with source and VERIFIED BY MATAN 2026-11-28; 40062 corrected, old value 6.22392e-5);
  - "Checks of this build" (side by side with 14 Nov);
  - the sample table (77 rows);
  - the full DOCUMENTED_EXCEPTIONS.md text;
  - the start-mass and D3 numbers.
- In git: `delivery_20261129/`, holding the README, MANIFEST, SHA256SUMS, the CSV copy and the 77 per-sample READMEs.
- Generators: `build_20261129/make_delivery_docs_20261129.py` and `make_manifest_20261129.py`.
- The 25 Oct uncropped data file still has sha256 fc954519…dbaf.

## Cluster files (`lfs quota`, column 6)

| moment | count |
|---|---:|
| start (29 Nov) | 123,823 |
| after the audit | 123,906 |
| after build, checks and packaging | 129,933 |
| end | 130,013 |

Ceiling: 140,000.

## Evidence

| what | where |
|---|---|
| job scripts | `build_20261129/pbs_*_20261129.sh` (the checks script as run, with its report commit) |
| job logs | `evidence/build_20261129/jobs/` |
| check outputs | `evidence/build_20261129/` (14 Nov references in `ref_14nov/`) |
| report-only scripts | `build_20261129/{unchanged_check,checks_n6,zpeak_plots_n6,build_summary_n6,start_masses_diff,make_delivery_docs_20261129,make_manifest_20261129}.py` |
| plots | `plots_20261129/` |
| delivery documents | `delivery_20261129/` |
