# Mass correlations in CMS 2016 data (28 December 2026)

**Question.** Could two bumps in our data come from one decay chain, a heavy particle decaying to a lighter one? If so,
the same events fill both bumps: events in the heavier bump should also pile up at the lighter mass.

**Selection.** Keep only events with the heavier mass within ±10% of its bump (pair 1: 1000-1200 GeV), then look at the
lighter mass.

**How to read the plots**
- Dashed line: The expected background. In the events just below and just above the selected range, we measure what
  share falls at each value of lighter mass / heavier mass, average the two, and apply it to the selected events. The
  scale is set by the selected events outside the counted range.
- Bins: 50 GeV wide, wider than the 10 GeV of the original histograms because few events remain at these masses, and
  still at least three times narrower than the range in which events are counted.

| pair | selected mass and range (GeV) | plotted mass and counted range (GeV) | observed | expected | significance |
|---|---|---|---|---|---|
TABLE

Observed and expected are the numbers of events within ±10% of the lower bump mass (edges rounded to 10 GeV), fixed
before looking at the result.

**Conclusion.** No pair shows a blob: the observed numbers agree with the expected ones. The opposite direction (select
the lighter mass, look at the heavier one) was also checked and also showed no blob.

**Keep in mind**
- The selection itself makes a hump in the plotted mass. The same hump is in the dashed line, so only data clearly
  above the line would count.
- Significance is in standard deviations and is local. Ten pairs were tested, chosen because they already looked high.

**Files.** `pair_X_2D.png`: the two masses against each other. `pair_X_selection.png`: the lighter mass after the
selection. `results.csv`: the numbers. The number after an object is its momentum rank (b1 = highest-momentum b-jet).
Data: CMS Open Data 2016, runs G and H, 16.4 fb⁻¹.
