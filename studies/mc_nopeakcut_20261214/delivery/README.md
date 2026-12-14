# CMS histograms for BumpNet: delivery of 14 Dec 2026

This delivery contains two things:

- `MC_nopeakcut/`: **new.** The background MC without peak removal ("nopeakcut"): the summed Standard Model
  background and `per_sample/` with one file per process (77 files). What it is and the check results are in
  `MC_nopeakcut/README.txt`.
- `LQ_signals/`: an **identical copy** of `CMS_delivary_13_Dec/LQ_signals/`. These signals are already nopeakcut and
  normalised to σ × BR × L. They are included so that signal and background for the injection studies are in one
  place. See `LQ_signals/README.txt`.

Both folders apply the same Z cut, so any mass with a same-flavour lepton pair starts at 110 GeV.

The data, the standard MC and `BumpNet/` remain in **CMS_delivary_13_Dec**, which stays valid and unchanged.

`SHA256SUMS.txt` holds the checksums of every file in this folder. To check them, run this inside the folder:
`shasum -a 256 -c SHA256SUMS.txt` (every line should say OK).
