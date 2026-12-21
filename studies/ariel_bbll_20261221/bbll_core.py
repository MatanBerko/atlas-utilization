"""Per-event lepton+b-jet masses for the 2-lepton + 2-b-jet final states (21 Dec 2026, Ariel's request).

Self-contained (sqlite3 + numpy only), like ../lq_2d_significance_20261218/lq2d_core.py, whose reading rules it reuses.

WHAT IS READ
A pipeline shard stores, per final state (FS) and mass combination (IM), one array of masses plus, for MC, per-entry
siblings (_mcw weight, _mcraw_acc trigger bits, _mcraw_genw, _mcraw_l1pf, ...). Within one FS signature every
combination holds one entry per event, in the same order (also after the upstream40 regrouping, which orders every
family by the same key). So entry i of e0b0 and entry i of e1b1 are the same event.

This is CHECKED here, never assumed, for every signature:
  1. chunk lengths identical for all IMs used;
  2. MC/LQ: every per-event sibling (_mcraw_acc, _mcraw_l1pf, _mcraw_genw, _mcw) identical element by element;
  3. all inputs (data too, which has no siblings): the four-object identity
         sum over the 6 pairs of m_ij^2  -  m(l0 l1 b0 b1)^2  =  2 * (m_l0^2 + m_l1^2 + m_b0^2 + m_b1^2) >= 0,
     a small number (lepton masses ~0, b-jet masses typically 5-30 GeV). Misaligned arrays break it by orders of
     magnitude. The residual R (GeV^2) is recorded; R < -TOL fails.

FINAL STATES (pipeline names): ee+bb = 2e_0m_0j_2b, mumu+bb = 0e_2m_0j_2b (upstream40: at most 4 objects, so light
jets never fit next to 2 leptons + 2 b-jets and are ignored).
Pairings: straight (l0 b0, l1 b1), crossed (l0 b1, l1 b0); index 0 = leading in pT.
"""
from __future__ import annotations

import io
import math
import re
import sqlite3
import zlib
from collections import defaultdict

import numpy as np

UNION_BITS = 1 | 2 | 4 | 8 | 64     # the five delivered acceptance flags (lq2d_core.UNION_BITS)
MAX_MASS = 10000.0
GRID_MIN, GRID_MAX, GRID_W, N1D = 0.0, 10000.0, 10.0, 1000
FINAL_STATES = {"ee_bb": ("2e_0m_0j_2b", "e"), "mumu_bb": ("0e_2m_0j_2b", "m")}
SIG_RE = re.compile(r"^(?P<base>.*_FS_(?P<fs>[0-9a-z_]+))_IM_(?P<im>[0-9a-z]+)(?P<sib>_mcw|_mcraw_[a-z0-9]+)?$")
SIBS = ("_mcraw_acc", "_mcraw_l1pf", "_mcraw_genw", "_mcw")
# per-event columns kept: the four pairings + the masses needed for the identity check
COLS = ("l0b0", "l1b1", "l0b1", "l1b0", "l0l1", "b0b1", "l0l1b0b1")
HISTS = ("l0b0", "l1b1", "l0b1", "l1b0")
TOL_R = -1.0        # GeV^2 (float32 storage: m^2 ~ 1e6 has ~0.1 GeV^2 round-off)


def im_of(col: str, lep: str) -> str:
    return col.replace("l", lep)


def bumpnet_name(col: str, fs: str) -> str:
    """histograms.py::_convert_to_bumpnet_name + the ROI_ prefix (lq2d_core.bumpnet_name)."""
    lep = "e" if fs.startswith("2e") else "m"
    parts = re.findall(r"(\d+)([emjgtb])", fs)
    return "ROI_mass_" + im_of(col, lep) + "_cat_" + "_".join(f"{c}{p}x" for c, p in parts) + "_width_10.0"


def deserialize(payload: bytes) -> np.ndarray:
    return np.load(io.BytesIO(zlib.decompress(payload)), allow_pickle=False)


def fill_1d(m, w=None):
    """weighted_histograms.fill_weighted_fixed_grid / merge_and_count.fixed_grid_histogram mapping:
    NaN dropped, exactly 10 TeV nudged into the last bin, [0, 10 TeV). Returns (sum w, sum w^2)."""
    m = np.asarray(m, dtype=np.float64)
    w = np.ones(len(m)) if w is None else np.asarray(w, dtype=np.float64)
    sw, sw2 = np.zeros(N1D), np.zeros(N1D)
    fin = np.isfinite(m)
    m, w = m[fin], w[fin]
    m = np.where(m == GRID_MAX, math.nextafter(GRID_MAX, GRID_MIN), m)
    ok = (m >= GRID_MIN) & (m < GRID_MAX)
    idx = np.clip(np.floor((m[ok] - GRID_MIN) / GRID_W).astype(np.int64), 0, N1D - 1)
    np.add.at(sw, idx, w[ok])
    np.add.at(sw2, idx, w[ok] * w[ok])
    return sw, sw2


def read_signatures(shard_path: str, fs_list) -> dict:
    """{signature: [chunk, ...]} for the given final states, one read-only connection, chunks in id order."""
    conn = sqlite3.connect(f"file:{shard_path}?mode=ro", uri=True)
    out = defaultdict(list)
    try:
        for fs in fs_list:
            pat = "%\\_FS\\_" + fs.replace("_", "\\_") + "\\_IM\\_%"
            for sig, payload in conn.execute(
                    "SELECT signature, payload FROM array_chunks WHERE signature LIKE ? ESCAPE '\\' ORDER BY id", (pat,)):
                out[sig].append(deserialize(payload))
    finally:
        conn.close()
    return dict(out)


def events_from_chunks(chunks_by_sig: dict, fs: str, lep: str, weighted: bool, stats: dict, sig_order=None) -> dict:
    """Per-event columns for one FS from {signature: [chunks]} (one shard, or the data builder's pooled dict).
    Applies, as the 1D builders do: MC union mask on _mcraw_acc; keeps every event (the 10 TeV cap is applied per
    axis later, exactly as the 1D histograms apply it per name). Returns {col: array, 'w': array, 'base': array}."""
    by_base = defaultdict(dict)
    for sig, parts in chunks_by_sig.items():
        m = SIG_RE.match(sig)
        if not m:
            raise ValueError(f"unexpected signature {sig}")
        if m["fs"] != fs:
            continue
        by_base[m["base"]][(m["im"], m["sib"] or "")] = parts
    bases = sorted(by_base) if sig_order is None else [b for b in sig_order if b in by_base]
    out = {c: [] for c in COLS}
    out["w"], out["base"] = [], []
    for base in bases:
        d = by_base[base]
        ims = [im_of(c, lep) for c in COLS]
        missing = [im for im in ims if (im, "") not in d]
        if missing:
            raise ValueError(f"{base}: missing {missing}")
        lens = [[len(c) for c in d[(im, "")]] for im in ims]
        if any(x != lens[0] for x in lens):
            raise ValueError(f"{base}: chunk lengths differ between combinations: NOT ALIGNED")
        cols = {c: np.concatenate([np.asarray(x, dtype=np.float64) for x in d[(im_of(c, lep), "")]]) for c in COLS}
        n = len(cols["l0b0"])
        if weighted:
            for s in SIBS:
                ref = d.get((ims[0], s))
                if ref is None:
                    raise ValueError(f"{base}: sibling {s} missing")
                ref = np.concatenate(ref)
                for im in ims[1:]:
                    if not np.array_equal(ref, np.concatenate(d[(im, s)])):
                        raise ValueError(f"{base}: sibling {s} differs between {ims[0]} and {im}: NOT ALIGNED")
            w = np.concatenate([np.asarray(x, dtype=np.float64) for x in d[(ims[0], "_mcw")]])
            acc = np.concatenate([np.asarray(x) for x in d[(ims[0], "_mcraw_acc")]]).astype(np.int64)
            keep = (acc & UNION_BITS) != 0
        else:
            w = np.ones(n)
            keep = np.ones(n, dtype=bool)
        if len(w) != n:
            raise ValueError(f"{base}: weight length {len(w)} != {n}")
        # four-object identity (all events, before any mask)
        pairs = ("l0b0", "l1b1", "l0b1", "l1b0", "l0l1", "b0b1")
        r = sum(cols[p] ** 2 for p in pairs) - cols["l0l1b0b1"] ** 2
        fin = np.isfinite(r)
        stats["n_events_identity_checked"] = stats.get("n_events_identity_checked", 0) + int(fin.sum())
        stats["n_events_identity_nonfinite"] = stats.get("n_events_identity_nonfinite", 0) + int((~fin).sum())
        if fin.any():
            stats["identity_R_min_GeV2"] = min(stats.get("identity_R_min_GeV2", np.inf), float(r[fin].min()))
            stats["identity_R_max_GeV2"] = max(stats.get("identity_R_max_GeV2", -np.inf), float(r[fin].max()))
            stats.setdefault("_R_samples", []).append(r[fin][:2000])
            bad = int((r[fin] < TOL_R).sum())
            stats["n_events_identity_fail"] = stats.get("n_events_identity_fail", 0) + bad
        stats["n_signatures"] = stats.get("n_signatures", 0) + 1
        stats["n_events_read"] = stats.get("n_events_read", 0) + n
        stats["n_events_kept_union"] = stats.get("n_events_kept_union", 0) + int(keep.sum())
        for c in COLS:
            out[c].append(cols[c][keep])
        out["w"].append(w[keep])
        out["base"].append(np.full(int(keep.sum()), base))
    if not bases:
        return {k: np.zeros(0) for k in list(COLS) + ["w"]} | {"base": np.zeros(0, dtype="U1")}
    return {k: np.concatenate(v) for k, v in out.items()}


def finish_stats(stats: dict) -> dict:
    s = dict(stats)
    smp = s.pop("_R_samples", None)
    if smp:
        r = np.concatenate(smp)
        s["identity_R_median_GeV2"] = float(np.median(r))
        s["identity_R_p99_GeV2"] = float(np.percentile(r, 99))
        s["identity_equiv_mass_median_GeV"] = float(np.sqrt(max(np.median(r), 0) / 4))
    s["identity_pass"] = s.get("n_events_identity_fail", 0) == 0
    return s


def hist1d_from_events(ev: dict, col: str, use_w=True):
    """1D on the delivered grid for one pairing column, with the 10 TeV cap of that name only."""
    m = ev[col]
    keep = m <= MAX_MASS
    return fill_1d(m[keep], ev["w"][keep] if use_w else None)


def hist2d_from_events(ev: dict, w=None):
    """Full-resolution 2D (1000 x 1000, 10 GeV): each event adds (l0b0, l1b1) and (l0b1, l1b0).
    A point is kept only if both of its coordinates are <= 10 TeV (the 1D cap, per axis)."""
    w = ev["w"] if w is None else w
    e = np.linspace(GRID_MIN, GRID_MAX, N1D + 1)
    H, H2 = np.zeros((N1D, N1D)), np.zeros((N1D, N1D))
    n_dropped = 0
    for x, y in (("l0b0", "l1b1"), ("l0b1", "l1b0")):
        xs, ys = ev[x].astype(np.float64), ev[y].astype(np.float64)
        ok = (xs <= MAX_MASS) & (ys <= MAX_MASS) & np.isfinite(xs) & np.isfinite(ys)
        n_dropped += int((~ok).sum())
        xs = np.where(xs == GRID_MAX, math.nextafter(GRID_MAX, GRID_MIN), xs)
        ys = np.where(ys == GRID_MAX, math.nextafter(GRID_MAX, GRID_MIN), ys)
        H += np.histogram2d(xs[ok], ys[ok], bins=(e, e), weights=w[ok])[0]
        H2 += np.histogram2d(xs[ok], ys[ok], bins=(e, e), weights=(w[ok] ** 2))[0]
    return H, H2, n_dropped
