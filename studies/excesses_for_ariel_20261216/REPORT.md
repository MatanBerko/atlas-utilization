# Excesses for Ariel: BumpNet local maxima Z ≥ 2 in the real CMS 2016 data, with raw histograms and metadata (16 Dec 2026), and event numbers (17 Dec 2026)

**What this is.** Ariel (Shikma's group) asked for the list of excesses BumpNet finds in the real data, for an LLM
pipeline that proposes theories from "BumpNet-type excesses", with the raw histograms and the data's metadata. This
folder builds that list from the **stored predictions of the 15 Dec real-data scan** (`../realdata_search_20261215`,
job 5808427, network 152430741, best checkpoint). **No network was run again.** The event numbers (§5) were added on
17 Dec by re-reading the 541 data files on the cluster with the unchanged production code (approved by Matan).

**Labels.** Every number is **VERIFIED BY RUNNING** unless marked **ESTIMATE** or **UNVERIFIED**.

## 1. Result in plain words

- **261 excesses with local Z ≥ 2 in 147 of the 286 scanned histograms** (first 20% of each excluded):
  242 with Z 2-3, 18 with Z 3-4, 1 with Z 4-5, **none ≥ 5**.
- **34** of the 261 are `also_in_MC` (BumpNet's Z on the MC ≥ 2 within ±1 bin).
- **144** have at least one partner excess at the same mass (±20 GeV) with the same object types in a *different*
  category. At this low threshold that is common (interpretation: with 261 excesses spread over ~0.2-5 TeV, chance
  coincidences within ±20 GeV are frequent), so it is not by itself evidence of anything.
- The 15 Dec top value (eμ, 145 GeV, Z 4.68) is no longer listed: it lies in the now-excluded first 20%.
- **Event numbers: 53,167 (event, excess) rows** for the data events in each excess bin ± 1 bin
  (`events/events_in_excesses.csv`); the counts equal the histograms exactly in all 781 bins (§5).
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

## 5. Event-level run / luminosity block / event numbers (done 17 Dec; `events/`)

**Why a re-read was needed** (VERIFIED, 16 Dec): the 25 Oct per-file outputs (SQLite shards in
`/storage/agrp/berkom/atlas-utilization/work/fullrun_20261025/data/runs/<dataset>/job_<i>/`) hold only mass values
per signature, no event identifiers; the production option `--debug-event-dump` that writes them was off.

**Method** (no change to the production code or to BumpNet):
- `make_targets.py` → `targets.json`: 147 histograms, **781 target bins** (each excess bin ± 1 bin; 261 × 3 − 2, as
  X102 and X226 are in the last bin of their histogram), **53,167 expected (event, histogram) entries** (sum of the
  data counts). The ±1-bin windows of different excesses never overlap.
- `extract_one_file.py`: runs the unchanged production driver (`run_dataset_on_file.py` at the pinned checkout
  `75b399e`, the 25 Oct commit) in-process on one file, with the same arguments as 25 Oct plus `--debug-event-dump`,
  and with the file URL recorded on 25 Oct. It only *listens* to three driver functions (final-state grouping,
  mass calculation, combination funnel) to note which rows land in a target bin, then joins those rows to the
  event dump (run, lumi, event). The delivered-version rule is kept (DoubleMuon inclusive, the others exclusive).
- `pbs_extract.sh`: 60 PBS jobs (`make_plan.py` → `plan.json`, 7-10 files each), queue N, `-m n`, io=25,
  outputs only in `/storage/agrp/berkom/excesses_for_ariel_20261216/`; guards before start (file count, checkout
  clean at `75b399e`, script checksums). Results are saved after every finished file.
- `merge_events.py` (Mac): checks and writes `events_in_excesses.csv` + `events_summary.json`.

**Checks** (all VERIFIED BY RUNNING, full run):
- 541 / 541 files done; all 60 jobs exit 0.
- For **every file**, the rebuilt intermediate shards were **byte-identical** to the 25 Oct production → same
  selection, same events.
- **0** label mismatches, **0** exclusive-flag mismatches.
- **All 781 bins: listed events = data count in the histogram, exactly** (53,167 / 53,167). 0 duplicate events within a
  histogram. The excess-bin counts of all 261 excesses equal `data_count_bin` in `excesses.csv`.
- 18,609 rows are in an excess bin itself; 50,292 different events; per excess 5-6,425 rows (median 50).
  By dataset: SingleMuon 23,008, SingleElectron 18,546, DoubleMuon 5,741, DoubleEG 5,504, MuonEG 368.

**History and cost:**
- Pilot (job 5817375, 3 files, one job): OK.
- **First full attempt lost** (array 5817395): its end-of-job collection step used a file-name pattern on the job's
  scratch folder, and in PBS array jobs that folder name contains brackets (`[n]`), so the pattern matched nothing and
  the results were deleted with the scratch. Found after 232 / 541 files; I stopped the array. ~34 job-hours wasted.
  Its 19 output files in `out/` are empty (kept).
- Fix: plain directory listing instead of the pattern, and a save after every file. **Smoke test** (array 5817649,
  3 jobs together, 1 file each): all 3 collected; counts equal the lost run's logs; shards identical. Passed.
- **Full run** (array 5817688, 60 jobs): 16 Dec 21:26 → 23:53 (~2.5 h wall), **59.5 job-hours** (limit ~80;
  first estimate ~40, files ran ~1.5× slower than on 25 Oct with 32+ jobs reading at once). Max memory 4.4 GB.
- Cluster files: 134,988 at submission → **135,169** after (limit 136,000). The project folder has 331 entries
  (scripts, scripts_v2, logs, out (empty, lost run), smoke, out2 (60 result files, 5.2 MB)).

## 6. Package

`~/Desktop/BumpNet_CMS2016_excesses_for_Ariel_2026-12-16/` and `.zip` next to it: `README.md` (= `package_README.md`
here, with every column defined and the caveats), `excesses.csv`, `excesses.json`, `metadata.json`, `histograms/`
(147 CSVs + the exact ROOT copies), `plots/` (147 PNG), and since 17 Dec `events_in_excesses.csv` (7.9 MB) and
`events_summary.json`. The zip was rebuilt with them. **Not sent to anyone.**

## 7. Files in git

- `make_excess_list.py`, `make_metadata.py`, `package_README.md`, this report;
- `results/`: `excesses.csv`, `excesses.json`, `metadata.json`, `histograms/*.csv` (147);
- `plots/`: only the plots of the histograms holding the top 20 excesses (all 147 are in the package; 16 MB in all).
- `events/`: `make_targets.py`, `make_plan.py`, `extract_one_file.py`, `pbs_extract.sh`, `merge_events.py`,
  `SHA256SUMS`, `targets.json`, `plan.json`, `files_25oct.json`, `events_summary.json`, `events_in_excesses.csv`.
- No ROOT files, predictions or checkpoints.

Reproduce (Mac, env `hep`):
```
python make_excess_list.py search_predictions.npz <13 Dec BumpNet data cropped .root> <MC cropped .root> OUTDIR
python make_metadata.py <29 Nov MC README> OUTDIR/metadata.json
```

**Cluster:** for the list itself, only reads. For the event numbers (§5), writes only in
`/storage/agrp/berkom/excesses_for_ariel_20261216/`; all inputs opened read-only (the pinned checkout and the 25 Oct
shards are copied to job scratch, never written). Nothing in `$HOME` (jobs point HOME and caches to scratch);
`/storage/agrp/marybo/` not touched. wipp-campus: no route; wipp-home used. One small note: early on 16 Dec a plain
`git status` was run in the pinned production checkout, which can refresh git's index file there (no content change;
later checks used `--no-optional-locks`). File count 135,169.

## 8. Next (for Matan to decide)

1. Look at the package and send it to Ariel (with the caveats).
2. ~~Event-level extraction~~: done (§5).
3. Optionally give the excess list a background reference: the same Z ≥ 2 count in pseudo-experiments from a
   smooth background (15 Dec report §9), so Ariel can see how many excesses to expect from fluctuations alone.
