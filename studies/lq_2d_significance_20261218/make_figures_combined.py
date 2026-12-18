#!/usr/bin/env python
"""COMBINED 2D figures (one point per event, the pairing with the most similar masses; lq2d_combined.py).
Same settings and code as v2 (make_figures_v2.py): 100 GeV squares, 0-1500 GeV, adaptive smoothed background as the
main model (raw MC = side figure), white = masked/empty, (M, M) marker, +-1-bin window vs the matching 1D window.

Checks (raise on failure):
  - each event once: per category, the combined map's total equals the total of the single-pairing map of the same
    category (b0b1 / b0j0 / j0j1 from the v1 inputs), signal and background, to 1e-9 relative;
  - smoothed background total = raw total (0-2000 GeV) and within 1 % in the display range.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LogNorm, Normalize  # noqa: E402

import make_figures_v2 as V  # noqa: E402
from make_figures import z_asimov, z_asimov_unc  # noqa: E402

# expected selected events per sample in 16.393 fb^-1 (13 Dec normalised table, all categories)
EXPECTED_SELECTED = {500: 7805.47, 700: 981.478}
XLAB = r"$m(\mu_0, \mathrm{jet})$ [GeV]  (chosen pairing)"
YLAB = r"$m(\mu_1, \mathrm{jet})$ [GeV]  (chosen pairing)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--signal-npz", required=True)            # make_signal_combined.py output
    ap.add_argument("--background-npz", required=True)        # extract_background_combined.py output
    ap.add_argument("--v1-signal-npz", required=True)         # evidence/inputs (single-pairing maps), for the check
    ap.add_argument("--v1-background-npz", required=True)
    ap.add_argument("--v2-summary", required=True)            # for the comparison with the best single pairing
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    st = dict(V.SETTINGS)
    st["pairing"] = "combined: per event, the pairing with the smaller |m(mu0,.) - m(mu1,.)|; tie -> (mu0,A),(mu1,B)"
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    sig, bg = np.load(a.signal_npz), np.load(a.background_npz)
    recs = sorted({k.split("|")[0] for k in bg.files if k.startswith("r")})
    Bw = sum(bg[f"{r}|comb|w"] for r in recs); Bw2 = sum(bg[f"{r}|comb|w2"] for r in recs)

    # ---- check: each event once (combined total == single-pairing total of the same category, summed)
    s1, b1 = np.load(a.v1_signal_npz), np.load(a.v1_background_npz)
    brecs = sorted({k.split("|")[0] for k in b1.files if k.startswith("r")})
    checks = {}
    for M in st["masses_gev"]:
        ref = sum(float(s1[f"s{M}|2d|{p}|w"].sum()) for p in ("b0b1", "b0j0", "j0j1"))
        got = float(sig[f"s{M}|comb|w"].sum())
        checks[f"signal_M{M}"] = {"combined_total": got, "single_pairing_total": ref, "rel_diff": abs(got - ref) / ref}
    ref = sum(float(b1[f"{r}|2d|{p}|w"].sum()) for r in brecs for p in ("b0b1", "b0j0", "j0j1"))
    checks["background"] = {"combined_total": float(Bw.sum()), "single_pairing_total": ref, "rel_diff": abs(Bw.sum() - ref) / ref}
    for k, v in checks.items():
        if v["rel_diff"] > 1e-9:
            raise SystemExit(f"STOP: each-event-once check failed for {k}: {v}")

    f = int(round(st["bin_width_gev"] / V.BASE)); nd = int(round(st["axis_max_gev"] / V.BASE)); nb = nd // f
    edges = np.arange(0, st["axis_max_gev"] + 0.5 * st["bin_width_gev"], st["bin_width_gev"])
    sm, smv, _ = V.smooth(Bw[:V.NBASE, :V.NBASE], Bw2[:V.NBASE, :V.NBASE], st)
    checks["smoothing_total_ratio_0_2000"] = float(sm.sum() / Bw[:V.NBASE, :V.NBASE].sum())
    checks["smoothing_total_ratio_display"] = float(sm[:nd, :nd].sum() / Bw[:nd, :nd].sum())
    if abs(checks["smoothing_total_ratio_display"] - 1) > 0.01:
        raise SystemExit("STOP: smoothed total not within 1 % of raw")
    proj = {}
    for ax_name, ax in (("x", 1), ("y", 0)):
        r = V.rebin(Bw[:V.NBASE, :V.NBASE].sum(ax), 2)[:nb]; e2 = V.rebin(Bw2[:V.NBASE, :V.NBASE].sum(ax), 2)[:nb]
        s_ = V.rebin(sm.sum(ax), 2)[:nb]
        neff = np.where(e2 > 0, r ** 2 / np.where(e2 > 0, e2, 1), 0); ok = neff >= 10
        pulls = np.where(ok, (s_ - r) / np.sqrt(np.where(e2 > 0, e2, np.inf)), np.nan)
        proj[ax_name] = {"raw": r, "raw_unc": np.sqrt(e2), "smooth": s_,
                         "chi2_ndf_neff_ge_10": float(np.nansum(pulls ** 2) / ok.sum()), "n_bins": int(ok.sum())}
    checks["smoothing_projections"] = {k: {"chi2_ndf_neff_ge_10": v["chi2_ndf_neff_ge_10"], "n_bins_neff_ge_10": v["n_bins"]}
                                       for k, v in proj.items()}

    braw, braw2 = V.rebin(Bw[:nd, :nd], f), V.rebin(Bw2[:nd, :nd], f)
    bsm, bsmv = V.rebin(sm[:nd, :nd], f), V.rebin(smv[:nd, :nd], f)
    v2 = json.loads(Path(a.v2_summary).read_text())
    summary = {"settings": st, "checks": checks, "per_mass": {}}
    arrays = {"edges_gev": edges}
    zf = lambda s_, b_: float(z_asimov(np.array([s_]), np.array([b_]))[0])
    for M in st["masses_gev"]:
        S, S2 = sig[f"s{M}|comb|w"], sig[f"s{M}|comb|w2"]
        s = V.rebin(S[:nd, :nd], f)
        mask = bsm <= 0
        with np.errstate(divide="ignore", invalid="ignore"):
            rel = np.where(braw > 0, np.sqrt(braw2) / np.where(braw > 0, braw, 1), np.inf)
        mask_raw = (braw <= 0) | (rel > st["mask_rel_err_raw"])
        Z = np.where(mask, np.nan, z_asimov(s, bsm)); Zr = np.where(mask_raw, np.nan, z_asimov(s, braw))
        Zu = np.where(mask, np.nan, z_asimov_unc(s, bsm, bsmv))
        c, w = V.window_slices(M, nb, st["bin_width_gev"], st["window_half_bins"])
        wb = slice(w.start * f, w.stop * f)
        s2d, b2d, b2dr, b2dv = float(s[w, w].sum()), float(bsm[w, w].sum()), float(braw[w, w].sum()), float(bsmv[w, w].sum())
        s1x, s1y = float(S[wb, :].sum()), float(S[:, wb].sum())
        b1x = float(sm[wb, :].sum() + Bw[wb, V.NBASE:].sum()); b1y = float(sm[:, wb].sum() + Bw[V.NBASE:, wb].sum())
        win = {"window_gev": [float(edges[w.start]), float(edges[w.stop])],
               "s_2d": s2d, "b_2d_smoothed": b2d, "b_2d_raw": b2dr, "b_2d_smoothed_mc_unc": float(np.sqrt(b2dv)),
               "Z_2d": zf(s2d, b2d), "Z_2d_raw_bkg": zf(s2d, b2dr),
               "Z_2d_with_bkg_mc_unc": float(z_asimov_unc(np.array([s2d]), np.array([b2d]), np.array([b2dv]))[0]),
               "s_1d_x": s1x, "b_1d_x_smoothed": b1x, "Z_1d_x": zf(s1x, b1x),
               "s_1d_y": s1y, "b_1d_y_smoothed": b1y, "Z_1d_y": zf(s1y, b1y),
               "Z_1d_x_raw_bkg": zf(s1x, float(Bw[wb, :].sum())), "Z_1d_y_raw_bkg": zf(s1y, float(Bw[:, wb].sum())),
               "signal_total_combined": float(S.sum()),
               "frac_signal_in_window_of_combined": s2d / float(S.sum()),
               "frac_signal_in_window_of_all_selected": s2d / EXPECTED_SELECTED[M],
               "raw_signal_events_in_window": float(V.rebin(sig[f"s{M}|comb|n"][:nd, :nd], f)[w, w].sum())}
        win["Z_1d_best"] = max(win["Z_1d_x"], win["Z_1d_y"])
        best_single = v2["per_mass"][str(M)]["best_pairing"]
        bsw = v2["per_mass"][str(M)]["pairings"][best_single]
        summary["per_mass"][M] = {
            "Z_max_2d": float(np.nanmax(Z)), "Z_max_2d_raw": float(np.nanmax(Zr)), "Z_max_2d_with_bkg_mc_unc": float(np.nanmax(Zu)),
            "n_masked": int(mask.sum()), "n_bins": int(mask.size), "signal_frac_in_masked": float(s[mask].sum() / s.sum()),
            "n_masked_raw": int(mask_raw.sum()), "window": win,
            "best_single_pairing_v2": {"pairing": best_single, "Z_max_2d": bsw["Z_max_2d"], "window": bsw["window"]}}
        for k, v in (("s", s), ("s_w2", V.rebin(S2[:nd, :nd], f)), ("b_smooth", bsm), ("b_smooth_var", bsmv),
                     ("b_raw", braw), ("b_raw_w2", braw2), ("Z", Z), ("Z_with_bkg_mc_unc", Zu), ("Z_raw", Zr),
                     ("mask", mask), ("mask_raw", mask_raw)):
            arrays[f"M{M}_combined_{k}"] = v
        _fig_main(edges, s, bsm, braw, braw2, Z, mask, (w.start, w.stop), win, M, st, out)
        _fig_raw(edges, braw, Zr, mask_raw, (w.start, w.stop), win, M, st, out)
    _fig_smoothing(edges, proj, checks, st, out)
    # ---- side check: the combined choice split by jet category (each category's background smoothed on its own)
    CATS = (("0e_2m_0j_2b", "2 b-jets"), ("0e_2m_1j_1b", "1 b-jet + 1 light jet"), ("0e_2m_2j_0b", "2 light jets"))
    for M in st["masses_gev"]:
        fig, axes = plt.subplots(1, 3, figsize=(17, 5.4), constrained_layout=True)
        cat_res = {}
        for ax, (fs, lab) in zip(axes, CATS):
            Sc = sig[f"s{M}|combcat|{fs}|w"]
            Bc = sum(bg[f"{r}|combcat|{fs}|w"] for r in recs); Bc2 = sum(bg[f"{r}|combcat|{fs}|w2"] for r in recs)
            smc, _, _ = V.smooth(Bc[:V.NBASE, :V.NBASE], Bc2[:V.NBASE, :V.NBASE], st)
            sc, bc = V.rebin(Sc[:nd, :nd], f), V.rebin(smc[:nd, :nd], f)
            mk = bc <= 0
            Zc = np.where(mk, np.nan, z_asimov(sc, bc))
            c, w = V.window_slices(M, nb, st["bin_width_gev"], st["window_half_bins"])
            sw_, bw_ = float(sc[w, w].sum()), float(bc[w, w].sum())
            cat_res[fs] = {"label": lab, "signal_total": float(Sc.sum()), "s_window": sw_, "b_window_smoothed": bw_,
                           "b_window_raw": float(V.rebin(Bc[:nd, :nd], f)[w, w].sum()),
                           "Z_window_2d": zf(sw_, bw_), "Z_max_2d": float(np.nanmax(Zc)),
                           "frac_signal_in_window": sw_ / float(Sc.sum())}
            V._map(ax, edges, Zc, mk, Normalize(0, np.nanmax(Zc)), M, (w.start, w.stop))
            ax.set_title(f"{lab}: window Z = {cat_res[fs]['Z_window_2d']:.1f}\n(s = {sw_:.0f}, b = {bw_:.1f}; "
                         f"{100 * cat_res[fs]['frac_signal_in_window']:.0f} % of its signal in the window)", fontsize=10)
            ax.set_xlabel(XLAB, fontsize=9); ax.set_ylabel(YLAB, fontsize=9)
            fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, np.nanmax(Zc)), cmap=V.CMAP), ax=ax, shrink=0.8).set_label("Z per square")
        fig.suptitle(f"SIDE FIGURE, LQ M = {M} GeV: the combined choice split by jet type (each event once; "
                     f"the main combined plot is the sum of the three)", fontsize=12)
        V._save(fig, out / f"combined_M{M}_side_by_jet_category")
        summary["per_mass"][M]["by_jet_category"] = cat_res
    np.savez_compressed(out / "combined_arrays_s_b_Z.npz", **arrays)
    (out / "combined_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in checks.items() if k != "smoothing_projections"}))
    for M, p in summary["per_mass"].items():
        for fs, v in p["by_jet_category"].items():
            print(f"  M{M} {v['label']:22s} window Z={v['Z_window_2d']:.1f} s={v['s_window']:.1f} b={v['b_window_smoothed']:.2f} (raw {v['b_window_raw']:.2f}) frac={v['frac_signal_in_window']:.3f} maxZ={v['Z_max_2d']:.1f}")
    for M, p in summary["per_mass"].items():
        w = p["window"]; b = p["best_single_pairing_v2"]
        print(f"M{M}: combined maxZ={p['Z_max_2d']:.1f} window Z2D={w['Z_2d']:.1f} (raw bkg {w['Z_2d_raw_bkg']:.1f}) "
              f"[s={w['s_2d']:.1f} b={w['b_2d_smoothed']:.2f}] Z1Dx={w['Z_1d_x']:.1f} Z1Dy={w['Z_1d_y']:.1f} "
              f"frac in window {w['frac_signal_in_window_of_combined']:.3f} (of all selected {w['frac_signal_in_window_of_all_selected']:.3f}) "
              f"masked {p['n_masked']} sig {p['signal_frac_in_masked']:.3f} | best single {b['pairing']}: maxZ {b['Z_max_2d']:.1f} "
              f"window Z2D {b['window']['Z_2d']:.1f} s={b['window']['s_2d']:.1f} b={b['window']['b_2d_smoothed']:.2f} Z1D {b['window']['Z_1d_best']:.1f}")


def _fig_main(edges, s, b, braw, braw2, Z, mask, win_sl, win, M, st, out):
    fig, axes = plt.subplots(1, 4, figsize=(22, 5.8), constrained_layout=True, gridspec_kw={"width_ratios": [1, 1, 1, 1.05]})
    sp = s[s > 0]
    im = V._map(axes[0], edges, np.where(s > 0, s, np.nan), None, LogNorm(max(sp.min(), sp.max() * 1e-4), sp.max()), M)
    fig.colorbar(im, ax=axes[0], shrink=0.75).set_label("signal events per square (log)")
    axes[0].set_title(f"Signal only: {s.sum():.0f} events (each once)", fontsize=11)
    bp = b[b > 0]
    im = V._map(axes[1], edges, np.where(b > 0, b, np.nan), None, LogNorm(max(bp.min(), bp.max() * 1e-6), bp.max()), M)
    fig.colorbar(im, ax=axes[1], shrink=0.75).set_label("background events per square (log)")
    axes[1].set_title(f"Background (smoothed SM simulation): {b.sum():.0f} events", fontsize=11)
    im = V._map(axes[2], edges, Z, mask, Normalize(0, np.nanmax(Z)), M, win_sl)
    fig.colorbar(im, ax=axes[2], shrink=0.75).set_label("expected significance Z per square")
    axes[2].set_title(f"Significance: max Z = {np.nanmax(Z):.1f}", fontsize=11)
    for ax in axes[:3]:
        ax.set_xlabel(XLAB, fontsize=9.5); ax.set_ylabel(YLAB, fontsize=9.5)
    ax = axes[3]
    lo, hi = edges[win_sl[0]], edges[win_sl[1]]
    ax.axvspan(lo, hi, color="#c0392b", alpha=0.08, lw=0)
    cc = 0.5 * (edges[1:] + edges[:-1])
    s1, bs1, br1, e1 = s.sum(1), b.sum(1), braw.sum(1), np.sqrt(braw2.sum(1))
    ax.stairs(bs1, edges, color="#08306b", lw=1.8, label="background, smoothed")
    ax.errorbar(cc, br1, yerr=e1, fmt="o", ms=3.5, color="#555555", lw=1, label="background, raw simulation")
    ax.stairs(s1, edges, color="#6a51a3", lw=2.0, label=f"LQ signal, M = {M} GeV")
    ax.set_yscale("log"); ax.set_xlim(edges[0], edges[-1])
    ax.set_ylim(max(min(bs1[bs1 > 0].min(), s1[s1 > 0].min()) * 0.5, 1e-3), max(bs1.max(), s1.max()) * 3)
    ax.set_xlabel(XLAB, fontsize=9.5); ax.set_ylabel(f"events per {st['bin_width_gev']} GeV (0-{st['axis_max_gev']} GeV in y)")
    ax.legend(frameon=False, fontsize=9, loc="upper right"); ax.set_title("1D: x only, all y", fontsize=11)
    txt = (f"window {lo:.0f}-{hi:.0f} GeV (shaded / dashed)\n"
           f"2D (3x3 squares): s = {win['s_2d']:.0f}, b = {win['b_2d_smoothed']:.1f}  ->  Z = {win['Z_2d']:.1f}\n"
           f"1D along x: s = {win['s_1d_x']:.0f}, b = {win['b_1d_x_smoothed']:.0f}  ->  Z = {win['Z_1d_x']:.1f}\n"
           f"1D along y: s = {win['s_1d_y']:.0f}, b = {win['b_1d_y_smoothed']:.0f}  ->  Z = {win['Z_1d_y']:.1f}\n"
           f"signal in 2D window: {100 * win['frac_signal_in_window_of_combined']:.0f} % of the events in this plot")
    ax.text(0.02, 0.03, txt, transform=ax.transAxes, fontsize=9, va="bottom", ha="left",
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#bbbbbb"))
    fig.suptitle(f"LQ pair, M = {M} GeV, COMBINED: one point per event, the muon-jet pairing with the most similar masses "
                 f"({st['bin_width_gev']} GeV squares, {st['lumi_fb']} fb$^{{-1}}$; + = (M, M); white = no signal / no background)",
                 fontsize=12)
    V._save(fig, out / f"combined_M{M}")


def _fig_raw(edges, braw, Zr, mask_raw, win_sl, win, M, st, out):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.6), constrained_layout=True)
    bp = braw[braw > 0]
    im = V._map(axes[0], edges, np.where(braw > 0, braw, np.nan), None, LogNorm(max(bp.min(), bp.max() * 1e-6), bp.max()), M)
    fig.colorbar(im, ax=axes[0], shrink=0.8).set_label("background events per square (log)")
    axes[0].set_title(f"Background, RAW simulation: {braw.sum():.0f} events", fontsize=11)
    im = V._map(axes[1], edges, Zr, mask_raw, Normalize(0, np.nanmax(Zr)), M, win_sl)
    fig.colorbar(im, ax=axes[1], shrink=0.8).set_label("expected significance Z per square")
    axes[1].set_title(f"Z with raw background: max {np.nanmax(Zr):.1f}; window Z = {win['Z_2d_raw_bkg']:.1f}\n"
                      f"(white = masked: b <= 0 or MC error > {st['mask_rel_err_raw']:.0%})", fontsize=11)
    for a in axes:
        a.set_xlabel(XLAB, fontsize=9.5); a.set_ylabel(YLAB, fontsize=9.5)
    fig.suptitle(f"SIDE FIGURE, LQ M = {M} GeV, combined pairing, raw (unsmoothed) background", fontsize=12)
    V._save(fig, out / f"combined_M{M}_side_raw_background")


def _fig_smoothing(edges, proj, checks, st, out):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), constrained_layout=True)
    cc = 0.5 * (edges[1:] + edges[:-1])
    for ax, (k, lab) in zip(axes, (("x", XLAB), ("y", YLAB))):
        p = proj[k]
        ax.stairs(p["smooth"], edges, color="#08306b", lw=1.8, label="smoothed")
        ax.errorbar(cc, p["raw"], yerr=p["raw_unc"], fmt="o", ms=3.5, color="#555555", lw=1, label="raw simulation")
        ax.set_yscale("log"); ax.set_xlim(edges[0], edges[-1]); ax.set_xlabel(lab, fontsize=9.5)
        ax.set_ylabel("background events per 100 GeV")
        ax.set_title(f"total smoothed/raw = {checks['smoothing_total_ratio_display']:.4f};  $\\chi^2$/ndf = "
                     f"{p['chi2_ndf_neff_ge_10']:.1f} ({p['n_bins']} well-filled bins)", fontsize=10)
    axes[0].legend(frameon=False)
    fig.suptitle("Combined pairing: smoothed background vs raw SM simulation, 1D projections", fontsize=12)
    V._save(fig, out / "combined_smoothing_check_projections")


if __name__ == "__main__":
    main()
