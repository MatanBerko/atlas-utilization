#!/usr/bin/env python
"""Final style of the decay-chain plots (28 Dec 2026), titles as in ../../realdata_delivery_20261226. Plotting only:
the numbers are recomputed from the event table with ../background.py and must equal ../results/results.csv (test A).
    python make_final.py <data_events.npz> <new delivery folder>"""
import csv
import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, LogNorm  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import background as B  # noqa: E402
import chains as C  # noqa: E402

INK, INK2, ORANGE = "#191919", "#666666", "#f47230"
CMAP = LinearSegmentedColormap.from_list("b", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
OBJ = {"e": "electron", "m": "muon", "j": "jet", "b": "b-jet"}
LUMI = "CMS 2016 data, 16.4 fb⁻¹"
FORBIDDEN = ("parent", "daughter", "real data")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.color": INK})


def mass(im, mu="μ"):
    return "m(" + ", ".join((mu if o == "m" else o) + str(int(i) + 1) for o, i in re.findall(r"([emjb])(\d)", im)) + ")"


def state(fs):
    n = [(int(t[:-1]), OBJ[t[-1]]) for t in fs.split("_")]
    return " + ".join(f"{k} {o}{'s' if k > 1 else ''}" for k, o in n if k)


def exp(e, u):
    r = lambda v: int(round(v, 2) + 0.5)  # noqa: E731  (half up)
    return f"{r(e)} ± {r(u)}" if e >= 100 else f"{e:.1f} ± {u:.1f}"


def figure(fs, line2, bottom, right):
    fig = plt.figure(figsize=(11, 7.6))
    fig.text(0.085, 0.945, state(fs), fontsize=18, weight="bold")
    fig.text(0.085, 0.903, line2, fontsize=13)
    return fig, fig.add_axes([0.085, bottom, right - 0.085, 0.875 - bottom])


def plot_2d(path, fs, sim, sm, pim, pm, x, y):
    ex, ey = np.arange(0, 1.8 * sm + 50, 50.0), np.arange(0, 1.8 * pm + 50, 50.0)
    h = np.histogram2d(x, y, bins=(ex, ey))[0]
    fig, ax = figure(fs, f"{LUMI}  ·  bumps at {sm} and {pm} GeV", 0.09, 0.86)
    m = ax.pcolormesh(ex, ey, np.where(h > 0, h, np.nan).T, cmap=CMAP, norm=LogNorm(1, max(h.max(), 10)))
    ax.set_xlabel(f"{mass(sim)} [GeV]", fontsize=14)
    ax.set_ylabel(f"{mass(pim)} [GeV]", fontsize=14)
    cax = fig.add_axes([0.88, 0.09, 0.022, 0.785])
    fig.colorbar(m, cax=cax).set_label("events per bin (50 x 50 GeV)", fontsize=13)
    fig.savefig(path, dpi=130, facecolor="white")
    plt.close(fig)


def plot_sel(path, fs, sim, pim, pm, sw, pw, x, y):
    e = np.arange(0, sw[1] + 100, 50.0)
    r = B.estimate(x, y, np.ones(len(x)), sw, C.neighbours(sw), pw, e)
    h = np.histogram(y[(x >= sw[0]) & (x < sw[1])], e)[0]
    assert h.sum() == r["n_window"]
    fig, ax = figure(fs, f"{LUMI}  ·  selection: {sw[0]} < {mass(sim)} < {sw[1]} GeV", 0.165, 0.97)
    band = ax.axvspan(*pw, color=ORANGE, alpha=0.18, lw=0)
    line = ax.stairs(r["curve"], e, color=INK2, lw=2.3, ls=(0, (4, 2)))
    c, ok = 0.5 * (e[1:] + e[:-1]), h > 0
    data = ax.errorbar(c[ok], h[ok], np.sqrt(h[ok]), fmt="o", ms=6, color=INK, lw=1.4)
    ax.set_xlabel(f"{mass(pim)} [GeV]", fontsize=14)
    ax.set_ylabel("events / 50 GeV", fontsize=14)
    ax.set_xlim(0, e[-1])
    ax.set_ylim(0, 1.25 * max((h + np.sqrt(h)).max(), r["curve"].max()))
    ax.grid(axis="y", color="#ececec", lw=0.6)
    ax.set_axisbelow(True)
    fig.legend([data, line, band], ["data", "expected without a new particle (from neighbouring mass ranges)", f"{pm} GeV ± 10%"],
               loc="lower center", bbox_to_anchor=(0.5275, 0.015), ncol=3, frameon=False, fontsize=11.5, columnspacing=1.8)
    ax.text(0.985, 0.97, f"in the band:\n{int(r['observed'])} observed\n{exp(r['expected'], r['expected_unc'])} expected",
            transform=ax.transAxes, ha="right", va="top", fontsize=13)
    fig.savefig(path, dpi=130, facecolor="white")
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
    for k, (cand, fs, sim, sm, pim, pm, _n) in C.PAIRS.items():
        x, y = D[f"{fs}|{sim}"].astype(float), D[f"{fs}|{pim}"].astype(float)
        sw, pw = C.window(sm, k, "parent"), C.window(pm, k, "daughter")
        folder = dst / f"candidate_{cand}"
        folder.mkdir(exist_ok=True)
        plot_2d(folder / f"pair_{k}_2D.png", fs, sim, sm, pim, pm, x, y)
        r = plot_sel(folder / f"pair_{k}_selection.png", fs, sim, pim, pm, sw, pw, x, y)
        o, e, u = int(r["observed"]), r["expected"], r["expected_unc"]
        z = B.significance(o, e, u)
        row = {"pair": k, "final_state": state(fs), "selected_mass": mass(sim, "mu"), "selected_mass_bump_gev": sm,
               "plotted_mass": mass(pim, "mu"), "plotted_mass_bump_gev": pm, "selected_range_gev": f"{sw[0]}-{sw[1]}",
               "band_gev": f"{pw[0]}-{pw[1]}", "observed": o, "expected": round(e, 2), "uncertainty": round(u, 2),
               "difference": round(o - e, 2), "significance": round(z, 2)}
        for a, b in (("observed", "observed"), ("expected", "expected_A"), ("uncertainty", "unc_A"), ("difference", "difference_A"),
                     ("significance", "significance_A"), ("selected_range_gev", "parent_window"), ("band_gev", "daughter_window"),
                     ("selected_mass_bump_gev", "parent_gev"), ("plotted_mass_bump_gev", "daughter_gev")):
            if str(row[a]) != full[k][b]:
                raise SystemExit(f"STOP: pair {k} {a}: {row[a]} != {full[k][b]}")
        rows.append(row)
        table.append(f"| {k} | {row['selected_mass']} {sw[0]}-{sw[1]} | {row['plotted_mass']} {pw[0]}-{pw[1]} | {o} | {exp(e, u)} | {z:+.1f} |")
    print("all", len(rows), "pairs equal test A in results/results.csv")
    with open(dst / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    (dst / "README.md").write_text((HERE / "readme_template.md").read_text().replace("TABLE", "\n".join(table)))
    files = [p for p in sorted(dst.rglob("*")) if p.is_file()]
    hits = [(p.name, t) for p in files for t in FORBIDDEN if t.encode() in p.read_bytes().lower() or t in p.name.lower()]
    print("forbidden words in delivered files:", hits or "none")
    if hits:
        raise SystemExit("STOP: forbidden word")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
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
