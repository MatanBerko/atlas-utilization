CMS leptoquark signal samples (LQ -> b mu), NORMALISED "nopeakcut" histograms for BumpNet
Built 13 Dec 2026 for Maryna. Code: github.com/MatanBerko/atlas-utilization, branch
feature/lq-xsec-prep-20261212, folder studies/lq_signals_20261212/normalise_20261213/.

WHAT IS IN THIS FOLDER
- 7 ROOT files, one per sample, e.g. CMS_2016GH_LQToBMu_M-700_pair_signal_nopeakcut_normalised_2026-12-13.root
- CMS_2016GH_LQToBMu_signals_normalised_table_2026-12-13.csv: the per-sample numbers (also below)
- SHA256SUMS.txt: checksums (check with: shasum -a 256 -c SHA256SUMS.txt)

WHAT WAS DONE
These are the "nopeakcut" files delivered on 12 Dec 2026 (CMS_LQ_signals_2026-12-12), with every histogram multiplied
by one number per sample:
    weight scale = sigma x BR x L / (sum genWeight),   L = 16.393 fb^-1
Bin contents are multiplied by the scale and the bin variances (Sumw2) by the scale squared. Nothing else changed:
the same histogram names, the same 1,000 bins of 10 GeV from 0 to 10,000 GeV, TH1D with exact errors, and the
same entry counts. Each bin now holds the expected number of selected events in 16.393 fb^-1.

THE SIGNAL MODEL (from the generator cards on the CERN Open Data records)
- Scalar leptoquark, the charge -4/3 member of the weak-triplet S3 (MadGraph model "NLO_LQ_S3"), generated at
  leading order with MadGraph and NNPDF3.1 LO, CMS 2016 simulation (RunIISummer20UL16NanoAODv9).
- The decay is forced to LQ -> b mu, and we take the branching fraction beta = 1 (100 % to b mu).
- Pair samples (M = 500, 700, 1000, 1300, 1500 GeV): pp -> LQ LQbar, both decaying to b mu.
- Single samples (M = 1600, 2000 GeV): pp -> LQ mu, LQ -> b mu, with coupling 1.0 to b mu as written in the card
  (the model's vertex is sqrt(2) x that number).

THE CROSS SECTIONS
Pair: NLO+NNLL, pure QCD, 13 TeV, NNPDF3.1, scale = M, from NNLL-fast-LQ v1.1 (grid_NNPDF31, exact rows, no
interpolation): C. Borschensky, B. Fuks, A. Kulesza, D. Schwartlaender, PRD 101 (2020) 115017, arXiv:2002.08971,
and JHEP 02 (2022) 157, arXiv:2108.11404.
  mass (GeV)   sigma x BR (pb)   scale uncertainty (pb)        PDF uncertainty
    500        0.51467           +0.0351 / -0.0386 (+6.8/-7.5 %)   2.1 % (0.0108 pb)
    700        0.064736          +0.00448 / -0.00428 (+6.9/-6.6 %) 2.3 % (0.0015 pb)
   1000        0.005441          +0.000392 / -0.000346 (+7.2/-6.4 %) 3.7 % (0.000203 pb)
   1300        0.00066729        +5.32e-05 / -3.63e-05 (+8.0/-5.4 %) 8.2 % (5.5e-05 pb)
   1500        0.00018348        +1.56e-05 / -1.12e-05 (+8.5/-6.1 %) 15.1 % (2.78e-05 pb)
Single: LEADING ORDER ONLY. No published cross section exists for this model and coupling, so we use the
generator's own LO value corrected for a width setting in the generator cards (set to half of the model's real
b mu width). The correction was confirmed by rerunning the generator (MadGraph 2.6.5, the cards' version): for the
mass range covered by these events, the value with the correct width agrees with the values below to within ~2 %.
With the full correct width, which also produces LQs far below their nominal mass that are NOT in these events, the
cross section would be 18-27 % higher. No uncertainty is available; treat the single-sample normalisation as
approximate (LO).
    1600       0.000163292 pb  (LO)
    2000       2.70900e-05 pb  (LO)
  Because this is LO and depends on the coupling, treat the single-sample normalisation as approximate.

PER-SAMPLE NUMBERS
  sample                  record   sigma x BR (pb)   weight scale   expected selected events in 16.393 fb^-1
  LQToBMu_M-500_pair      42411    0.51467            0.126782       7,805.47
  LQToBMu_M-700_pair      42425    0.064736           0.125892         981.478
  LQToBMu_M-1000_pair     42293    0.005441           0.123232          82.582
  LQToBMu_M-1300_pair     42311    0.00066729         0.116088          10.108
  LQToBMu_M-1500_pair     42319    0.00018348         0.106680           2.77572
  LQToBMu_M-1600_single   42331    0.000163292 (LO)   0.16393            2.48509
  LQToBMu_M-2000_single   42347    2.70900e-05 (LO)   0.16393            0.411313
"Expected selected events" = sigma x BR x L x (sum of weights of the selected events / sum genWeight), where the
event weight is genWeight x L1PreFiringWeight_Nom (the weight the histograms are filled with) and "selected" means
passing the same five-dataset trigger emulation as the background. One event can fill several histograms (one per
mass combination), so adding up all histograms in a file gives MORE than this number. The muon + b-jet mass
histograms (ROI_mass_m0b0_cat_*) summed over all categories hold 75-91 % of it.

SELECTION: THE SAME AS THE BACKGROUND MC DELIVERY
The same object selection, b-tagging, overlap removal, at-most-4-objects rule, trigger emulation, Z-peak cut
(110 GeV, dilepton channels), 10 TeV cap, 10 GeV bins and histogram names as the data and background files, with:
- min_events_per_fs = 1 (no final state removed for having few events);
- exclude_outliers = false (main part and tail in one histogram);
- NO peak removal ("nopeakcut"), so the signal peak is complete;
- no cropping (every histogram covers 0-10,000 GeV).

CHECKS (all passed, verified by running)
- Every histogram of every file equals the 12 Dec histogram times the sample's scale (contents), and times the scale
  squared (variances). Largest relative difference found: 0.
- Same histogram names (159-186 per file), same bins, same titles and entry counts as the 12 Dec files.
- No NaN or infinite values, no negative contents or variances, empty under/overflow bins.
- For each sample, the summed muon + b-jet histograms divided by the expected selected events above reproduce the
  12 Dec "events with a mu+b mass" fraction exactly. This ties the files to the yields.
- Each scale equals sigma x BR x 16,393 pb^-1 / sum genWeight to the 6 digits shown. The expected events use the
  unrounded formula, and the files differ from them by at most 4 parts in a million because of that rounding.
