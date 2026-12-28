#!/usr/bin/env python
"""Final style of the decay-chain plots (28 Dec 2026), titles as in ../../realdata_delivery_20261226. Plotting only,
data only (the version with the background estimate is commit e4827b0). Event counts must equal ../results/results.csv.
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
import chains as C  # noqa: E402

INK = "#191919"
CMAP = LinearSegmentedColormap.from_list("b", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
OBJ = {"e": "electron", "m": "muon", "j": "jet", "b": "b-jet"}
LUMI = "CMS 2016 data, 16.4 fb⁻¹"
# bin widths in GeV (selection plot, 2D plot): pair 1 has enough events for finer bins
BINS, BINS_DEFAULT = {"1": (10, 20)}, (50, 50)
FORBIDDEN = ("parent", "daughter", "real data", "expected background")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.color": INK})


def mass(im, mu="μ"):
    return "m(" + ", ".join((mu if o == "m" else o) + str(int(i) + 1) for o, i in re.findall(r"([emjb])(\d)", im)) + ")"


def state(fs):
    n = [(int(t[:-1]), OBJ[t[-1]]) for t in fs.split("_")]
    return " + ".join(f"{k} {o}{'s' if k > 1 else ''}" for k, o in n if k)


def figure(fs, line2, bottom, right, line3=None):
    fig = plt.figure(figsize=(11, 7.6))
    fig.text(0.085, 0.945, state(fs), fontsize=18, weight="bold")
    fig.text(0.085, 0.903, line2, fontsize=13)
    if line3:
        fig.text(0.085, 0.868, line3, fontsize=11.5)
    top = 0.845 if line3 else 0.875
    return fig, fig.add_axes([0.085, bottom, right - 0.085, top - bottom])


def plot_2d(path, fs, sim, sm, pim, pm, x, y, bw=50):
    xmax, ymax = (np.arange(0, 1.8 * m + 50, 50.0)[-1] for m in (sm, pm))     # axis ranges do not depend on the bin width
    ex, ey = (np.arange(0, np.ceil(v / bw) * bw + bw / 2, float(bw)) for v in (xmax, ymax))   # last bin may pass the axis end
    h = np.histogram2d(x, y, bins=(ex, ey))[0]
    fig, ax = figure(fs, LUMI, 0.09, 0.86,
                     f"BumpNet excesses: {mass(sim)} = {sm} GeV, {mass(pim)} = {pm} GeV")
    m = ax.pcolormesh(ex, ey, np.where(h > 0, h, np.nan).T, cmap=CMAP, norm=LogNorm(1, max(h.max(), 10)))
    ax.set_xlabel(f"{mass(sim)} [GeV]", fontsize=14)
    ax.set_ylabel(f"{mass(pim)} [GeV]", fontsize=14)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    cax = fig.add_axes([0.88, 0.09, 0.022, 0.755])
    fig.colorbar(m, cax=cax).set_label(f"events per bin ({bw} x {bw} GeV)", fontsize=13)
    fig.savefig(path, dpi=130, facecolor="white")
    plt.close(fig)


def plot_sel(path, fs, sim, pim, sw, x, y, bw=50):
    e = np.arange(0, np.arange(0, sw[1] + 100, 50)[-1] + bw / 2, float(bw))
    h = np.histogram(y[(x >= sw[0]) & (x < sw[1])], e)[0]
    fig, ax = figure(fs, f"{LUMI}  ·  selection: {sw[0]} < {mass(sim)} < {sw[1]} GeV", 0.09, 0.97)
    c, ok = 0.5 * (e[1:] + e[:-1]), h > 0
    ax.errorbar(c[ok], h[ok], np.sqrt(h[ok]), fmt="o", ms=6 if bw == 50 else 3.2, color=INK, lw=1.4 if bw == 50 else 0.8)
    ax.set_xlabel(f"{mass(pim)} [GeV]", fontsize=14)
    ax.set_ylabel(f"events / {bw} GeV", fontsize=14)
    ax.set_xlim(0, e[-1])
    ax.set_ylim(0, 1.08 * (h + np.sqrt(h)).max())
    ax.grid(axis="y", color="#ececec", lw=0.6)
    ax.set_axisbelow(True)
    fig.savefig(path, dpi=130, facecolor="white")
    plt.close(fig)
    return int(h.sum())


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
        b1, b2 = BINS.get(k, BINS_DEFAULT)
        plot_2d(folder / f"pair_{k}_2D.png", fs, sim, sm, pim, pm, x, y, b2)
        n = plot_sel(folder / f"pair_{k}_selection.png", fs, sim, pim, sw, x, y, b1)
        o = int(((x >= sw[0]) & (x < sw[1]) & (y >= pw[0]) & (y < pw[1])).sum())
        row = {"pair": k, "final_state": state(fs), "selected_mass": mass(sim, "mu"), "selected_mass_bump_gev": sm,
               "plotted_mass": mass(pim, "mu"), "plotted_mass_bump_gev": pm, "selected_range_gev": f"{sw[0]}-{sw[1]}",
               "counted_range_gev": f"{pw[0]}-{pw[1]}", "observed": o}
        for a, b in ((o, "observed"), (n, "n_events_window_A"), (row["selected_range_gev"], "parent_window"),
                     (row["counted_range_gev"], "daughter_window"), (sm, "parent_gev"), (pm, "daughter_gev")):
            if str(a) != full[k][b]:
                raise SystemExit(f"STOP: pair {k} {b}: {a} != {full[k][b]}")
        rows.append(row)
        table.append(f"| {k} | {row['selected_mass']} {sw[0]}-{sw[1]} | {row['plotted_mass']} | {pm} | {n} |")
    print("all", len(rows), "pairs: events after the selection and in the counted range equal results/results.csv")
    with open(dst / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    (dst / "README.md").write_text((HERE / "readme_template.md").read_text().replace("TABLE", "\n".join(table)))
    files = [p for p in sorted(dst.rglob("*")) if p.is_file()]
    hits = [(p.name, t) for p in files for t in FORBIDDEN if t.encode() in p.read_bytes().lower() or t in p.name.lower()]
    hits += [(p.name, "band") for p in files if p.suffix != ".png" and "band" in p.read_text().lower()]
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
