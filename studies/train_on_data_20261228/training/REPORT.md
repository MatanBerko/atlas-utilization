# Stage 2: training on smoothed CMS 2016 data. Status at launch (29 Dec 2026, 17:20)

Definitions: `README.md`. Final results: to be added when job 4 has ended. VERIFIED BY RUNNING unless marked otherwise.

## Before the launch
- **Smoothing repeated** (job 5961998): 283 shapes, all 283 curves bit-identical to stage 1. Split 212 training / 71 held out (`lists/`).
- **Dry run** (5962334): 87 steps; all 87 planned commands identical to 14 Dec apart from folder names, so same settings and seeds.
- **Rehearsal** at 2% size (5962335, 11 min): the whole chain except the training itself, with the small 14 Dec network in place of the new
  one. 110 functions; 65.8% of the shapes are data. 50 of 56 checks passed; the 6 failures are the seed lists, which must differ at this
  size (as on 14 Dec); the dry run shows that the full-size seeds are right. Job 4 ended with all parts OK.
- **26 Dec predictions reproduced**: 289 of 289 histograms bit-identical. The 15 Dec evaluation of the old network is reproduced exactly.
- **Control:** the stand-in network never saw data, yet its "trained minus held out" is -0.047 +- 0.023 (same bin) and -0.052 +- 0.019
  (+-2 bins). The rule for "absorption" was therefore made stricter before the training (README section 3).
- There are 198 bumps in trained and 64 in held-out histograms; of the 17 excesses, 12 are in trained and 5 in held-out ones.

## The four jobs (submitted 17:18:52 from wipp-ml2, code of commit cb6ee1e)
| Job | id | expected (ESTIMATE, from the 14 Dec times) |
|---|---|---|
| 1 samples | 5962364 | about 19:15 |
| 2 checks | 5962365 | about 19:25 |
| 3 training + prediction (1 GPU) | 5962366 | about 09:30 on 30 Dec, later if the GPU queue is full or the GPU slower |
| 4 results | 5962367 | about 30 min after job 3 |

## To collect the results
Folder `/storage/agrp/berkom/bumpnet/work/data_training_20261229/`: `logs/job1.log` ... `job4.log` (written when each job ends),
`run/checks/checks_result.txt`, `results/final_5962367/` (`evaluation/`, `scan/`, `comparison/summary.txt`, `training/`, plots tar).
If a job failed, the later ones stay on hold: find the reason first; do not train again without asking Matan.
