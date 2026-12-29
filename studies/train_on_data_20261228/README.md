# Training BumpNet on CMS data, stage 1: smooth the data and measure what the smoothing keeps (29 Dec 2026)

No training and no generation of training samples. Results: `REPORT.md` (written after the run).
**The definitions below were committed before any Step 3 result existed** (see the git history of this file).

## Inputs (all read-only)

| | |
|---|---|
| Data | `atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root`, 313 histograms, SHA-256 `372f325b...` = the input of the 26 Dec delivery |
| MC (Step 0 only) | `bumpnet/work/full_20261214/run/rebinned/NOSYS/rebinned.root`, 331 histograms, SHA-256 `d6839fbe...` |
| 14 Dec shapes (Step 0, comparison) | `bumpnet/work/full_20261214/run/smoothed/NOSYS` (282 accepted) |
| Smoothing | BumpNet's own `smooth_histogram()` through `scripts/smooth_robust_seeded.py`, raw cuts 25 / 100 / 1.0 / 10, R seeded per histogram |

`scripts/smooth_robust_seeded.py` is a copy of the 14 Dec driver with one change: the R seed comes from the part of the
name before `@@` (names with `@@ctrl` use the full name). Real histograms have no `@@`, so their seeds are unchanged.
Before use, 10 MC histograms are smoothed again and compared with the 14 Dec result.

## Spike procedure

- **The code's rule** (`utilities/data_loading.py`, `find_heavy_weight_bumps`), called by `load_ATLAS(..., MC=True)`.
  Neighbours = the up to 3 bins on each side that have positive content; at least 2 are needed.
- **Leftover count:** bins with content > 5 x the mean content of those neighbours; separately, those whose mean is > 1 event.
- **"As described by Maryna"**: the same condition on contents (> 5 x the neighbours' mean). It is only counted, never applied.
- `smooth.py` always uses `MC=True` for ROOT files, so the data is smoothed with `MC=True` too.

## Step 3: definitions (fixed before the run)

**Curves.** All accepted data curves are ordered by their total number of events and cut into 40 consecutive groups of
(nearly) equal size; one curve is drawn at random from each. "Low statistics" = the 20 lowest groups, "high" = the 20
highest. Each curve, on its accepted range, is the true background B. Seed for everything random: **20261228**.

**Signals.** Gaussian, sigma 1 bin (10 GeV) or 3 bins (30 GeV), shape from BumpNet's `Workspace.asimov`.
- *Position:* a random bin with index from ceil(0.2 n) to n - 7 (so that +-2 sigma of the wide signal fits), plus a random
  offset within the bin (+-0.5 bin). One position per curve, the same for its four signal versions.
- *Strength:* the maximum over the scan of BumpNet's true Z (likelihood ratio, **1-bin Gaussian hypothesis**, unfluctuated
  B + S) is 3 or 5. The same 1-bin hypothesis is used for the 3-bin signal, because that is BumpNet's Z. A wide signal
  therefore holds more events, and its Z with a matching 3-bin hypothesis is higher; that value is recorded too.

**Histograms.** Per curve: b = Poisson(B) once; s = Poisson(S) for each of the four signals; the versions are b, b + s
(4 times) = 200 histograms. Written without stored errors, as in the data file, so the errors are sqrt(N).
All versions of a curve use the same R seed. Bins and cuts are treated exactly as for the data.
In addition **40 control histograms**: b again, with a different R seed. They measure the smoothing's own random noise.

**Kept fraction** = (curve of b + s - curve of b, summed over the window) / (s summed over the window).
Window = bins whose centre is within 2 sigma of the signal's position. 0 = the bump is removed, 1 = fully kept.
Not computed, and counted separately, when: either smoothing fails; the window is not fully inside both curves; s is 0 in the window.

**Reported** per Z and width: median, 16-84% range, failed fits, spike-procedure changes; the same for low and high statistics.

**Too noisy to use**
- *One histogram:* noise = |curve of control - curve of b| in the window / (s in the window) > 0.25, or fewer than 5
  signal events in the window. The median is given with and without these.
- *A median:* fewer than 20 values, or a bootstrap (2,000 draws) 68% half-width above 0.15.

## Step 2

For each of the 17 excesses: the data, the smooth curve, and (data - curve) / sqrt(curve). Also BumpNet's likelihood-ratio Z of
the data against the smooth curve, highest value within +-2 bins of the excess, next to the Z of the 26 Dec delivery.
