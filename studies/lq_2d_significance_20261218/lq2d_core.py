"""2D muon+jet mass maps from the pipeline's per-file SQLite shards (18 Dec 2026).

Self-contained (sqlite3 + numpy only), so the cluster job needs no repository checkout.
Used by the background job (extract_background.py) and by the signal step (make_signal.py).

WHAT IS READ
A shard stores, per final state (FS) and per mass combination ("IM", e.g. m0b0), one array of
masses plus per-entry "siblings": _mcw (the final event weight; background only, LQ gets it from
the builder), _mcraw_acc (trigger-acceptance bits), _mcraw_l1pf (L1 prefiring weight),
_mcraw_genw. Within one FS signature, every combination is computed for every event of that FS,
in the same order. So entry i of m0b0 and entry i of m1b1 are the same event. This is CHECKED,
never assumed: for each pair the acc, l1pf, genw and _mcw arrays of x and y must be identical
element by element, chunk lengths included. Any difference raises.

THE SAME CUTS AS THE 1D HISTOGRAMS (build_mc_delivery.py, nopeakcut / tails-kept builds)
- event union: (acc & UNION_BITS) != 0 (the five delivered acceptance flags);
- 10 TeV cap: mass <= 10000 GeV (per axis);
- the Z cut does NOT apply: it acts only on same-flavour dilepton combinations (m0m1, e0e1),
  never on muon+jet masses;
- no peak removal; main part and tail kept together.

PAIRINGS
For ordered pairs (A, B) of distinct jet objects from {b0, b1, j0, j1}: x = m(mu0, A),
y = m(mu1, B), in every 0-electron, 2-muon final state that contains both A and B.
"""
from __future__ import annotations

import io
import math
import re
import sqlite3
import zlib
from collections import defaultdict

import numpy as np

UNION_BITS = 1 | 2 | 4 | 8 | 64     # DoubleMuon, SingleMuon, DoubleEG, MuonEG, SingleElectron(T=32)
MAX_MASS = 10000.0                  # MAX_MASS_CUTOFF
GRID_MIN, GRID_MAX, GRID_W = 0.0, 10000.0, 10.0   # the delivered 1D grid (1000 bins)
N1D = 1000
OBJECTS = ("b0", "b1", "j0", "j1")
PAIRINGS = [(a, b) for a in OBJECTS for b in OBJECTS if a != b]     # 12, in a fixed order
SIG_RE = re.compile(r"^(?P<base>.*_FS_(?P<fs>[0-9a-z_]+))_IM_(?P<im>[0-9a-z]+)(?P<sib>_mcw|_mcraw_[a-z0-9]+)?$")
FS_RE = re.compile(r"^(\d+)e_(\d+)m_(\d+)j_(\d+)b$")
SIBS_CHECKED = ("_mcraw_acc", "_mcraw_l1pf", "_mcraw_genw", "_mcw")


def deserialize(payload: bytes) -> np.ndarray:
    """services/storage/sqlite_shards.py::_deserialize_array, verbatim logic."""
    return np.load(io.BytesIO(zlib.decompress(payload)), allow_pickle=False)


def edges_2d(bin_gev: float, max_gev: float) -> np.ndarray:
    """Display bins 0..max_gev in steps of bin_gev, plus ONE overflow bin [max_gev, 10 TeV]
    so a projection over all y can be checked against the 1D histogram exactly."""
    e = np.arange(0.0, max_gev + 0.5 * bin_gev, bin_gev)
    return np.append(e, MAX_MASS + 1.0)


def fill_1d(m: np.ndarray, w: np.ndarray):
    """weighted_histograms.fill_weighted_fixed_grid, same mapping (NaN dropped, exact 10 TeV
    nudged into the last bin, [0, 10 TeV))."""
    m = np.asarray(m, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    sw, sw2 = np.zeros(N1D), np.zeros(N1D)
    fin = ~np.isnan(m)
    m, w = m[fin], w[fin]
    m = np.where(m == GRID_MAX, math.nextafter(GRID_MAX, GRID_MIN), m)
    ok = (m >= GRID_MIN) & (m < GRID_MAX)
    idx = np.clip(np.floor((m[ok] - GRID_MIN) / GRID_W).astype(np.int64), 0, N1D - 1)
    np.add.at(sw, idx, w[ok])
    np.add.at(sw2, idx, w[ok] * w[ok])
    return sw, sw2


def objects_in_fs(fs: str):
    m = FS_RE.match(fs)
    if not m:
        return None
    ne, nm, nj, nb = (int(x) for x in m.groups())
    return ne, nm, {f"b{i}" for i in range(min(nb, 2))} | {f"j{i}" for i in range(min(nj, 2))}


def read_2mu_signatures(shard_path: str) -> dict:
    """{signature: [chunk, ...]} for the 0e_2m final states only, one read-only connection,
    chunks in id order (as build_mc_delivery.read_shard_arrays)."""
    conn = sqlite3.connect(f"file:{shard_path}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            "SELECT signature, payload FROM array_chunks WHERE signature LIKE '%\\_FS\\_0e\\_2m\\_%' ESCAPE '\\' "
            "ORDER BY id").fetchall()
    finally:
        conn.close()
    out = defaultdict(list)
    for sig, payload in rows:
        a = deserialize(payload)
        if len(a):
            out[sig].append(a)
    return dict(out)


class Accumulator:
    """Per-sample sums: 2D (sum w, sum w^2, raw count) per pairing, and 1D (10 GeV grid) per
    BumpNet-style name 'm0b0|0e_2m_0j_2b' for every muon+jet IM used, for validation."""

    def __init__(self, ex: np.ndarray, ey: np.ndarray):
        self.ex, self.ey = ex, ey
        shape = (len(ex) - 1, len(ey) - 1)
        self.h2 = {p: {"w": np.zeros(shape), "w2": np.zeros(shape), "n": np.zeros(shape)} for p in PAIRINGS}
        self.mass_1d = defaultdict(list)     # name -> list of (masses, weights) in signature order
        self.stats = defaultdict(float)

    def add_shard(self, chunks: dict, weight_suffix: str = "_mcw") -> None:
        by_base = defaultdict(dict)
        for sig, parts in chunks.items():
            m = SIG_RE.match(sig)
            if not m:
                raise ValueError(f"unexpected signature {sig}")
            by_base[(m["base"], m["fs"])][(m["im"], m["sib"] or "")] = parts
        for (base, fs), d in sorted(by_base.items()):
            info = objects_in_fs(fs)
            if info is None or info[0] != 0 or info[1] != 2:
                continue
            objs = info[2]
            for a in sorted(objs):                    # 1D for validation: m0A and m1A
                for mu in ("m0", "m1"):
                    im = _im(mu, a)
                    if (im, "") in d:
                        mm, ww, _ = self._entries(d, im, weight_suffix, base)
                        self.mass_1d[f"{im}|{fs}"].append((base, mm, ww))
            for (a, b) in PAIRINGS:
                if a not in objs or b not in objs:
                    continue
                imx, imy = _im("m0", a), _im("m1", b)
                if (imx, "") not in d or (imy, "") not in d:
                    raise ValueError(f"{base}: {imx} or {imy} missing although {a},{b} are in {fs}")
                # alignment proof: chunk lengths and every per-event sibling identical
                lx = [len(c) for c in d[(imx, "")]]
                ly = [len(c) for c in d[(imy, "")]]
                if lx != ly:
                    raise ValueError(f"{base}: chunk lengths differ {imx} {lx} vs {imy} {ly}")
                for s in SIBS_CHECKED:
                    if s == "_mcw" and weight_suffix != "_mcw":
                        continue
                    cx, cy = d.get((imx, s)), d.get((imy, s))
                    if cx is None or cy is None:
                        raise ValueError(f"{base}: sibling {s} missing")
                    if not np.array_equal(np.concatenate(cx), np.concatenate(cy)):
                        raise ValueError(f"{base}: sibling {s} differs between {imx} and {imy}: NOT ALIGNED")
                self.stats["n_pair_signatures_checked"] += 1
                x, w, keepx = self._entries(d, imx, weight_suffix, base, return_mask=True)
                y, _, keepy = self._entries(d, imy, weight_suffix, base, return_mask=True)
                # x and y share the union mask (same acc); the 10 TeV cap is per axis
                xall = np.concatenate([np.asarray(c, dtype=np.float64) for c in d[(imx, "")]])
                yall = np.concatenate([np.asarray(c, dtype=np.float64) for c in d[(imy, "")]])
                wall = np.concatenate([np.asarray(c, dtype=np.float64) for c in d[(imx, weight_suffix)]])
                acc = np.concatenate([np.asarray(c) for c in d[(imx, "_mcraw_acc")]]).astype(np.int64)
                union = (acc & UNION_BITS) != 0
                keep = union & (xall <= MAX_MASS) & (yall <= MAX_MASS)
                self.stats[f"n_y_above_10TeV_with_x_kept|{a}{b}"] += int((union & (xall <= MAX_MASS) & (yall > MAX_MASS)).sum())
                xs, ys, ws = xall[keep], yall[keep], wall[keep]
                h = self.h2[(a, b)]
                h["w"] += np.histogram2d(xs, ys, bins=(self.ex, self.ey), weights=ws)[0]
                h["w2"] += np.histogram2d(xs, ys, bins=(self.ex, self.ey), weights=ws * ws)[0]
                h["n"] += np.histogram2d(xs, ys, bins=(self.ex, self.ey))[0]
                self.stats[f"n_entries|{a}{b}"] += int(keep.sum())

    @staticmethod
    def _entries(d, im, wsuf, base, return_mask=False):
        mm = np.concatenate([np.asarray(c, dtype=np.float64) for c in d[(im, "")]])
        if (im, wsuf) not in d or (im, "_mcraw_acc") not in d:
            raise ValueError(f"{base}: {im} lacks {wsuf} or _mcraw_acc")
        ww = np.concatenate([np.asarray(c, dtype=np.float64) for c in d[(im, wsuf)]])
        aa = np.concatenate([np.asarray(c) for c in d[(im, "_mcraw_acc")]]).astype(np.int64)
        if not (len(mm) == len(ww) == len(aa)):
            raise ValueError(f"{base}: {im} length mismatch")
        keep = ((aa & UNION_BITS) != 0) & (mm <= MAX_MASS)
        if return_mask:
            return mm[keep], ww[keep], keep
        return mm[keep], ww[keep], keep

    def finish_1d(self) -> dict:
        """Fill the 1D histograms with the entries concatenated in signature order, as
        name_arrays_for_shards does (sorted signatures, then one fill per sample)."""
        out = {}
        for name, items in self.mass_1d.items():
            items = sorted(items, key=lambda t: t[0])
            m = np.concatenate([t[1] for t in items])
            w = np.concatenate([t[2] for t in items])
            out[name] = fill_1d(m, w)
        return out


def _im(mu: str, obj: str) -> str:
    """IM string as the pipeline writes it: types in the order e, m, j, b (e.g. m0j0, m1b0)."""
    return f"{mu}{obj}"


def bumpnet_name(im: str, fs: str) -> str:
    """histograms.py::_convert_to_bumpnet_name + the ROI_ prefix of the delivered files."""
    parts = re.findall(r"(\d+)([emjgtb])", fs)
    return "ROI_mass_" + im + "_cat_" + "_".join(f"{c}{p}x" for c, p in parts) + "_width_10.0"
