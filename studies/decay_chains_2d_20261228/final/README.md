# Mass correlations in CMS 2016 data (28 December 2026)

**Question.** Could two bumps found by BumpNet come from one decay chain, a heavy particle decaying to a lighter one? If
so, the same events fill both bumps: events in the heavier bump should also pile up at the lighter mass.

**Selection.** Keep only events with the heavier mass within ±10% of its bump (edges rounded to 10 GeV; pair 1: 1000-1200
GeV), then look at the lighter mass.

**What the plots show**
- `pair_X_2D.png`: all events of the final state, one mass against the other; the colour is the number of events per bin.
- `pair_X_selection.png`: the lighter mass of the selected events, with √N error bars.

Bin width: for pair 1, 10 GeV in the selection plot (as in the BumpNet histograms) and 20 x 20 GeV in the 2D plot. The
other pairs have fewer events and use 50 GeV.

| pair | selected mass and range (GeV) | plotted mass | BumpNet excess in the plotted mass (GeV) | events after the selection |
|---|---|---|---|---|
| 1 | m(mu1, j1, b1) 1000-1200 | m(j1, b1) | 855 | 2630 |
| 2a | m(e1, mu1, j1, b1) 1580-1930 | m(e1, j1, b1) | 1235 | 70 |
| 2b | m(e1, j1, b1) 1110-1360 | m(e1, j1) | 925 | 159 |
| 2c | m(e1, mu1, j1, b1) 1580-1930 | m(e1, j1) | 925 | 70 |
| 3a | m(e1, j2, b1) 1660-2030 | m(e1, b1) | 775 | 348 |
| 3b | m(e1, j1, b1) 1700-2070 | m(e1, b1) | 775 | 303 |
| 4a | m(e1, j1, j2, b1) 2340-2850 | m(e1, j2, b1) | 1845 | 569 |
| 4b | m(e1, j2, b1) 1660-2030 | m(e1, b1) | 1455 | 348 |
| 4c | m(e1, j1, j2, b1) 2340-2850 | m(e1, b1) | 1455 | 569 |
| 5 | m(e1, j1, j2, j3) 2380-2910 | m(e1, j2) | 1465 | 1615 |

**Notes**
- The selection itself shapes the plotted mass: the lighter mass cannot be larger than the selected one, so a broad hump
  below the selected range is expected without any new particle.
- No background estimate is shown. A first rough estimate from the neighbouring mass ranges showed no significant excess;
  it is not part of this delivery.
- By eye there is no clear narrow peak at the BumpNet masses and no blob in the 2D plots. Some selections leave few events.

In `results.csv`, `observed` is the number of selected events within ±10% of the lower bump mass (`counted_range_gev`).
The number after an object is its momentum rank (b1 = highest-momentum b-jet). Data: CMS Open Data 2016, runs G and H,
16.4 fb⁻¹.
