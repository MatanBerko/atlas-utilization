"""README.md of the delivery folder; every number is taken from the run output and the delivery's own INDEX files.

    python make_readme.py OUTDIR JOBID
"""
import csv
import sys
from collections import Counter

OUT, JOB = sys.argv[1:3]
ix = list(csv.DictReader(open(f'{OUT}/INDEX.csv')))
ns = list(csv.DictReader(open(f'{OUT}/data/not_scanned.csv')))
z = [float(r['max_Z']) for r in ix]
N, n3, n4, n5 = len(ix), *(sum(x >= t for x in z) for t in (3, 4, 5))
top = ix[:n3]
nfs = len({r['final_state'] for r in ix})
why = '; '.join(f'{c}: {r}' for r, c in Counter(r['reason'] for r in ns).most_common())
table = '\n'.join(f"| {r['rank']} | {float(r['max_Z']):.2f} | {r['position_GeV']} GeV | {r['final_state']} | "
                  f"{r['mass'][8:]} |" for r in top)
res5 = ('No histogram reaches 5, the level at which BumpNet would flag a bump.' if n5 == 0 else
        f'{n5} histogram(s) reach 5, the level at which BumpNet flags a bump.')
open(f'{OUT}/README.md', 'w').write(f"""# BumpNet on real CMS 2016 data ({N} mass histograms)

**What is shown.** One plot per histogram. Each histogram uses collisions with a fixed number of electrons, muons, jets
and b-jets (jets and b-jets are counted separately), and shows the combined mass of some of those objects in 10 GeV
bins. Top: the data, with √N error bars. Bottom: BumpNet's Z in each bin, which says how strongly a bump at that mass
stands out above a smooth background. The dotted line is Z = 5. The circle marks the highest Z; any other separate
peak with Z of 3 or more is circled too.

**Dataset.** CMS Open Data, proton-proton collisions of 2016, runs G and H, 16.4 fb⁻¹. The Z boson and the low-mass
resonances were removed from these histograms beforehand.

**Network.** BumpNet (arXiv:2501.05603), our training of 14 December 2026 (network 152430741, epoch 498), run on the
data on 26 December 2026 (cluster job {JOB}).

**Window.** Each histogram runs from its first bin to its last bin with more than 1 event. The window comes from the
data alone; simulation was not used in this run or in these plots. {len(ns)} of the {N + len(ns)} histograms fail
BumpNet's minimum requirements and were not scanned ({why}); see `data/not_scanned.csv`.

**The first 20% is not scanned.** BumpNet is unreliable at the start of a falling spectrum and gives false alarms
there. The first 20% of the bins of each histogram is therefore shaded grey and ignored. The data points are still
shown; the maximum Z is taken from the rest.

**Z is local.** It describes one bin in one histogram. It does not account for having looked at many bins in {N}
histograms, and a search this wide is expected to produce some high values by chance.

## Results

Highest Z of 3 or more: {n3} histograms. 4 or more: {n4}. 5 or more: {n5}. {res5}

| # | max Z | at | final state | mass of |
|---|---|---|---|---|
{table}

These plots are collected in `highest_local_excesses/`. The name means "largest fluctuations to look at". It does
**not** mean evidence of a signal. Several of them can come from the same collisions, because one final state gives
several mass histograms.

## Limits

- One network, no ensemble, so the network's own variation is not measured.
- BumpNet underestimates wide bumps.

## Files

- `all_histograms/`: all {N} plots, one subfolder for each of the {nfs} final states. `2e_0mu_1j_1b` = 2 electrons,
  0 muons, 1 jet, 1 b-jet; `mass_e2_b1` = mass of electron 2 and b-jet 1 (1 = highest momentum).
- `highest_local_excesses/`: copies of the {n3} plots above, named by rank and Z, with their own `INDEX.csv`.
- `INDEX.csv`, `INDEX.md`: all {N} histograms, highest Z first.
- `data/bumpnet_values_per_bin.csv`: data count and BumpNet's Z for every bin (`excluded` = in the first 20%).
- `data/not_scanned.csv`: the {len(ns)} histograms that were not scanned, and why.

This folder replaces `BumpNet_CMS2016_realdata_all_histograms_2026-12-21`. In that version, 101 histograms were missing
1 to 5 good bins at the start and 3 histograms were missing altogether.
""")
print('README written:', N, n3, n4, n5)
