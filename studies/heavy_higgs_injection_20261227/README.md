# Can BumpNet find a heavy Higgs boson in real CMS data? (27 December 2026)

**The particle.** Some theories predict heavier relatives of the Higgs boson. One of them, called A, can decay into two
muons. Adding up the two muons then gives one narrow peak at the mass of A. We tested masses of 500 and 800 GeV.

**What we did.** We took the real CMS 2016 data (16.4 fb⁻¹), added simulated A → μμ events, and asked BumpNet to find the
peak. We scanned the signal size N from 0 to 300 events, with 100 random tries for each N. The main histogram is the
two-muon mass in events with 2 muons and no jets. "Found" means BumpNet's Z is above 5 within ±20 GeV of the peak.

## Main numbers

| | 500 GeV | 800 GeV |
|---|---|---|
| **Events needed to find it in half of the tries** | **about 87** | **about 68** |
| Events needed to find it in 90% of the tries | about 112 | about 93 |
| Width of the peak (holds 68% of the events) | 29 GeV (3 bins) | 52 GeV (5 bins) |
| Share of all produced A bosons that reach the main histogram | 31% | 29% |
| A bosons produced in total, for the 50% point | about 280 | about 230 |
| The same as a production rate (cross section × branching ratio) | 0.017 pb | 0.014 pb |

- **No false alarms in the main histogram.** BumpNet never went above 5 away from the particle, for any N. With no signal
  added (N = 0) it found nothing, and it gave exactly the same values as on the data alone.
- **The position is right.** Once the particle is found, BumpNet's peak is typically within 10 GeV of the expected one.
- **Events with 2 muons and 1 jet** also show the particle. Half of the tries succeed at N = 128 (500 GeV) and N = 64
  (800 GeV), where N still counts the events in the main histogram. Both histograms show it at the same mass in 88% of the
  tries at N = 150 (500 GeV) and 98% at N = 100 (800 GeV).
- ±50 GeV instead of ±20 GeV gives the same answers.

## Limits

- **This is not a prediction.** We chose the signal size. The real production rate of this particle is very small.
- One theory setting only (tan β = 10), and one trained network.
- Z is local: it does not account for the many places where BumpNet looks.
- The simulated samples are small: 4,600 events each, about 1,400 of them in the main histogram.
- There is only one real data set. The 100 tries vary the signal, not the data, so a chance dip or rise in the data near
  500 or 800 GeV shifts these numbers. The 50% and 90% points are read off between the scanned values of N.

## Files

- `1_fraction_found.png`: how often the particle is found, against N (the main result).
- `2_median_Z.png`: BumpNet's typical Z against N.
- `3_example_500GeV.png`, `3_example_800GeV.png`: one typical try for each mass, at N = 75.
- `4_signal_peaks.png`: the simulated signal alone, with its width.
- `results.csv`: all numbers, one row per mass, histogram and N.
