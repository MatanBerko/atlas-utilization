"""Toy test: ratio y/x independent of x -> the estimate must be unbiased, with pulls of width ~1."""
import numpy as np
import background as B
rng = np.random.default_rng(1)
for ntot, sig in ((40000, 0), (3000, 0), (40000, 60)):
    pulls, exps, boxes = [], [], []
    for _ in range(400):
        x = 300 * (1 - rng.random(ntot)) ** (-1 / 3.0)
        y = x * rng.beta(6, 2, ntot)
        x = np.append(x, rng.normal(1105, 30, sig)); y = np.append(y, rng.normal(855, 30, sig))
        for a, b, wa, nb, wb in ((x, y, (1000, 1200), ((800, 1000), (1200, 1400)), (770, 940)),
                                 (y, x, (770, 940), ((600, 770), (940, 1110)), (1000, 1200))):
            r = B.estimate(a, b, np.ones(len(a)), wa, nb, wb)
            pulls.append(B.significance(r["observed"], r["expected"], r["expected_unc"])); exps.append(r["expected"]); boxes.append(r["observed"])
    for t in (0, 1):
        p = np.array(pulls[t::2]); print(f"N={ntot} signal={sig} test {'AB'[t]}: observed {np.mean(boxes[t::2]):.1f} expected {np.mean(exps[t::2]):.1f}, significance mean {p.mean():+.2f} width {p.std():.2f}")
