# Excesses for Ariel: BumpNet local maxima Z ≥ 2 in the real CMS 2016 data, with raw histograms and metadata (16 Dec 2026)

**What this is.** Ariel (Shikma's group) asked for the list of excesses BumpNet finds in the real data, for an LLM
pipeline that proposes theories from "BumpNet-type excesses", with the raw histograms and the data's metadata. This
folder builds that list from the **stored predictions of the 15 Dec real-data scan** (`../realdata_search_20261215`,
job 5808427, network 152430741, best checkpoint). **No network was run again and no cluster job was submitted.**

**Labels.** Every number is **VERIFIED BY RUNNING** unless marked **ESTIMATE** or **UNVERIFIED**.

## 1. Result in plain words

- **261 excesses with local Z ≥ 2 in 147 of the 286 scanned histograms** (first 20% of each excluded):
  242 with Z 2-3, 18 with Z 3-4, 1 with Z 4-5, **none ≥ 5**.
- **34** of the 261 are `also_in_MC` (BumpNet's Z on the MC ≥ 2 within ±1 bin).
- **144** have at least one partner excess at the same mass (±20 GeV) with the same object types in a *different*
  category. At this low threshold that is common (interpretation: with 261 excesses spread over ~0.2-5 TeV, chance
  coincidences within ±20 GeV are frequent), so it is not by itself evidence of anything.
- The 15 Dec top value (eμ, 145 GeV, Z 4.68) is no longer listed: it lies in the now-excluded first 20%.
- Top 5:

| id | final state | mass of | position (GeV) | local Z | also in MC | data/MC ±2 bins |
|---|---|---|---|---|---|---|
| X001 | 2e 0mu 1j 1b | e2 + b1 | 665 | 4.04 | no (MC Z 0.0) | 1.51 |
| X002 | 1e 0mu 3j 0b | e1 + j1 + j2 + j3 | 2645 | 3.79 | no (−0.75) | 2.63 |
| X003 | 1e 0mu 2j 1b | e1 + b1 | 1455 | 3.73 | no (0.62) | 2.71 |
| X004 | 0e 1mu 1j 2b | j1 + b1 | 855 | 3.72 | no (0.27) | 1.03 |
| X005 | 1e 0mu 1j 2b | e1 + b1 | 635 | 3.57 | no (−0.94) | 1.45 |

  These five agree with the 15 Dec report's table (rows 2-6), as they should (same predictions).
  At X002 and X003 (electron + jets) the data are 2.6-2.7× the MC around the excess; the MC lacks QCD multijet
  (fake electrons), so the MC comparison there is weak (interpretation).

## 2. Definitions (`make_excess_list.py`)

- Window: the 15 Dec scan window (common start of data and MC, BumpNet's raw cuts), n bins of 10 GeV.
- **First 20% excluded:** bins [0, floor(0.2 n)) (Matan, 16 Dec: the group's current rule).
- **Local maximum:** a scanned bin with Z ≥ 2 and Z not below its scanned neighbours. In decreasing Z, a maximum is
  kept only if no kept maximum of the same histogram is within 2 bins (kept maxima are ≥ 3 bins apart).
  *(Choice: the first scanned bin is compared only with its scanned neighbour; 7 such maxima are marked
  `at_scan_start`.)*
- `also_in_MC`: MC Z ≥ 2 in bins j−1..j+1. Data/MC: sums over j−2..j+2.
- Same-mass partners: other listed excesses within ±2 bins with the same object-type multiset (e = μ → l, j = b → j),
  as the paper's GAA; partners are counted separately by category (same category = correlated).
- Objects in the mass: index 0 = highest pT of that type (`run_dataset_on_file.py` sorts by pT), written 1-based
  (`m1b0` → `mu2 + b1`). j = light (non-b-tagged) jets, b = b-tagged jets.

## 3. Inputs and checks

- `search_predictions.npz`: the local copy from the 15 Dec session, SHA-256 `1306fa73…6eb2` = the job's own
  `sha256_outputs.txt`.
- The 13 Dec delivery files on the Mac (`~/Desktop/CMS_delivary_13_Dec/BumpNet/`): SHA-256 equal to the
  delivery's `SHA256SUMS.txt` and to the 15 Dec job's input list (data `372f325b…`, MC `d6839fbe…`).
- **Cross-check:** in all 147 histograms the stored data, MC, MC errors and edges equal the ROOT files bin by bin
  (largest difference 0). The ROOT copies are exact (contents and variances identical; 147 TH1F + 147 TH1D).
- Name note: BumpNet's loader drops the `ROI_` prefix; the package uses the ROOT key names (`ROI_mass_…`).

## 4. Metadata: confirmed and not confirmed (`make_metadata.py` → `metadata.json`)

Confirmed from records in the repository or the delivery folders:
- the 10 Open Data record ids, dataset names and **DOIs** (portal metadata stored in the repo at commit 1528046,
  branch `archive/master-2026-10-14`, `studies/cms_coverage/portal_raw/data/`); their file counts sum to the 541 files
  processed (57/152/133/48/151);
- NanoAOD v9 (`UL2016_MiniAODv2_NanoAODv9`); era run ranges G 278820-280385, H 280919-284044;
- golden JSON `Cert_271036-284044_13TeV_Legacy2016_Collisions16_JSON.txt` (record 14220; SHA-256 recomputed today,
  equal to its README);
- 16.393 fb⁻¹ (G 7.653 + H 8.740) and **1.2%** uncertainty (record 1059, quoted in `studies/hgg_cms/INVENTORY.md`
  A.2, commit c1e4da5);
- triggers, offline thresholds, de-duplication priority and object selection with file:line pointers (25 Oct
  `MANIFEST.md`);
- data production commit `75b399e` (all 541 per-file `job_metadata.json` on the cluster record exactly this commit,
  checked today, read-only); tails rebuild `7ab56e5`; delivery `f5dc90d`/`aefba40`; MC build `6de9d3e`, registry v6
  at `871b2a5`; the 77 MC samples with σ_eff and source (29 Nov MC README);
- BumpNet: training run, network id, checkpoint SHA-256 `35bf0175…` (epoch 498), config SHA-256 `8fa1d378…`, equal
  to the config committed at dc44f97; inference script `749eb3e`, wrapper validation `29e4e89`.

Not confirmed (**UNVERIFIED** in `metadata.json`):
- **BumpNet code version:** Ilan's copy is not a git checkout, so there is no commit id; it is identified only by
  the md5 of four files.
- **Luminosity for the exact trigger mix:** 16.393 fb⁻¹ is the certified G+H total; it was never recomputed per
  trigger path (the portal says to do so for a trigger subset).
- The first/last run actually present among the selected events (not stored, see §5).
- The Open Data portal itself could not be reached from the Mac today, so the DOIs were not re-read live; they come
  from the stored portal metadata above.

## 5. Event-level run / luminosity block / event numbers: NOT available; cost estimate (not run)

**Are they stored?** No (VERIFIED, read-only, 16 Dec):
- The 541 per-file outputs (`/storage/agrp/berkom/atlas-utilization/work/fullrun_20261025/data/runs/<dataset>/job_<i>/`)
  hold SQLite shards with one table of **mass values per signature** (`<dataset>_record<id>_file<i>_FS_<final state>_IM_<objects>`),
  plus counts and per-file metadata. One shard (MuonEG job 0) was copied to the Mac and opened there: tables
  `array_chunks(signature, n_entries, payload)`, `shard_metadata`, `final_state_counts`; no event identifiers.
- The production code reads `run`, `luminosityBlock`, `event` (`run_dataset_on_file.py:199`) but writes them only
  with `--debug-event-dump` (`:2970`), which was off: 0 `debug_events.csv` files among the 541 job folders.

**What re-reading would cost (ESTIMATE):**
- **Files:** all 541 NanoAOD files (0.83 TB, streamed from EOS). The excesses lie in 36 categories, 15 without
  electrons and 13 without muons, so both the muon and the electron datasets are needed. A category also needs
  every higher-priority dataset to apply the de-duplication, which the per-file code does within each file.
- **CPU:** the 25 Oct production took **39.9 job-hours** in total (sum of `elapsed_sec` of the 541 jobs, VERIFIED):
  SingleMuon 18.3 h, SingleElectron 14.2 h, DoubleEG 3.4 h, DoubleMuon 2.4 h, MuonEG 1.7 h; median 92-388 s per file,
  max 1,414 s. A re-read with the same selection would cost about the same, **~40 CPU-hours**, and ~2-3 h wall
  time with 32 jobs at once (io=25).
- **Cluster files:** the file count is 134,838 (16 Dec), 1,162 below the 136,000 stop. One job per file (541 outputs
  + 1,082 logs) would cross it. Plan: ~60 jobs of ~9 files each, each writing one small CSV, so ~200 new files.

**Plan, if Matan decides to do it:**
1. A new wrapper (no change to the production or BumpNet code) that runs the 25 Oct per-file selection at commit
   `75b399e` with the event dump on, and keeps only events in the listed categories whose mass falls in an excess
   bin ± 1 bin: (run, luminosity block, event, dataset, category, mass).
2. Validation: the number of events per bin must equal `data_count` in the histogram CSVs exactly; a 2-file pilot
   first.
3. Queue N, `#PBS -m n`, io=25, outputs only in a new folder `/storage/agrp/berkom/excesses_for_ariel_20261216/`.
- A cheaper option: only the top ~20 excesses. This does **not** reduce the file count much, since every dataset is
  needed for most categories; CPU stays ~40 h (I/O-bound reading).

## 6. Package

`~/Desktop/BumpNet_CMS2016_excesses_for_Ariel_2026-12-16/` and `.zip` next to it: `README.md` (= `package_README.md`
here, with every column defined and the caveats), `excesses.csv`, `excesses.json`, `metadata.json`, `histograms/`
(147 CSVs + the exact ROOT copies), `plots/` (147 PNG). **Not sent to anyone.**

## 7. Files in git

- `make_excess_list.py`, `make_metadata.py`, `package_README.md`, this report;
- `results/`: `excesses.csv`, `excesses.json`, `metadata.json`, `histograms/*.csv` (147);
- `plots/`: only the plots of the histograms holding the top 20 excesses (all 147 are in the package; 16 MB in all).
- No ROOT files, predictions or checkpoints.

Reproduce (Mac, env `hep`):
```
python make_excess_list.py search_predictions.npz <13 Dec BumpNet data cropped .root> <MC cropped .root> OUTDIR
python make_metadata.py <29 Nov MC README> OUTDIR/metadata.json
```

**Cluster:** only read (listing, `job_metadata.json`, one shard copied out via `tar` to the Mac). Nothing written on
the cluster, nothing in `$HOME`, `/storage/agrp/marybo/` not touched. wipp-campus: no route; wipp-home used.
File count 134,838 (unchanged).

## 8. Next (for Matan to decide)

1. Look at the package and send it to Ariel (with the caveats).
2. Decide whether to run the event-level extraction (§5, ~40 CPU-hours).
3. Optionally give the excess list a background reference: the same Z ≥ 2 count in pseudo-experiments from a
   smooth background (15 Dec report §9), so Ariel can see how many excesses to expect from fluctuations alone.
