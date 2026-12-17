# CMS 2016 new-physics (BSM) signal samples in CERN Open Data: candidates for BumpNet injection tests (17 Dec 2026)

**What this is.** A read-only survey of the CERN Open Data catalogue: every CMS simulated dataset for 2016 in
NANOAODSIM format, sorted into model families and graded as a candidate for a "can BumpNet find it?" injection test like
the leptoquark (LQ → b μ) test of 15-16 Dec. Only catalogue metadata (JSON) and the small generator setting files
("cards") of 40 representative records were downloaded. **No ROOT file was downloaded, the cluster was not used, and no
existing repository file was changed.** No CMS exclusion limits were looked up (to be done separately).

**Labels.** VERIFIED BY READING (from the record, its cards or our code, with the source named), VERIFIED BY RUNNING
(counted by the scripts here), UNVERIFIED (judgement from the dataset name or physics knowledge, not checked in the
cards), ESTIMATE.

## 1. Our pipeline: what we histogram (facts the ranking depends on)

All VERIFIED BY READING at the production commit `75b399e` (the 25 Oct 2026 data production that made the histograms
BumpNet scanned), unless noted.

| fact | value | source |
|---|---|---|
| objects | **electrons, muons, light jets, b-jets only**. No photons, no taus, no missing energy: the only branches read are run/lumi/event, `Muon_*`, `Electron_*`, `Jet_*` (incl. `Jet_btagDeepFlavB`). Photons and taus appear in the label tuple copied from upstream but are never read or filled | `studies/cms_datasets/cluster/run_dataset_on_file.py:198-216` (`BASE_OBJECT_BRANCHES`, `OBJECT_TYPES`, `FINAL_STATE_OBJECTS`) |
| muons | pT > 25 GeV, \|η\| < 2.4, `Muon_looseId`, `pfRelIso04_all` < 0.15 | `studies/m0m1j0_cms/selection.py:56-61` |
| electrons | pT > 25 GeV, \|η\| < 2.5, `cutBased` ≥ 2 (Loose); electrons within ΔR < 0.12 of a muon removed | `selection.py:63-67`; `run_dataset_on_file.py:489` |
| jets | pT > 30 GeV, \|η\| < 2.5, tight jet ID, removed within ΔR < 0.4 of a selected lepton; standard (narrow, R = 0.4) jets | `selection.py:69-71` |
| b-jets | DeepJet `Jet_btagDeepFlavB` > 0.2489 (medium); split from light jets before the cuts | `selection.py:77` |
| categories | exclusive counts of e, μ, light j, b, e.g. `cat_2ex_0mx_1jx_1bx`; at most 4 objects counted (e+μ+b > 4 rejected, light jets fill the free slots) | `studies/cms_datasets/common/multiplicity.py:56` (`THRESHOLD = 4`), `:86-87` |
| mass combinations | every combination of 1-4 objects, at most 4 of one type, using only the leading or sub-leading object of each type (index 0 or 1, e.g. `e1b0` = sub-leading electron + leading b-jet); 186 combinations | `run_dataset_on_file.py:218-224`; `multiplicity.py:87` |
| binning | 10 GeV bins, 0-10,000 GeV; same-flavour lepton-pair masses < 110 GeV removed (Z peak); ≥ 100 events per final state | `studies/cms_coverage/cluster/merge_and_count.py:60-73` |
| what BumpNet actually scans | **286 histograms in 48 categories, 90 object combinations; every category has at least one electron or muon** (the data come from lepton-triggered datasets) and **at most three leptons**. Windows start at 60-300 GeV and end at 350-5,120 GeV (where the data run out); the first 20% of each window is not scanned | VERIFIED BY RUNNING on `search_predictions.npz` of the 15 Dec scan (job 5808427); table in `hist286_windows.csv` |
| background MC campaign | **RunIISummer20UL16 NanoAODv9 (postVFP) only**; the MC registry states "any APV/preVFP record is a hard error" | `studies/cms_mc_weights_v3/cms_mc_normalisation_v6.json` (80 mentions of `RunIISummer20UL16NanoAODv9`, none of APV) |
| data | Run2016G + Run2016H (postVFP) of five lepton-triggered datasets: DoubleMuon, DoubleEG, MuonEG, SingleMuon, SingleElectron (one record each for G and H); 16.393 fb⁻¹ | `studies/cms_datasets/cluster/datasets_records.py:20-39` (`record_g`, `record_h`); luminosity from the LQ normalisation report (`studies/tidy_master_20261213/evidence/old/lq_norm_report.json`, `lumi_fb`) |

Typical scanned ranges (start of the scanned part → end), VERIFIED BY RUNNING (all 286 in `hist286_windows.csv`):
μμ (0 jets) 380-1440 GeV, ee 380-1460, eμ 230-880, μ+b 370-1370 (2μ 2b), e+b 350-1290 (2e 2b), μ+jet 620-2640
(2μ 2j), e+jet 590-2500 (2e 2j), b+b 330-1240 (2μ 2b), ℓℓjj from ~900 GeV, ℓjj from ~600-850 GeV.

**Why the LQ → b μ test worked:** the leptoquark decays only into objects we histogram (μ + b), it is produced through
the strong force (many events), and it is narrow. Its 500 and 700 GeV points were found; the ≥ 1 TeV points were not,
although several lie inside the scanned windows (15-16 Dec reports). **So "inside the scanned window" is necessary
but not sufficient: sensitivity falls off towards the upper end of a window.**

## 2. Search method and counts

- Source: CERN Open Data search API (`https://opendata.cern.ch/api/records/`), query `experiment=CMS&file_type=nanoaodsim`.
  The portal's facets show that **all 21,575 CMS NANOAODSIM records are 2016, 13 TeV** (VERIFIED BY RUNNING, facet counts).
  No category or keyword filter was applied at download: the whole set was read, then classified locally, so the
  search does not depend on keyword choices.
- The API refuses more than 10,000 results per query, so the set was split by the portal's number-of-events facet
  (1k-10k, 10k-100k, 100k-1M, 1M-10M, > 10M events; the 100k-1M bucket, 11,527 records, was read in both title
  orders and de-duplicated). `fetch_catalogue.py`.
- **Records scanned: 21,575 of 21,575** (VERIFIED BY RUNNING). Campaign: all 21,575 are `RunIISummer20UL16NanoAODv9` (postVFP); **no APV record exists**.
- **Cross sections: 0 of 21,575 records carry a cross-section field** (VERIFIED BY RUNNING). Every row therefore says
  "none given". Generator-level cross sections exist in CMS's production database (McM), as used for the LQ test, but
  that is outside this catalogue survey.
- In scope (BSM): primary categories Exotica, Supersymmetry, Beyond 2 Generations, Miscellaneous (except one SM
  sample), Higgs Physics / "Beyond Standard Model", plus BSM-named samples filed elsewhere (doubly charged Higgs under
  Standard Model / Drell-Yan, heavy-mass Higgs samples under Higgs / Standard Model; 120-129 GeV Higgs samples
  excluded). **19,186 BSM records**, every one assigned to one of 39 families; **0 unclassified**
  (`classify.py`, `scope_counts.json`).
- Generator cards of 40 representative records were read (`fetch_cards.py`) to verify decays and widths of every
  GOOD/POSSIBLE family.
- Connection problems (17 Dec): the portal returned time-outs on large pages and the Mac's name lookups for
  `cern.ch` failed for long stretches. The download is resumable, re-reads failing pages in small pieces, and can pin
  the portal address in-process (`OPENDATA_IP`); this changes nothing in the content.

The "did the search catch it?" check (the list asked for):

| asked for | found in 2016 NanoAODv9? | family / grade |
|---|---|---|
| Z′ → ee / μμ (high mass) | **one** sample: Z′ → μμ at 1 TeV in the B3−L2 model (produced with b/s quarks, record 75112); otherwise only light Z′ → μμ (1-90 GeV); no sequential/SSM Z′ → ℓℓ | `Zprime_B3L2_mumu` POSSIBLE; `Zprime_low` POOR |
| W′ | yes: W′ → WZ (leptonic and Z-lep/W-had), W′ → tb, W′ → B′t | `VV_lep_had` POSSIBLE; others POOR |
| heavy neutrinos / W_R → ℓℓjj | heavy Majorana N (Drell-Yan, VBF, trilepton, W → ℓN ...); W_R only → τ N | `HN_DY_dilepton` POSSIBLE; rest POOR |
| excited leptons / quarks | e*, μ*, τ*, q* → qW, b* → tW, t*t* | `Lstar_qq` POSSIBLE; rest POOR |
| leptoquarks | LQ → bμ, be, de, sμ (pair and single), 300-4000 GeV | 4 GOOD + `LQ_single` POSSIBLE |
| vector-like quarks T′, B′ | B′B̄′ pairs; single T′ → tH; B′ → bH(γγ), tW | `BprimeBprime` POSSIBLE; rest POOR |
| vector-like leptons | VLL doublet / singlet (e, μ, τ) | `VLL`, POOR |
| heavy / charged Higgs, 2HDM | MSSM A/H → μμ; H → ZA → ℓℓbb; H±±; H± → τν / tb / HW; heavy H → ZZ / WW / tt; NMSSM X → YH (9,293 records) | see sections 3-4 |
| gravitons / radions | bulk graviton and radion → ZZ, WW, HH, gg, γγ | `VV_lep_had` POSSIBLE; rest POOR |
| Z′ → tt̄ / bb̄ | Z′ → tt̄ (+jets, + dark matter), narrow Z′ → bb̄ (21 records), KK gluon → tt̄ | POOR (no clean lepton peak) |
| dijet resonances | RS graviton → gg, X → YY′ → 4q, Suu → jets | POOR (no lepton) |
| RPV SUSY | stop → ℓ b / ℓ d (displaced, 0.1-1000 mm); stop → b b / d d (displaced) | `RPV_stop_short` POSSIBLE; rest POOR |
| stops | only the RPV / displaced ones above; no prompt R-parity-conserving stop scan in NanoAOD 2016 | — |
| long-lived particles | many (HSCP, split SUSY, displaced Higgs decays, SUEP, dark showers) | `LLP`, POOR |

## 3. Shortlist (GOOD and POSSIBLE, best first)

**The shortlist is rows 1-9 (ten families incl. 6b), best first.** Rows 10-12 are also POSSIBLE but lower priority.
Mass points "in window" = mass inside the scanned part (after the first 20%) of at least one of the listed histograms
(VERIFIED BY RUNNING, `classify.py`). Decay and width statements are VERIFIED BY READING the cards named in
`bsm_families.csv` (column `decay_evidence`). Production rate: no record gives a cross section; the type of
production is from the cards and standard physics (strong ≫ electroweak). Cost = all records of the family.

| # | family | particle and decay | where the peak lands (our histograms) | in window | grade | cost |
|---|---|---|---|---|---|---|
| 0 | LQ → b μ, pair (reference) | done 15-16 Dec | m(μ,b) in 0e2m0j2b (370-1370) | 300-1400 GeV | GOOD | 30 rec., 69 files, 5.0 GB |
| 1 | **LQ → b e, pair** | LQ → e b only, width 0.9 GeV at 500 GeV | **m(e,b)** in 2e0m0j2b (350-1290), 1e0m0j2b (380-1460) | 300-1400 GeV (12 of 30) | **GOOD** | 30 rec., 263 files, 5.9 GB |
| 2 | **LQ → s μ, pair** | LQ → μ s only (s-quark = light jet), width 0.7 GeV at 500 | **m(μ,jet)** in 0e2m2j0b (620-2640) | 400-2600 GeV (46 of 60) | **GOOD** | 60 rec., 60 files, 9.2 GB |
| 3 | **LQ → d e, pair** | LQ → e d only, width 0.9 GeV at 500 | **m(e,jet)** in 2e0m2j0b (590-2500), 1e0m2j0b (740-3270) | 400-3000 GeV (54 of 60) | **GOOD** | 60 rec., 60 files, 9.8 GB |
| 4 | RPV stop → ℓ b (or ℓ d), decay length 0.1-1 mm | stop → b e / b μ / b τ, 1/3 each; QCD pair production | m(μ,b) 0e2m0j2b, m(e,b), m(μ,jet) 0e2m2j0b | 300-1800 GeV (54 of 60) | POSSIBLE | 60 rec., 1117 files, 20.6 GB |
| 5 | LQ, single production (4 flavours) | pp → LQ + ℓ, LQ → ℓ q; width 9.9 GeV at 500 | m(μ,b) 0e2m0j1b (370-1490), m(μ,j) 0e2m1j0b, m(e,j) 2e0m1j0b | 300-1800 GeV (120 of 204) | POSSIBLE | 204 rec., 576 files, 26.9 GB |
| 6 | MSSM A/H → μ μ | A → μμ only; width 3.8 GeV at 500 GeV, tan β = 10 | m(μ,μ) 0e2m0j0b (380-1440), 0e2m0j1b (240-720) | 250-1200 GeV (440 of 642) | POSSIBLE | 642 rec., 1091 files, 8.0 GB |
| 6b | Z′ → μ μ (B3−L2 model) | Z′ → μμ only; produced with b or s quarks (cards of 75112); width not in the cards | m(μ,μ) 0e2m0j0b (380-1440), 0e2m0j1b, 0e2m1j0b | 1000 GeV (1 of 1) | POSSIBLE | 1 rec., 2 files, 0.5 GB |
| 7 | H → Z A (A → Z H) → ℓℓ b b | Z → ℓℓ, A → bb; heavy width 38 GeV (500, tan β 1.5) to 290 GeV (1000, tan β 20) | m(μ,μ,b,b) 0e2m0j2b (630-2050), m(e,e,b,b) 2e0m0j2b (590-1830); m(b,b) 330-1240 | 440-1000 GeV (204 of 454) | POSSIBLE | 454 rec., 1264 files, 18.5 GB |
| 8 | Doubly charged Higgs H⁺⁺H⁻⁻ | Drell-Yan pairs; DY samples → ee / μμ only; HTo2L samples incl. τ | m(e,e) 3e0m0j0b (230-640), m(μ,μ) 0e3m0j0b (250-800) | 300-700 GeV (6 of 17) | POSSIBLE | 17 rec., 32 files, 1.8 GB |
| 9 | Heavy neutrino N, Drell-Yan, ℓℓqq | pp → ℓ N, N → ℓ W, W → jj | m(μ,j,j) 0e2m2j0b (830-3350), m(e,j,j) 2e0m2j0b | 600-3000 GeV (26 of 48) | POSSIBLE | 48 rec., 191 files, 3.8 GB |
| 10 | B′ B̄′ pairs | B′ → tW / bZ / bH, 1/3 each | m(μ,μ,b) 0e2m0j1b (460-1710), m(e,e,b) | 420-1600 GeV (11 of 25) | POSSIBLE | 25 rec., 39 files, 57.6 GB |
| 11 | X → Z(ℓℓ) + hadronic W/Z/H (W′, graviton, radion, Z′ → ZH) | Z → ℓℓ, V → qq; graviton width 0.001 GeV | m(μ,μ,jet) 0e2m1j0b (570-2250), m(e,e,jet) | 600-2000 GeV (56 of 120) | POSSIBLE | 120 rec., 574 files, 9.6 GB |
| 12 | Excited e*, μ* → ℓ q q | qq̄ → ℓ ℓ* via contact interaction, Λ = 10 TeV | m(μ,j,j) 0e2m2j0b (830-3350), m(e,j,j) | 1000-3000 GeV (19 of 63) | POSSIBLE | 63 rec., 171 files, 2.9 GB |

One sentence each, in plain words:

1. **LQ → b e (pair):** the exact electron twin of our successful test: same production, same sharp peak, just an
   electron instead of a muon. Best next test; its usable masses are 300-1400 GeV, and by analogy with the μ test
   ≲ 1 TeV is realistic.
2. **LQ → s μ (pair):** same physics with a light jet instead of the b-jet; the μ+jet histograms reach higher (to
   ~2.6 TeV), so it can test whether BumpNet finds heavier leptoquarks when the window is wider.
3. **LQ → d e (pair):** the electron version of 2; widest usable range (400-3000 GeV).
4. **RPV stop → lepton + b:** physically a leptoquark (strong pair production, b + lepton peak), but a third of the
   decays go to taus, electron and muon decays mix, and the stop flies 0.1-1 mm before decaying (should matter little,
   UNVERIFIED).
5. **Single leptoquark:** same sharp peak, but the number of events depends on an unknown coupling (fewer than pair
   production) and an extra lepton can be paired by mistake.
6. **MSSM heavy Higgs → μμ:** the cleanest possible peak (two muons, narrow at moderate tan β), but a heavy Higgs is
   produced much more rarely than a leptoquark, and at large tan β it becomes wide.
6b. **Z′ → μμ (B3−L2):** the only heavy Z′ → μμ sample in the catalogue; a clean μμ peak and tiny (0.5 GB), but just one
   mass point (1 TeV), an unknown rate, and 1 TeV is where the LQ test began to lose sensitivity.
7. **H → Z A → ℓℓbb:** everything visible and two peaks at once (ℓℓbb and bb), but electroweak-size rates, wide heavy
   states at large tan β, and most of the grid has a light A (30-100 GeV) below our b+b windows.
8. **Doubly charged Higgs:** sharp lepton-pair peaks, but each event has four leptons and our histograms keep at most
   three, so a lepton must be lost and the two leading leptons are often the wrong pair.
9. **Heavy neutrino (ℓℓqq):** fully visible ℓ+q+q peak, but the rate depends on a small mixing and the right lepton
   must be picked from two.
10. **B′ pairs:** strong production, but only ~2% of B′ decays (b Z, Z → ee/μμ) give the clean ℓℓb peak.
11. **Z(ℓℓ) + hadronic boson resonances:** the Z → ℓℓ part is clean, but the hadronic W/Z/H must sit inside one
    standard jet (it is wider than that), and most mass points (2-8 TeV) are above our windows.
12. **Excited leptons:** fully visible, but produced through a 10 TeV contact interaction (very low rate) and only the
    1-3 TeV points fit our ℓjj windows.

## 4. Full graded list

`bsm_families.csv` has one row per family (grade, decay, peak, our histograms with scanned ranges, production, width,
evidence, reason, mass points, number of records in window, files, GB). `bsm_samples.csv` has one row per record
(every record id: name, family, category, campaign, masses, width in the name, events, files, GB, cross section,
DOI, URL, whether the peak falls in a scanned window and in which histogram).

POOR families (25 families, 17,372 records), with the main reason (details in `bsm_families.csv`):

| family | records | main reason |
|---|---|---|
| `ExtHiggs_other`: Other extended-Higgs models (charged Higgs, H/A -> tops, taus, photons, light a -> bb/tautau, NMSSM X -> YH, inert doublet, dark photons, triple-Higgs) | 10521 | decays through top quarks (neutrinos, many objects), so no clean peak in our masses; decays to tau leptons, which we do not histogram (and they hide neutrinos); decays to photons, which we do not histogram; no electron or muon in the decay: every one of our 286 histograms needs at least one e or mu; the new particle is lighter than the start of our scanned windows (~150-380 GeV for lepton pairs); decay includes neutrinos (invisible), so there is no sharp mass peak in our visible-object masses |
| `LLP`: Long-lived / stable particles and hidden valleys (displaced decays, HSCP, SUEP) | 1919 | long-lived or stable particle (displaced vertices, stable charged tracks): our selection is for prompt objects |
| `VV_had_or_HH`: Gravitons / radions / generic X to hadronic boson pairs, Higgs pairs, photons or gluons | 1237 | no electron or muon in the decay: every one of our 286 histograms needs at least one e or mu; decays to tau leptons, which we do not histogram (and they hide neutrinos); decays to photons, which we do not histogram; too many objects for our at-most-4-object categories, or a multi-step decay with no single clean mass |
| `Zprime_other`: Z'/W'/KK gluon to tops, b-quark or quark pairs (no lepton), taus, photons, invisible or dark particles | 809 | decays through top quarks (neutrinos, many objects), so no clean peak in our masses; no electron or muon in the decay: every one of our 286 histograms needs at least one e or mu; decays to tau leptons, which we do not histogram (and they hide neutrinos); decays to photons, which we do not histogram; dark matter / invisible particles: the signature is missing energy, not a peak |
| `VLQ_other`: Vector-like T'/B' single production and T'/B' in W'/Z' decays | 673 | decays through top quarks (neutrinos, many objects), so no clean peak in our masses; decays to photons, which we do not histogram |
| `HN_other`: Heavy neutrinos with neutrinos or taus in the decay (trilepton, W->lN->l nu jj, ttbar, W_R -> tau N) | 609 | decay includes neutrinos (invisible), so there is no sharp mass peak in our visible-object masses |
| `Higgs125_AC`: Anomalous couplings of the 125 GeV Higgs (ggH, VBF, WH, ZH, ttH, tH; H -> ZZ, WW, photons) | 404 | the new particle is lighter than the start of our scanned windows (~150-380 GeV for lepton pairs); peak needs four leptons together; our categories stop at three leptons; decays to photons, which we do not histogram |
| `CI`: Contact interactions and effective couplings (b b -> l l, b s -> l l, anomalous W t b, lepton-flavour-violating top couplings, same-sign WW EFT, Z -> e mu) | 267 | non-resonant (contact interaction or continuum): no peak to find |
| `HeavyH_WW_gg`: Heavy SM-like Higgs -> W W or photons; H -> e e near 125 GeV | 157 | decay includes neutrinos (invisible), so there is no sharp mass peak in our visible-object masses; decays to photons, which we do not histogram; the new particle is lighter than the start of our scanned windows (~150-380 GeV for lepton pairs) |
| `Qstar`: Excited quarks (q* -> q W, b* -> t W, t* t*) | 132 | decays through top quarks (neutrinos, many objects), so no clean peak in our masses; no electron or muon in the decay: every one of our 286 histograms needs at least one e or mu; decays to photons, which we do not histogram |
| `DM`: Dark matter / mono-X / ALPs and light scalars with tops or bosons | 103 | dark matter / invisible particles: the signature is missing energy, not a peak; decays to photons, which we do not histogram |
| `WR_tau`: W_R -> tau N -> tau tau jets | 100 | decays to tau leptons, which we do not histogram (and they hide neutrinos) |
| `VLL`: Vector-like leptons (doublet / singlet) | 76 | decay includes neutrinos (invisible), so there is no sharp mass peak in our visible-object masses; too many objects for our at-most-4-object categories, or a multi-step decay with no single clean mass Mixed decays, most with neutrinos or several bosons; tau versions also present. |
| `Lstar_nu_tau`: Excited leptons with neutrino or tau+photon decays | 49 | decay includes neutrinos (invisible), so there is no sharp mass peak in our visible-object masses; decays to photons, which we do not histogram |
| `RPV_stop_long`: R-parity-violating stop -> lepton + quark, long decay length (3-1000 mm) | 40 | long-lived or stable particle (displaced vertices, stable charged tracks): our selection is for prompt objects |
| `HN_VBF`: Heavy Majorana neutrino N (vector-boson fusion) | 36 | too many objects for our at-most-4-object categories, or a multi-step decay with no single clean mass Six objects (2 leptons + 4 jets): our at-most-4-object categories keep the two leading jets, often the forward ones. |
| `HeavyH_ZZ_4l`: Heavy SM-like Higgs -> Z Z -> 4 leptons | 36 | peak needs four leptons together; our categories stop at three leptons |
| `HeavyH_ZZ_2l2q`: Heavy SM-like Higgs -> Z Z -> l l q q (filed under Higgs / Standard Model) | 35 | all or most mass points lie above our scanned windows (they end where the data run out, ~1-4 TeV) Fully visible, but our l+l+j+j histograms are scanned only from ~900 GeV, where these SM-like heavy Higgs samples are hundreds of GeV wide; the narrower low-mass points (200-500 GeV) fall in the excluded first 20%. The l+l+j targets (one merged Z jet) are listed for completeness. |
| `ggX_YY_4mu`: X -> Y Y -> 4 muons (Y around 19-20 GeV) | 30 | the new particle is lighter than the start of our scanned windows (~150-380 GeV for lepton pairs); peak needs four leptons together; our categories stop at three leptons |
| `HToAATo4L`: H -> a a -> 4 leptons | 28 | peak needs four leptons together; our categories stop at three leptons; the new particle is lighter than the start of our scanned windows (~150-380 GeV for lepton pairs) Most a masses are 1-50 GeV (below our windows); the 4-lepton mass needs a 4-lepton histogram. |
| `SUSY_prompt_other`: SUSY simplified models (charginos/neutralinos) | 27 | dark matter / invisible particles: the signature is missing energy, not a peak |
| `Wprime_lep`: W' -> W Z (all leptonic) or t b (leptonic) | 23 | decay includes neutrinos (invisible), so there is no sharp mass peak in our visible-object masses |
| `Zprime_low`: Light Z' -> mu mu (1-90 GeV) | 22 | the new particle is lighter than the start of our scanned windows (~150-380 GeV for lepton pairs) Clean and visible, but 1-90 GeV, far below our mu+mu windows (from ~380 GeV, and masses < 110 GeV are cut). |
| `LFV_H_emu`: Lepton-flavour-violating H -> e mu (110-160 GeV) | 21 | the new particle is lighter than the start of our scanned windows (~150-380 GeV for lepton pairs) Fully visible and narrow, but 110-160 GeV is below the scanned part of our e+mu windows (from 230 GeV). |
| `Misc_jets`: Other exotica (Suu -> jets, toponium-like eta_t, b-hadron decays, RPV chargino/neutralino and stop to many jets, stealth SUSY, generic q g -> DY+q / W+q) | 18 | no electron or muon in the decay: every one of our 286 histograms needs at least one e or mu; decay includes neutrinos (invisible), so there is no sharp mass peak in our visible-object masses; too many objects for our at-most-4-object categories, or a multi-step decay with no single clean mass; decays through top quarks (neutrinos, many objects), so no clean peak in our masses |

## 5. Caveats

1. **"In window" is necessary, not sufficient.** The LQ → bμ test found 500 and 700 GeV but not ≥ 1 TeV, although
   1.0-1.4 TeV are inside the scanned window. Near a window's upper end the data (and the background estimate) run
   out, and BumpNet sees few bins after the peak (interpretation from the 15-16 Dec results).
2. **No cross sections on the records.** Production rates are stated only qualitatively (strong / electroweak /
   contact interaction). The cross sections used for an injection must come from elsewhere (McM, the generator, or
   theory papers), as for the LQ test. Most samples are LO.
3. **Our categories hold at most three leptons and at most four objects.** Signals with four leptons (H⁺⁺H⁻⁻,
   H → aa → 4ℓ, H → ZZ → 4ℓ) or many jets land in our histograms only partly.
4. **Peak assignment uses the leading / sub-leading objects** (index 0 or 1). When a signal has two leptons of which
   only one belongs to the resonance (single LQ, heavy N, ℓ*), the peak is split between combinations.
5. **Merged (boosted) bosons** are not reconstructed: a hadronic W/Z/H above ~1 TeV appears as one standard jet with
   part of its energy outside, so its peak is broadened and shifted (UNVERIFIED size).
6. **Displaced decays:** the RPV stops at 0.1-1 mm are graded POSSIBLE on the assumption that our loose lepton IDs do
   not cut on the impact parameter; not checked on simulation.
7. **Grades are judgements** from the cards and the dataset names plus standard physics; only decays and widths of the
   GOOD/POSSIBLE families were checked in the cards (40 records). POOR families were graded from the names.
8. **Campaign:** every record is `RunIISummer20UL16NanoAODv9` (postVFP), the same as our background MC and our data
   (Run2016G+H). No APV (preVFP) NanoAODv9 sample is in the catalogue.
9. No CMS exclusion limits were considered (to be done separately): some candidates (e.g. low-mass leptoquarks) are
   already excluded by CMS; that does not stop them from being useful as test signals.

## 6. Files

In git (`studies/bsm_sample_survey_20261217/`):
- `REPORT.md` (this file), `bsm_samples.csv` (one row per BSM record), `bsm_families.csv` (one row per family),
  `scope_counts.json` (counts by category and scope), `hist286_windows.csv` (our 286 scanned histograms and windows);
- `fetch_catalogue.py` (catalogue download), `fetch_cards.py` (cards of chosen records), `classify.py` (families,
  grades, window check), `make_hist_windows.py` (window table from the 15 Dec predictions).

Not in git (local, large): `~/Research/bsm_survey_raw_20261217/`: `pages.jsonl` (raw slimmed catalogue pages, 25 MB),
`nanoaodsim_all_slim.jsonl` (one line per record), `cards/<record>/` (the 40 card sets), download logs.

Reproduce: `python fetch_catalogue.py OUTDIR` → `python make_hist_windows.py search_predictions.npz hist286.json
hist286_windows.csv` → `python classify.py OUTDIR/nanoaodsim_all_slim.jsonl hist286.json .` ;
cards: `python fetch_cards.py OUTDIR/cards <record ids>`.

## 7. Next step

Run the injection test on the three new leptoquark samples (b e, s μ, d e pair) at 500 and 700 GeV, exactly as for
LQ → b μ: download those few NanoAOD files (per mass point 50,000 events in 1-8 files, 0.13-0.17 GB; VERIFIED BY READING the records, e.g. 42267, 42281, 42879, 42895, 42639, 42655), process them with the same code, inject into the
real-data histograms, and see whether BumpNet finds them. This needs Matan's go-ahead (cluster use and file
downloads), and cross sections for the injection (from McM or the generator, as for the μ test).
