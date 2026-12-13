# MadGraph re-run of the LQ -> b mu cross sections (check of XSEC_PROPOSAL.md section 1 "Width problem")

Run 12 Dec 2026 on Matan's Mac. **Every number below is VERIFIED BY RUNNING** (MadGraph output in `mg_check/`), except
the lines marked [UNVERIFIED]. Nothing delivered or normalised was changed by this check.

## Verdict

| claim in XSEC_PROPOSAL.md | result |
|---|---|
| Pair samples: genWeight cross section = 4 x the real one | **CONFIRMED.** M-1000 pair: a/b = **3.99 +- 0.02** |
| Single samples: genWeight cross section = 2 x the real one, so sigma = sum(genWeight)/(2N) (choice S1) | **REFUTED as stated.** a/b = **1.70 +- 0.01** (M-1600) and **1.58 +- 0.01** (M-2000), not 2 |
| The model's b mu width is 2 y^2 M/(16 pi), twice the card value | **CONFIRMED** to all printed digits for all three masses |

Why the single factor is not 2: the width part of the reasoning is right, but the single-production LQ is wide
(Gamma/M = 4 %). MadGraph keeps LQ masses within M +- 15 Gamma (run card `bwcutoff = 15`), so doubling the width also
doubles that mass window. The extra, far-off-shell low-mass LQs (cheap to make, because the proton is more likely to supply
the lower energy) add back part of the cross section. In run (b) 22 % (M-1600) and 30 % (M-2000) of the events have
the LQ more than 200 GeV below its nominal mass, against 5 % and 7 % in run (a) (`mg_check/lq_mass_fractions_output.txt`).
Diagnostic run (d) proves it: same real width, but the mass window kept the same as in run (a) (`bwcutoff = 7.5`).
Then a/d = **1.98 +- 0.01** (M-1600) and **1.96 +- 0.01** (M-2000), close to 2. For the pair samples (Gamma/M = 0.36 %)
the resonance is narrow and the factor 4 holds.

**Corrected single-production values from run (b)** (MadGraph LO, real width, everything else exactly as the cards):

| sample | run (b) sigma (pb) | S1 value now used (pb) | (b) / S1 |
|---|---|---|---|
| M-1600_single | **1.929e-04 +- 0.009e-04** | 1.6329e-04 | 1.181 |
| M-2000_single | **3.451e-05 +- 0.017e-05** | 2.709e-05 | 1.274 |

**I stopped here. Matan decides.** Point to weigh [UNVERIFIED reasoning]: the delivered single samples were generated
with the card's (narrow) width, so their events contain only a small low-mass tail, while the run (b) value includes the
larger tail of the real-width process. The like-for-like value for the delivered events' mass range is closer to run (d):
1.656e-04 pb (M-1600) and 2.770e-05 pb (M-2000), that is 1.4 % and 2.3 % above S1. So the choice is between
(b) "the real-width LO cross section" (+18 % / +27 % vs S1) and keeping S1 (within ~2 % of the like-for-like value (d)).
The normalised files built from S1 (commit 4d69e97, `~/Desktop/CMS_LQ_signals_normalised_2026-12-13`) were **not touched**.
Pair values (NLO+NNLL table) are not affected by this check.

## Results table

Statistical errors are MadGraph's integration errors (5,000 events per run).
"Stored" = mean genWeight of the delivered sample (XSEC_PROPOSAL.md section 2).

| sample | run | width of S3m43 (GeV) | sigma (pb) | stat. error (pb) | ratio a / this run | matches stored genWeight value? |
|---|---|---|---|---|---|---|
| M-1600_single | (a) card width | 31.831 (card) | 3.277e-04 | 1.5e-06 | 1 | **yes**: stored 3.2658e-04, +0.34 % (0.7 sigma) |
| M-1600_single | (b) real width | **63.66198** (MadGraph, 2-body, b mu only) | 1.929e-04 | 8.7e-07 | **1.699 +- 0.011** | no (expected) |
| M-1600_single | (d) real width, bwcutoff 7.5 (diagnostic) | 63.66198 | 1.656e-04 | 7.3e-07 | 1.979 +- 0.013 | no (expected) |
| M-1600_single | (c) MadGraph `Auto` (reference only) | 81.7546 (adds 3-/4-body, see below) | 2.010e-04 | 9.0e-07 | 1.630 +- 0.011 | no |
| M-2000_single | (a) card width | 39.789 (card) | 5.439e-05 | 2.1e-07 | 1 | **yes**: stored 5.418e-05, +0.39 % (1.0 sigma) |
| M-2000_single | (b) real width | **79.57747** | 3.451e-05 | 1.7e-07 | **1.576 +- 0.010** | no (expected) |
| M-2000_single | (d) real width, bwcutoff 7.5 (diagnostic) | 79.57747 | 2.770e-05 | 1.2e-07 | 1.964 +- 0.011 | no (expected) |
| M-2000_single | (c) MadGraph `Auto` (reference only) | multi-body, unstable (see below) | 6.613e-05 | 3.1e-07 | 0.822 +- 0.005 | no |
| M-1000_pair | (a) card width | 1.790 (card) | 1.448e-02 | 5.3e-05 | 1 | **yes**: stored 1.44759e-02, +0.03 % (0.1 sigma) |
| M-1000_pair | (b) real b mu partial width | **3.580985** (= total 32.22881 x BR(b mu) 1/9) | 3.627e-03 | 1.2e-05 | **3.992 +- 0.020** | no (expected) |
| M-1000_pair | (c) MadGraph `Auto` = total width, all 9 channels (reference only) | 32.22881 (2-body; 3-/4-body negligible) | 4.479e-05 | 1.6e-07 | 323.3 +- 1.6 | no |

Widths vs the formula 2 y^2 M/(16 pi): M-1600 (y = 1): 63.66198 (MadGraph) vs 63.66198; M-2000 (y = 1): 79.57747 vs 79.57747;
M-1000 (y = 0.3): 3.580985 vs 3.580986. The card widths are exactly half of these.

Other checks:
- Pair run (b) / NLO+NNLL (5.441e-03 pb) = **0.667**, inside the 0.65-0.77 expected for an LO/NLO+NNLL ratio.
- Pair (b)/(c) = **81.0** = 9^2: with the card's literal couplings (all nine yll = 0.3) and the real total width, each LQ
  decays to b mu 1/9 of the time. This is Q1 option P2 (beta = 1/9) seen in the generator; Matan chose beta = 1.
- Run (c) `Auto` in MadGraph 2.6.5 also adds 3- and 4-body decays (e.g. S3m43 -> W- b nu, through the other, equal-mass
  S3 triplet members, `mg_check/*/cards_used/` and logs). For the single samples these are large and poorly
  determined (the M-2000 run's LQ mass median is 573 GeV), so (c) is shown for reference only and is not the
  "real b mu width" asked for. The b mu 2-body width is the one the proposal's reasoning is about.

## What was run

- **MadGraph5_aMC@NLO 2.6.5**, the cards' version (`V5_2.6.5` in the gridpack path), from the CMS generator mirror
  `https://cms-project-generators.web.cern.ch/cms-project-generators/MG5_aMC_v2.6.5.tar.gz` (Launchpad no longer has it).
  It needs Python 2: Python 2.7.15 (conda-forge, Intel build, run under Rosetta) in `~/Research/mg5_lqcheck/` (outside the repo, 2.0 GB).
- **Model**: `LQ_S3_NLO.tar.gz` from the cards' extramodels link
  (`https://cms-project-generators.web.cern.ch/cms-project-generators/LQbmu/NLO_LQ_S3/LQ_S3_NLO.tar.gz`), loaded as
  `NLO_LQ_S3`. The tarball's precompiled `*.pyo` and `model.pkl` were left out, so MadGraph built the model from its text files.
- **PDF**: LHAPDF 6.5.6 (conda-forge) with `NNPDF31_lo_as_0130` (SetIndex 315200 = the card's `lhaid`).
- **Cards**: proc card, param card, run card and customizecards from `cards/<sample>/`, used as they are
  (exact copies in `mg_check/<sample>/cards_used/`; each MadGraph command file is `launch_<run>.mg5`). The only changes,
  listed per run in `run_card_changes_<run>.diff`:
  1. `nevents` 50000 -> 5000 (only the cross section is needed).
  2. The CMS template placeholder line `$DEFAULT_PDF_MEMBERS = reweight_PDF` removed and `use_syst` T -> F: they only
     control the extra PDF/scale weights, not the cross section.
  3. A fixed random seed per run (11, 12, ...).
  4. Run (b): `set param_card decay 9000007 <width>` with the width MadGraph computed itself
     (`compute_widths S3m43 --body_decay=2` on the customised param card, `cards_used/param_card_widths2body.dat`;
     for the pair, total x BR(b mu-)). Run (d): additionally `set run_card bwcutoff 7.5`. Run (c): `decay 9000007 Auto`.
- **Toolchain fixes** (no physics content; in `mg_check/setup/`): MadGraph 2.6.5 (2018) compiled with gfortran 16 and
  Apple clang on macOS 27 for Intel: `-std=legacy -fallow-argument-mismatch` for old Fortran, one rpath per library
  directory (the macOS 27 loader rejects duplicates), `-lstdc++` -> `-lc++`, C++17 and Boost headers for MadGraph's
  LHAPDF interface. Run (a) reproducing the delivered values within 0.03-0.4 % shows the setup matches production.
- Driver: `mg_check/run_one.sh`; LQ mass fractions: `mg_check/lq_mass_fractions.py` (output `lq_mass_fractions_output.txt`; N counts LQs, so 2 per pair event);
  one-line summary of all runs: `mg_check/driver_summary.txt`; full logs in `mg_check/<sample>/logs/`.
- Time: setup and toolchain fixes about 10 minutes, all 11 runs about 5 minutes (Mac, 23:24-23:37 IST). The cluster was not used.
