"""Normalise the 7 delivered LQ -> b mu "nopeakcut" files (12 Dec 2026) to sigma x BR x 16.393 fb^-1.

Matan's decisions, 13 Dec 2026 (after his hand check of xsec_prep/XSEC_PROPOSAL.md):
  Q1 = P1 (beta = 1), Q2 = NLO+NNLL (NNLL-fast-LQ grid_NNPDF31, column 17), Q3 = S1 (LO generator value / 2).
Approved weight scales (fixed inputs, NOT recomputed here; they are only cross-checked):
  pair  M-500/700/1000/1300/1500: 0.126782, 0.125892, 0.123232, 0.116088, 0.106680
  single M-1600 / M-2000:        0.16393, 0.16393

Per histogram: contents x scale, Sumw2 x scale^2. Names, titles, binning (0-10 TeV, 10 GeV), fEntries (raw fill count)
are unchanged. Written with the background builder's own writer (to_writable_th1d) and read-back check
(verify_written_th1d).

Checks (all raise on failure):
  1. scale cross-checks: approved scale == round(sigma x L / sum genWeight, 6 significant digits); pair sigma == grid col 17.
  2. per histogram: same key set; TH1D; same edges, title, fEntries; new contents == old x scale and
     new Sumw2 == old x scale^2 (rtol 1e-15); no NaN/inf; no negative content or Sumw2; under/overflow zero.
  3. per sample: expected yield = sigma x L x (sum w selected / sum genWeight), with w = genWeight x L1PreFiringWeight_Nom
     (the weight the histograms were filled with; from the 12 Dec event audit); and the normalised m0b0 histograms
     summed over all final states / expected yield == the 12 Dec mu_b_fraction_of_selected.

Usage (conda env hep, from the repo root):
  python -I studies/lq_signals_20261212/normalise_20261213/normalise_lq_nopeakcut.py \
      --in-dir ~/Desktop/CMS_LQ_signals_2026-12-12 --out-dir ~/Desktop/CMS_LQ_signals_normalised_2026-12-13
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import pathlib
import re
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
import uproot  # noqa: E402

from studies.cms_mc_weights_v3.deliver.weighted_histograms import (  # noqa: E402
    to_writable_th1d, verify_written_th1d)

HERE = pathlib.Path(__file__).resolve().parent
LQ = HERE.parent
GRID = LQ / "xsec_prep" / "sources" / "nnllfast-lq-1.1_grid_NNPDF31.txt"
TABLE_12DEC = LQ / "delivery_20261212" / "CMS_2016GH_LQToBMu_signals_table_2026-12-12.csv"
LUMI_FB = 16.393
LUMI_PB = LUMI_FB * 1e3
IN_TAG, OUT_TAG = "2026-12-12", "2026-12-13"
MUB = re.compile(r"^ROI_mass_m0b0_cat_")

# Approved by Matan, 13 Dec 2026.
APPROVED_SCALE = {
    "LQToBMu_M-500_pair": 0.126782,
    "LQToBMu_M-700_pair": 0.125892,
    "LQToBMu_M-1000_pair": 0.123232,
    "LQToBMu_M-1300_pair": 0.116088,
    "LQToBMu_M-1500_pair": 0.106680,
    "LQToBMu_M-1600_single": 0.16393,
    "LQToBMu_M-2000_single": 0.16393,
}
BETA = 1.0  # Q1 = P1


def sig6(x: float) -> float:
    return float(f"{x:.6g}")


def read_grid() -> dict:
    g = {}
    for line in GRID.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        v = [float(x) for x in line.split()]
        g[int(v[0])] = v
    return g


def pair_xsec(grid: dict, mass: int) -> dict:
    v = grid[mass]
    c = v[16]                      # column 17: NLO+NNLL, mu = M
    var = v[17:23]                 # columns 18-23: 6 scale variations
    up, dn = max(var) - c, min(var) - c
    if up * dn > 0:                # same sign: symmetric max, as NNLLfast_LQ.py does
        up = max(abs(up), abs(dn))
        dn = -up
    return {"sigma_pb": c, "scale_up_pb": up, "scale_down_pb": dn, "pdf_rel": v[23],
            "pdf_pb": v[23] * c, "order": "NLO+NNLL (QCD)",
            "source": "NNLL-fast-LQ v1.1 grid_NNPDF31, row %d, column 17; arXiv:2002.08971, arXiv:2108.11404" % mass}


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_hists(path: pathlib.Path) -> dict:
    out = {}
    with uproot.open(str(path)) as f:
        for k, cls in f.classnames().items():
            name = k.split(";")[0]
            if cls != "TH1D":
                raise AssertionError(f"{path.name}: {name} is {cls}, expected TH1D")
            if name in out:
                raise AssertionError(f"{path.name}: duplicate key {name}")
            h = f[k]
            out[name] = {
                "values": np.asarray(h.values(flow=True), dtype=np.float64),
                "sumw2": np.asarray(h.member("fSumw2"), dtype=np.float64),
                "edges": np.asarray(h.axis().edges(), dtype=np.float64),
                "title": h.member("fTitle"),
                "entries": float(h.member("fEntries")),
            }
    return out


def finite_nonneg(name: str, what: str, a: np.ndarray) -> None:
    if not np.all(np.isfinite(a)):
        raise AssertionError(f"{name}: {what} has NaN/inf")
    if np.any(a < 0):
        raise AssertionError(f"{name}: {what} has negative entries")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--report", default=str(HERE / "normalise_report.json"))
    a = ap.parse_args()
    in_dir, out_dir = pathlib.Path(a.in_dir).expanduser(), pathlib.Path(a.out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=False)   # refuse to touch an existing folder

    grid = read_grid()
    rows = {r["sample"]: r for r in csv.DictReader(open(TABLE_12DEC))}
    assert set(rows) == set(APPROVED_SCALE), (sorted(rows), sorted(APPROVED_SCALE))

    report, table = {}, []
    for sample, scale in APPROVED_SCALE.items():
        r = rows[sample]
        mass = int(re.search(r"M-(\d+)_", sample).group(1))
        n = int(r["events_generated"])
        sum_gw = float(r["sum_genWeight"])
        sum_w_sel = float(r["sum_genWeight_x_L1PreFiringWeight_Nom_selected"])
        mub_frac_12dec = float(r["mu_b_fraction_of_selected"])

        if sample.endswith("_pair"):
            xs = pair_xsec(grid, mass)
        else:
            gen = sum_gw / n
            xs = {"sigma_pb": gen / 2.0, "scale_up_pb": None, "scale_down_pb": None, "pdf_rel": None, "pdf_pb": None,
                  "order": "LO (generator)",
                  "source": "MadGraph LO generator value sum(genWeight)/N = %.6g pb divided by 2 (width factor 2, "
                            "xsec_prep/XSEC_PROPOSAL.md section 1)" % gen}
        sigma_br = xs["sigma_pb"] * BETA ** 2
        exact_scale = sigma_br * LUMI_PB / sum_gw
        # check 1: the approved number is this sigma x L / sum genWeight, to its 6 printed digits
        if sig6(exact_scale) != scale:
            raise AssertionError(f"{sample}: approved scale {scale} != sigma x L / sumGW = {exact_scale:.8g}")

        src = in_dir / f"CMS_2016GH_{sample}_signal_nopeakcut_{IN_TAG}.root"
        dst = out_dir / f"CMS_2016GH_{sample}_signal_nopeakcut_normalised_{OUT_TAG}.root"
        old = read_hists(src)

        hists, expected = {}, {}
        s2 = scale * scale
        for name, h in old.items():
            for what in ("values", "sumw2"):
                if h[what][0] != 0 or h[what][-1] != 0:
                    raise AssertionError(f"{src.name}: {name} has non-zero under/overflow {what}")
            v = h["values"][1:-1] * scale
            w2 = h["sumw2"][1:-1] * s2
            hists[name] = to_writable_th1d(v, w2, h["edges"], h["title"], h["entries"])
            expected[name] = (v, w2)
        with uproot.recreate(str(dst)) as fout:
            for name in sorted(hists):
                fout[name] = hists[name]
        verify_written_th1d(str(dst), expected)  # background builder's read-back assertion

        # check 2: independent re-read, old vs new, every histogram
        new = read_hists(dst)
        if set(new) != set(old):
            raise AssertionError(f"{dst.name}: key sets differ ({len(new)} vs {len(old)})")
        max_rel_v = max_rel_w2 = 0.0
        for name, h in old.items():
            g = new[name]
            if not np.array_equal(g["edges"], h["edges"]):
                raise AssertionError(f"{name}: edges differ")
            if g["title"] != h["title"] or g["entries"] != h["entries"]:
                raise AssertionError(f"{name}: title/fEntries changed")
            for what, f in (("values", scale), ("sumw2", s2)):
                want = h[what] * f
                if not np.allclose(g[what], want, rtol=1e-15, atol=0.0):
                    raise AssertionError(f"{name}: {what} != old x scale")
                nz = want != 0
                if nz.any():
                    rel = float(np.max(np.abs(g[what][nz] / want[nz] - 1.0)))
                    if what == "values":
                        max_rel_v = max(max_rel_v, rel)
                    else:
                        max_rel_w2 = max(max_rel_w2, rel)
                finite_nonneg(name, what, g[what])
                if g[what][0] != 0 or g[what][-1] != 0:
                    raise AssertionError(f"{name}: {what} under/overflow not zero")
        edges0 = next(iter(new.values()))["edges"]
        grid_ok = all(len(h["edges"]) == 1001 and h["edges"][0] == 0.0 and h["edges"][-1] == 10000.0
                      for h in new.values())
        if not grid_ok:
            raise AssertionError(f"{dst.name}: not the 0-10 TeV 1000-bin grid")

        # check 3: yields
        yield_formula = sigma_br * LUMI_PB * (sum_w_sel / sum_gw)
        yield_files = scale * sum_w_sel
        mub_new = sum(float(h["values"].sum()) for nm, h in new.items() if MUB.match(nm))
        mub_old = sum(float(h["values"].sum()) for nm, h in old.items() if MUB.match(nm))
        mub_frac_new = mub_new / yield_files
        if not math.isclose(mub_frac_new, mub_frac_12dec, rel_tol=1e-12):
            raise AssertionError(f"{sample}: m0b0 fraction {mub_frac_new} != 12 Dec {mub_frac_12dec}")
        if not math.isclose(mub_new, mub_old * scale, rel_tol=1e-12):
            raise AssertionError(f"{sample}: m0b0 sum not scaled")

        rep = {
            "sample": sample, "record": r["record"], "mass_gev": mass,
            "production": "pair" if sample.endswith("_pair") else "single",
            **xs, "beta": BETA, "sigma_x_br_pb": sigma_br, "lumi_fb": LUMI_FB,
            "events_generated": n, "sum_genWeight": sum_gw,
            "sum_w_selected": sum_w_sel, "weight_scale_applied": scale, "weight_scale_unrounded": exact_scale,
            "expected_yield_selected_formula": yield_formula, "expected_yield_selected_with_applied_scale": yield_files,
            "yield_rel_diff_rounding": yield_files / yield_formula - 1.0,
            "n_histograms": len(new), "max_rel_diff_contents": max_rel_v, "max_rel_diff_variances": max_rel_w2,
            "m0b0_sum_normalised": mub_new, "m0b0_fraction_of_yield": mub_frac_new,
            "m0b0_fraction_12dec": mub_frac_12dec,
            "input_file": src.name, "input_sha256": sha256(src),
            "output_file": dst.name, "output_sha256": sha256(dst),
            "all_checks_pass": True,
        }
        report[sample] = rep
        table.append(rep)
        print(f"{sample:24s} scale={scale:<9g} sigmaxBR={sigma_br:.6g} pb  hists={len(new)}  "
              f"max rel diff c={max_rel_v:.1e} v={max_rel_w2:.1e}  yield={yield_formula:.6g} "
              f"(files {yield_files:.6g})  m0b0 frac {mub_frac_new:.6f} == 12 Dec {mub_frac_12dec:.6f}", flush=True)

    cols = ["sample", "record", "mass_gev", "production", "sigma_pb", "scale_up_pb", "scale_down_pb", "pdf_rel",
            "pdf_pb", "order", "source", "beta", "sigma_x_br_pb", "lumi_fb", "events_generated", "sum_genWeight",
            "sum_w_selected", "weight_scale_applied", "expected_yield_selected_formula",
            "expected_yield_selected_with_applied_scale", "n_histograms", "m0b0_fraction_of_yield", "output_file"]
    tpath = out_dir / f"CMS_2016GH_LQToBMu_signals_normalised_table_{OUT_TAG}.csv"
    with open(tpath, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for rep in table:
            w.writerow({k: ("" if rep[k] is None else rep[k]) for k in cols})
    pathlib.Path(a.report).write_text(json.dumps({"all_pass": True, "samples": report}, indent=1))
    print(f"ALL CHECKS PASS; table {tpath}; report {a.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
