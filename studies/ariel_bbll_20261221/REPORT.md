# REPORT: ee+bb and μμ+bb lepton+b-jet histograms for Ariel's LLM study (21 Dec 2026)

**Request.** Matan, 21 Dec 2026. The delivery layout follows his final instruction of the same day: PNG plots of the real
data only, without and with a leptoquark (LQ).

**Branch and worktree.** Branch `feature/ariel-bbll-20261221` from the fork's master 86043d4, worktree
`~/Research/atlas-utilization-bbll`.

**Labels.** Every number is **VERIFIED BY RUNNING** unless it is marked BY READING or ESTIMATE.

## 1. Result in plain words

**The LQ search.** BumpNet finds the injected leptoquark at the right mass in every one of the 16 lepton+b-jet
histograms with an LQ: 2 final states × 2 masses × 4 pairings.
- **M = 500 GeV.** Clearly found in every histogram (8.7–21.8 σ).
- **M = 700 GeV.**
  - **ee+bb:** found in all 4 histograms (5.1–9.1 σ).
  - **μμ+bb:** found in the 2 crossed-pairing histograms (7.6 and 11.9 σ). The 2 straight-pairing histograms show
    the LQ but stay below 5 σ (3.6 and 4.6 σ).

**Data alone.** No histogram reaches 5 σ; the largest is 3.7 σ, in μμ+bb, m(μ2, b2), at 125 GeV.

**The 2D maps.** With the LQ, the maps show a clear spot at (M, M) at 500 GeV and a visible one at 700 GeV.

## 2. Inputs and the chain

### Data (`extract_data.py`)
- **Builder.** The 25 Oct data builder at 75b399e, from a clean checkout, imported and never edited.
- **Settings.** Z cut on, peak removal off, tails kept. These are the settings of the data used by the 16 Dec
  LQ-into-data test.
- **Per-event capture.** Its function `load_chunks_by_signature` was wrapped in memory to keep the per-event arrays
  of the two final states. The wrapper returns its input unchanged.
- **The run.** It used a hash-verified node-local copy of `work/fullrun_20261025/data/runs`.
- **Rebuilt output.** It equals the kept `cms_nocuts_20261215/data_builds/zcut_on_peak_off/fullrun_bumpnet.root` in
  313 of 313 histograms: same names, edges and contents (`evidence/data_compare.json`).
- **Captured arrays.** They reproduce the builder's 8 lepton+b-jet histograms exactly.

### MC (`extract_mc.py`)
- **Source.** The kept 29 Nov scratch (`full/scratch_20261129`), 77 records, read as on 18 Dec: each record is copied
  to node-local disk and the WAL-mode shards are never opened in place.
- **Weights.** `_mcw` with the five-flag union, as used for the delivered MC.

### LQToBEle, the new signal
- **Records.** 42267 (M-500, 8 files, 50,000 events) and 42281 (M-700, 1 file, 50,000 events). Both are the plain
  `RunIISummer20UL16NanoAODv9` pair samples; the titles were checked live on the portal (`make_samples_bele.py`,
  `samples_bele.json`).
- **Production.** The unchanged production script `pbs_mc_pilot.sh` at the background pin 6de9d3e, the same as for
  LQToBMu on 12 Dec.
- **Event sums.** The unchanged 12 Dec `lq_event_sums.py`. The json output is named per file, because 42267 has 8
  files.
- **Build.** The unchanged 12 Dec `lq_build.py`, standard and nopeakcut.
- **Per-event extraction** (`extract_signal.py`): the same steps as `lq_build.py`: `write_mcw_siblings(1.0)`,
  `regroup_shard`, prune at 1.

### LQToBMu
The 12 Dec production shards of 42411 and 42425, through the same per-event extraction.

### Generator cards (`evidence/cards/`)
At both masses the LQToBEle cards equal the LQToBMu cards except for the decay line (e instead of μ) and the gridpack
name. That covers the model NLO_LQ_S3 (scalar S3, charge −4/3), all nine couplings 0.3, the width (0.895 GeV at
500 GeV, 1.253 GeV at 700 GeV), the run card and the param card. So no STOP was needed (VERIFIED BY RUNNING diff).

### Normalisation
- **Formula.** σ × BR × 16.393 fb⁻¹ / Σ genWeight, with σ = NNLL-fast-LQ NLO+NNLL (grid_NNPDF31, column 17) and BR = 1.
  This is the 13 Dec formula.

| sample | record | σ (pb) | Σ genWeight | weight scale | expected events in its 2ℓ2b category |
|---|---|---|---|---|---|
| LQToBEle M-500 | 42267 | 0.51467 | 66,661.12 | 0.126565 | 3,012.5 (ee+bb) |
| LQToBEle M-700 | 42281 | 0.064736 | 8,426.10 | 0.125944 | 384.3 (ee+bb) |
| LQToBMu M-500 | 42411 | 0.51467 | 66,546.93 | 0.126782 (approved 13 Dec) | 3,462.9 (μμ+bb) |
| LQToBMu M-700 | 42425 | 0.064736 | 8,429.59 | 0.125892 (approved 13 Dec) | 450.0 (μμ+bb) |

- **Check of the formula.** It reproduces the approved LQToBMu scales to 6 significant digits.
- **Generator weight.** The mean genWeight / σ is 2.59 and 2.60 for both lepton flavours. So the generator-weight
  inflation is the same, and the same correction (dividing by Σ genWeight) applies.
- **No cross-flavour signal.** 0.0 expected LQToBEle events fall in μμ+bb, and 0.0 LQToBMu events in ee+bb, so no
  cross-flavour injection was needed.

## 3. Method

### Categories
`2e_0m_0j_2b` (ee+bb) and `0e_2m_0j_2b` (μμ+bb). Under the pipeline's at-most-4-objects rule, light jets never fit
next to 2 leptons + 2 b-jets. So these categories hold every 2ℓ2b event, and extra light jets are ignored (BY READING
`multiplicity.py`).

### Event alignment
Every (lepton, b-jet) mass array of one event category holds one entry per event, in the same order. This was checked
for every signature:
- chunk lengths;
- for MC and LQ, every per-event sibling element by element;
- for all inputs, the four-object identity Σ m_ij² − m(l1 l2 b1 b2)² = 2 Σ m_i² ≥ 0.
  - **Result:** 0 failures in 23,109 + 31,433 data events, all MC and all LQ events.
  - **Data:** median √(R/4) = 10.5 GeV, about the b-jet mass scale.

### Versions
- **data only:** whole-number counts.
- **data + LQ:** one pseudo-experiment per final state and mass.
  - **The draw.** N ~ Poisson(μ), with μ = the expected LQ events in the category. Then N simulated events are drawn
    with probability ∝ weight.
  - **Seed:** `default_rng(SeedSequence(20261221, spawn_key=(fs_index, mass)))`, with ee = 0 and μμ = 1.
  - **Drawn N:** ee 3,071 (M-500) and 399 (M-700); μμ 3,521 and 458.
  - **Each drawn event** enters each 1D histogram once and the 2D map twice. Every 1D bin is therefore Poisson with
    the expected mean, as in the 16 Dec per-bin draw. Drawing whole events keeps the 1D and 2D histograms the same
    pseudo-data.
- **LQ alone, expected:** computed internally only.
- **SM MC, expected:** computed internally only.

### Peak removal
The delivered pictures show the histograms without peak removal, on the full 0–10 TeV grid of 10 GeV bins. A
per-histogram peak cut cannot be applied to a 2D map consistently. BumpNet still gets the 16 Dec processing: peak
removal, crop, BumpNet's raw cuts, then a scan that skips the first 10% of bins.

### BumpNet
- **Network.** `full_20261214`, network 152430741, `best_model.ckpt` (epoch 498), on CPU, called as the 16 Dec
  wrapper calls it.
- **Control.** The 8 data-only windows equal BumpNet's own `load_ATLAS(cuts)` of the 13 Dec data: 8/8.
- **Integrity.** Inputs unchanged (SHA-256); BumpNet code unchanged (md5).

## 4. Checks (`evidence/checks.json`, all_pass = true)

| check | result |
|---|---|
| 1. 2D projections = sum of the matching 1D (x: l1b1 + l1b2; y: l2b2 + l2b1), 12 version×state cases | max rel. diff 0 (data, data+LQ), ≤ 1.6e-15 (LQ), ≤ 5.9e-13 (MC, summation order); 0 points above 10 TeV |
| 2a. data 1D vs the 16 Dec input data (peak off) | 8/8 identical |
| 2b. data 1D vs the 13 Dec delivered data (peak removal on) | 8/8 identical from the 13 Dec first bin on. Below it: the entries peak removal took out, 6,350–12,401 per histogram |
| 2c. MC 1D vs the 14 Dec MC nopeakcut | 8/8 bit-identical (contents and Σw²) |
| 2d. MC 1D vs the 13 Dec MC (peak removal on) | identical from its first bin on, 8/8 |
| 2e. LQToBMu vs the 13 Dec normalised files; LQToBEle vs today's `lq_build.py` nopeakcut × scale | ≤ 2.5e-16 / 0 |
| 3. LQ peak near M | LQToBEle: 495 GeV (M-500), 695 GeV (M-700), as LQToBMu (495 / 695). 21–58% of each histogram within ±10% of M (lowest for the second lepton + second b-jet) |
| 4. (data + LQ) − data | non-negative whole numbers in every bin, 1D and 2D, all 4 cases |

## 5. BumpNet max Z (VERIFIED BY RUNNING; `bumpnet_maxz_table.json`)

Position = the bin centre (GeV) of the highest significance in the scanned bins.

| final state | histogram | data only | data + LQ 500 | data + LQ 700 |
|---|---|---|---|---|
| ee+bb | m(e1,b1) | 2.06 @ 725 | 13.83 @ 495 | 5.10 @ 715 |
| ee+bb | m(e2,b2) | 1.26 @ 375 | 8.74 @ 485 | 5.66 @ 685 |
| ee+bb | m(e1,b2) | 1.61 @ 305 | 14.87 @ 495 | 7.27 @ 695 |
| ee+bb | m(e2,b1) | 2.20 @ 185 | 21.83 @ 495 | 9.09 @ 695 |
| μμ+bb | m(μ1,b1) | 1.55 @ 445 | 12.42 @ 495 | 3.62 @ 705 |
| μμ+bb | m(μ2,b2) | 3.75 @ 125 | 9.44 @ 475 | 4.59 @ 655 |
| μμ+bb | m(μ1,b2) | 1.50 @ 505 | 14.60 @ 495 | 7.55 @ 685 |
| μμ+bb | m(μ2,b1) | 2.32 @ 305 | 19.27 @ 495 | 11.88 @ 695 |

- **Cross-check with 16 Dec:** μμ+bb m(μ2,b1) at M-500 gives 19.3. On 16 Dec the median over 100 pseudo-experiments
  was 19.9, range 18.1–22.0.
- **One random sample only:** another seed would move these numbers by roughly ±2 at M-500 (ESTIMATE, from the 16 Dec
  spread).
- **The grey "not scanned" band** can show values above 5, for example 5.8 at 125 GeV in ee m(e2,b1) with the 500 GeV LQ.
  These bins are excluded by the standard rule, as in every earlier scan.

## 6. Cluster

- **Access.** wipp-campus: "No route to host". wipp-home worked.
- **Work folder.** `/storage/agrp/berkom/ariel_bbll_20261221/` (new): `scripts/`, `runs/`, `audit/`, `event_sums/`,
  `build/`, `signal/`, `data/`, `mc/`, `bumpnet_in/`, `bumpnet_out/`, `logs/`.
- **Rules.** Queue N, `#PBS -m n`, io=25. Nothing was written to $HOME, and scratch was on node-local disk. Nothing
  under /storage/agrp/marybo was touched.
- **Inputs.** Read only. Data runs hashed before and after, unchanged; MC scratch listing unchanged; BumpNet inputs
  SHA-256 unchanged.

| job | id | walltime | exit |
|---|---|---|---|
| production, 9 files (`pbs_mc_pilot.sh` @ 6de9d3e, unchanged) | 5861197[] | 34.5 min total | 9/9 OK |
| event sums, 9 files | 5861198[] | 34.9 min total | 9/9 OK |
| build + signal extraction | 5861199 | 2.2 min | 0 |
| data + MC extraction | 5861200 | 41.9 min | 0 |
| BumpNet (CPU) | 5861884 | ~1 min | 0 |

- **Job-hours:** about 1.9 in total. The estimate before submitting was 4–5 (ESTIMATE).
- **File count** (lfs quota, column 6): 125,878 at the start, 126,158 after the main jobs, 126,171 after BumpNet.
- **The 18 Dec trap avoided:** no repository checkout was made on /storage. The existing 6de9d3e, f228095 and 75b399e
  checkouts were used, and they stayed clean.

## 7. Files here

- **Code:** `bbll_core.py`, `extract_data.py`, `extract_mc.py`, `extract_signal.py`, `make_samples_bele.py`,
  `assemble.py`, `bumpnet_bbll.py`, `make_plots.py`, and `cluster/*.sh`.
- **Inputs and plots:** `samples_bele.json`; `plots/` = the delivered PNGs; `README.md` = the delivery README.
- **Evidence:** `evidence/` (checks, info, logs, card diffs).
- **Kept off git, on the Mac:** the data arrays (npz) are in `~/Research/bbll_raw_20261221/`, under `inputs/`,
  `assembled/` and `bumpnet_out/`.

**Reproduce the delivery from those arrays:**
```
python assemble.py --inputs <inputs> --refs <refs> --out <new>
python make_plots.py --hists <new>/bbll_histograms.npz --bumpnet-npz … --bumpnet-json … --out <new folder> --table <json>
```

## 8. Delivery
- **Folder:** `~/Desktop/BumpNet_CMS2016_bbll_for_Ariel_2026-12-21/`, 30 PNGs + README.md, 3.0 MB.
- **Zip:** `.zip`, 2,810,554 bytes, SHA-256 `8d8c66d8…4b3481`.
- **Not sent.**

## 9. Next
Matan reviews the pictures and sends them to Ariel. Optional follow-ups, Matan's decision:
- more pseudo-experiments, to give Ariel a range rather than one sample;
- the same for LQ → s μ / d e (the 17 Dec survey's other good candidates).

## 10. Update 22 Dec 2026: 100 pseudo-experiments per case

Matan's request: replace the single LQ draw by 100 draws per case, report the median and the spread of BumpNet's
max Z, and show a median draw in the plots. Delivery: `~/Desktop/BumpNet_CMS2016_bbll_for_Ariel_2026-12-22/` + zip
(the 21 Dec folder and zip untouched). Plots also in `plots_100draws/` (yesterday's `plots/` unchanged).

### What was reused, unchanged
Data 1D histograms, expected LQ signal events and scales (`assembled/`, `inputs/signal_events.npz` of 8d197b8),
the same BumpNet wrapper `bumpnet_bbll.py` (sha256 6e4e6c43…, identical to 21 Dec), network 152430741 best_model.ckpt,
the same processing, window, and first-10% exclusion. BumpNet code md5 unchanged (VERIFIED BY RUNNING, job log).

### Draws (`pseudo_100.py`)
Draw i = yesterday's whole-event draw (assemble.py) with seed `default_rng(SeedSequence(20261222,
spawn_key=(fs_index, mass, i)))`, i = 0..99, fs_index ee_bb=0, mumu_bb=1. One draw per final state and mass feeds all
four 1D histograms and the 2D (same pseudo-events). Expected events μ identical to 21 Dec (3,012.55 / 384.28 /
3,462.87 / 449.97); drawn N median 3,002.5 / 389.5 / 3,463 / 448, ranges 2,871–3,146 / 347–429 / 3,363–3,565 /
391–503 (VERIFIED BY RUNNING, `evidence/pe100/pe100_draws.json`).

### Windows (Matan's choice, 22 Dec)
- **B (headline, plot titles):** expected signal peak ± 20 GeV; peak = the 16 Dec best-histogram definition
  (inject_data.py `expected()`: window on data + expected signal, per-bin Asimov Z with b = data, max over the scanned
  bins), computed by `expected_peak.py` in the job. Peaks: 475–505 GeV (M500), 635–705 GeV (M700).
- **A (CSV extra columns):** nominal LQ mass ± 20 GeV (the 16 Dec headline/family definition).
Max Z in a window = largest BumpNet Z over the scanned bins whose centre is within ±20 GeV.

### Results (VERIFIED BY RUNNING; `results_100draws.csv`)
| final state | M | hist | peak B | median B | 16–84% | min–max | >5σ in B | >5σ in A | max outside B |
|---|---|---|---|---|---|---|---|---|---|
| ee | 500 | e1b1 | 505 | 13.1 | 12.2–13.8 | 10.8–15.2 | 100 | 100 | 0% |
| ee | 500 | e2b2 | 475 | 9.9 | 8.8–10.9 | 7.6–12.4 | 100 | 100 | 0% |
| ee | 500 | e1b2 | 495 | 14.4 | 13.5–15.3 | 11.9–17.6 | 100 | 100 | 0% |
| ee | 500 | e2b1 | 505 | 21.4 | 20.8–22.2 | 18.5–23.8 | 100 | 100 | 0% |
| ee | 700 | e1b1 | 695 | 5.6 | 4.8–6.4 | 3.6–8.0 | 76 | 76 | 0% |
| ee | 700 | e2b2 | 695 | 4.3 | 3.1–5.5 | 1.6–7.4 | 24 | 19 | 15% |
| ee | 700 | e1b2 | 675 | 7.7 | 6.2–8.8 | 4.5–9.5 | 99 | 98 | 15% |
| ee | 700 | e2b1 | 675 | 10.7 | 9.9–11.5 | 8.6–13.9 | 100 | 100 | 11% |
| μμ | 500 | μ1b1 | 505 | 12.3 | 11.8–12.9 | 10.0–14.2 | 100 | 100 | 0% |
| μμ | 500 | μ2b2 | 475 | 8.4 | 7.6–9.5 | 4.9–11.2 | 99 | 99 | 2% |
| μμ | 500 | μ1b2 | 495 | 14.5 | 13.6–15.6 | 12.2–16.8 | 100 | 100 | 0% |
| μμ | 500 | μ2b1 | 505 | 19.7 | 18.9–20.5 | 17.6–21.4 | 100 | 100 | 0% |
| μμ | 700 | μ1b1 | 685 | 5.1 | 3.9–6.0 | 2.6–7.3 | 53 | 53 | 1% |
| μμ | 700 | μ2b2 | 635 | 3.0 | 2.2–4.0 | 1.2–5.8 | 3 | 18 | 75% |
| μμ | 700 | μ1b2 | 705 | 7.5 | 6.6–8.6 | 4.3–10.4 | 99 | 99 | 9% |
| μμ | 700 | μ2b1 | 705 | 10.5 | 9.6–11.4 | 8.2–12.8 | 100 | 100 | 0% |

Data alone (fixed, no randomness): as in §5 (max 3.75 σ, μμ m(μ2,b2) at 125 GeV).

Caveat on window B for μμ M700 m(μ2,b2): its expected-significance peak is 635 GeV, while the signal's own highest
bin is 665 GeV and BumpNet's largest Z lies outside 615–655 GeV in 75% of draws (mostly 655–700 GeV, where the data
are sparse). There window B gives median 3.0 σ, window A 3.7 σ and "anywhere" 4.0 σ. ee M700 crossed pairings have
the same effect, smaller (peak 675 vs signal highest bin 685/695).

### Checks (`evidence/pe100/checks_100draws.json`, all_pass = true; VERIFIED BY RUNNING)
- expected signal total μ equal to 21 Dec in all 4 cases (exact); median drawn N within 0.4% of μ;
- data alone: BumpNet Z, background and window bit-identical to 8d197b8, 8/8; data-alone PNGs byte-identical; the
  job's own control (window and contents = BumpNet's load_ATLAS of the 13 Dec data) 8/8;
- yesterday's draw rebuilt with yesterday's seed: inputs 16/16 and BumpNet outputs (Z, max Z, position) 16/16
  bit-identical to 8d197b8;
- 2D of the shown draws: projections equal that draw's 1D sums exactly (difference 0), no point above 10 TeV;
- no histogram failed BumpNet's cuts (0 of 1,624); job inputs unchanged (SHA-256).

### Cluster
Job 5876980 (queue N, CPU, wipp-home; wipp-campus "No route to host"): exit 0, 10.9 min wall (0.18 job-hours),
40 CPU-minutes. Files: 126,172 before upload → 126,186 after (VERIFIED BY RUNNING, lfs quota).

### Next (22 Dec)
Matan reviews the 22 Dec folder and sends it to Ariel. Open point for Matan/Ariel: for μμ M700 m(μ2,b2) the window-B
centre (635 GeV, the 16 Dec expected-significance definition) sits below where BumpNet finds the bump; if Ariel wants
"the LQ bump where it actually is", the CSV's window-A and "anywhere" columns show the alternatives.

## 11. Fix 22 Dec evening: signal region as the main window

Matan's fix: window B (expected peak ±20 GeV) missed the broad signal in μμ M700 m(μ2,b2) (title 3.0 σ at 635 GeV,
while the LQ bump is at ~695 GeV). New main window, the **signal region**: the contiguous bins around the highest bin of
the expected LQ signal histogram (same one per plot) where the expected signal is ≥ 50% of that bin; max Z = largest
BumpNet Z over the scanned bins inside it. Recomputed from the saved 100 predictions per case of job 5876980
(`pe100_outputs.npz`, sha256 6f0f6cde…): no BumpNet rerun, no new draws, no cluster. Window A and B kept in the CSV as
`nominal_mass_pm20` and `expected_peak_pm20`. Shown draws re-chosen by the new median.

Results (VERIFIED BY RUNNING; `results_100draws.csv`, `evidence/pe100/analysis_stdout.txt`):

| final state | M | plot | signal region [GeV] | median | 16–84% | min–max | >5σ | change of median vs 975062c |
|---|---|---|---|---|---|---|---|---|
| ee | 500 | e1b1 | 460–520 | 13.1 | 12.2–13.8 | 10.8–15.2 | 100/100 | +0.00 |
| ee | 500 | e2b2 | 150–520 | 9.9 | 8.8–10.9 | 7.6–12.4 | 100/100 | +0.00 |
| ee | 500 | e1b2 | 420–520 | 14.4 | 13.5–15.3 | 11.9–17.6 | 100/100 | +0.00 |
| ee | 500 | e2b1 | 460–520 | 21.4 | 20.8–22.2 | 18.5–23.8 | 100/100 | +0.00 |
| ee | 700 | e1b1 | 650–730 | 5.6 | 4.8–6.4 | 3.6–8.0 | 76/100 | +0.00 |
| ee | 700 | e2b2 | 210–720 | 4.3 | 3.2–5.6 | 1.7–7.4 | 24/100 | +0.04 |
| ee | 700 | e1b2 | 600–720 | 7.7 | 6.2–8.8 | 4.5–9.5 | 99/100 | +0.02 |
| ee | 700 | e2b1 | 660–720 | 10.7 | 9.9–11.5 | 8.7–13.9 | 100/100 | +0.01 |
| μμ | 500 | μ1b1 | 460–530 | 12.3 | 11.8–12.9 | 10.0–14.2 | 100/100 | +0.00 |
| μμ | 500 | μ2b2 | 140–520 | 8.4 | 7.6–9.5 | 4.9–11.2 | 99/100 | +0.00 |
| μμ | 500 | μ1b2 | 430–520 | 14.5 | 13.6–15.6 | 12.2–16.8 | 100/100 | +0.00 |
| μμ | 500 | μ2b1 | 460–520 | 19.7 | 18.9–20.5 | 17.6–21.4 | 100/100 | +0.00 |
| μμ | 700 | μ1b1 | 640–740 | 5.1 | 3.9–6.0 | 2.6–7.3 | 53/100 | +0.00 |
| μμ | 700 | μ2b2 | 200–720 | 3.9 | 3.2–5.3 | 2.1–7.4 | 21/100 | +0.92 |
| μμ | 700 | μ1b2 | 600–730 | 7.5 | 6.6–8.6 | 4.3–10.4 | 99/100 | +0.03 |
| μμ | 700 | μ2b1 | 650–720 | 10.5 | 9.6–11.4 | 8.2–12.8 | 100/100 | +0.00 |

Notes (VERIFIED BY RUNNING):
- The four "lepton 2 + b-jet 2" plots have very wide regions (140–520 to 210–720 GeV): their expected signal is a low
  plateau. Even so, the largest Z inside the region lies within 100 GeV of the LQ mass in every draw, and with data
  alone the region's max Z is at most 2.6 σ (`data_alone_maxZ_signal_region`). The low end of these wide regions is
  sometimes in BumpNet's unscanned first 10%; only scanned bins count (`signal_region_bins_scanned_min_max_of_total`
  in `evidence/pe100/checks_100draws.json`).
- Largest change of a median vs 975062c: μμ M700 m(μ2,b2) +0.92 σ (3.03 → 3.95); all others ≤ 0.04 σ; all eight
  LQ500 medians unchanged (0.00); data alone unchanged (0), data-alone PNGs byte-identical to 21 Dec.
- All earlier checks re-run and pass (all_pass = true).
- Delivery rebuilt: ~/Desktop/BumpNet_CMS2016_bbll_for_Ariel_2026-12-22/ + zip (3,123,090 bytes, sha256 08f97a1d…);
  21 Dec folder and zip untouched.

Next: Matan reviews and sends the 22 Dec folder to Ariel.
