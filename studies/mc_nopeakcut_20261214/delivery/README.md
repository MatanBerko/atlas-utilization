# CMS histograms for BumpNet: delivery of 14 Dec 2026

This delivery adds one thing: the **background MC without peak removal ("nopeakcut")**, in `MC_nopeakcut/`.

It complements **CMS_delivary_13_Dec**, which stays valid and unchanged.

The data, the standard MC, `BumpNet/` and `LQ_signals/` are not repeated here. Take them from CMS_delivary_13_Dec.

- `MC_nopeakcut/`: the summed Standard Model background and `per_sample/` with one file per process (77 files).
  What it is and the check results are in `MC_nopeakcut/README.txt`.
- `SHA256SUMS.txt`: checksums of every file in this folder. To check, run this inside the folder:
  `shasum -a 256 -c SHA256SUMS.txt` (every line should say OK).
