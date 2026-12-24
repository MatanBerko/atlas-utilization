#!/usr/bin/env python
"""BumpNet inputs for item 4, m(mu, b, j, j) (24 Dec 2026), from extract_item4.py's histograms.

Data = the item-4 data histogram (whole numbers). LQ expected = Sum _mcw x approved scale (as the 13 Dec
normalisation). Draws exactly as make_inputs.py, hist_index = 100 + position (seeds distinct from items 1-6).
Ariel's correction (24 Dec): item 4 is data alone only (no draws); the expected LQ counts are still recorded.
Data version name 'data_alone' (not 'data_only'): these histograms are not in the 13 Dec data file, so the wrapper's
13 Dec control does not apply to them.
Validation (stops on failure): the reader's m0b0 over all exact labels 0e_2m_<k>j_2b equals the delivered mumu+bb
m(mu1, b1) histogram: data bin for bin, LQ x scale to 1e-9 relative.

    python make_inputs_item4.py --item4 item4_hists.npz --data DATA.root --lq500 .. --lq700 .. --out DIR
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fs_common as F  # noqa: E402
from make_inputs import read  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--item4", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--lq500", required=True)
    ap.add_argument("--lq700", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    X = np.load(a.item4)
    D = read(a.data)
    L = {500: read(a.lq500), 700: read(a.lq700)}
    ref = F.bumpnet_name("m0b0", "0e_2m_0j_2b")
    val = {"data_equal": bool(np.array_equal(X["data|validation_m0b0_all_k"], D[ref]))}
    for M in F.MASSES:
        s = X[f"LQ{M}|validation_m0b0_all_k|w"] * F.SCALES[M]
        val[f"LQ{M}_max_rel_diff"] = float(np.max(np.abs(s - L[M][ref])) / L[M][ref].max())
    print("validation:", val)
    if not (val["data_equal"] and all(v < 1e-9 for k, v in val.items() if k.endswith("diff"))):
        raise SystemExit("STOP: item-4 reader validation failed")
    item, cat, title, hists = F.ITEM4
    inp, exp, meta = {}, {}, {"seed_rule": f"default_rng(SeedSequence({F.SEED}, spawn_key=(hist_index, mass)))"
                                           f".poisson(s, size=({F.NPE}, 1000)), hist_index = 100 + position",
                              "validation": val, "hists": []}
    for j, (im, stem, label) in enumerate(hists):
        h = 100 + j
        name = f"item4_{im}"
        d = X[f"data|{im}"]
        assert np.all(d >= 0) and np.array_equal(d, np.round(d))
        inp[f"data_alone@{item}|{name}"] = d
        exp[f"{item}|{name}|data"] = d
        row = {"hist_index": h, "item": item, "category": cat, "im": im, "stem": stem, "label": label, "name": name,
               "data_total": float(d.sum())}
        for M in F.MASSES:
            s = X[f"LQ{M}|{im}|w"] * F.SCALES[M]
            n_exp = float(s.sum())
            row[f"expected_LQ{M}"] = n_exp
            exp[f"{item}|{name}|LQ{M}"] = s
            row[f"injected_LQ{M}"] = item in F.INJECT_ITEMS and n_exp >= F.MIN_EXPECTED   # item 4: data alone only
            if not row[f"injected_LQ{M}"]:
                continue
            lo, hi = F.signal_region(s)
            row[f"signal_region_LQ{M}_gev"] = [float(F.EDGES[lo]), float(F.EDGES[hi + 1])]
            toys = np.random.default_rng(F.seed_of(h, M)).poisson(s, size=(F.NPE, 1000)).astype(np.float64)
            for i in range(F.NPE):
                inp[f"pe{i:03d}_LQ{M}@{item}|{name}"] = d + toys[i]
            row[f"median_injected_LQ{M}"] = float(np.median(toys.sum(axis=1)))
        meta["hists"].append(row)
        print(row)
    np.savez_compressed(out / "fs_inputs.npz", **inp)
    np.savez_compressed(out / "fs_expected.npz", **exp)
    (out / "fs_inputs_meta.json").write_text(json.dumps(meta, indent=1))
    print("inputs", len(inp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
