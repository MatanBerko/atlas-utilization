"""COMBINED 2D map (18 Dec 2026): one point per event, the pairing with the most similar masses.

For every event with 2 muons, 0 electrons and two jet objects (the pipeline's 4-object rule leaves exactly one of
{b0,b1}, {b0,j0}, {j0,j1}; call them A, B in that order) there are two valid pairings:
    P1: (mu0, A) & (mu1, B)        P2: (mu0, B) & (mu1, A)
The one with the smaller |m(mu0, .) - m(mu1, .)| is chosen (the standard LQ pair-search choice); a tie
(equal differences) goes to P1. The event is filled ONCE at x = m(mu0, chosen), y = m(mu1, chosen).
Same cuts as everywhere else: event union on the acceptance bits, 10 TeV cap on the two chosen masses.
Per-event alignment of the four mass arrays is CHECKED (identical chunk lengths and acc / l1pf / genw / weight
siblings for m0A, m1B, m0B, m1A), never assumed.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

import lq2d_core as C

CATEGORY_OBJECTS = {"0e_2m_0j_2b": ("b0", "b1"), "0e_2m_1j_1b": ("b0", "j0"), "0e_2m_2j_0b": ("j0", "j1")}


class CombinedAccumulator:
    def __init__(self, e: np.ndarray):
        self.e = e
        n = len(e) - 1
        self.h = {k: np.zeros((n, n)) for k in ("w", "w2", "n")}
        # the same map split by category (2 b-jets / 1 b + 1 light / 2 light); their sum is self.h
        self.h_cat = {fs: {k: np.zeros((n, n)) for k in ("w", "w2", "n")} for fs in CATEGORY_OBJECTS}
        self.per_cat = defaultdict(lambda: {"sum_w_union": 0.0, "sum_w_filled": 0.0, "n_union": 0, "n_P1": 0, "n_P2": 0})
        self.stats = defaultdict(float)

    def add_shard(self, chunks: dict, weight_suffix: str = "_mcw") -> None:
        by_base = defaultdict(dict)
        for sig, parts in chunks.items():
            m = C.SIG_RE.match(sig)
            if not m:
                raise ValueError(f"unexpected signature {sig}")
            by_base[(m["base"], m["fs"])][(m["im"], m["sib"] or "")] = parts
        for (base, fs), d in sorted(by_base.items()):
            if fs not in CATEGORY_OBJECTS:
                continue
            A, B = CATEGORY_OBJECTS[fs]
            ims = ["m0" + A, "m1" + B, "m0" + B, "m1" + A]
            for im in ims:
                if (im, "") not in d:
                    raise ValueError(f"{base}: {im} missing in {fs}")
            lens = [[len(c) for c in d[(im, "")]] for im in ims]
            if any(l != lens[0] for l in lens):
                raise ValueError(f"{base}: chunk lengths differ {lens}")
            for s in C.SIBS_CHECKED:
                if s == "_mcw" and weight_suffix != "_mcw":
                    continue
                ref = np.concatenate(d[(ims[0], s)])
                for im in ims[1:]:
                    if not np.array_equal(ref, np.concatenate(d[(im, s)])):
                        raise ValueError(f"{base}: sibling {s} differs between {ims[0]} and {im}: NOT ALIGNED")
            self.stats["n_signatures_checked"] += 1
            cat = lambda im: np.concatenate([np.asarray(c, dtype=np.float64) for c in d[(im, "")]])
            m0A, m1B, m0B, m1A = (cat(im) for im in ims)
            w = np.concatenate([np.asarray(c, dtype=np.float64) for c in d[(ims[0], weight_suffix)]])
            acc = np.concatenate([np.asarray(c) for c in d[(ims[0], "_mcraw_acc")]]).astype(np.int64)
            union = (acc & C.UNION_BITS) != 0
            p1 = np.abs(m0A - m1B) <= np.abs(m0B - m1A)
            x = np.where(p1, m0A, m0B)
            y = np.where(p1, m1B, m1A)
            keep = union & (x <= C.MAX_MASS) & (y <= C.MAX_MASS)
            pc = self.per_cat[fs]
            pc["sum_w_union"] += float(w[union].sum()); pc["n_union"] += int(union.sum())
            pc["sum_w_filled"] += float(w[keep].sum())
            pc["n_P1"] += int((keep & p1).sum()); pc["n_P2"] += int((keep & ~p1).sum())
            xs, ys, ws = x[keep], y[keep], w[keep]
            hw = np.histogram2d(xs, ys, bins=(self.e, self.e), weights=ws)[0]
            hw2 = np.histogram2d(xs, ys, bins=(self.e, self.e), weights=ws * ws)[0]
            hn = np.histogram2d(xs, ys, bins=(self.e, self.e))[0]
            for k, v in (("w", hw), ("w2", hw2), ("n", hn)):
                self.h[k] += v
                self.h_cat[fs][k] += v
