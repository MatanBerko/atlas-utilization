CMS leptoquark signal samples (LQ -> b mu), histograms for BumpNet
Built 12 Dec 2026 for Maryna. Code: github.com/MatanBerko/atlas-utilization, branch
feature/lq-signals-20261212, folder studies/lq_signals_20261212/.

WHAT IS IN THIS FOLDER
- 14 ROOT files: 7 samples x 2 versions ("standard" and "nopeakcut", see below), one file per
  sample and version, e.g. CMS_2016GH_LQToBMu_M-700_pair_signal_standard_2026-12-12.root
- CMS_2016GH_LQToBMu_signals_table_2026-12-12.csv: the per-sample numbers (also below)
- 2 PNGs: the muon + b-jet mass of each sample, one picture per version
- SHA256SUMS.txt: checksums (check with: shasum -a 256 -c SHA256SUMS.txt)

THE SAMPLES (CERN Open Data, CMS 2016 simulation, RunIISummer20UL16NanoAODv9, plain variants only)
Full names: /LQToBMu_M-<mass>_<pair|single>_TuneCP2_13TeV-madgraph-pythia8/
            RunIISummer20UL16NanoAODv9-106X_mcRun2_asymptotic_v17-v1/NANOAODSIM
Each record has 1 file with 50,000 events. All 50,000 were read in every sample.

  sample                  record   events   selected   selected   mu+b peak bin   events with a
                                                       fraction   (GeV)           mu+b mass*
  LQToBMu_M-500_pair      42411    50,000   48,356     96.7 %      490-500        90.7 %
  LQToBMu_M-700_pair      42425    50,000   48,431     96.9 %      680-690        90.5 %
  LQToBMu_M-1000_pair     42293    50,000   48,486     97.0 %      980-990        89.3 %
  LQToBMu_M-1300_pair     42311    50,000   48,394     96.8 %     1280-1290       88.0 %
  LQToBMu_M-1500_pair     42319    50,000   48,288     96.6 %     1470-1480       86.7 %
  LQToBMu_M-1600_single   42331    50,000   48,591     97.2 %     1580-1590       77.3 %
  LQToBMu_M-2000_single   42347    50,000   48,551     97.1 %     1950-1960       74.6 %
  * weighted fraction of the selected events that have a leading-muon + leading-b-jet mass
    (all final-state categories together, nopeakcut version).

  Sums of weights (w = genWeight x L1PreFiringWeight_Nom):
  sample                  sum genWeight   sum w, all events   sum w, selected
  LQToBMu_M-500_pair       66,546.9        63,661.3            61,565.8
  LQToBMu_M-700_pair        8,429.59        8,050.43            7,796.19
  LQToBMu_M-1000_pair         723.794         691.092             670.136
  LQToBMu_M-1300_pair          94.2295         89.9665             87.0725
  LQToBMu_M-1500_pair          28.1944         26.9450             26.0191
  LQToBMu_M-1600_single        16.3292         15.6010             15.1594
  LQToBMu_M-2000_single         2.70900         2.58437             2.50908
  Full precision is in the CSV. No genWeight is negative. Within a sample genWeight varies by
  about 5 %, but between samples its size differs by a factor of up to ~25,000 (see WEIGHTS).

  Generator cross section: not printed in the record metadata or in the files, so none is
  given here.

SELECTION: THE SAME AS THE BACKGROUND MC DELIVERY (29 Nov 2026)
Exactly the CMS MC chain of the delivered background MC (same code, commit 6de9d3e):
the same object selection, b-tagging, overlap removal, multiplicity rule (at most 4 objects),
MC trigger emulation (an event is selected if it passes any of the five dataset acceptances:
DoubleMuon, SingleMuon, DoubleEG, MuonEG, SingleElectron), Z-peak cut (110 GeV, dilepton
channels), 10 TeV upper mass cap, 10 GeV bins and the same histogram names as the data and
background files. "Selected" in the table above = passes that five-flag trigger emulation.

WEIGHTS: NO NORMALISATION
Each entry is filled with genWeight x L1PreFiringWeight_Nom only. No cross section, no
luminosity and no sum-of-weights scaling is applied. To normalise a sample yourself, multiply
its histograms by  sigma x luminosity / (sum genWeight)  with sum genWeight from the table.
Because genWeight is very different in size between the samples, the raw histogram heights of
different samples must not be compared with each other before such a normalisation.

DIFFERENCES FROM THE BACKGROUND SETTINGS (as requested)
- min_events_per_fs = 1: no final state is removed for having few events.
- exclude_outliers = false: the main part and the tail of each spectrum are in ONE histogram
  per name (the background files contain only the main part).
- Histograms are not cropped: every histogram covers 0-10,000 GeV in 1,000 bins of 10 GeV.
  They are TH1D with exact errors (sqrt of the sum of squared weights).
- Each file contains only the histograms this sample fills (159-186 per file), not the full
  list of the background files.

THE TWO VERSIONS
- standard: the background chain exactly, including peak removal (masses below the highest
  bin of each histogram are removed).
- nopeakcut: identical except that peak removal is NOT applied. The Z-peak cut and the 10 TeV
  cap stay.
Why two: in a signal-only sample the highest bin is the signal itself, so peak removal cuts
away its lower half (see the "standard" PNG). Peak removal removes 35-46 % of the total weight
of each sample. Both versions have the same histogram names, and wherever "standard" is
filled the two are identical bin by bin.

CHECKS (all passed)
- Events read = events in the record (50,000) for every sample; sum genWeight from the file
  equals the file's own Runs-tree total.
- No NaN or infinite values, no negative contents or variances, empty under/overflow bins.
- nopeakcut >= standard in every bin, and equal wherever standard is filled.
- The main part of the standard version equals the background builder's own output for these
  samples (run unchanged on them; to 3e-15 relative), and a second independent run of the
  selection gave identical results.
- The muon + b-jet mass peaks within 50 GeV of the nominal LQ mass in every sample.
