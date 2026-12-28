"""2D plots and the two one-dimensional tests (28 Dec 2026)."""
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.patches import Rectangle

INK, INK2, GRIDC, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
CMAP = LinearSegmentedColormap.from_list("b", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
CMAP.set_under("#eaf3fe")
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": AXIS,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"]})
OBJ = {"e": "electron", "m": "muon", "j": "jet", "b": "b-jet"}


def pretty(im, fs):
    n = {t[-1]: int(t[:-1]) for t in fs.split("_")}
    return " + ".join(OBJ[o] + (f" {int(i) + 1}" if n[o] > 1 else "") for o, i in re.findall(r"([emjb])(\d)", im))


def pretty_fs(fs):
    w = []
    for t in fs.split("_"):
        k = int(t[:-1])
        if k:
            w.append(f"{k} {OBJ[t[-1]]}{'s' if k > 1 else ''}")
    return ", ".join(w)


def edges(mass, bw):
    return np.arange(0, 1.8 * mass + bw, bw)


def bin_width(P, Y, mp, md):
    """50 GeV; 100 GeV if more than half of the filled bins in the plotted range hold fewer than 2 events."""
    h = np.histogram2d(P, Y, bins=(edges(mp, 50), edges(md, 50)))[0]
    return 100 if np.mean(h[h > 0] < 2) > 0.5 else 50


def make(folder, k, fs, pim, mp, dim, md, pw, dw, pn, dn, bw, data, mc, A, B):
    folder.mkdir(parents=True, exist_ok=True)
    pl, dl = pretty(pim, fs), pretty(dim, fs)
    ep, ed = edges(mp, bw), edges(md, bw)
    H = np.histogram2d(*data, bins=(ep, ed))[0]
    HM = np.histogram2d(mc[0], mc[1], bins=(ep, ed), weights=mc[2])[0]
    norm = LogNorm(vmin=1, vmax=max(H.max(), HM.max(), 10))
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 5.6), sharey=True, constrained_layout=True)
    for ax, h, t in ((axs[0], H, "Real data"), (axs[1], HM, "Simulation (no multijet background)")):
        mesh = ax.pcolormesh(ep, ed, np.where(h > 0, h, np.nan).T, cmap=CMAP, norm=norm)
        ax.add_patch(Rectangle((pw[0], dw[0]), pw[1] - pw[0], dw[1] - dw[0], fill=False, ec=ORANGE, lw=2,
                               label="signal window"))
        ax.plot([mp], [md], "+", ms=13, mew=2.2, color=ORANGE, label="expected crossing point")
        ax.set_title(t, loc="left", fontsize=11)
        ax.set_xlabel(f"parent mass: {pl} [GeV]")
        ax.set_xlim(0, ep[-1])
        ax.set_ylim(0, ed[-1])
    axs[0].set_ylabel(f"daughter mass: {dl} [GeV]")
    axs[0].legend(loc="upper left", frameon=False)
    fig.colorbar(mesh, ax=axs, extend="min", label=f"events per {bw} x {bw} GeV", pad=0.01)
    fig.suptitle(f"Pair {k}: parent {mp} GeV to daughter {md} GeV, final state {pretty_fs(fs)}", x=0.01, ha="left", fontsize=13)
    fig.savefig(folder / f"pair_{k}_2D.png", dpi=150)
    plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(12.5, 5.2), constrained_layout=True)
    for ax, t, x, y, xw, xn, yw, e, r, cut, shown in (
            (axs[0], "A", data[0], data[1], pw, pn, dw, ed, A, "parent", dl),
            (axs[1], "B", data[1], data[0], dw, dn, pw, ep, B, "daughter", pl)):
        s = (x >= xw[0]) & (x < xw[1])
        n = s.sum()
        h = np.histogram(y[s], e)[0]
        ax.axvspan(*yw, color=ORANGE, alpha=0.13, lw=0, label="signal window")
        for nb, c, lab in ((xn[0], BLUE, "below"), (xn[1], AQUA, "above")):
            m = (x >= nb[0]) & (x < nb[1])
            if m.any():
                ax.stairs(np.histogram(y[m], e)[0] * n / m.sum(), e, color=c, lw=1.6,
                          label=f"{cut} {nb[0]}–{nb[1]} GeV ({lab}), scaled; {m.sum()} events")
        if "curve" in r:
            ax.stairs(r["curve"], e, color=INK2, lw=2, ls=(0, (4, 2)), label="background estimate (from mass ratios)")
        c = 0.5 * (e[1:] + e[:-1])
        ok = h > 0
        ax.errorbar(c[ok], h[ok], np.sqrt(h[ok]), fmt="o", ms=5, color=INK, lw=1.2,
                    label=f"data, {cut} {xw[0]}–{xw[1]} GeV; {n} events")
        ax.set_title(f"Test {t}: cut on the {cut} mass", loc="left", fontsize=11)
        ax.set_xlabel(f"{'daughter' if t == 'A' else 'parent'} mass: {shown} [GeV]")
        ax.set_ylabel(f"events per {bw} GeV")
        ax.set_xlim(0, e[-1])
        ax.set_ylim(0, ax.get_ylim()[1] * 1.45)
        ax.grid(axis="y", color=GRIDC, lw=0.7)
        ax.set_axisbelow(True)
        ax.legend(loc="upper left", frameon=False, fontsize=8.5)
        ax.text(0.98, 0.97, f"in the box: {int(r['observed'])} observed\n{r['expected']:.1f} ± {r['expected_unc']:.1f} expected",
                transform=ax.transAxes, ha="right", va="top", fontsize=9.5)
    fig.suptitle(f"Pair {k}: parent {mp} GeV to daughter {md} GeV, final state {pretty_fs(fs)}", x=0.01, ha="left", fontsize=13)
    fig.savefig(folder / f"pair_{k}_tests_A_B.png", dpi=150)
    plt.close(fig)
