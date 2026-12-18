# REPORT: 2D LQ muon+jet significance maps (18 Dec 2026)

Request: Matan, 18 Dec 2026, for Ariel's LLM paper (asked by Shikma). Branch `feature/lq-2d-significance-20261218`
from `origin/master` 86043d4, worktree `~/Research/atlas-utilization-2d`. No file outside this folder was changed.
Plain-language description, settings and result tables: `README.md` (identical copy in the delivery folder).

## 1. Data access decision
The 29 Nov MC scratch (`work/mcexp_20261103/full/scratch_20261129`, 77 records, 1,867 SQLite shards, 34 GB on disk) and the
12 Dec LQ shards (`work/lq_signals_20261212/runs/record*/job_0`) do NOT store four-vectors or b-tag flags. They store, per final
state (FS, e.g. `0e_2m_0j_2b`) and per mass combination (IM, e.g. `m0b0`), one mass array plus per-entry siblings
(`_mcw` weight [background], `_mcraw_genw`, `_mcraw_l1pf`, `_mcraw_puntrue`, `_mcraw_acc`, `_mcraw_ele27pt`). The b-tag and the
category are in the FS label. Within one FS every IM is filled for every event in the same order, so `m0b0[i]` and `m1b1[i]`
are the same event. This was CHECKED for every pair used (`lq2d_core.Accumulator.add_shard`): identical chunk lengths and
element-wise identical `_mcraw_acc`, `_mcraw_l1pf`, `_mcraw_genw` (and `_mcw`) arrays; any difference raises. Result:
8,656 background pair-signatures and 12 signal pair-signatures, 0 mismatches (VERIFIED BY RUNNING). So no NanoAOD was re-read.

Not available: generator truth. Task item (d), truth matching, was SKIPPED.

## 2. Processing
- Background (`extract_background.py`, PBS 5836467, `cluster/pbs_extract_background.sh`): per record, all shard files copied
  to node-local `$TMPDIR` (WAL mode: never opened in place), only `0e_2m` signatures read, 2D and 1D filled, copy deleted.
  Weights = the stored `_mcw` (sigma x 16.393 fb^-1 / Sigma-w, caps applied), the upstream40 multiplicity rule and the >= 100 rule
  already applied in that scratch. Event union `(acc & 0b1001111) != 0`, 10 TeV cap per axis, no Z cut (it acts only on
  same-flavour dileptons), no peak removal. 77/77 records, 1,867 shards, 29.88 GB read; walltime 3 min 13 s, cput 1 min 52 s,
  exit 0 (VERIFIED BY RUNNING). Job-hours: 0.05. (PBS reported 30 GB memory used against 16 GB requested; most likely the page
  cache of the copies; the job was not killed. UNVERIFIED cause.)
- Signal (`make_signal.py`, on the Mac, on copies): `write_mcw_siblings(shard, 1.0, caps)` -> `regroup_shard` (upstream40) ->
  `prune_final_states_below_min_events(.., 1)`, i.e. the steps of `lq_signals_20261212/lq_build.py`; then the same filling;
  histograms x approved 13 Dec scale (0.126782 / 0.125892), sum w^2 x scale^2, as `normalise_lq_nopeakcut.py` did.
- Maps (`make_figures.py`): 50 GeV bins 0-2000 GeV stored with one overflow bin to 10 TeV (dropped in the maps); Asimov Z per
  bin; mask b <= 0 or sqrt(sum w^2)/b > 0.5; side check Z with sigma_b^2 = sum w^2 (Cowan et al., Asimov with uncertain b).

## 3. Validation (`validate.py`, `evidence/validation.json`, all_pass = true, VERIFIED BY RUNNING)
| comparison | reference | result |
|---|---|---|
| 1D, 16 muon+jet names of the 0e_2m categories, background | 14 Dec MC nopeakcut summed file | 16/16 bit-identical (contents and Sumw2) |
| same, signal M-500 and M-700 | 13 Dec normalised LQ nopeakcut files | 32/32 bit-identical |
| 2D projections (x and y, 6 non-empty pairings) vs those 1D histograms rebinned to 50 GeV | as above | max relative difference 2.4e-14 (background), 1.4e-15 (signal): summation order only |
| background 1D vs 13 Dec MC (peak removal on) | 13 Dec summed MC | 0 difference in every bin above the peak cut (16/16), for information |

## 4. Results (default settings; full table in README.md; VERIFIED BY RUNNING)
- 6 of 12 pairings are empty by construction (at most 4 objects: with 2 muons only {b0,b1}, {b0,j0}, {j0,j1} occur).
- M-500: best pairing (b1, b0), max Z 2D = 51.2 at bin (450-500, 500-550); best 1D bin along x 64.3; combined (quadrature sum,
  ESTIMATE) 109.5 vs 94.3. Signal in masked bins 32 %.
- M-700: best pairing by the rule (j0, b0), max Z 2D = 7.6 vs 2.8 (1D x) / 6.3 (1D y). In (b1, b0): 5.6 vs 11.5; 78 % of its
  signal in masked bins.
- Side checks (evidence/lq2d_summary_side_check_*.json): with 100 GeV bins, M-700 (b1, b0) gives 27.7 (2D) vs 20.7 (1D) and
  M-500 76.1 vs 68.6; with the mask at 100 %, 21.4 vs 18.1 (M-700). The default-setting outcome is driven by the background
  simulation running out near (M, M), not by the physics.

## 5. Cluster and files
wipp-campus: "No route to host"; wipp-home: first 6 tries failed (jump host), then worked.
`/storage/agrp/berkom/atlas-utilization/work/lq_2d_significance_20261218/{scripts,logs,background}`.
File count (lfs quota, column 6): 125,847 before, 125,853 after submitting, 125,858 after the job (VERIFIED BY RUNNING).
Nothing under /storage/agrp/marybo was touched; all inputs read only (copied before opening).

## 6. Files here
`lq2d_core.py`, `extract_background.py`, `make_signal.py`, `validate.py`, `make_figures.py`, `cluster/pbs_extract_background.sh`;
`figures/` (PNG; PDFs are in the delivery folder); `evidence/` (reports, validation, summaries, the two input npz).
Reproduce the figures: `python make_figures.py --signal-npz evidence/inputs/signal_2d_and_1d.npz --background-npz
evidence/inputs/background_2d_and_1d.npz --out-dir <new folder> [--bin-width-gev 100] [--mask-rel-err 1.0]`.

## 7. Next
Shikma reviews the figures and chooses bin size / mask / background model. The obvious candidate is 100 GeV bins, or a smooth
background fit in the sparse region. Then the paper version.

---

## 8. Version 2 (18 Dec 2026, Matan's second request)
v1 files (code, figures, Desktop folder) are unchanged; v2 is new code and new folders only.

**Code.** `make_figures_v2.py` (imports the v1 Z formulas unchanged). Inputs: `evidence/inputs/*.npz` (the v1 50 GeV maps); no new
cluster read was needed for v2 itself. Runtime 5 s on the Mac.
- Squares 100 GeV, 0-1500 GeV; main background = adaptive smoothing (method in the module docstring and README "Settings").
- Smoothing choice (VERIFIED BY RUNNING, prototype tests; not kept as code): uniform Gaussian smoothing, linear 25/50 GeV or
  log 5-15 %, gave chi2/ndf 180-3,300 on the axes with the second b-jet (the top-quark mu-b endpoint ~153 GeV is smeared).
  Adaptive (width scaled by the square's own raw MC relative error, none below 20 %, full from 100 %) gave mean chi2/ndf 1.4,
  with log 10 % chosen over lin 75 GeV (fewer empty squares left: 30/19/13/14/7/23 vs 38/22/12/14/10/17 of 225).
- Checks (`v2_summary.json` -> smoothing_checks): totals 1.000000 (0-2000), >= 0.9999 (0-1500); chi2/ndf over 100 GeV bins with
  N_eff >= 10: 0.02-0.42 on 10 of 12 axes, 6.1 (b0b1 y) and 9.6 (b0j0 y), each from one tail bin (pull 6.5 / 9.8) where a
  neighbouring heavy-weight event is spread in (smoothed > raw; conservative for Z).
- Window: centre square = the square containing M, or the one just below if M is on an edge; +-1 square. 1D window = same
  range on one axis, all entries of that 1D histogram (y up to 10 TeV; the smoothed map for 0-2000 GeV + the raw overflow).
- Result (best pairing (b1, b0) for both masses, by 2D window Z): 103.2 vs best 1D 77.3 (M-500); 40.5 vs 26.2 (M-700).
  With the raw background in the window: 103.0 and 39.8. Signal in white squares 0-4.6 %.

## 9. Combined plot (Matan's third request)
**Definition** (`lq2d_combined.py`): per event in 0e_2m_0j_2b / 0e_2m_1j_1b / 0e_2m_2j_0b (objects (A, B) = (b0, b1) /
(b0, j0) / (j0, j1)), choose P1 = (mu0 A, mu1 B) if |m(mu0,A) - m(mu1,B)| <= |m(mu0,B) - m(mu1,A)|, else P2; fill once.
Alignment of all four mass arrays checked per signature (4,328 background, 3 per signal mass; 0 mismatches).
**Runs.** Signal on the Mac (`make_signal_combined.py`, same builder steps as v1). Background: PBS 5836637 (2 min 11 s,
exit 0) and PBS 5836877 (1 min 25 s, exit 0; adds per-category maps; its combined maps are bit-identical to 5836637's and the
three category maps sum to them; the signal rerun likewise). Job-hours for v2 + combined: 0.06. Cluster folders (new):
`scripts_combined/`, `background_combined/`, `scripts_combined_cat/`, `background_combined_cat/`, logs `combined*.out/err`.
File count 125,858 -> 125,863 -> 125,868 -> 125,878 (VERIFIED BY RUNNING).
**Checks** (`make_figures_combined.py`, raise on failure): each event once: combined total = sum over categories of the
single-pairing map totals: rel. diff 0 (M-500), 4.3e-16 (M-700), 4.7e-16 (background). Smoothed total 1.000000 / 0.99999.
Signal choice counts (raw events, M-500): 2b: P1 6,105 / P2 15,258; 1b1j: 7,033 / 7,253; 2j: 669 / 1,620.
**Results** (VERIFIED BY RUNNING; tables in README "VERSION 2"):
| | M-500 window Z (2D / best 1D) | M-700 window Z (2D / best 1D) | signal in window |
|---|---|---|---|
| combined, all jet types | 56.6 / 35.4 | 20.8 / 11.1 | 80 % / 71 % of the plot (63 % / 57 % of all selected) |
| combined, 2 b-jets only | 116.2 / - | 46.9 / - | 84 % / 75 % |
| best single pairing (b1, b0) | 103.2 / 77.3 | 40.5 / 26.2 | - |
The combined plot is diluted by the light-jet categories (window background 6,086 vs 125 events at M-500); restricted to 2
b-jets it is the most significant view.

## 10. Next (v2)
Shikma chooses: combined (2 b-jets, or >= 1 b-jet) vs best single pairing for the paper; bin size; smoothing width.
