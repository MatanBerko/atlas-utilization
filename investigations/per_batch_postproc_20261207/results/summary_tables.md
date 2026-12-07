# Result tables (VERIFIED BY RUNNING, synthetic shards, 7 Dec 2026)

Columns: total content of the merged histogram (events for data, sum of weights for MC),
first and last non-empty bin edge in GeV. `a` = single job (reference).

## data_me10_excl0

Parallel repeats identical to each other: True; parallel identical to sequential: True.

| histogram | a: total | a: start | a: end | 20 jobs sequential (b): total / start / end | 20 jobs parallel (b): total / start / end | PROTOTYPE: B1 fixed only: total / start / end | PROTOTYPE: O1 two-pass: total / start / end |
|---|---|---|---|---|---|---|---|
| 8/batch e0e1 | 116 | 730 | 5750 | 95 / 580 / 5750 | 95 / 580 / 5750 | 26 / 580 / 5750 | identical |
| only batch 13 e0e1j0 | 115 | 300 | 990 | 230 / 300 / 990 | 230 / 300 / 990 | identical | identical |
| 8/batch e0e2 | 148 | 420 | 6390 | 98 / 690 / 6390 | 98 / 690 / 6390 | 40 / 420 / 6390 | identical |
| 15/batch e0j0j1j2 | 207 | 700 | 6050 | 211 / 470 / 6050 | 211 / 470 / 6050 | 102 / 470 / 6050 | identical |
| e-mu e0m0 | 11323 | 90 | 650 | 17602 / 80 / 650 | 17602 / 80 / 650 | 10835 / 80 / 650 | identical |
| e-mu-jet e0m0j0 | 11348 | 90 | 570 | 18073 / 70 / 570 | 18073 / 70 / 570 | 10981 / 70 / 570 | identical |
| two peaks j0j1 | 3923 | 500 | 700 | 7070 / 300 / 700 | 7070 / 300 / 700 | 4907 / 300 / 700 | identical |
| gap above peak m0j0 | 17362 | 170 | 950 | 24906 / 170 / 950 | 24906 / 170 / 950 | 15713 / 170 / 950 | identical |
| total 95 m0j0j1 | 58 | 360 | 990 | 51 / 360 / 990 | 51 / 360 / 990 | 22 / 370 / 990 | identical |
| Z dimuon m0m1 | 5708 | 110 | 2330 | 8756 / 110 / 2330 | 8756 / 110 / 2330 | 5604 / 110 / 2330 | identical |
| only batch 7 (60 ev) m0m1m2 | 37 | 330 | 780 | identical | identical | identical | identical |

## data_me10_excl1

Parallel repeats identical to each other: True; parallel identical to sequential: True.

| histogram | a: total | a: start | a: end | 20 jobs sequential (b): total / start / end | 20 jobs parallel (b): total / start / end | PROTOTYPE: B1 fixed only: total / start / end | PROTOTYPE: O1 two-pass: total / start / end |
|---|---|---|---|---|---|---|---|
| 8/batch e0e1 | 116 | 730 | 5750 | 95 / 580 / 5750 | 95 / 580 / 5750 | 26 / 580 / 5750 | identical |
| only batch 13 e0e1j0 | 103 | 300 | 590 | 206 / 300 / 590 | 206 / 300 / 590 | identical | identical |
| 8/batch e0e2 | 10 | 420 | 470 | 98 / 690 / 6390 | 98 / 690 / 6390 | 40 / 420 / 6390 | identical |
| 15/batch e0j0j1j2 | 37 | 700 | 820 | 124 / 470 / 6050 | 124 / 470 / 6050 | 102 / 470 / 6050 | identical |
| e-mu e0m0 | 11317 | 90 | 530 | 17437 / 80 / 530 | 17437 / 80 / 530 | 10672 / 80 / 390 | identical |
| e-mu-jet e0m0j0 | 11345 | 90 | 510 | 17902 / 70 / 500 | 17902 / 70 / 500 | 10787 / 70 / 380 | identical |
| two peaks j0j1 | 3923 | 500 | 700 | 5775 / 300 / 700 | 5775 / 300 / 700 | 3581 / 300 / 700 | identical |
| gap above peak m0j0 | 16388 | 170 | 400 | 23330 / 170 / 400 | 23330 / 170 / 400 | 14665 / 170 / 400 | identical |
| total 95 m0j0j1 | 52 | 360 | 630 | 27 / 360 / 990 | 27 / 360 / 990 | 22 / 370 / 990 | identical |
| Z dimuon m0m1 | 5660 | 110 | 570 | 8379 / 110 / 500 | 8379 / 110 / 500 | 5251 / 110 / 400 | identical |
| only batch 7 (60 ev) m0m1m2 | 7 | 330 | 350 | identical | identical | identical | identical |

## data_me100_excl0

Parallel repeats identical to each other: True; parallel identical to sequential: True.

| histogram | a: total | a: start | a: end | 20 jobs sequential (b): total / start / end | 20 jobs parallel (b): total / start / end | PROTOTYPE: B1 fixed only: total / start / end | PROTOTYPE: O1 two-pass: total / start / end | parallel, injected 10 s lock (jobs 1-4 failed): total / start / end | parallel, injected 15 s lock (jobs 1-14 failed): total / start / end |
|---|---|---|---|---|---|---|---|---|---|
| 8/batch e0e1 | 116 | 730 | 5750 | 95 / 580 / 5750 | 95 / 580 / 5750 | 26 / 580 / 5750 | identical | 16 / 1370 / 5750 | 6 / 1430 / 5670 |
| only batch 13 e0e1j0 | 115 | 300 | 990 | 230 / 300 / 990 | 230 / 300 / 990 | identical | identical | identical | MISSING |
| 8/batch e0e2 | 148 | 420 | 6390 | 98 / 690 / 6390 | 98 / 690 / 6390 | 40 / 420 / 6390 | identical | 23 / 1060 / 6390 | 11 / 1060 / 2770 |
| 15/batch e0j0j1j2 | 207 | 700 | 6050 | 211 / 470 / 6050 | 211 / 470 / 6050 | 102 / 470 / 6050 | identical | 81 / 470 / 6050 | 33 / 630 / 4840 |
| e-mu e0m0 | 11323 | 90 | 650 | 17602 / 80 / 650 | 17602 / 80 / 650 | 10835 / 80 / 650 | identical | 8633 / 80 / 650 | 3178 / 80 / 650 |
| e-mu-jet e0m0j0 | 11348 | 90 | 570 | 18073 / 70 / 570 | 18073 / 70 / 570 | 10981 / 70 / 570 | identical | 9001 / 70 / 570 | 3269 / 80 / 570 |
| two peaks j0j1 | 3923 | 500 | 700 | 7070 / 300 / 700 | 7070 / 300 / 700 | 4907 / 300 / 700 | identical | 4119 / 300 / 700 | 1574 / 300 / 700 |
| gap above peak m0j0 | 17362 | 170 | 950 | 24906 / 170 / 950 | 24906 / 170 / 950 | 15713 / 170 / 950 | identical | 12668 / 170 / 950 | 4766 / 170 / 950 |
| Z dimuon m0m1 | 5708 | 110 | 2330 | 8756 / 110 / 2330 | 8756 / 110 / 2330 | 5604 / 110 / 2330 | identical | 4483 / 110 / 2330 | 1673 / 110 / 2090 |

## data_me100_excl1

Parallel repeats identical to each other: True; parallel identical to sequential: True.

| histogram | a: total | a: start | a: end | 20 jobs sequential (b): total / start / end | 20 jobs parallel (b): total / start / end | PROTOTYPE: B1 fixed only: total / start / end | PROTOTYPE: O1 two-pass: total / start / end | parallel, injected 10 s lock (jobs 1-4 failed): total / start / end | parallel, injected 15 s lock (jobs 1-14 failed): total / start / end |
|---|---|---|---|---|---|---|---|---|---|
| 8/batch e0e1 | 116 | 730 | 5750 | 95 / 580 / 5750 | 95 / 580 / 5750 | 26 / 580 / 5750 | identical | 16 / 1370 / 5750 | 6 / 1430 / 5670 |
| only batch 13 e0e1j0 | 103 | 300 | 590 | 206 / 300 / 590 | 206 / 300 / 590 | identical | identical | identical | MISSING |
| 8/batch e0e2 | 10 | 420 | 470 | 98 / 690 / 6390 | 98 / 690 / 6390 | 40 / 420 / 6390 | identical | 23 / 1060 / 6390 | 11 / 1060 / 2770 |
| 15/batch e0j0j1j2 | 37 | 700 | 820 | 124 / 470 / 6050 | 124 / 470 / 6050 | 102 / 470 / 6050 | identical | 81 / 470 / 6050 | 33 / 630 / 4840 |
| e-mu e0m0 | 11317 | 90 | 530 | 17437 / 80 / 530 | 17437 / 80 / 530 | 10672 / 80 / 390 | identical | 8487 / 80 / 380 | 3128 / 80 / 370 |
| e-mu-jet e0m0j0 | 11345 | 90 | 510 | 17902 / 70 / 500 | 17902 / 70 / 500 | 10787 / 70 / 380 | identical | 8873 / 70 / 380 | 3234 / 80 / 380 |
| two peaks j0j1 | 3923 | 500 | 700 | 5775 / 300 / 700 | 5775 / 300 / 700 | 3581 / 300 / 700 | identical | 2824 / 300 / 700 | 1033 / 300 / 620 |
| gap above peak m0j0 | 16388 | 170 | 400 | 23330 / 170 / 400 | 23330 / 170 / 400 | 14665 / 170 / 400 | identical | 11828 / 170 / 400 | 4458 / 170 / 400 |
| Z dimuon m0m1 | 5660 | 110 | 570 | 8379 / 110 / 500 | 8379 / 110 / 500 | 5251 / 110 / 400 | identical | 4204 / 110 / 400 | 1567 / 110 / 370 |

## mc_me10_excl0

Parallel repeats identical to each other: False; parallel identical to sequential: False.

| histogram | a: total | a: start | a: end | 20 jobs sequential (b): total / start / end | 20 jobs parallel (b): total / start / end | PROTOTYPE: B1 fixed only: total / start / end | PROTOTYPE: O1 two-pass: total / start / end |
|---|---|---|---|---|---|---|---|
| 8/batch e0e1 | 1.536 | 730 | 5750 | 2.031 / 420 / 5750 | 2.031 / 420 / 5750 | 1.207 / 420 / 5750 | 1.536 / 730 / 5750 (max rel diff 1.2e-16) |
| only batch 13 e0e1j0 | 1.778 | 300 | 990 | 3.556 / 300 / 990 | 3.556 / 300 / 990 | 1.778 / 300 / 990 (max rel diff 2.1e-16) | identical |
| 8/batch e0e2 | 2.127 | 420 | 6390 | 2.034 / 120 / 6390 | 2.034 / 120 / 6390 | 1.258 / 120 / 6390 | 2.127 / 420 / 6390 (max rel diff 1.8e-16) |
| 15/batch e0j0j1j2 | 3.676 | 540 | 6050 | 4.512 / 320 / 6050 | 4.512 / 320 / 6050 | 2.546 / 320 / 6050 | 3.676 / 540 / 6050 (max rel diff 2.4e-16) |
| e-mu e0m0 | 170 | 90 | 650 | 236.5 / 70 / 650 | 236.5 / 70 / 650 | 163.3 / 60 / 650 | 170 / 90 / 650 (max rel diff 1.7e-15) |
| e-mu-jet e0m0j0 | 191.4 | 80 | 570 | 275.6 / 70 / 570 | 275.6 / 70 / 570 | 169.3 / 70 / 570 | 191.4 / 80 / 570 (max rel diff 1.4e-15) |
| two peaks j0j1 | 61.27 | 500 | 700 | 117.2 / 300 / 700 | 117.2 / 300 / 700 | 83.23 / 300 / 700 | 61.27 / 500 / 700 (max rel diff 1.5e-15) |
| gap above peak m0j0 | 263.6 | 170 | 950 | 379.6 / 170 / 950 | 379.6 / 170 / 950 | 240.1 / 170 / 950 | 263.6 / 170 / 950 (max rel diff 8.6e-16) |
| total 95 m0j0j1 | 0.579 | 430 | 990 | 1.458 / 250 / 990 | 1.458 / 250 / 990 | 1.026 / 250 / 990 | 0.579 / 430 / 990 (max rel diff 2.2e-16) |
| Z dimuon m0m1 | 86.48 | 110 | 2330 | 130 / 110 / 2330 | 130 / 110 / 2330 | 82.15 / 110 / 2330 | 86.48 / 110 / 2330 (max rel diff 1.6e-15) |
| only batch 7 (60 ev) m0m1m2 | 0.7853 | 270 | 780 | identical | identical | identical | 0.7853 / 270 / 780 (max rel diff 0.0e+00) |

## mc_me10_excl1

Parallel repeats identical to each other: False; parallel identical to sequential: False.

| histogram | a: total | a: start | a: end | 20 jobs sequential (b): total / start / end | 20 jobs parallel (b): total / start / end | PROTOTYPE: B1 fixed only: total / start / end | PROTOTYPE: O1 two-pass: total / start / end |
|---|---|---|---|---|---|---|---|
| 8/batch e0e1 | 1.536 | 730 | 5750 | 2.031 / 420 / 5750 | 2.031 / 420 / 5750 | 1.207 / 420 / 5750 | 1.536 / 730 / 5750 (max rel diff 1.2e-16) |
| only batch 13 e0e1j0 | 1.622 | 300 | 590 | 3.245 / 300 / 590 | 3.245 / 300 / 590 | 1.622 / 300 / 590 (max rel diff 2.1e-16) | identical |
| 8/batch e0e2 | 0.1957 | 420 | 470 | 2.034 / 120 / 6390 | 2.034 / 120 / 6390 | 1.258 / 120 / 6390 | 0.1957 / 420 / 470 (max rel diff 1.8e-16) |
| 15/batch e0j0j1j2 | 0.4611 | 540 | 650 | 4.302 / 320 / 6050 | 4.302 / 320 / 6050 | 2.336 / 320 / 6050 | 0.4611 / 540 / 650 (max rel diff 1.7e-16) |
| e-mu e0m0 | 170 | 90 | 530 | 233.9 / 70 / 530 | 233.9 / 70 / 530 | 160.7 / 60 / 390 | 170 / 90 / 530 (max rel diff 1.7e-15) |
| e-mu-jet e0m0j0 | 191.4 | 80 | 510 | 273 / 70 / 500 | 273 / 70 / 500 | 166.2 / 70 / 380 | 191.4 / 80 / 510 (max rel diff 1.4e-15) |
| two peaks j0j1 | 61.27 | 500 | 700 | 100.1 / 300 / 700 | 100.1 / 300 / 700 | 65.53 / 300 / 700 | 61.27 / 500 / 700 (max rel diff 1.5e-15) |
| gap above peak m0j0 | 248.8 | 170 | 400 | 355.8 / 170 / 400 | 355.8 / 170 / 400 | 224.3 / 170 / 400 | 248.8 / 170 / 400 (max rel diff 8.6e-16) |
| total 95 m0j0j1 | 0.4654 | 430 | 630 | 1.121 / 250 / 990 | 1.121 / 250 / 990 | 1.026 / 250 / 990 | 0.4654 / 430 / 630 (max rel diff 2.2e-16) |
| Z dimuon m0m1 | 85.85 | 110 | 570 | 124.3 / 110 / 500 | 124.3 / 110 / 500 | 76.75 / 110 / 400 | 85.85 / 110 / 570 (max rel diff 1.6e-15) |
| only batch 7 (60 ev) m0m1m2 | 0.2726 | 270 | 350 | identical | identical | identical | 0.2726 / 270 / 350 (max rel diff 0.0e+00) |

## mc_me100_excl0

Parallel repeats identical to each other: False; parallel identical to sequential: False.

| histogram | a: total | a: start | a: end | 20 jobs sequential (b): total / start / end | 20 jobs parallel (b): total / start / end | PROTOTYPE: B1 fixed only: total / start / end | PROTOTYPE: O1 two-pass: total / start / end |
|---|---|---|---|---|---|---|---|
| 8/batch e0e1 | 1.536 | 730 | 5750 | 2.031 / 420 / 5750 | 2.031 / 420 / 5750 | 1.207 / 420 / 5750 | 1.536 / 730 / 5750 (max rel diff 1.2e-16) |
| only batch 13 e0e1j0 | 1.778 | 300 | 990 | 3.556 / 300 / 990 | 3.556 / 300 / 990 | identical | 1.778 / 300 / 990 (max rel diff 2.1e-16) |
| 8/batch e0e2 | 2.127 | 420 | 6390 | 2.034 / 120 / 6390 | 2.034 / 120 / 6390 | 1.258 / 120 / 6390 | 2.127 / 420 / 6390 (max rel diff 1.4e-16) |
| 15/batch e0j0j1j2 | 3.676 | 540 | 6050 | 4.512 / 320 / 6050 | 4.512 / 320 / 6050 | 2.546 / 320 / 6050 | 3.676 / 540 / 6050 (max rel diff 1.8e-16) |
| e-mu e0m0 | 170 | 90 | 650 | 236.5 / 70 / 650 | 236.5 / 70 / 650 | 163.3 / 60 / 650 | 170 / 90 / 650 (max rel diff 1.5e-15) |
| e-mu-jet e0m0j0 | 191.4 | 80 | 570 | 275.6 / 70 / 570 | 275.6 / 70 / 570 | 169.3 / 70 / 570 | 191.4 / 80 / 570 (max rel diff 1.5e-15) |
| two peaks j0j1 | 61.27 | 500 | 700 | 117.2 / 300 / 700 | 117.2 / 300 / 700 | 83.23 / 300 / 700 | 61.27 / 500 / 700 (max rel diff 1.2e-15) |
| gap above peak m0j0 | 263.6 | 170 | 950 | 379.6 / 170 / 950 | 379.6 / 170 / 950 | 240.1 / 170 / 950 | 263.6 / 170 / 950 (max rel diff 1.3e-15) |
| Z dimuon m0m1 | 86.48 | 110 | 2330 | 130 / 110 / 2330 | 130 / 110 / 2330 | 82.15 / 110 / 2330 | 86.48 / 110 / 2330 (max rel diff 1.2e-15) |

## mc_me100_excl1

Parallel repeats identical to each other: False; parallel identical to sequential: False.

| histogram | a: total | a: start | a: end | 20 jobs sequential (b): total / start / end | 20 jobs parallel (b): total / start / end | PROTOTYPE: B1 fixed only: total / start / end | PROTOTYPE: O1 two-pass: total / start / end |
|---|---|---|---|---|---|---|---|
| 8/batch e0e1 | 1.536 | 730 | 5750 | 2.031 / 420 / 5750 | 2.031 / 420 / 5750 | 1.207 / 420 / 5750 | 1.536 / 730 / 5750 (max rel diff 1.2e-16) |
| only batch 13 e0e1j0 | 1.622 | 300 | 590 | 3.245 / 300 / 590 | 3.245 / 300 / 590 | identical | 1.622 / 300 / 590 (max rel diff 2.1e-16) |
| 8/batch e0e2 | 0.1957 | 420 | 470 | 2.034 / 120 / 6390 | 2.034 / 120 / 6390 | 1.258 / 120 / 6390 | identical |
| 15/batch e0j0j1j2 | 0.4611 | 540 | 650 | 4.302 / 320 / 6050 | 4.302 / 320 / 6050 | 2.336 / 320 / 6050 | 0.4611 / 540 / 650 (max rel diff 1.8e-16) |
| e-mu e0m0 | 170 | 90 | 530 | 233.9 / 70 / 530 | 233.9 / 70 / 530 | 160.7 / 60 / 390 | 170 / 90 / 530 (max rel diff 1.5e-15) |
| e-mu-jet e0m0j0 | 191.4 | 80 | 510 | 273 / 70 / 500 | 273 / 70 / 500 | 166.2 / 70 / 380 | 191.4 / 80 / 510 (max rel diff 1.5e-15) |
| two peaks j0j1 | 61.27 | 500 | 700 | 100.1 / 300 / 700 | 100.1 / 300 / 700 | 65.53 / 300 / 700 | 61.27 / 500 / 700 (max rel diff 1.2e-15) |
| gap above peak m0j0 | 248.8 | 170 | 400 | 355.8 / 170 / 400 | 355.8 / 170 / 400 | 224.3 / 170 / 400 | 248.8 / 170 / 400 (max rel diff 1.3e-15) |
| Z dimuon m0m1 | 85.85 | 110 | 570 | 124.3 / 110 / 500 | 124.3 / 110 / 500 | 76.75 / 110 / 400 | 85.85 / 110 / 570 (max rel diff 1.2e-15) |

## stress_me100_excl0

Parallel repeats identical to each other: True; parallel identical to sequential: None.

| histogram | a: total | a: start | a: end | 20 jobs parallel (b): total / start / end |
|---|---|---|---|---|
| 8/batch e0e1 | 116 | 730 | 5750 | 95 / 580 / 5750 |
| only batch 13 e0e1j0 | 115 | 300 | 990 | 230 / 300 / 990 |
| 8/batch e0e2 | 148 | 420 | 6390 | 98 / 690 / 6390 |
| 15/batch e0j0j1j2 | 207 | 700 | 6050 | 211 / 470 / 6050 |
| e-mu e0m0 | 11323 | 90 | 650 | 17602 / 80 / 650 |
| e-mu-jet e0m0j0 | 11348 | 90 | 570 | 18073 / 70 / 570 |
| two peaks j0j1 | 3923 | 500 | 700 | 7070 / 300 / 700 |
| gap above peak m0j0 | 17362 | 170 | 950 | 24906 / 170 / 950 |
| Z dimuon m0m1 | 5708 | 110 | 2330 | 8756 / 110 / 2330 |

## stress_me100_excl1

Parallel repeats identical to each other: True; parallel identical to sequential: None.

| histogram | a: total | a: start | a: end | 20 jobs parallel (b): total / start / end |
|---|---|---|---|---|
| 8/batch e0e1 | 116 | 730 | 5750 | 95 / 580 / 5750 |
| only batch 13 e0e1j0 | 103 | 300 | 590 | 206 / 300 / 590 |
| 8/batch e0e2 | 10 | 420 | 470 | 98 / 690 / 6390 |
| 15/batch e0j0j1j2 | 37 | 700 | 820 | 124 / 470 / 6050 |
| e-mu e0m0 | 11317 | 90 | 530 | 17437 / 80 / 530 |
| e-mu-jet e0m0j0 | 11345 | 90 | 510 | 17902 / 70 / 500 |
| two peaks j0j1 | 3923 | 500 | 700 | 5775 / 300 / 700 |
| gap above peak m0j0 | 16388 | 170 | 400 | 23330 / 170 / 400 |
| Z dimuon m0m1 | 5660 | 110 | 570 | 8379 / 110 / 500 |

