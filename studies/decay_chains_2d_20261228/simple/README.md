# Decay-chain test in real CMS 2016 data (simple version, 28 December 2026)

**Question.** Could two bumps in our data be one decay chain, a heavy parent decaying to a lighter daughter? If so, the
events in the parent bump should also pile up at the daughter mass.

**Selection.** Keep only events with the parent mass within ±10% of its bump (pair 1: 1000-1200 GeV), then look at the
daughter mass and count the events within ±10% of its bump.

**Expected background.** It comes from the data: the parent-mass ranges just below and just above the selected one.
Their distribution of daughter mass / parent mass is averaged and scaled to the selected events outside the
daughter window.

| pair | parent mass selected (GeV) | daughter window (GeV) | observed | expected | significance |
|---|---|---|---|---|---|
| 1 | m(mu, j, b1) 1000-1200 | m(j, b1) 770-940 | 783 | 840 ± 35 | -1.3 |
| 2a | m(e, mu, j, b) 1580-1930 | m(e, j, b) 1110-1360 | 16 | 9.0 ± 3.1 | +1.6 |
| 2b | m(e, j, b) 1110-1360 | m(e, j) 830-1020 | 31 | 29.5 ± 5.8 | +0.2 |
| 2c | m(e, mu, j, b) 1580-1930 | m(e, j) 830-1020 | 5 | 14.7 ± 5.1 | -1.5 |
| 3a | m(e, j2, b) 1660-2030 | m(e, b) 700-850 | 18 | 21.3 ± 4.6 | -0.5 |
| 3b | m(e, j, b1) 1700-2070 | m(e, b1) 700-850 | 28 | 19.3 ± 4.2 | +1.4 |
| 4a | m(e, j1, j2, b) 2340-2850 | m(e, j2, b) 1660-2030 | 83 | 89.4 ± 10.3 | -0.5 |
| 4b | m(e, j2, b) 1660-2030 | m(e, b) 1310-1600 | 71 | 78.7 ± 10.0 | -0.6 |
| 4c | m(e, j1, j2, b) 2340-2850 | m(e, b) 1310-1600 | 30 | 32.0 ± 5.6 | -0.3 |
| 5 | m(e, j1, j2, j3) 2380-2910 | m(e, j2) 1320-1610 | 140 | 146 ± 13 | -0.3 |

**Conclusion.** No pair shows a blob: the observed numbers agree with the expected background. The opposite direction
(select the daughter, look at the parent) was also checked and also showed no blob.

**Keep in mind**
- The selection itself makes a hump in the daughter mass. The same hump is in the background line, so only data
  clearly above the line would count.
- Significance is in standard deviations and is local. Ten pairs were tested, chosen because they already looked high.

**Files.** `pair_X_2D.png`: the two masses against each other, with the windows (box) and the expected crossing point.
`pair_X_selection.png`: the daughter mass after the selection. `results.csv`: the numbers. A number after an object is
its momentum rank (b1 = highest-momentum b-jet), given when there is more than one.
