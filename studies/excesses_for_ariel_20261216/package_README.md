# BumpNet excesses in the CMS 2016 open data: list, raw histograms and metadata (16 Dec 2026)

Prepared for Ariel (Shikma's group) by the CMS side of the BumpNet project. **No excess in this package is a claim of new
physics.** Read section 5 (caveats) before using any entry.

## 1. What this is

BumpNet is a neural network that looks at one invariant-mass histogram and predicts, bin by bin, the local
significance Z of a bump at that bin. Our network was trained **only on simulated (MC) Standard Model shapes**
(run `full_20261214`, network 152430741, checkpoint epoch 498). On 15 Dec 2026 it was run, unchanged, on the
**286 real CMS 2016 data histograms** that pass BumpNet's input cuts (job 5808427). This package lists every local
maximum of the predicted Z on the data with **Z ≥ 2**, taken from the stored predictions of that run. No network was
run again for this package.

- Data: CMS Run2016G + Run2016H, 16.393 fb⁻¹, five primary datasets (DoubleMuon, SingleMuon, DoubleEG, MuonEG,
  SingleElectron), NanoAOD v9. Details in `metadata.json` and section 4.
- Histograms: invariant mass of a fixed set of objects in one exclusive final state, 10 GeV bins.
- Result: **261 excesses with Z ≥ 2 in 147 of the 286 histograms**: 242 with Z 2-3, 18 with Z 3-4, 1 with Z 4-5,
  none ≥ 5. 34 of them are flagged `also_in_MC`.
- Event numbers (added 17 Dec 2026): for every excess, the run, luminosity block and event number of each data event
  in the excess bin ± 1 bin, with its mass value (`events_in_excesses.csv`, section 3.3).

## 2. Files

| file | content |
|---|---|
| `excesses.csv` | one row per excess, sorted by local Z (largest first); columns in section 3 |
| `excesses.json` | the same rows, plus the definitions, a summary, the input checksums and one entry per histogram |
| `histograms/<histogram>.csv` | one file per histogram with at least one excess: the data and MC bin by bin, with BumpNet's Z (section 3.2) |
| `histograms/excess_histograms_exact_copies.root` | exact copies of the 147 data histograms (`data/<name>`) and MC histograms (`mc/<name>`) as delivered to BumpNet (full delivered range, before the scan window is applied) |
| `plots/<histogram>.png` | per histogram: data and MC (top, log scale) and BumpNet's Z on data and MC (bottom); linear mass axis; grey = excluded first 20%; vertical lines = listed excesses |
| `events_in_excesses.csv` | one row per (data event, excess): run, luminosity block, event number and mass of every data event in the excess bin ± 1 bin; 53,167 rows (section 3.3) |
| `events_summary.json` | the checks of the event extraction (all 541 files read, every bin count equal to the histogram) |
| `metadata.json` | datasets, record ids and DOIs, luminosity, triggers, selection, code versions, MC samples and cross sections, BumpNet version |

Source files of the histograms (13 Dec 2026 delivery, folder `BumpNet/`), SHA-256:
- data: `CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_tailskept2026-12-12_data_bumpnet_cropped.root`
  `372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a`
- MC: `CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc_bumpnet_cropped.root`
  `d6839fbe9aece00afb2c21fd15f8e797c6ccb4ce25fdba7d47be7c88746846d7`
- stored predictions: `search_predictions.npz` `1306fa73a540f386d3a003496fa75f100696d1b097b3f9362f50260ba9096eb2`

Check: in all 147 histograms the data counts, MC values, MC errors and bin edges in the CSVs are identical to the
ROOT files (largest difference 0).

## 3. Column definitions

### 3.1 `excesses.csv`

**Window.** Each histogram is scanned over a window: it starts at the later of the first filled bins of data and MC
("common start") and ends at the last data bin with more than 1 event. The window has n bins of 10 GeV. The **first
20% of the window's bins, floor(0.2 n), are not scanned** (the group's current rule; BumpNet often responds at the
falling start of a spectrum).

**Excess.** A scanned bin where BumpNet's predicted Z on the data is ≥ 2 and not below its scanned neighbours. If two
such bins in the same histogram are less than 3 bins apart, only the higher one is kept.

| column | meaning |
|---|---|
| `excess_id` | X001, X002, … in order of decreasing local Z |
| `histogram` | histogram name in the ROOT files: `ROI_mass_<objects>_cat_<N>ex_<N>mx_<N>jx_<N>bx_width_10.0` |
| `final_state` | the event category in plain form: exact numbers of electrons (e), muons (mu), light jets (j, not b-tagged) and b-tagged jets (b), e.g. `1e 1mu 0j 0b`. Each event belongs to exactly one category |
| `final_state_compact` | the same as a list of objects, e.g. `e mu`, `mu j b b` |
| `objects_in_mass` | the objects whose invariant mass is histogrammed. The number is the rank in transverse momentum within that object type: `mu2 + b1` = second-highest-pT muon with the highest-pT b-jet |
| `object_types_gaa` | the mass's object types with e = mu → `l` (lepton) and j = b → `j` (jet), sorted: e.g. `mu2 + b1` → `jl`. Used for the same-mass comparison |
| `position_gev` | resonance position: centre of the excess bin [GeV] |
| `bin_low_gev`, `bin_high_gev` | edges of the excess bin [GeV] |
| `local_z` | BumpNet's predicted local significance at the excess bin, on the data |
| `relative_position` | bin index in the window / number of bins in the window (0 = window start, 1 = end); always ≥ 0.2 here |
| `also_in_MC` | TRUE if BumpNet's Z on the MC expectation is ≥ 2 in the excess bin or one of its two neighbours |
| `mc_z_same_bin` | BumpNet's Z on the MC expectation at the excess bin |
| `mc_z_max_pm1bin` | the largest BumpNet Z on the MC within ±1 bin |
| `data_over_mc_pm2bins` | observed events / MC expected events, summed over the excess bin ± 2 bins (5 bins). Empty if the MC sum is ≤ 0 |
| `mc_relerr_pm2bins` | relative MC statistical uncertainty of that MC sum |
| `data_pm2bins`, `mc_pm2bins` | the two sums |
| `data_count_bin`, `mc_expected_bin`, `mc_stat_err_bin` | observed count, MC expectation and its MC statistical uncertainty in the excess bin itself |
| `same_mass_same_type_ids` | other listed excesses within ±2 bins (±20 GeV) of this position whose mass has the same object types (`object_types_gaa`), as in the Global Analysis Algorithm of the BumpNet paper (arXiv:2501.05603 §4.2) |
| `n_same_mass_same_type` | how many such excesses |
| `n_same_mass_same_type_other_category` | how many different OTHER categories they come from. Excesses in different categories share no events (statistically independent); excesses in the same category are different mass combinations of the same events (correlated) |
| `at_scan_start` | TRUE if the excess is the first scanned bin (right after the excluded 20%); 7 such |
| `bin_index_in_window`, `first_scanned_bin_index`, `n_bins_window` | bin bookkeeping (0-based) |
| `window_low_gev`, `window_high_gev` | the scanned window's edges, including the excluded part |
| `mass_objects_code`, `category_code` | the two parts of the histogram name |

### 3.2 `histograms/<histogram>.csv` (window bins only)

| column | meaning |
|---|---|
| `bin_low_gev`, `bin_high_gev` | bin edges [GeV] |
| `data_count` | observed events |
| `mc_expected` | summed Standard Model MC expectation (77 samples, normalised to 16.393 fb⁻¹; weighted, can be negative in rare bins) |
| `mc_stat_err` | MC statistical uncertainty (sqrt of the sum of squared weights) |
| `z_bumpnet_data`, `z_bumpnet_mc` | BumpNet's predicted Z per bin on the data and on the MC expectation |
| `excluded_first20pct` | 1 for the first 20% of the window (not scanned) |
| `listed_excess_id` | the excess id if this bin is a listed excess |

The ROOT copies hold the complete delivered histograms (data: TH1F counts; MC: TH1D with exact sums of squared
weights), on the same 10 GeV grid; the window above is a sub-range.

### 3.3 `events_in_excesses.csv` (event numbers)

One row per data event and excess, for the events in the excess bin and its two neighbours (excess bin ± 1 bin,
30 GeV in total). Sorted by excess id, then bin, run, luminosity block and event.

| column | meaning |
|---|---|
| `excess_id`, `histogram`, `final_state`, `objects_in_mass` | as in `excesses.csv` |
| `excess_position_gev` | centre of the excess bin [GeV] |
| `run`, `luminosityBlock`, `event` | the CMS event identifiers, as stored in the NanoAOD file |
| `mass_gev` | the event's invariant mass for this histogram [GeV], exactly as filled (32-bit float) |
| `bin_low_gev`, `bin_high_gev` | the bin this event fills |
| `in_excess_bin` | 1 if the event is in the excess bin itself, 0 if in a neighbouring bin |
| `primary_dataset`, `opendata_record_id`, `file_index_in_record` | where the event was read: CMS primary dataset, CERN Open Data record id (see `metadata.json`) and position of the file in that record's file list (0-based) |

How it was made: the 541 data files were re-read on the cluster with the same, unchanged production code and
settings as the 25 Oct 2026 production (commit `75b399e`), with the code's own event-list output switched on; each
event's mass was taken at the point where the histogram is filled. Checks (all passed): for all 541 files the
intermediate outputs from which the histograms are built were byte-identical to the 25 Oct production; in all 781
bins the number of listed events equals the data count in the histogram exactly; no event appears twice in one
histogram. (781 = 261 × 3 − 2: X102 and X226 are in the last bin of their histogram and have no upper neighbour.)

Numbers: 53,167 rows, 18,609 of them in an excess bin itself; 50,292 different events (one event can be in excesses
of different histograms). Per excess 5 to 6,425 rows (median 50). The excess-bin counts of all 261 excesses equal
`data_count_bin` in `excesses.csv`.

## 4. Metadata (details and sources in `metadata.json`)

- **Datasets.** CMS Open Data, NanoAOD v9 (`UL2016_MiniAODv2_NanoAODv9`), 541 files:

  | primary dataset | Run2016G record / DOI | Run2016H record / DOI | files |
  |---|---|---|---|
  | DoubleMuon | 30522 / 10.7483/OPENDATA.CMS.ZQS3.LGLP | 30555 / 10.7483/OPENDATA.CMS.UZD7.Z50M | 57 |
  | SingleMuon | 30530 / 10.7483/OPENDATA.CMS.DM27.QUP0 | 30563 / 10.7483/OPENDATA.CMS.4BUS.64MV | 152 |
  | DoubleEG | 30521 / 10.7483/OPENDATA.CMS.1L0M.8KNQ | 30554 / 10.7483/OPENDATA.CMS.NNTS.OX28 | 133 |
  | MuonEG | 30528 / 10.7483/OPENDATA.CMS.LHU6.56MQ | 30561 / 10.7483/OPENDATA.CMS.9VSG.QAKY | 48 |
  | SingleElectron | 30529 / 10.7483/OPENDATA.CMS.W8GF.6EVL | 30562 / 10.7483/OPENDATA.CMS.C1XT.GE54 | 151 |

- **Runs.** Run2016G 278820-280385, Run2016H 280919-284044 (era boundaries from the certified-luminosity record).
- **Certified luminosity.** Golden JSON `Cert_271036-284044_13TeV_Legacy2016_Collisions16_JSON.txt` (Open Data record
  14220, SHA-256 `e63961f7…2e28`); only certified luminosity sections are used. Certified: G 70 runs / 43,014
  luminosity sections, H 86 runs / 47,793.
- **Integrated luminosity** 16.393 fb⁻¹ (G 7.653 + H 8.740), **uncertainty 1.2%** (Open Data record 1059). It is the
  value for all certified sections; it was not recomputed for the exact trigger paths (UNVERIFIED for this trigger mix).
- **Triggers and de-duplication.** One dataset per trigger group; each collision is counted once, with priority
  DoubleMuon > SingleMuon > DoubleEG > MuonEG > SingleElectron. Paths and offline thresholds in `metadata.json`.
- **Objects.** muons pT > 25 GeV, |η| < 2.4, loose ID, isolation < 0.15; electrons pT > 25 GeV, |η| < 2.5, loose
  cut-based ID; jets pT > 30 GeV, |η| < 2.5, tight ID, cleaned from leptons (ΔR < 0.4); b-jets DeepJet medium (0.2489).
  At most 4 objects per final state, ≥ 100 events per final state. Same-flavour dilepton masses below 110 GeV are
  removed (Z-peak cut), and each histogram starts at its highest bin (peak removal).
- **MC.** 77 Standard Model samples (RunIISummer20UL16 NanoAODv9), list and cross sections in `metadata.json`.
  **QCD multijet and photon+jets are not included**, so the MC underestimates electron final states with fake
  electrons (data/MC up to ~2.7 in some electron histograms).
- **Code.** Data production commit `75b399e` (25 Oct 2026), tails rebuild `7ab56e5` (12 Dec), delivery 13 Dec
  (`f5dc90d`/`aefba40`), MC build `6de9d3e`, scan `749eb3e`; repository github.com/MatanBerko/atlas-utilization.
- **BumpNet.** Ilan's BumpNet code, unmodified copy (no git commit id available; identified by file md5 in
  `metadata.json`); training run `full_20261214`, network 152430741, checkpoint epoch 498
  (SHA-256 `35bf0175…e5b2`), training config SHA-256 `8fa1d378…9718`.

## 5. Caveats (read before using any entry)

1. **These are LOCAL significances.** One network looked at 286 histograms with 47-482 scanned-window bins each. At Z ≥ 2 many
   excesses are expected from ordinary statistical fluctuations alone (look-elsewhere effect). **Most or all of the
   261 entries are expected to be fluctuations.** No global significance has been computed.
2. **`also_in_MC` = TRUE** means BumpNet also sees a bump in the Standard Model simulation at the same place. Such
   entries are more likely features of the background shape (or of MC statistical noise) than of the data.
3. **The first 20% of each histogram is excluded.** Excesses near the start of a spectrum are not listed.
4. **BumpNet underestimates signals wider than one 10 GeV bin.** In our tests, a wide peak with a true per-bin
   significance of ~48 was predicted at ~20. A real wide resonance can appear here with a modest Z, or not at all.
5. **No excess here is a claim of new physics.** The largest local Z is 4.04; the BumpNet paper's threshold for a
   flag is 5, and none of the 286 histograms reaches it.
6. The MC lacks QCD multijet and photon+jets, and its own statistical noise is visible as bin-to-bin wiggles; the
   data/MC column is therefore only indicative.
7. One network, no ensemble (the BumpNet paper uses an ensemble on real data).
8. Event numbers (`events_in_excesses.csv`) cover only the excess bin ± 1 bin. They were obtained by re-running the
   production code on all 541 files (17 Dec 2026); the counts match the histograms exactly in all 781 bins. Events of
   excesses in the same category overlap (different mass combinations of the same events).
