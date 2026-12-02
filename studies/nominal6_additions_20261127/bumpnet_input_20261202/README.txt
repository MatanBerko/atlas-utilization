CMS BumpNet input, 2 Dec 2026: cropped data + cropped summed MC + common start masses
====================================================================================

CMS 2016 Run G+H, 16.393 fb^-1. Two ROOT files and one table, ready for BumpNet:

1. CMS_Run2016GH_DoubleMuon-SingleMuon-DoubleEG-MuonEG-SingleElectron_16p393invfb_prod2026-10-25_data_bumpnet_cropped.root
   The DATA. This is exactly the cropped file of the 25 Oct 2026 data delivery
   (same bytes, sha256 08b0be76...9136). 313 histograms, TH1F, event counts.
   Its full README and the uncropped version are in the 25 Oct data folder.

2. CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc_bumpnet_cropped.root
   The SIMULATION (summed Standard Model MC, 77 samples), cut out of the summed
   MC file of the 29 Nov 2026 MC delivery
   (CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_mc.root).
   331 histograms, TH1D, weighted events normalised to 16.393 fb^-1.
   Its full README (samples, cross sections, selection, checks, what is missing:
   QCD multijet and photon processes) is in the 29 Nov MC folder.

3. CMS_Run2016GH_data-prod2026-10-25_MC-build2026-11-29_common_start_masses.csv
   One row per histogram name: where the data and the MC start and end, and
   the common start mass to use when comparing them.

Both deliveries above (25 Oct data, 29 Nov MC) are already on the drive with
their full READMEs.

HOW THE FILES ARE CROPPED
  * Every histogram was built on one fixed grid: 0-10,000 GeV in 10 GeV bins.
    Cropping keeps each histogram from its first to its last filled bin and
    drops the empty bins before and after. Internal bins (also empty ones) are
    kept unchanged. The bins keep their original edges on the 10 GeV grid that
    starts at 0, so the same mass is the same bin edge in both files (for
    example 140 GeV is a bin edge in the data and in the MC).
  * The first bin of every histogram in both files has positive content.
  * Data: a bin is filled if it has at least one event (the 25 Oct crop).
  * MC: a bin is filled if its content is not zero. The MC uses generator
    weights, some of them negative, so a few MC bins have a small negative
    content. No MC histogram starts with a negative bin, but 26 MC histograms
    end with one or a few negative bins; these are kept (nothing was thrown
    away: the bins removed by cropping all had content exactly 0).
    This is the same "filled" rule the start-mass table uses.
  * The MC keeps its per-bin statistical uncertainties: the sum of squared
    weights of every bin is stored (TH1D with Sumw2), unchanged; the bin error
    is its square root. The data bin error is sqrt(N).

HOW TO USE THE TABLE (compare data and MC bin by bin)
  * The data and the MC histogram of the same name can start at different
    masses (each was cut at its own peak, found separately in data and in MC,
    as in the ATLAS pipeline). They differ in 165 of the 313 shared names.
  * To compare a pair, cut BOTH histograms at common_start_gev (the later of
    the two starts); from there on bin i of the data and bin i of the MC
    cover the same mass range.
  * The two histograms also END at different masses: data_last_filled_gev and
    mc_last_filled_gev. The MC usually reaches further into the sparse
    high-mass tail, where its bins hold small weights (and occasionally a
    negative one).
  Columns (all masses in GeV; the first 16 are unchanged from the start-mass
  table of the 29 Nov MC delivery):
    histogram, final_state            name and final state (e, mu, jets, b-jets)
    status                            "both" (in data and MC) or "mc_only"
    data_first_filled_gev / mc_first_filled_gev   first filled bin (low edge)
    shift_mc_minus_data_gev           MC start minus data start
    common_start_gev                  the later of the two starts
    data_from_common_start, mc_from_common_start, mc_stat_error_from_common_start
                                      integrals from the common start
                                      (MC error = sqrt(sum of squared weights))
    data_over_mc_from_common_start    their ratio
    data_own_range, mc_own_range, data_over_mc_own_range   integrals over each
                                      histogram's own range and their ratio
    data_last_filled_gev / mc_last_filled_gev     last filled bin (high edge)
    data_cropped_first_edge_gev, mc_cropped_first_edge_gev   NEW: the low edge
                                      of bin 1 in each cropped file (empty if
                                      the histogram is not in that file). They
                                      equal data_first_filled_gev and
                                      mc_first_filled_gev for every histogram
                                      (checked).
  The integrals are printed with 6 significant figures.

MC-ONLY HISTOGRAMS
  18 MC histograms have no data counterpart (four-lepton final states with no
  data histogram); they are in the MC file as in the full MC delivery and
  marked "mc_only" in the table (data columns empty).

WHAT IS NOT IN THIS FOLDER
  The uncropped data (25 Oct data folder) and the full MC on the 0-10,000 GeV
  axis with one file per sample (29 Nov MC folder) remain in the earlier
  folders.

CHECKS (all passed)
  MC bin contents and uncertainties identical to the source in the kept range;
  removed bins hold 0 content; the table matches both cropped files (starts,
  ends, common start on a bin edge of both); integrals from the common start
  reproduce the table; 313 data and 331 MC histograms, 10 GeV bins
  everywhere, no NaN/inf; read back with uproot and with ROOT 6.40.
  Details: MANIFEST.md. Checksums of every file: SHA256SUMS.txt.
