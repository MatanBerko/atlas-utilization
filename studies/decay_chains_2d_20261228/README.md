# Decay-chain test in CMS 2016 data (28 December 2026)

**Question.** Could two bumps of the real-data scan be one decay chain: a heavy parent decaying to an object plus a
lighter daughter? In a real chain the same events fill both bumps, so a plot of one mass against the other shows a blob.

**Answer.** No. None of the 10 pairs shows a blob. The largest excess is pair 2a: 16 events seen, 9 to 10 expected,
about 1.5 standard deviations, which is not notable among 10 pairs.

| pair | parent -> daughter (GeV) | events in box | expected, A | expected, B | difference A / B | significance A / B | run G: seen (exp. A / B) | run H: seen (exp. A / B) | simulation | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | m(mu1,j1,b1) 1105 -> m(j1,b1) 855 | 783 | 840 ± 34.5 | 929 ± 37.7 (!) | -57.4 / -146.3 | -1.3 / -3.0 | 341 (400 / 447) | 442 (441 / 483) | 859 ± 19.6 | no blob |
| 2a | m(e1,mu1,j1,b1) 1755 -> m(e1,j1,b1) 1235 | 16 | 9.0 ± 3.1 | 10.1 ± 2.5 (!) | +7.0 / +5.9 | +1.6 / +1.4 | 7 (3.9 / 4.2) | 9 (5.0 / 5.9) | 12.4 ± 0.7 | no blob |
| 2b | m(e1,j1,b1) 1235 -> m(e1,j1) 925 | 31 | 29.5 ± 5.8 | 32.9 ± 6.7 (!) | +1.5 / -1.9 | +0.2 / -0.2 | 12 (12.7 / 15.1) | 19 (16.6 / 17.8) | 36.6 ± 2.2 | no blob |
| 2c | m(e1,mu1,j1,b1) 1755 -> m(e1,j1) 925 | 5 | 14.7 ± 5.1 | 12.9 ± 3.5 | -9.7 / -7.9 | -1.5 / -1.6 | 1 (9.6 / 6.0) | 4 (6.4 / 6.5) | 10.4 ± 0.6 | no blob |
| 3a | m(e1,j2,b1) 1845 -> m(e1,b1) 775 | 18 | 21.3 ± 4.6 | 20.4 ± 3.5 | -3.3 / -2.4 | -0.5 / -0.4 | 11 (9.1 / 10.1) | 7 (12.3 / 10.3) | 10.1 ± 4.3 | no blob |
| 3b | m(e1,j1,b1) 1885 -> m(e1,b1) 775 | 28 | 19.3 ± 4.2 | 24.0 ± 4.2 | +8.7 / +4.0 | +1.4 / +0.6 | 11 (9.3 / 9.9) | 17 (10.1 / 13.9) | 16.8 ± 2.4 | no blob |
| 4a | m(e1,j1,j2,b1) 2595 -> m(e1,j2,b1) 1845 | 83 | 89.4 ± 10.3 | 95.2 ± 11.5 | -6.4 / -12.2 | -0.5 / -0.8 | 45 (37.7 / 34.2) | 38 (52.2 / 64.4) | 62.5 ± 10.8 | no blob |
| 4b | m(e1,j2,b1) 1845 -> m(e1,b1) 1455 | 71 | 78.7 ± 10.0 | 75.2 ± 9.9 (!) | -7.7 / -4.2 | -0.6 / -0.3 | 35 (29.3 / 32.7) | 36 (51.5 / 42.0) | 26.8 ± 9.7 | no blob |
| 4c | m(e1,j1,j2,b1) 2595 -> m(e1,b1) 1455 | 30 | 32.0 ± 5.6 | 37.0 ± 5.7 | -2.0 / -7.0 | -0.3 / -0.8 | 11 (15.9 / 18.0) | 19 (16.1 / 19.2) | 14.4 ± 6.7 | no blob |
| 5 | m(e1,j1,j2,j3) 2645 -> m(e1,j2) 1465 | 140 | 146 ± 12.9 | 146 ± 13.2 | -6.1 / -5.8 | -0.3 / -0.3 | 62 (64.0 / 75.3) | 78 (81.7 / 71.0) | 58.6 ± 14.0 | no blob |

"(!)" = the two neighbouring windows disagree with each other by more than 2 standard deviations, so that estimate is
less reliable than its error says. mu1, e1, j1, b1 = highest-momentum muon, electron, jet, b-jet; j2 = second jet.

**How to read it.** The box is each mass ±10% (parent of pair 1: 1000-1200 GeV). Test A cuts on the parent mass and
looks at the daughter mass; test B does the reverse. A cut on one mass always makes a hump in the other, so a hump alone
means nothing. The expected number comes from the windows just below and above the cut: their distribution of
daughter mass / parent mass is averaged and scaled to the events outside the box. Significance = difference /
sqrt(expected + uncertainty^2). "Blob" required 3 or more in both tests; windows and rule were fixed before looking.

**Please keep in mind**
- 10 pairs were tested, and they were chosen because they already looked high. The significances are local: they do not
  account for either fact. The pairs also share events (2a-2c, 4a-4c).
- Pair 1, test B shows a shortage of 3 standard deviations. It most likely comes from the method: the two neighbours
  disagree strongly (5 standard deviations), so this estimate is unreliable. Test A, where they agree better, gives -1.3.
- "No blob" is not "no particle". A blob had to add roughly 12 to 145 events, depending on the pair, to be called.
- The simulation lacks multijet background, so its totals are unreliable in the electron final states.

**Files.** `candidate_1` to `candidate_5`: for each pair, `pair_X_2D.png` (data and simulation, 50 GeV bins, box and
crossing point marked) and `pair_X_tests_A_B.png`. `results.csv`: all numbers, including each neighbour alone and the
same method applied to the simulation. `events_in_boxes.csv`: every data event in each box with both masses. Run, lumi block and
event number are filled for 543 of 1205 rows; they are not stored in our intermediate files and were matched to the
16 December excess list. For the others, the run period and CMS file are given.

**Data.** CMS Open Data 2016, runs G and H, 16.4 fb-1; same selection and duplicate removal as the delivered histograms.
