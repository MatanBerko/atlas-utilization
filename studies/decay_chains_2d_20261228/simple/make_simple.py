#!/usr/bin/env python
"""Simple version of the decay-chain delivery (28 Dec 2026): real data, test A only. Plotting only, no new numbers.
Numbers are recomputed from the event table with ../background.py and must equal ../results/results.csv, else STOP.
    python make_simple.py <data_events.npz> <new delivery folder>"""
import csv
import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import background as B  # noqa: E402
import chains as C  # noqa: E402
import plots as P  # noqa: E402
from plots import CMAP, GRIDC, INK, INK2, ORANGE, plt  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

plt.rcParams.update({"font.size": 15, "axes.labelsize": 16, "axes.labelcolor": INK, "font.sans-serif": ["Arial", "DejaVu Sans"]})


def mass(im, fs, mu="μ"):
    n = {t[-1]: int(t[:-1]) for t in fs.split("_")}
    return "m(" + ", ".join((mu if o == "m" else o) + (str(int(i) + 1) if n[o] > 1 else "") for o, i in re.findall(r"([emjb])(\d)", im)) + ")"


def exp(e, u):
    r = lambda v: int(round(v, 2) + 0.5)  # noqa: E731  (half up: 34.50 -> 35)
    return f"{r(e)} ± {r(u)}" if e >= 100 else f"{e:.1f} ± {u:.1f}"


def plot_2d(path, fs, pim, mp, dim, md, pw, dw, x, y):
    ex, ey = P.edges(mp, 50), P.edges(md, 50)
    h = np.histogram2d(x, y, bins=(ex, ey))[0]
    fig, ax = plt.subplots(figsize=(9, 6.6), constrained_layout=True)
    m = ax.pcolormesh(ex, ey, np.where(h > 0, h, np.nan).T, cmap=CMAP, norm=LogNorm(1, max(h.max(), 10)))
    ax.add_patch(Rectangle((pw[0], dw[0]), pw[1] - pw[0], dw[1] - dw[0], fill=False, ec=ORANGE, lw=2.5, label="selected windows"))
    ax.plot([mp], [md], "+", ms=16, mew=2.8, color=ORANGE, label="expected crossing point")
    ax.set(xlabel=f"parent mass {mass(pim, fs)} [GeV]", ylabel=f"daughter mass {mass(dim, fs)} [GeV]", xlim=(0, ex[-1]), ylim=(0, ey[-1]))
    ax.set_title(f"Real data: {P.pretty_fs(fs)}", loc="left", fontsize=17)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.27), ncol=2, frameon=False)
    fig.colorbar(m, ax=ax, label="events per 50 x 50 GeV", pad=0.01)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_sel(path, fs, pim, dim, pw, dw, x, y, pn):
    e = np.arange(0, pw[1] + 100, 50.0)
    r = B.estimate(x, y, np.ones(len(x)), pw, pn, dw, e)
    h = np.histogram(y[(x >= pw[0]) & (x < pw[1])], e)[0]
    assert h.sum() == r["n_window"]
    fig, ax = plt.subplots(figsize=(10, 6.6), constrained_layout=True)
    ax.axvspan(*dw, color=ORANGE, alpha=0.18, lw=0, label=f"window {dw[0]}–{dw[1]} GeV")
    ax.stairs(r["curve"], e, color=INK2, lw=2.5, ls=(0, (4, 2)), label="expected background")
    c, ok = 0.5 * (e[1:] + e[:-1]), h > 0
    ax.errorbar(c[ok], h[ok], np.sqrt(h[ok]), fmt="o", ms=7, color=INK, lw=1.6, label="data")
    ax.set_title(f"Events with {mass(pim, fs)} between {pw[0]} and {pw[1]} GeV", loc="left", fontsize=18)
    ax.set(xlabel=f"daughter mass {mass(dim, fs)} [GeV]", ylabel="events per 50 GeV", xlim=(0, e[-1]),
           ylim=(0, 1.42 * max((h + np.sqrt(h)).max(), r["curve"].max())))
    ax.grid(axis="y", color=GRIDC, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(*[q[::-1] for q in ax.get_legend_handles_labels()], loc="upper left", frameon=True, framealpha=1, edgecolor="none")
    ax.text(0.985, 0.975, f"in the window:\n{int(r['observed'])} observed\n{exp(r['expected'], r['expected_unc'])} expected",
            transform=ax.transAxes, ha="right", va="top", bbox=dict(fc="white", ec="none", pad=3))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return r


def main():
    dst = Path(sys.argv[2])
    zp = Path(str(dst) + ".zip")
    if dst.exists() or zp.exists():
        raise SystemExit("STOP: delivery exists")
    D = np.load(sys.argv[1])
    full = {r["pair"]: r for r in csv.DictReader(open(HERE.parent / "results/results.csv"))}
    dst.mkdir()
    rows, table = [], []
    for k, (cand, fs, pim, mp, dim, md, _n) in C.PAIRS.items():
        x, y = D[f"{fs}|{pim}"].astype(float), D[f"{fs}|{dim}"].astype(float)
        pw, dw = C.window(mp, k, "parent"), C.window(md, k, "daughter")
        folder = dst / f"candidate_{cand}"
        folder.mkdir(exist_ok=True)
        plot_2d(folder / f"pair_{k}_2D.png", fs, pim, mp, dim, md, pw, dw, x, y)
        r = plot_sel(folder / f"pair_{k}_selection.png", fs, pim, dim, pw, dw, x, y, C.neighbours(pw))
        o, e, u = int(r["observed"]), r["expected"], r["expected_unc"]
        z = B.significance(o, e, u)
        f = full[k]
        row = {"pair": k, "final_state": P.pretty_fs(fs), "parent": mass(pim, fs, "mu"), "parent_gev": mp,
               "daughter": mass(dim, fs, "mu"), "daughter_gev": md, "parent_window_gev": f"{pw[0]}-{pw[1]}",
               "daughter_window_gev": f"{dw[0]}-{dw[1]}", "observed": o, "expected": round(e, 2), "uncertainty": round(u, 2),
               "difference": round(o - e, 2), "significance": round(z, 2)}
        for a, b in (("observed", "observed"), ("expected", "expected_A"), ("uncertainty", "unc_A"), ("difference", "difference_A"),
                     ("significance", "significance_A"), ("parent_window_gev", "parent_window"), ("daughter_window_gev", "daughter_window")):
            if str(row[a]) != f[b]:
                raise SystemExit(f"STOP: pair {k} {a}: {row[a]} != {f[b]}")
        rows.append(row)
        table.append(f"| {k} | {row['parent']} {pw[0]}-{pw[1]} | {row['daughter']} {dw[0]}-{dw[1]} | {o} | {exp(e, u)} | {z:+.1f} |")
    print("all 10 pairs equal test A in results/results.csv")
    with open(dst / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    (dst / "README.md").write_text((HERE / "readme_template.md").read_text().replace("TABLE", "\n".join(table)))
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        files = [p for p in sorted(dst.rglob("*")) if p.is_file()]
        for p in files:
            z.write(p, p.relative_to(dst.parent))
    with zipfile.ZipFile(zp) as z:
        ok = len(z.namelist()) == len(files) and all(z.read(str(p.relative_to(dst.parent))) == p.read_bytes() for p in files)
    print("plots:", len(list(dst.rglob("*.png"))), "| zip identical to folder:", ok, "| bytes:", zp.stat().st_size,
          "| sha256:", hashlib.sha256(zp.read_bytes()).hexdigest())
    for p in files:
        q = HERE / p.relative_to(dst)
        q.parent.mkdir(exist_ok=True)
        shutil.copy(p, q)


if __name__ == "__main__":
    main()
