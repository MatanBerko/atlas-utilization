# BumpNet on CMS 2016, for Ariel (1 January 2027)

One folder per final state. Each mass has up to four plots: data, smoothed MC, MC + LQ 500 GeV, MC + LQ 700 GeV (16.4 fb⁻¹, 10 GeV bins).

- **The LQ decays only to a muon and a b-quark. It is injected into MC, never into data.**
- **This package replaces the December ones, where the LQ was injected into data.**
- MC and MC + LQ: 100 pseudo-experiments per histogram. The plot shows the one closest to the median. Top right: median, 16–84% range, and how many of the 100 reach 5σ. For LQ, Z is the highest within 2 bins of the expected peak.
- Z is local. Data: DATA network; MC: MC network (both numbered 152430741).

**Results** (all numbers in `results.csv`)
- Data: no bump of 5σ. Highest: Z = 3.74 at 195 GeV, mumu_bb, m(μ2, b2).
- LQ 500 GeV: 5σ in all 100 pseudo-experiments in 6 histograms: mumu_bb m(μ1, b1); mumu_bb m(μ1, b2); mumu_bb m(μ2, b1); mumu_bj m(μ1, b); mumu_bj m(μ2, b); mumu_bj m(μ2, j).
- LQ 700 GeV: at best 54 of 100 (mumu_bb, m(μ1, b1)). Its peak lies at the end of the mumu_bb curves, so part of the signal is cut off.
- mumu_jj and mumu_b: LQ not found.
- ee_bb: the simulation gives no LQ events, so only data and MC are shown. emu_bb: only about 2 (500 GeV) and 0.3 (700 GeV) events are expected, too few to see.
- BumpNet underestimates wide bumps like the LQ. Every requested histogram has an accepted smooth curve.
