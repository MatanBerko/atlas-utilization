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
TABLE

**Conclusion.** No pair shows a blob: the observed numbers agree with the expected background. The opposite direction
(select the daughter, look at the parent) was also checked and also showed no blob.

**Keep in mind**
- The selection itself makes a hump in the daughter mass. The same hump is in the background line, so only data
  clearly above the line would count.
- Significance is in standard deviations and is local. Ten pairs were tested, chosen because they already looked high.

**Files.** `pair_X_2D.png`: the two masses against each other, with the windows (box) and the expected crossing point.
`pair_X_selection.png`: the daughter mass after the selection. `results.csv`: the numbers. A number after an object is
its momentum rank (b1 = highest-momentum b-jet), given when there is more than one.
