CMS histograms for BumpNet: delivery of 13 Dec 2026
===================================================

FOLDERS
- data/        CMS 2016 G+H collision data, 16.393 fb^-1, tails kept. Two files: uncropped (full grid) and
               cropped (first..last filled bin).
- MC/          77-sample Standard Model background, normalised to sigma x 16.393 fb^-1, tails kept. The summed
               background, its start-masses table, and per_sample/ with one file per process (77 files).
- BumpNet/     BumpNet input: cropped data + cropped summed MC + common-start table, made as on 2 Dec.
- LQ_signals/  7 leptoquark samples (LQ -> b mu), "nopeakcut" version, normalised to sigma x BR x 16.393 fb^-1.
               Pair production at NLO+NNLL, single production at LO. See LQ_signals/README.txt.

WHAT CHANGED SINCE THE PREVIOUS DELIVERY (folder CMS_delivary_7_Dec)
Only one thing: the high-mass tails are now kept (exclude_outliers = false). The sparse entries above the first
empty bin used to be cut off; now they stay in the same histogram. Everything else is unchanged. Details and checks
are in README_tails.txt (data, MC, BumpNet) and LQ_signals/README.txt (signals).
The LQ signals replace the unnormalised files of 12 Dec (folder CMS_LQ_signals_2026_12_12): these are the
"nopeakcut" versions, now normalised to sigma x BR x 16.393 fb^-1.

BINNING
All histograms use the same 10 GeV bins starting at 0 GeV. The uncropped data, the MC and the LQ files all cover
0-10 TeV, so they line up bin by bin. The cropped files are cut from the same grid.

ONE NOTE
A few small three-lepton data histograms have most of their content in the tail (up to 59 %, e.g. 49 of 83
events), simply because they hold very few events.

CHECKING THE FILES
In this folder run:  shasum -a 256 -c SHA256SUMS.txt   (every line should say OK)
