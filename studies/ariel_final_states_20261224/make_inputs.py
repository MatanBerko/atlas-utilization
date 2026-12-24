#!/usr/bin/env python
"""BumpNet inputs for the new final states (24 Dec 2026), items 1, 2, 3, 5, 6 (17 histograms).

Data: the 21-22 Dec data (CMS 2016 G+H, Z cut ON, peak removal OFF, tails kept):
      cms_nocuts_20261215/data_builds/zcut_on_peak_off/fullrun_bumpnet.root (sha256 a0c9476f...), whole numbers.
LQ:   the 13 Dec normalised LQToBMu nopeakcut histograms (sigma x L / Sigma genW applied; same files as the 21 Dec
      check 2 and the 16 Dec injection), M500 and M700.
Pseudo-experiments: per bin Poisson(expected LQ) added to the data, 100 per histogram and mass (the 16 Dec method;
for a 1D histogram this has the same distribution as drawing whole events). Seed of histogram h, mass M:
      numpy default_rng(SeedSequence(20261224, spawn_key=(h, M))).poisson(s, size=(100, 1000)), row i = draw i.
No injected plot when the expected LQ events in the histogram are < 1 (MIN_EXPECTED).

    python make_inputs.py --data DATA.root --lq500 LQ500.root --lq700 LQ700.root --out DIR
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import uproot

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fs_common as F  # noqa: E402


def read(path):
    r = uproot.open(path)
    out = {}
    for k in r.keys():
        v, e = r[k].to_numpy()
        assert len(v) == 1000 and np.allclose(e, F.EDGES), k
        out[k.split(";")[0]] = np.asarray(v, dtype=np.float64)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--lq500", required=True)
    ap.add_argument("--lq700", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    D = read(a.data)
    L = {500: read(a.lq500), 700: read(a.lq700)}
    inp, exp, meta = {}, {}, {"seed_rule": f"default_rng(SeedSequence({F.SEED}, spawn_key=(hist_index, mass)))"
                                           f".poisson(s, size=({F.NPE}, 1000)), row i = draw i", "hists": []}
    h = 0
    for item, cat, title, hists in F.ITEMS:
        for im, stem, label in hists:
            name = F.bumpnet_name(im, cat)
            d = D[name]
            assert np.all(d >= 0) and np.array_equal(d, np.round(d)), name
            inp[f"data_only@{item}|{name}"] = d
            exp[f"{item}|{name}|data"] = d
            row = {"hist_index": h, "item": item, "category": cat, "im": im, "stem": stem, "label": label,
                   "name": name, "data_total": float(d.sum())}
            for M in F.MASSES:
                s = L[M].get(name, np.zeros(1000))
                n_exp = float(s.sum())
                row[f"expected_LQ{M}"] = n_exp
                exp[f"{item}|{name}|LQ{M}"] = s
                if n_exp < F.MIN_EXPECTED:
                    row[f"injected_LQ{M}"] = False
                    continue
                row[f"injected_LQ{M}"] = True
                lo, hi = F.signal_region(s)
                row[f"signal_region_LQ{M}_gev"] = [float(F.EDGES[lo]), float(F.EDGES[hi + 1])]
                toys = np.random.default_rng(F.seed_of(h, M)).poisson(s, size=(F.NPE, 1000)).astype(np.float64)
                for i in range(F.NPE):
                    inp[f"pe{i:03d}_LQ{M}@{item}|{name}"] = d + toys[i]
                row[f"median_injected_LQ{M}"] = float(np.median(toys.sum(axis=1)))
            meta["hists"].append(row)
            h += 1
    # reference: the 22 Dec mumu+bb LQ counts (2 muons + 2 b-jets, one entry per event in m(mu1, b1))
    ref = F.bumpnet_name("m0b0", "0e_2m_0j_2b")
    meta["check_mumubb_expected"] = {"LQ500": float(L[500][ref].sum()), "LQ700": float(L[700][ref].sum()),
                                     "22Dec": {"LQ500": 3462.87, "LQ700": 449.97}}
    meta["n_inputs"] = len(inp)
    np.savez_compressed(out / "fs_inputs.npz", **inp)
    np.savez_compressed(out / "fs_expected.npz", **exp)
    (out / "fs_inputs_meta.json").write_text(json.dumps(meta, indent=1))
    for r in meta["hists"]:
        print(f"{r['item']:10s} {r['im']:9s} data {r['data_total']:9.0f}  LQ500 {r['expected_LQ500']:8.2f} "
              f"LQ700 {r['expected_LQ700']:7.2f}  SR500 {r.get('signal_region_LQ500_gev')} SR700 {r.get('signal_region_LQ700_gev')}")
    print(json.dumps(meta["check_mumubb_expected"]), "inputs", len(inp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
