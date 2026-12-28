"""Background in the signal box, predicted from the two neighbouring windows (28 Dec 2026). numpy only.

One function serves both directions. x = the mass that is cut on, y = the other mass.
  test A: x = parent, y = daughter;   test B: x = daughter, y = parent.
A cut on x fixes the scale of y, so the neighbours are compared in the RATIO y/x, not in y.
  F_k(s)  : cumulative distribution of s = y/x of the events in neighbour k (below, above); F = (F_1 + F_2)/2
  p(x_i)  : probability, from F, that a background event with this x_i has y inside the y-window: F(hi/x_i) - F(lo/x_i)
  expected in the box = sum over the events of the x-window with y OUTSIDE the y-window of p(x_i) / (1 - p(x_i))
i.e. the averaged shape, normalised to the outside events. The box events themselves never enter.
Statistical uncertainty: Poisson of the outside events, plus the finite neighbours (Beta posterior with +1/2 terms, so
that a neighbour with zero events in the window still gets an uncertainty). A disagreement of the two neighbours is
reported separately, not included. Weighted events (simulation) use effective numbers of events.
"""
import math

import numpy as np


class Shape:
    def __init__(self, s, w):
        o = np.argsort(s)
        self.s, self.c = s[o], np.concatenate([[0], np.cumsum(w[o])]) / w.sum()
        self.neff = w.sum() ** 2 / (w ** 2).sum()

    def cdf(self, v):
        return self.c[np.searchsorted(self.s, v, side="left")]


def _inside(v, win):
    return (v >= win[0]) & (v < win[1])


def estimate(x, y, w, xwin, xnb, ywin, edges=None):
    sel = _inside(x, xwin)
    box = sel & _inside(y, ywin)
    out = sel & ~box
    X, W = x[out], w[out]
    shapes = [Shape((y / x)[m], w[m]) if (m := _inside(x, nb)).any() else None for nb in xnb]
    good = [s for s in shapes if s is not None]
    res = {"observed": float(w[box].sum()), "observed_unc": float(math.sqrt((w[box] ** 2).sum())),
           "n_window": float(w[sel].sum()), "n_neighbours": [float(w[_inside(x, nb)].sum()) for nb in xnb],
           "expected": float("nan"), "expected_unc": float("nan"), "each": [None, None], "each_unc": [None, None],
           "disagreement_sigma": None}
    if not good or not len(X):
        return res

    def pred(group):
        ps = [s.cdf(ywin[1] / X) - s.cdf(ywin[0] / X) for s in group]
        p = np.clip(np.mean(ps, axis=0), 0, 0.99)
        e = float((W * p / (1 - p)).sum())
        pbar = float((W * p).sum() / W.sum())
        varp = 0.0
        for s, pk in zip(group, ps):
            k = float((W * pk).sum() / W.sum()) * s.neff
            a, b = k + 0.5, s.neff - k + 0.5
            varp += a * b / ((a + b) ** 2 * (a + b + 1)) / len(group) ** 2
        shape = W.sum() / (1 - pbar) ** 2 * math.sqrt(varp)
        return e, math.sqrt(((W * p / (1 - p)) ** 2).sum() + shape ** 2), shape, p

    e, s, _, p = pred(good)
    res["expected"], res["expected_unc"] = e, s
    if len(good) == 2:
        (e1, s1, h1, _), (e2, s2, h2, _) = pred(good[:1]), pred(good[1:])
        res["each"], res["each_unc"] = [e1, e2], [s1, s2]
        res["disagreement_sigma"] = abs(e1 - e2) / math.hypot(h1, h2)
    if edges is not None:       # the predicted y spectrum, for the plots
        W2 = W / (1 - p)
        cum = np.array([sum((W2 * g.cdf(ed / X)).sum() for g in good) / len(good) for ed in edges])
        res["curve"] = np.diff(cum)
    return res


def significance(obs, exp, unc):
    """(observed - expected) / sqrt(expected + uncertainty^2)."""
    v = exp + unc ** 2
    return (obs - exp) / math.sqrt(v) if v > 0 else float("nan")
