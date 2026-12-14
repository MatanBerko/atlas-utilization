CMS background MC, "nopeakcut" version (14 Dec 2026)
====================================================

WHAT IT IS
The 77-sample Standard Model background MC of CMS_delivary_13_Dec/MC, rebuilt WITHOUT the left-side peak removal.
- CMS_Run2016GH_MC-summedSM-77samples_..._nopeakcut2026-12-14_mc.root   the summed background (331 histograms)
- per_sample/   one file per process (77 files)
File names and histogram names are the 13 Dec ones, with "_nopeakcut2026-12-14" added before "_mc.root".

THE ONE DIFFERENCE FROM CMS_delivary_13_Dec/MC
No peak removal. In the 13 Dec files each histogram keeps only the masses at or above its highest bin (the "start
mass", found on the summed spectrum). Here nothing below that peak is removed. This is the same "nopeakcut" setting
as the LQ signals (CMS_delivary_13_Dec/LQ_signals).

EVERYTHING ELSE IS IDENTICAL TO 13 DEC
- Same events, same event selection, same weights: sigma x L at 16.393 fb^-1.
- Same Z cut: a mass that contains a same-flavour lepton pair (ee or mumu) is kept only from 110 GeV upwards. This
  includes the four-lepton histograms, so the Z region stays empty there; the Higgs region (125 GeV) is present.
- Same 10 TeV cap, and the same rules on the minimum number of events.
- Tails kept in the same histogram (exclude_outliers = false), as on 13 Dec.
- Uncropped: 0-10 TeV in 10 GeV bins starting at 0 GeV. This is the same grid as the LQ signals and the 13 Dec files,
  so everything lines up bin by bin. TH1D with exact sum of w^2 errors.
How it was made: only the last stage (histogram filling) was rerun, from the same intermediate files as the 13 Dec
MC. No new production.

CHECK RESULTS (all run on the files, all passed)
 1. Same code with peak removal switched ON: all 78 files reproduce the 13 Dec files exactly (every bin, error and
    statistic of all 21,849 histograms). The files differ only in their write date and internal file ID.
 2. Every bin at or above the 13 Dec start mass is identical to 13 Dec, in all 21,849 histograms. Only bins below it
    differ (and the 13 Dec files are empty there).
 3. The 77 per-process files add up to the summed file exactly (difference 0).
 4. Summed file: the same 331 histogram names as 13 Dec, none added or missing. Per-process files: 220 names added in
    44 files, none missing. Each added name is a process whose entries all lie below the start mass, so on 13 Dec it
    had nothing left after the peak removal.
 5. Content added below the old start, as a fraction of the 13 Dec content of the same summed histogram:
    median 35 %, 90 % of histograms below 58 %; 25 histograms gain nothing; largest e0b0 (2e 1mu 1b) +126 %.
 6. No NaN or infinite values, no negative errors. Bins with negative content (from negative-weight MC events):
    summed file 4,790 (13 Dec: 4,768); all 78 files 60,235 (13 Dec: 58,050).

The 10 largest relative additions (summed file):
  histogram                 13 Dec start   added
  e0b0     2e 1mu 0j 1b         140 GeV     126 %
  m0m1     2e 2mu               180 GeV      99 %
  e0m0m1   1e 3mu               230 GeV      87 %
  e0m0m1m2 1e 3mu               280 GeV      86 %
  e1m0     2e 1mu 0j 1b          80 GeV      85 %
  e1m1     2e 2mu                70 GeV      84 %
  e0b1     1e 0j 2b             100 GeV      84 %
  m1b0     2mu 0j 2b            100 GeV      80 %
  e0m0b0   2e 1mu 0j 1b         220 GeV      79 %
  e0b1     1e 1j 2b             100 GeV      77 %
