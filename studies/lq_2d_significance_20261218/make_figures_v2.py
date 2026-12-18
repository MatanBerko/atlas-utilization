#!/usr/bin/env python
"""v2 of the 2D LQ significance figures (18 Dec 2026). v1 (make_figures.py) is kept unchanged.

Changes from v1 (Matan, 18 Dec): 100 GeV bins by default (50 GeV still possible); a SMOOTHED background as the main
background model (raw MC kept as a side figure); axes 0-1500 GeV; masked/empty squares white; one colour scale;
a window comparison (+-1 bin around (M, M) in 2D vs the matching 1D window); only the 6 pairings that have events.

BACKGROUND SMOOTHING (adaptive kernel, on the stored 50 GeV grid 0-2000 GeV, per pairing):
  every 50 GeV source square (i, j) with content w and sum w^2 is spread over the grid with a separable Gaussian kernel in
  log(mass), width  s = SMOOTH_WIDTH_REL x f,   f = clip((r - R_MIN) / (R_FULL - R_MIN), 0, 1),  r = sqrt(sum w^2)/w
  (r = infinity for w <= 0). So precisely simulated squares (r <= R_MIN) are NOT moved (this keeps sharp physical edges,
  e.g. the top-quark mu-b endpoint near 153 GeV), and sparse squares (r >= R_FULL) get the full width. Each source
  square's kernel is normalised to 1 over the grid, so the total is kept exactly; the kernel includes the bin's width in
  log(mass) (a density in log mass). The MC variance is carried along (sum w^2 x kernel^2).
  Then: crop to the display range, rebin to the display bins.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

import lq2d_core as C  # noqa: E402
from make_figures import z_asimov, z_asimov_unc  # noqa: E402  (v1 formulas, unchanged)

SETTINGS = {
    "masses_gev": [500, 700],
    "bin_width_gev": 100,            # display bins (multiple of the stored 50 GeV); 50 still possible
    "axis_max_gev": 1500,            # display range 0..axis_max on both axes
    "background_model": "smoothed",  # main background: 'smoothed' (raw MC = side figure)
    "smooth_space": "log",           # kernel in log(mass) ('lin' = in mass, width then in GeV)
    "smooth_width_rel": 0.10,        # full kernel width: 10 % of the mass (log space)
    "smooth_width_gev": 75.0,        # used only if smooth_space = 'lin'
    "smooth_r_min": 0.20,            # no smoothing for squares with raw MC rel. error <= 20 %
    "smooth_r_full": 1.00,           # full width from 100 % rel. error (and for empty/negative squares)
    "mask_smoothed": "b <= 0",       # main maps: mask only where the smoothed background is <= 0
    "mask_rel_err_raw": 0.50,        # raw-MC side figure: the v1 mask (b <= 0 or rel. error > 50 %)
    "window_half_bins": 1,           # window = +-1 display bin around the centre bin (3 x 3 squares)
    "window_centre": "bin containing M; if M is on a bin edge, the bin just below it "
                     "(the reconstructed peak sits 5-45 GeV below M, 12 Dec checks)",
    "best_pairing_by": "window",     # 'window' (2D window Z, smoothed bkg) or 'maxbin'
    "lumi_fb": 16.393,
    "colormap": "Blues from 15 % (so Z ~ 0 is light blue, distinct from white = masked/empty)",
}
NONEMPTY = [("b0", "b1"), ("b1", "b0"), ("b0", "j0"), ("j0", "b0"), ("j0", "j1"), ("j1", "j0")]
LABEL = {"b0": "b_0", "b1": "b_1", "j0": "j_0", "j1": "j_1"}
CMAP = LinearSegmentedColormap.from_list("blues15", plt.get_cmap("Blues")(np.linspace(0.15, 1.0, 256)))
CMAP.set_bad("white")
BASE = 50.0
NBASE = 40                           # 0-2000 GeV stored grid (+ 1 overflow bin, not smoothed)
C50 = np.arange(25.0, 2000.0, 50.0)


def kernel_column(j, s, space):
    if s <= 1e-12:
        k = np.zeros(NBASE); k[j] = 1.0
        return k
    if space == "log":
        k = np.exp(-0.5 * ((np.log(C50) - np.log(C50[j])) / s) ** 2) * (BASE / C50)
    else:
        k = np.exp(-0.5 * ((C50 - C50[j]) / s) ** 2)
    return k / k.sum()


def smooth(h, h2, st):
    """Adaptive smoothing of one 40 x 40 (50 GeV) background map. Returns (content, variance, width map)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.where(h > 0, np.sqrt(h2) / np.where(h > 0, h, 1.0), np.inf)
    f = np.clip((rel - st["smooth_r_min"]) / (st["smooth_r_full"] - st["smooth_r_min"]), 0, 1)
    full = st["smooth_width_rel"] if st["smooth_space"] == "log" else st["smooth_width_gev"]
    out, var, cache = np.zeros_like(h), np.zeros_like(h), {}
    for i in range(NBASE):
        for j in range(NBASE):
            if h[i, j] == 0 and h2[i, j] == 0:
                continue
            s = round(full * f[i, j], 9)
            ki = cache.setdefault((i, s), kernel_column(i, s, st["smooth_space"]))
            kj = cache.setdefault((j, s), kernel_column(j, s, st["smooth_space"]))
            kk = np.outer(ki, kj)
            out += h[i, j] * kk
            var += h2[i, j] * kk * kk
    return out, var, full * f


def rebin(a, f):
    if a.ndim == 1:
        n = a.shape[0] // f * f
        return a[:n].reshape(n // f, f).sum(1)
    n0, n1 = a.shape[0] // f * f, a.shape[1] // f * f
    return a[:n0, :n1].reshape(n0 // f, f, n1 // f, f).sum(axis=(1, 3))


def load(signal_npz, background_npz):
    sig, bg = np.load(signal_npz), np.load(background_npz)
    if not np.array_equal(sig["edges"], bg["edges"]) or not np.isclose(sig["edges"][1], BASE):
        raise SystemExit("unexpected stored edges")
    recs = sorted({k.split("|")[0] for k in bg.files if k.startswith("r")})
    B = {p: {k: sum(bg[f"{r}|2d|{p[0]}{p[1]}|{k}"] for r in recs) for k in ("w", "w2", "n")} for p in NONEMPTY}
    return sig, B, len(recs)


def window_slices(M, nb, width, half):
    """Centre bin: the bin containing M, or the bin just below if M is on an edge."""
    c = int(np.ceil(M / width)) - 1
    lo, hi = max(c - half, 0), min(c + half, nb - 1)
    return c, slice(lo, hi + 1)


def analyse(sig, B, st):
    f = int(round(st["bin_width_gev"] / BASE))
    nd = int(round(st["axis_max_gev"] / BASE))          # display part of the 50 GeV grid
    if f * BASE != st["bin_width_gev"] or nd % f:
        raise SystemExit("bin width must be a multiple of 50 GeV that divides the axis range")
    nb = nd // f
    edges = np.arange(0, st["axis_max_gev"] + 0.5 * st["bin_width_gev"], st["bin_width_gev"])
    res, smoothing = {}, {}
    for p in NONEMPTY:
        hw, hw2 = B[p]["w"], B[p]["w2"]                    # 41 x 41: 40 grid bins + overflow
        sm, smv, wmap = smooth(hw[:NBASE, :NBASE], hw2[:NBASE, :NBASE], st)
        smoothing[p] = {"raw": hw, "raw_w2": hw2, "smooth": sm, "smooth_var": smv, "width": wmap}
    for M in st["masses_gev"]:
        for p in NONEMPTY:
            x, y = p
            S = sig[f"s{M}|2d|{x}{y}|w"]; S2 = sig[f"s{M}|2d|{x}{y}|w2"]
            sd = smoothing[p]
            s = rebin(S[:nd, :nd], f)
            braw, braw2 = rebin(sd["raw"][:nd, :nd], f), rebin(sd["raw_w2"][:nd, :nd], f)
            bsm, bsmv = rebin(sd["smooth"][:nd, :nd], f), rebin(sd["smooth_var"][:nd, :nd], f)
            mask_sm = bsm <= 0
            with np.errstate(divide="ignore", invalid="ignore"):
                rel_raw = np.where(braw > 0, np.sqrt(braw2) / np.where(braw > 0, braw, 1), np.inf)
            mask_raw = (braw <= 0) | (rel_raw > st["mask_rel_err_raw"])
            z_sm = np.where(mask_sm, np.nan, z_asimov(s, bsm))
            z_sm_u = np.where(mask_sm, np.nan, z_asimov_unc(s, bsm, bsmv))
            z_raw = np.where(mask_raw, np.nan, z_asimov(s, braw))
            # window: 2D = 3 x 3 squares; 1D = the same x (or y) bins, ALL events (any other mass, overflow incl.)
            c, w = window_slices(M, nb, st["bin_width_gev"], st["window_half_bins"])
            wb = slice(w.start * f, w.stop * f)             # same window on the 50 GeV grid
            s2d = float(s[w, w].sum()); b2d = float(bsm[w, w].sum()); b2d_raw = float(braw[w, w].sum())
            b2d_var = float(bsmv[w, w].sum())
            s1x = float(S[wb, :].sum()); s1y = float(S[:, wb].sum())
            b1x = float(sd["smooth"][wb, :].sum() + sd["raw"][wb, NBASE:].sum())   # smoothed + raw overflow
            b1y = float(sd["smooth"][:, wb].sum() + sd["raw"][NBASE:, wb].sum())
            b1x_raw = float(sd["raw"][wb, :].sum()); b1y_raw = float(sd["raw"][:, wb].sum())
            zf = lambda s_, b_: float(z_asimov(np.array([s_]), np.array([b_]))[0])
            win = {"centre_bin_gev": [float(edges[c]), float(edges[c + 1])],
                   "window_gev": [float(edges[w.start]), float(edges[w.stop])],
                   "s_2d": s2d, "b_2d_smoothed": b2d, "b_2d_smoothed_mc_unc": float(np.sqrt(b2d_var)), "b_2d_raw": b2d_raw,
                   "Z_2d": zf(s2d, b2d), "Z_2d_raw_bkg": zf(s2d, b2d_raw),
                   "Z_2d_with_bkg_mc_unc": float(z_asimov_unc(np.array([s2d]), np.array([b2d]), np.array([b2d_var]))[0]),
                   "s_1d_x": s1x, "b_1d_x_smoothed": b1x, "b_1d_x_raw": b1x_raw, "Z_1d_x": zf(s1x, b1x), "Z_1d_x_raw_bkg": zf(s1x, b1x_raw),
                   "s_1d_y": s1y, "b_1d_y_smoothed": b1y, "b_1d_y_raw": b1y_raw, "Z_1d_y": zf(s1y, b1y), "Z_1d_y_raw_bkg": zf(s1y, b1y_raw)}
            win["Z_1d_best"] = max(win["Z_1d_x"], win["Z_1d_y"])
            def mx(z):
                return (None, None) if np.all(np.isnan(z)) else (float(np.nanmax(z)), [int(v) for v in np.unravel_index(np.nanargmax(z), z.shape)])
            res[(M, x, y)] = {
                "s": s, "s_w2": rebin(S2[:nd, :nd], f), "b_smooth": bsm, "b_smooth_var": bsmv, "b_raw": braw, "b_raw_w2": braw2,
                "Z": z_sm, "Z_with_bkg_mc_unc": z_sm_u, "Z_raw": z_raw, "mask": mask_sm, "mask_raw": mask_raw,
                "window_slice": (w.start, w.stop),
                "summary": {"signal_total_display": float(s.sum()), "background_smoothed_display": float(bsm.sum()),
                            "background_raw_display": float(braw.sum()),
                            "n_bins": int(s.size), "n_masked": int(mask_sm.sum()),
                            "signal_in_masked": float(s[mask_sm].sum()),
                            "signal_frac_in_masked": float(s[mask_sm].sum() / s.sum()) if s.sum() > 0 else None,
                            "n_masked_raw": int(mask_raw.sum()), "signal_frac_in_masked_raw": float(s[mask_raw].sum() / s.sum()),
                            "Z_max_2d": mx(z_sm)[0], "Z_max_2d_bin": mx(z_sm)[1], "Z_max_2d_raw": mx(z_raw)[0],
                            "Z_max_2d_with_bkg_mc_unc": mx(z_sm_u)[0], "window": win}}
    return res, smoothing, edges, nb


def smoothing_checks(smoothing, st):
    """Totals and 1D projections, smoothed vs raw, per pairing and axis (stored 50 GeV grid, 100 GeV for the test)."""
    out = {}
    nd = int(round(st["axis_max_gev"] / BASE))
    for p, d in smoothing.items():
        raw, raw2, sm = d["raw"][:NBASE, :NBASE], d["raw_w2"][:NBASE, :NBASE], d["smooth"]
        rec = {"total_raw_0_2000": float(raw.sum()), "total_smoothed_0_2000": float(sm.sum()),
               "total_ratio_0_2000": float(sm.sum() / raw.sum()),
               "total_ratio_display": float(sm[:nd, :nd].sum() / raw[:nd, :nd].sum()), "axes": {}}
        for ax_name, ax in (("x", 1), ("y", 0)):
            r, e2, s_ = rebin(raw.sum(ax), 2)[: nd // 2], rebin(raw2.sum(ax), 2)[: nd // 2], rebin(sm.sum(ax), 2)[: nd // 2]
            neff = np.where(e2 > 0, r ** 2 / np.where(e2 > 0, e2, 1), 0)
            ok = neff >= 10
            pulls = np.where(ok, (s_ - r) / np.sqrt(np.where(e2 > 0, e2, np.inf)), np.nan)
            ranges = {}
            for lo, hi in ((0, 200), (200, 400), (400, 600), (600, 800), (800, 1000), (1000, 1500)):
                a, b = lo // 100, hi // 100
                ranges[f"{lo}-{hi}"] = {"raw": float(r[a:b].sum()), "raw_unc": float(np.sqrt(e2[a:b].sum())),
                                        "smoothed": float(s_[a:b].sum()),
                                        "ratio": float(s_[a:b].sum() / r[a:b].sum()) if r[a:b].sum() > 0 else None}
            rec["axes"][ax_name] = {"chi2_ndf_neff_ge_10": float(np.nansum(pulls ** 2) / ok.sum()),
                                    "n_bins_neff_ge_10": int(ok.sum()),
                                    "pulls_100GeV_neff_ge_10": [None if np.isnan(v) else round(float(v), 2) for v in pulls],
                                    "ranges": ranges}
        out["".join(p)] = rec
    return out


# ---------------------------------------------------------------- figures
def _labels(ax, x, y, ylab=True):
    ax.set_xlabel(rf"$m(\mu_0, {LABEL[x]})$ [GeV]")
    if ylab:
        ax.set_ylabel(rf"$m(\mu_1, {LABEL[y]})$ [GeV]")


def _map(ax, edges, arr, mask, norm, M, win=None):
    a = np.ma.array(arr.T, mask=(mask.T if mask is not None else ~np.isfinite(arr.T)) | ~np.isfinite(arr.T))
    im = ax.pcolormesh(edges, edges, a, cmap=CMAP, norm=norm, shading="flat", rasterized=True)
    ax.plot([M], [M], marker="+", ms=13, mew=1.8, color="#c0392b", zorder=6)
    if win is not None:
        lo, hi = edges[win[0]], edges[win[1]]
        ax.add_patch(Rectangle((lo, lo), hi - lo, hi - lo, fill=False, ec="#c0392b", lw=1.2, ls="--", zorder=5))
    ax.set_xlim(edges[0], edges[-1]); ax.set_ylim(edges[0], edges[-1]); ax.set_aspect("equal")
    for sp in ax.spines.values():
        sp.set_color("#888888")
    return im


def _save(fig, stem):
    fig.savefig(str(stem) + ".png", dpi=150)
    fig.savefig(str(stem) + ".pdf")
    plt.close(fig)


def fig_grid(res, edges, st, M, out):
    zmax = max(res[(M, *p)]["summary"]["Z_max_2d"] or 0 for p in NONEMPTY)
    norm = Normalize(0, zmax)
    fig, axes = plt.subplots(2, 3, figsize=(14, 9.6), constrained_layout=True)
    for ax, p in zip(axes.flat, NONEMPTY):
        r = res[(M, *p)]; sm = r["summary"]; w = sm["window"]
        _map(ax, edges, r["Z"], r["mask"], norm, M, r["window_slice"])
        ax.set_title(f"max Z = {sm['Z_max_2d']:.1f};  window Z: 2D {w['Z_2d']:.1f}, 1D {w['Z_1d_best']:.1f}", fontsize=10)
        _labels(ax, *p)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=CMAP), ax=axes, shrink=0.7, pad=0.015)
    cb.set_label("expected significance Z per square (Asimov, smoothed background)")
    fig.suptitle(f"LQ pair, M = {M} GeV: the 6 muon-jet pairings with events ({st['bin_width_gev']} GeV squares, "
                 f"{st['lumi_fb']} fb$^{{-1}}$).  + = (M, M);  dashed = window;  white = no background", fontsize=12)
    _save(fig, out / f"v2_M{M}_grid_6_pairings")


def fig_best(res, edges, st, M, p, out):
    x, y = p
    r = res[(M, x, y)]; sm = r["summary"]; w = sm["window"]
    fig, axes = plt.subplots(1, 4, figsize=(22, 5.8), constrained_layout=True,
                             gridspec_kw={"width_ratios": [1, 1, 1, 1.05]})
    s, b = r["s"], r["b_smooth"]
    sp = s[s > 0]
    im = _map(axes[0], edges, np.where(s > 0, s, np.nan), None, LogNorm(max(sp.min(), sp.max() * 1e-4), sp.max()), M)
    fig.colorbar(im, ax=axes[0], shrink=0.75).set_label("signal events per square (log)")
    axes[0].set_title(f"Signal only: {s.sum():.0f} events", fontsize=11)
    bp = b[b > 0]
    im = _map(axes[1], edges, np.where(b > 0, b, np.nan), None, LogNorm(max(bp.min(), bp.max() * 1e-6), bp.max()), M)
    fig.colorbar(im, ax=axes[1], shrink=0.75).set_label("background events per square (log)")
    axes[1].set_title(f"Background (smoothed SM simulation): {b.sum():.0f} events", fontsize=11)
    im = _map(axes[2], edges, r["Z"], r["mask"], Normalize(0, sm["Z_max_2d"]), M, r["window_slice"])
    fig.colorbar(im, ax=axes[2], shrink=0.75).set_label("expected significance Z per square")
    axes[2].set_title(f"Significance: max Z = {sm['Z_max_2d']:.1f}", fontsize=11)
    for i in range(3):
        _labels(axes[i], x, y)
    # 1D panel: x projection (all y), window shaded
    ax = axes[3]
    f = int(round(st["bin_width_gev"] / BASE))
    lo, hi = edges[r["window_slice"][0]], edges[r["window_slice"][1]]
    ax.axvspan(lo, hi, color="#c0392b", alpha=0.08, lw=0)
    s1 = r["s"].sum(1); braw1 = r["b_raw"].sum(1); bsm1 = r["b_smooth"].sum(1)
    e1 = np.sqrt(r["b_raw_w2"].sum(1))
    cc = 0.5 * (edges[1:] + edges[:-1])
    ax.stairs(bsm1, edges, color="#08306b", lw=1.8, label="background, smoothed")
    ax.errorbar(cc, braw1, yerr=e1, fmt="o", ms=3.5, color="#555555", lw=1, label="background, raw simulation")
    ax.stairs(s1, edges, color="#6a51a3", lw=2.0, label=f"LQ signal, M = {M} GeV")
    ax.set_yscale("log"); ax.set_xlim(edges[0], edges[-1])
    ax.set_ylim(max(min(bsm1[bsm1 > 0].min(), s1[s1 > 0].min()) * 0.5, 1e-3), max(bsm1.max(), s1.max()) * 3)
    ax.set_xlabel(rf"$m(\mu_0, {LABEL[x]})$ [GeV]"); ax.set_ylabel(f"events per {st['bin_width_gev']} GeV (0-{st['axis_max_gev']} GeV in y)")
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    ax.set_title("1D: x only, all y", fontsize=11)
    txt = (f"window {lo:.0f}-{hi:.0f} GeV (shaded / dashed)\n"
           f"2D (3x3 squares): s = {w['s_2d']:.0f}, b = {w['b_2d_smoothed']:.1f}  ->  Z = {w['Z_2d']:.1f}\n"
           f"1D along x: s = {w['s_1d_x']:.0f}, b = {w['b_1d_x_smoothed']:.0f}  ->  Z = {w['Z_1d_x']:.1f}\n"
           f"1D along y: s = {w['s_1d_y']:.0f}, b = {w['b_1d_y_smoothed']:.0f}  ->  Z = {w['Z_1d_y']:.1f}")
    ax.text(0.02, 0.03, txt, transform=ax.transAxes, fontsize=9, va="bottom", ha="left",
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#bbbbbb"))
    fig.suptitle(rf"LQ pair, M = {M} GeV, best pairing: x = $m(\mu_0, {LABEL[x]})$, y = $m(\mu_1, {LABEL[y]})$ "
                 f"({st['bin_width_gev']} GeV squares, {st['lumi_fb']} fb$^{{-1}}$; + = (M, M); white = no signal / no background)",
                 fontsize=12)
    _save(fig, out / f"v2_M{M}_best_{x}{y}")


def fig_raw_side(res, edges, st, M, p, out):
    x, y = p
    r = res[(M, x, y)]; sm = r["summary"]; w = sm["window"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.6), constrained_layout=True)
    b = r["b_raw"]; bp = b[b > 0]
    im = _map(axes[0], edges, np.where(b > 0, b, np.nan), None, LogNorm(max(bp.min(), bp.max() * 1e-6), bp.max()), M)
    fig.colorbar(im, ax=axes[0], shrink=0.8).set_label("background events per square (log)")
    axes[0].set_title(f"Background, RAW simulation: {b.sum():.0f} events", fontsize=11)
    zr = sm["Z_max_2d_raw"] or 0
    im = _map(axes[1], edges, r["Z_raw"], r["mask_raw"], Normalize(0, max(zr, 1e-9)), M, r["window_slice"])
    fig.colorbar(im, ax=axes[1], shrink=0.8).set_label("expected significance Z per square")
    axes[1].set_title(f"Z with raw background: max {zr:.1f}; window Z = {w['Z_2d_raw_bkg']:.1f}\n"
                      f"(white = masked: b <= 0 or MC error > {st['mask_rel_err_raw']:.0%})", fontsize=11)
    for a in axes:
        _labels(a, x, y)
    fig.suptitle(f"SIDE FIGURE, LQ M = {M} GeV: the same as the main figure but with the raw (unsmoothed) background", fontsize=12)
    _save(fig, out / f"v2_M{M}_best_{x}{y}_side_raw_background")


def fig_smoothing_check(smoothing, checks, st, out):
    nd = int(round(st["axis_max_gev"] / BASE))
    e100 = np.arange(0, st["axis_max_gev"] + 50, 100.0)
    fig, axes = plt.subplots(3, 4, figsize=(19, 12), constrained_layout=True)
    for k, p in enumerate(NONEMPTY):
        d = smoothing[p]; ck = checks["".join(p)]
        for a, (ax_name, ax_i) in enumerate((("x", 1), ("y", 0))):
            ax = axes.flat[2 * k + a]
            raw = rebin(d["raw"][:NBASE, :NBASE].sum(ax_i), 2)[: nd // 2]
            e2 = rebin(d["raw_w2"][:NBASE, :NBASE].sum(ax_i), 2)[: nd // 2]
            sm = rebin(d["smooth"].sum(ax_i), 2)[: nd // 2]
            cc = 0.5 * (e100[1:] + e100[:-1])
            ax.stairs(sm, e100, color="#08306b", lw=1.8, label="smoothed")
            ax.errorbar(cc, raw, yerr=np.sqrt(e2), fmt="o", ms=3.5, color="#555555", lw=1, label="raw simulation")
            ax.set_yscale("log"); ax.set_xlim(0, st["axis_max_gev"])
            pos = np.concatenate([raw[raw > 0], sm[sm > 0]])
            ax.set_ylim(max(pos.min() * 0.3, 1e-3), pos.max() * 3)
            mu = "\\mu_0" if ax_name == "x" else "\\mu_1"
            obj = p[0] if ax_name == "x" else p[1]
            ax.set_xlabel(rf"$m({mu}, {LABEL[obj]})$ [GeV]   (pairing {p[0]},{p[1]})")
            ax.set_ylabel("background events per 100 GeV")
            ca = ck["axes"][ax_name]
            ax.set_title(f"total smoothed/raw = {ck['total_ratio_display']:.4f};  "
                         f"$\\chi^2$/ndf = {ca['chi2_ndf_neff_ge_10']:.1f} ({ca['n_bins_neff_ge_10']} well-filled bins)", fontsize=9.5)
            if k == 0 and a == 0:
                ax.legend(frameon=False, fontsize=9)
    fig.suptitle("Smoothed background vs raw SM simulation: 1D projections of each 2D background map (0-1500 GeV; "
                 "chi2 only over 100 GeV bins with >= 10 effective simulated events)", fontsize=12)
    _save(fig, out / "v2_smoothing_check_projections")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--signal-npz", required=True)
    ap.add_argument("--background-npz", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--bin-width-gev", type=int, default=SETTINGS["bin_width_gev"])
    ap.add_argument("--axis-max-gev", type=int, default=SETTINGS["axis_max_gev"])
    ap.add_argument("--smooth-space", choices=["log", "lin"], default=SETTINGS["smooth_space"])
    ap.add_argument("--smooth-width-rel", type=float, default=SETTINGS["smooth_width_rel"])
    ap.add_argument("--smooth-width-gev", type=float, default=SETTINGS["smooth_width_gev"])
    ap.add_argument("--smooth-r-min", type=float, default=SETTINGS["smooth_r_min"])
    ap.add_argument("--smooth-r-full", type=float, default=SETTINGS["smooth_r_full"])
    ap.add_argument("--window-half-bins", type=int, default=SETTINGS["window_half_bins"])
    ap.add_argument("--best-pairing-by", choices=["window", "maxbin"], default=SETTINGS["best_pairing_by"])
    a = ap.parse_args()
    st = dict(SETTINGS)
    for k in ("bin_width_gev", "axis_max_gev", "smooth_space", "smooth_width_rel", "smooth_width_gev",
              "smooth_r_min", "smooth_r_full", "window_half_bins", "best_pairing_by"):
        st[k] = getattr(a, k)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=False)                 # never write into an existing folder
    sig, B, nrec = load(a.signal_npz, a.background_npz)
    res, smoothing, edges, nb = analyse(sig, B, st)
    checks = smoothing_checks(smoothing, st)
    fig_smoothing_check(smoothing, checks, st, out)
    summary = {"settings": st, "n_background_records": nrec, "smoothing_checks": checks, "per_mass": {}}
    arrays = {"edges_gev": edges}
    for M in st["masses_gev"]:
        key = (lambda p: res[(M, *p)]["summary"]["window"]["Z_2d"]) if st["best_pairing_by"] == "window" \
            else (lambda p: res[(M, *p)]["summary"]["Z_max_2d"] or -1)
        best = max(NONEMPTY, key=key)
        fig_grid(res, edges, st, M, out)
        fig_best(res, edges, st, M, best, out)
        fig_raw_side(res, edges, st, M, best, out)
        summary["per_mass"][M] = {"best_pairing": "".join(best),
                                  "pairings": {"".join(p): res[(M, *p)]["summary"] for p in NONEMPTY}}
        for p in NONEMPTY:
            r = res[(M, *p)]
            for k in ("s", "s_w2", "b_smooth", "b_smooth_var", "b_raw", "b_raw_w2", "Z", "Z_with_bkg_mc_unc", "Z_raw", "mask", "mask_raw"):
                arrays[f"M{M}_{''.join(p)}_{k}"] = r[k]
    np.savez_compressed(out / "v2_arrays_s_b_Z.npz", **arrays)
    (out / "v2_summary.json").write_text(json.dumps(summary, indent=1))
    for M in st["masses_gev"]:
        pm = summary["per_mass"][M]
        for pp, v in pm["pairings"].items():
            w = v["window"]
            print(f"M{M} {pp}{' *' if pp == pm['best_pairing'] else '  '} maxZ2D={v['Z_max_2d']:.1f} (raw {v['Z_max_2d_raw'] or 0:.1f}) "
                  f"| window {w['window_gev']}: Z2D={w['Z_2d']:.2f} [s={w['s_2d']:.1f} b={w['b_2d_smoothed']:.2f}] "
                  f"Z1Dx={w['Z_1d_x']:.2f} [s={w['s_1d_x']:.1f} b={w['b_1d_x_smoothed']:.1f}] Z1Dy={w['Z_1d_y']:.2f} "
                  f"| raw-bkg Z2D={w['Z_2d_raw_bkg']:.2f} Z1Dx={w['Z_1d_x_raw_bkg']:.2f} | masked {v['n_masked']}/{v['n_bins']} sig {v['signal_frac_in_masked']:.3f}")


if __name__ == "__main__":
    main()
