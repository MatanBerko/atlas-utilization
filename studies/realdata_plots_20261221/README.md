# All-histogram plots of the 15 Dec 2026 real-data BumpNet scan (21 Dec 2026)

Plotting only: no new BumpNet run. Reads the saved output of scan job 5808427
(`/storage/agrp/berkom/realdata_search_20261215/run_5808427/search_predictions.npz`, copied read-only to the Mac,
SHA-256 `1306fa73…`, the same as in `../realdata_search_20261215/results/output_sha256_job5808427.txt`).

    python plot_all_histograms.py search_predictions.npz ../realdata_search_20261215/results/per_histogram.csv OUT.pdf

(conda env `hep`: numpy, matplotlib 3.11; about 15 s.)

**Output** (not in git): `~/Desktop/BumpNet_CMS2016_realdata_all_histograms_2026-12-21.pdf`, 3.6 MB, vector graphics,
293 pages = 1 cover + 6 contents + 286 histograms. SHA-256 `8ed42c8e…`.

**Each histogram page**
- top, log y: data (black, √N error bars) and the summed SM MC used in the scan (blue), with the scan's window and 10 GeV binning;
- bottom: BumpNet's predicted local Z of the data (orange), dotted line at 5;
- grey: the first 10% of bins (floor(0.1 n)), which the scan did not use; dashed line: 20% (bin floor(0.2 n)), for reference only;
- top right: max Z over the scanned bins and its position (the definition of `analyze_search.py`).

Order: by final state (number of electrons, muons, jets, b-jets), then by number of objects in the mass, then by object.

**Checks (VERIFIED BY RUNNING, 21 Dec 2026)**
- histogram pages = 286 = histograms in the scan (also: 286 "max Z =" labels found in the PDF's text; 293 pages in all);
- max Z and its position recomputed from the npz equal `per_histogram.csv` (`data_maxZ`, 3 decimals; `data_pos_GeV`)
  for all 286: **0 mismatches**;
- largest 4.684 (`e0m0 1ex_1mx_0jx_0bx`, 145 GeV), second 4.036 (`e1b0 2ex_0mx_1jx_1bx`, 665 GeV); 0 above 5;
- pages 1, 2, 8, 150, 159, 247 and 293 rendered and read by eye.
