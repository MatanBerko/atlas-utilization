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
