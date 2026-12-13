CMS background histograms with the high-mass tails KEPT (12 Dec 2026)
=====================================================================

Requested by Maryna on 12 Dec 2026: the CMS data and MC histograms with
exclude_outliers = false.

THE ONLY CHANGE
---------------
Earlier deliveries cut each histogram at its first empty bin (after the
peak). The sparse high-mass entries beyond that bin (the "tail") were dropped.
Now the tail is KEPT, in the SAME histogram as the main part. Upstream does
the same when exclude_outliers is false.

Nothing else changed. That covers the events and selection, the de-duplication
of the 5 datasets, the multiplicity rule, >= 100 events per final state, the
Z-peak cut at 110 GeV, the 10 TeV cap, the peak removal (for the MC, the peak of
the combined spectrum of all samples, per histogram name, as on 29 Nov), the
10 GeV bins on 0-10,000 GeV, the histogram names, the MC normalisation
(sigma x 16.393 fb^-1) and the cropping rules. For all of these, the READMEs of
the earlier deliveries still apply:
  data: 25 Oct 2026 delivery  (..._prod2026-10-25_data_bumpnet_*.root)
  MC:   29 Nov 2026 delivery  (..._build2026-11-29_mc.root, 77 samples)
  BumpNet input: 2 Dec 2026 folder.
These files REPLACE them where the tails matter. The earlier files are not
changed.

No collision data or MC was processed again. The data was rebuilt from the
same 541 per-file outputs of 25 Oct, with the 25 Oct code. The MC was refilled
from the 29 Nov build's own saved intermediate files, with the 29 Nov code.
Without the tails, the refill reproduces all 78 files of 29 Nov exactly, in
every bin (checked).

FILES
-----
data/     ..._prod2026-10-25_tailskept2026-12-12_data_bumpnet_uncropped.root  313 histograms, full 0-10 TeV grid
          ..._prod2026-10-25_tailskept2026-12-12_data_bumpnet_cropped.root    the same, cropped to first..last bin > 0
MC/       CMS_Run2016GH_MC-summedSM-77samples_16p393invfb_build2026-11-29_tailskept2026-12-12_mc.root
                                       summed SM, 331 histograms (TH1D, exact sum of w^2)
          ...mc.root.start_masses.csv  start/end masses of data and MC, as on 29 Nov
          per_sample/                  77 per-process files, same names as on 29 Nov plus _tailskept2026-12-12
BumpNet/  cropped data (same file as in data/), cropped summed MC (first..last bin != 0, TH1D exact
          variances) and the common-start table, made with the 2 Dec script unchanged
SHA256SUMS.txt   check with:  shasum -a 256 -c SHA256SUMS.txt

CHECKS (all VERIFIED BY RUNNING, old = tail cut, new = tail kept)
------
a. Histogram names
   - data: 313 old, 313 new, the same names.
   - summed MC: 331 old, 331 new, the same names.
   - Per-process MC: no name removed. 6 names were ADDED in 3 files. In those
     samples, all entries of that histogram lie in the tail, so the old file had
     no histogram:
       WWJJToLNuLNu_EWK_noTop (72648):  e0m0m1 and e0m0m1m2, cat 1ex_3mx_0jx_0bx
       ZJetsToNuNu_HT-2500ToInf (74900): e0b0 cat 1ex_0mx_0jx_1bx, m0b0 cat 0ex_1mx_1jx_1bx,
                                         m0j0 cat 0ex_1mx_1jx_0bx
       ZJetsToNuNu_HT-800To1200 (74906): e0e1 cat 2ex_0mx_1jx_0bx
     The summed MC already had these names.
b. Below the old end of every histogram, every bin is bit-identical (contents
   and variances) in data, the summed MC and all 77 per-process files. Every
   old bin at or after the old end was exactly 0. So the only change is the
   tail, added after the old end. Start masses are unchanged. The common-start
   table has the same start columns as on 2 Dec in all 331 rows; only the end
   masses moved.
c. How much tail was added
   - data: 311 of 313 histograms gained a tail; +19,383 events in total,
     against 137,641,202 events in the main parts (0.014 %). The largest tails
     add 200-251 events (lepton + jets / b-jets histograms, e.g.
     j0b0 cat 0ex_1mx_1jx_1bx +251, j0j1 cat 1ex_0mx_2jx_0bx +238). In small
     3-lepton histograms the tail can be large relative to the histogram,
     e.g. e0e1e2b0 cat 3ex_0mx_0jx_1bx: +49 events = 59 % of the new total.
   - summed MC: all 331 histograms gained a tail; +709.1 weighted events in
     total, against 98,145,811 (0.0007 %). Largest: e0b0 cat 1ex_0mx_0jx_1bx
     +23.5; largest relative: e0e1 cat 3ex_1mx_0jx_0bx, 4.8 %.
   - The tails now reach up to 6.56 TeV in data and 8.1 TeV in MC (the cap is still 10 TeV).
   Per-histogram numbers: tails_data.csv, tails_mc_summed.csv,
   tails_mc_per_process.csv (in the project repository).
d. The 77 per-process files sum exactly to the summed MC (largest relative
   difference 0, contents and variances). No NaN/inf, no negative variances.
   All MC histograms are TH1D.
BumpNet folder: the 2 Dec checks all pass. Cropping removed only bins equal to
   exactly 0. The cropped data equals the uncropped window. Integrals from the
   common start agree to 4e-16. 10 GeV bins; the first bin is positive
   everywhere. ROOT 6.40.04 reads the files.

Still as before: QCD multijet and photon processes are not in the MC.
