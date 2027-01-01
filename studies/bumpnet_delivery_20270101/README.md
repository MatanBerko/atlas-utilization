# BumpNet delivery, 1 January 2027: data, MC, LQ on MC, Ariel's package, check against Maryna

- Definitions fixed before the network was run: `DEFINITIONS.md` (commit 41eabc3). Results: `deliveries/README_delivery.md`, `deliveries/README_for_Ariel.md`, `4_check_against_Maryna/README.md`.
- Delivery folders and zips: `~/Research/CMS_deliveries/BumpNet_CMS2016_{delivery,for_Ariel,check_against_Maryna}_2027-01-01`. Arrays: `~/Research/delivery_raw_20270101/`, cluster `/storage/agrp/berkom/bumpnet/work/delivery_20270101/results/job_6018715/`.
- Steps: `scripts/choose_top10.py` (no network) → `scripts/job.sh` (job 6018715; 6018713 stopped at once because the data reader needs the ROOT environment) → `scripts/make_deliveries.py`, `make_readmes.py` → `check_numbers.py`, `check_zips_readme.py` (outputs in `results/`). `scripts/why_bumpnet_differs.py` ran on the login node.
- `SHA256SUMS.txt` is the list of the files as they were when the job ran; the plotting scripts were changed afterwards.
- `highest_Z/`: the plots of the highest-Z folders. At 700 and 1000 GeV no histogram shown reached 5, so the highest one is here instead.
- No training; signals only on smoothed MC; BumpNet's code, both networks and all inputs unchanged (checked by checksum before and after the job).
