#!/usr/bin/env python
"""2D significance maps for LQ pair production (pp -> LQ LQbar -> (mu b)(mu b)), 18 Dec 2026.

Inputs: signal npz (make_signal.py) and background npz (extract_background.py; summed here over the
77 records in sorted record order). All choices are SETTINGS below (also command-line options).

Significance per 2D bin, expected, no fluctuations (Asimov):
    Z = sqrt(2 [ (s+b) ln(1 + s/b) - s ])
Side check only (not the main map): the same with the background MC statistical uncertainty
sigma_b = sqrt(sum w^2) (Cowan's Asimov formula with an uncertain background):
    Z = sqrt(2 [ (s+b) ln( (s+b)(b+sb2) / (b^2 + (s+b) sb2) ) - (b^2/sb2) ln( 1 + sb2 s / (b (b+sb2)) ) ])
Masking: bins with b <= 0, or with background relative MC stat error sqrt(sum w^2)/b > MASK_REL_ERR.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402

import lq2d_core as C  # noqa: E402

SETTINGS = {
    "masses_gev": [500, 700],
    "bin_width_gev": 50,             # display bin width; must be a multiple of the stored 50 GeV
    "axis_max_gev": 2000,            # display range 0..axis_max on both axes
    "mask_rel_err": 0.50,            # mask bins whose background rel. MC stat error exceeds this
    "mask_b_le_zero": True,          # mask bins with b <= 0 (always on: Z undefined)
    "lumi_fb": 16.393,
    "signal_scale_note": "13 Dec LQ_signals normalisation (sigma x BR x L / sum genWeight), no extra scaling",
    "peak_removal": "none", "z_cut": "none (applies only to same-flavour dilepton masses)",
    "colormap_Z": "Blues", "colormap_yield": "Purples",
}
LABEL = {"b0": "b_0", "b1": "b_1", "j0": "j_0", "j1": "j_1"}


def z_asimov(s, b):
    s, b = np.asarray(s, float), np.asarray(b, float)
    out = np.zeros_like(s)
    ok = b > 0
    ss, bb = s[ok], b[ok]
    val = 2 * ((ss + bb) * np.log1p(ss / bb) - ss)
    out[ok] = np.sqrt(np.clip(val, 0, None)) * np.sign(ss)
    return out


def z_asimov_unc(s, b, sb2):
    s, b, v = (np.asarray(a, float) for a in (s, b, sb2))
    out = np.zeros_like(s)
    ok = (b > 0) & (v > 0)
    ss, bb, vv = s[ok], b[ok], v[ok]
    t1 = (ss + bb) * np.log((ss + bb) * (bb + vv) / (bb * bb + (ss + bb) * vv))
    t2 = (bb * bb / vv) * np.log1p(vv * ss / (bb * (bb + vv)))
    out[ok] = np.sqrt(np.clip(2 * (t1 - t2), 0, None))
    nv = (b > 0) & (v <= 0)
    out[nv] = z_asimov(s[nv], b[nv])
    return out


def rebin2(a, f):
    """Sum f x f blocks of the display part (overflow row/column dropped first)."""
    n = a.shape[0] // f * f
    a = a[:n, :n]
    return a.reshape(n // f, f, n // f, f).sum(axis=(1, 3))


def load(signal_npz, background_npz, st):
    sig, bg = np.load(signal_npz), np.load(background_npz)
    e = sig["edges"]
    if not np.array_equal(e, bg["edges"]):
        raise SystemExit("signal and background edges differ")
    stored_w = e[1] - e[0]
    f = int(round(st["bin_width_gev"] / stored_w))
    if f * stored_w != st["bin_width_gev"]:
        raise SystemExit("bin_width_gev must be a multiple of the stored 50 GeV")
    ndisp = int(round(st["axis_max_gev"] / stored_w))
    if ndisp > len(e) - 2:
        raise SystemExit("axis_max_gev beyond the stored range")
    recs = sorted({k.split("|")[0] for k in bg.files if k.startswith("r")})
    B = {}
    for (x, y) in C.PAIRINGS:
        for k in ("w", "w2", "n"):
            tot = None
            for r in recs:
                a = bg[f"{r}|2d|{x}{y}|{k}"]
                tot = a.copy() if tot is None else tot + a
            B[(x, y, k)] = rebin2(tot[:ndisp, :ndisp], f)
    S = {}
    for m in st["masses_gev"]:
        for (x, y) in C.PAIRINGS:
            for k in ("w", "w2", "n"):
                S[(m, x, y, k)] = rebin2(sig[f"s{m}|2d|{x}{y}|{k}"][:ndisp, :ndisp], f)
    edges = np.arange(0, st["axis_max_gev"] + 0.5 * st["bin_width_gev"], st["bin_width_gev"])
    return S, B, edges, len(recs)


def analyse(S, B, st):
    res = {}
    for m in st["masses_gev"]:
        for (x, y) in C.PAIRINGS:
            s, b, bw2 = S[(m, x, y, "w")], B[(x, y, "w")], B[(x, y, "w2")]
            with np.errstate(divide="ignore", invalid="ignore"):
                rel = np.where(b > 0, np.sqrt(bw2) / np.abs(b), np.inf)
            mask = (b <= 0) | (rel > st["mask_rel_err"])
            z = np.where(mask, np.nan, z_asimov(s, b))
            zu = np.where(mask, np.nan, z_asimov_unc(s, b, bw2))
            empty = (s.sum() == 0) and (b.sum() == 0)
            # 1D along x and along y: projections of the same (displayed) 2D arrays
            sx, bx, bx2 = s.sum(1), b.sum(1), bw2.sum(1)
            sy, by, by2 = s.sum(0), b.sum(0), bw2.sum(0)
            def z1(s1, b1, w1):
                with np.errstate(divide="ignore", invalid="ignore"):
                    r1 = np.where(b1 > 0, np.sqrt(w1) / np.abs(b1), np.inf)
                mk = (b1 <= 0) | (r1 > st["mask_rel_err"])
                return np.where(mk, np.nan, z_asimov(s1, b1)), mk
            zx, mx = z1(sx, bx, bx2)
            zy, my = z1(sy, by, by2)
            def best(zz):
                if np.all(np.isnan(zz)):
                    return None, None
                i = np.unravel_index(np.nanargmax(zz), zz.shape)
                return float(zz[i]), [int(v) for v in i]
            zmax, imax = best(z)
            res[(m, x, y)] = {
                "s": s, "b": b, "b_w2": bw2, "s_w2": S[(m, x, y, "w2")], "Z": z, "Z_with_bkg_mc_unc": zu, "mask": mask,
                "Z_1d_x": zx, "Z_1d_y": zy, "s_1d_x": sx, "b_1d_x": bx, "mask_1d_x": mx,
                "summary": {
                    "empty": bool(empty),
                    "signal_total": float(s.sum()), "background_total": float(b.sum()),
                    "n_bins": int(s.size), "n_masked": int(mask.sum()),
                    "n_masked_b_le_0": int((b <= 0).sum()),
                    "n_masked_relerr_only": int(((b > 0) & mask).sum()),
                    "signal_in_masked_bins": float(s[mask].sum()),
                    "signal_frac_in_masked_bins": float(s[mask].sum() / s.sum()) if s.sum() > 0 else None,
                    "Z_max_2d": zmax, "Z_max_2d_bin": imax,
                    "Z_max_2d_with_bkg_mc_unc": best(zu)[0],
                    "Z_max_1d_x": best(zx)[0], "Z_max_1d_x_bin": best(zx)[1],
                    "Z_max_1d_y": best(zy)[0],
                    "Z_quadsum_2d": float(np.sqrt(np.nansum(z ** 2))) if not empty else None,
                    "Z_quadsum_1d_x": float(np.sqrt(np.nansum(zx ** 2))) if not empty else None,
                }}
    return res


def _ax_labels(ax, x, y, show_y=True):
    ax.set_xlabel(rf"$m(\mu_0, {LABEL[x]})$ [GeV]")
    if show_y:
        ax.set_ylabel(rf"$m(\mu_1, {LABEL[y]})$ [GeV]")


def _draw_map(ax, edges, arr, mask, cmap, norm, M):
    cm = plt.get_cmap(cmap).copy()
    cm.set_bad("#d9d9d9")
    a = np.ma.array(arr.T, mask=mask.T if mask is not None else None)
    im = ax.pcolormesh(edges, edges, a, cmap=cm, norm=norm, shading="flat", rasterized=True)
    ax.plot([M], [M], marker="+", ms=14, mew=1.6, color="#c0392b", zorder=5)
    ax.set_xlim(edges[0], edges[-1]); ax.set_ylim(edges[0], edges[-1]); ax.set_aspect("equal")
    return im


def fig_grid(res, edges, st, m, out):
    zmax = max((r["summary"]["Z_max_2d"] or 0) for (mm, *_), r in res.items() if mm == m)
    norm = plt.Normalize(0, zmax)
    fig, axes = plt.subplots(3, 4, figsize=(15, 11.5), constrained_layout=True)
    for ax, (x, y) in zip(axes.flat, C.PAIRINGS):
        r = res[(m, x, y)]
        if r["summary"]["empty"]:
            ax.set_facecolor("#f4f4f4")
            ax.text(0.5, 0.5, f"no events:\n{x} and {y} never appear together\n(at most 4 objects:\n2 muons + 2 jets)",
                    ha="center", va="center", transform=ax.transAxes, fontsize=9, color="#555")
            ax.set_xlim(edges[0], edges[-1]); ax.set_ylim(edges[0], edges[-1]); ax.set_aspect("equal")
        else:
            im = _draw_map(ax, edges, r["Z"], r["mask"], st["colormap_Z"], norm, m)
            zt = r["summary"]["Z_max_2d"]
            ax.set_title("all bins masked" if zt is None else f"max Z = {zt:.1f}", fontsize=10)
        _ax_labels(ax, x, y)
        ax.tick_params(labelsize=8)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=st["colormap_Z"]), ax=axes, shrink=0.6, pad=0.01)
    cb.set_label("expected significance Z (Asimov)")
    fig.suptitle(f"LQ pair, M = {m} GeV: significance per {st['bin_width_gev']} GeV bin, 12 muon-jet pairings "
                 f"(CMS 2016 G+H simulation, {st['lumi_fb']} fb$^{{-1}}$; grey = masked; + = (M, M))", fontsize=12)
    _save(fig, out / f"lq2d_M{m}_grid_12_pairings")


def fig_best(res, edges, st, m, best, out):
    x, y = best
    r = res[(m, x, y)]
    fig, axes = plt.subplots(1, 3, figsize=(18, 6.2), constrained_layout=True)
    s = r["s"]; b = r["b"]
    spos = s[s > 0]
    im = _draw_map(axes[0], edges, np.where(s > 0, s, np.nan), None, st["colormap_yield"],
                   LogNorm(max(spos.min(), spos.max() * 1e-4), spos.max()), m)
    fig.colorbar(im, ax=axes[0], shrink=0.8).set_label("signal events per bin")
    axes[0].set_title(f"Signal only: {s.sum():.0f} events\n(grey = no signal)", fontsize=11)
    bpos = b[b > 0]
    im = _draw_map(axes[1], edges, np.where(b > 0, b, np.nan), None, st["colormap_yield"],
                   LogNorm(max(bpos.min(), bpos.max() * 1e-6), bpos.max()), m)
    fig.colorbar(im, ax=axes[1], shrink=0.8).set_label("background events per bin (log)")
    axes[1].set_title(f"Background only (SM simulation): {b.sum():.0f} events\n(grey = no simulated background)", fontsize=11)
    im = _draw_map(axes[2], edges, r["Z"], r["mask"], st["colormap_Z"], plt.Normalize(0, r["summary"]["Z_max_2d"]), m)
    fig.colorbar(im, ax=axes[2], shrink=0.8).set_label("expected significance Z")
    axes[2].set_title(f"Significance: max Z = {r['summary']['Z_max_2d']:.1f}\n(grey = masked)", fontsize=11)
    for i, ax in enumerate(axes):
        _ax_labels(ax, x, y)
    fig.suptitle(rf"LQ pair, M = {m} GeV, best pairing: x = $m(\mu_0, {LABEL[x]})$, y = $m(\mu_1, {LABEL[y]})$"
                 f"  ({st['bin_width_gev']} GeV bins, {st['lumi_fb']} fb$^{{-1}}$; + = (M, M))", fontsize=12)
    _save(fig, out / f"lq2d_M{m}_best_{x}{y}_signal_background_Z")


def fig_1d_vs_2d(res, edges, st, m, best, out):
    x, y = best
    r = res[(m, x, y)]
    sm = r["summary"]
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.4), constrained_layout=True,
                             gridspec_kw={"width_ratios": [1.1, 1.1, 1]})
    c = 0.5 * (edges[1:] + edges[:-1])
    ax = axes[0]
    ax.stairs(r["b_1d_x"], edges, color="#555555", lw=1.6, label="background (SM)")
    ax.stairs(r["s_1d_x"], edges, color="#5b3a9e", lw=2.0, label=f"LQ signal, M = {m} GeV")
    ax.set_yscale("log"); ax.set_xlim(edges[0], edges[-1])
    ax.set_xlabel(rf"$m(\mu_0, {LABEL[x]})$ [GeV]"); ax.set_ylabel(f"events per {st['bin_width_gev']} GeV")
    ax.axvline(m, color="#c0392b", lw=1, ls=":")
    ax.legend(frameon=False, fontsize=9); ax.set_title("1D yields: x only (summed over all y)", fontsize=11)
    ax = axes[1]
    ax.stairs(np.nan_to_num(r["Z_1d_x"]), edges, color="#1f4e8c", lw=2.0)
    ax.axvline(m, color="#c0392b", lw=1, ls=":")
    ax.set_xlim(edges[0], edges[-1]); ax.set_ylim(0, max(sm["Z_max_2d"], sm["Z_max_1d_x"]) * 1.1)
    ax.set_xlabel(rf"$m(\mu_0, {LABEL[x]})$ [GeV]"); ax.set_ylabel("expected significance Z per bin")
    ax.set_title(f"1D significance: max Z = {sm['Z_max_1d_x']:.1f}")
    ax.axhline(sm["Z_max_2d"], color="#1f4e8c", lw=1, ls="--")
    ax.text(edges[-1] * 0.98, sm["Z_max_2d"], f"2D max Z = {sm['Z_max_2d']:.1f}", ha="right", va="bottom",
            fontsize=9, color="#333")
    im = _draw_map(axes[2], edges, r["Z"], r["mask"], st["colormap_Z"],
                   plt.Normalize(0, max(sm["Z_max_2d"], sm["Z_max_1d_x"])), m)
    fig.colorbar(im, ax=axes[2], shrink=0.8).set_label("expected significance Z")
    _ax_labels(axes[2], x, y)
    axes[2].set_title(f"2D significance: max Z = {sm['Z_max_2d']:.1f}")
    fig.suptitle(rf"LQ pair, M = {m} GeV, pairing x = $m(\mu_0, {LABEL[x]})$, y = $m(\mu_1, {LABEL[y]})$: "
                 f"1D (left, middle) vs 2D (right); same events, same {st['bin_width_gev']} GeV bins", fontsize=12)
    _save(fig, out / f"lq2d_M{m}_best_{x}{y}_1D_vs_2D")


def _save(fig, stem):
    fig.savefig(str(stem) + ".png", dpi=150)
    fig.savefig(str(stem) + ".pdf")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--signal-npz", required=True)
    ap.add_argument("--background-npz", required=True)
    ap.add_argument("--out-dir", required=True)
    for k in ("bin_width_gev", "axis_max_gev"):
        ap.add_argument("--" + k.replace("_", "-"), type=int, default=SETTINGS[k])
    ap.add_argument("--mask-rel-err", type=float, default=SETTINGS["mask_rel_err"])
    a = ap.parse_args()
    st = dict(SETTINGS, bin_width_gev=a.bin_width_gev, axis_max_gev=a.axis_max_gev, mask_rel_err=a.mask_rel_err)
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    S, B, edges, nrec = load(a.signal_npz, a.background_npz, st)
    res = analyse(S, B, st)
    summary = {"settings": st, "n_background_records": nrec, "per_mass": {}}
    arrays = {"edges_gev": edges}
    for m in st["masses_gev"]:
        cand = [(r["summary"]["Z_max_2d"] or -1, (x, y)) for (mm, x, y), r in res.items() if mm == m]
        best = max(cand)[1]
        fig_grid(res, edges, st, m, out)
        fig_best(res, edges, st, m, best, out)
        fig_1d_vs_2d(res, edges, st, m, best, out)
        summary["per_mass"][m] = {"best_pairing": "".join(best),
                                  "pairings": {f"{x}{y}": res[(m, x, y)]["summary"] for (x, y) in C.PAIRINGS}}
        for (x, y) in C.PAIRINGS:
            r = res[(m, x, y)]
            for k in ("s", "s_w2", "b", "b_w2", "Z", "Z_with_bkg_mc_unc", "mask"):
                arrays[f"M{m}_{x}{y}_{k}"] = r[k]
    np.savez_compressed(out / "lq2d_arrays_s_b_Z.npz", **arrays)
    (out / "lq2d_summary.json").write_text(json.dumps(summary, indent=1))
    for m in st["masses_gev"]:
        p = summary["per_mass"][m]; bs = p["pairings"][p["best_pairing"]]
        print(f"M{m}: best {p['best_pairing']} Z2D={bs['Z_max_2d']:.2f} Z1Dx={bs['Z_max_1d_x']:.2f} "
              f"masked={bs['n_masked']}/{bs['n_bins']} sig_in_masked={bs['signal_frac_in_masked_bins']}")


if __name__ == "__main__":
    main()
