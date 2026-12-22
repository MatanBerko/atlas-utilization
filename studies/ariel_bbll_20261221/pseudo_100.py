#!/usr/bin/env python
"""100 LQ pseudo-experiments per final state and mass for Ariel's ee+bb / mumu+bb histograms (22 Dec 2026).

Reuses yesterday's (8d197b8) arrays unchanged: the data 1D histograms and the expected LQ signal events/scales.
Pseudo-experiment i (i = 0..99) is drawn EXACTLY as yesterday's single draw (assemble.py), only with another seed:
  N ~ Poisson(mu), mu = expected LQ events in the category; N simulated LQ events drawn with probability
  proportional to their weight (with replacement); each drawn event enters the four 1D histograms once (and the
  2D twice, see make_plots.py). Seed of draw i:
      numpy default_rng(SeedSequence(20261222, spawn_key=(fs_index, mass, i))), fs_index ee_bb=0, mumu_bb=1.
Yesterday's draw (seed SeedSequence(20261221, spawn_key=(fs_index, mass))) is rebuilt by the same function as a
control and must equal yesterday's BumpNet inputs bit for bit.

Writes (to --out):
  pe100_inputs.npz     BumpNet inputs, keys '<version>@<fs>|<histogram name>' (whole numbers), versions:
                       data_only, yday_LQ<M> (yesterday's draw), pe<iii>_LQ<M> (i = 000..099)
  expected_inputs.npz  float arrays '<fs>|<col>|data' and '<fs>|M<M>|<col>|signal' for expected_peak.py
  pe100_draws.json     seeds, mu, drawn N per draw, checks

    python pseudo_100.py --raw ~/Research/bbll_raw_20261221 --out DIR
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bbll_core as C  # noqa: E402

SEED_YDAY, SEED = 20261221, 20261222
FS_INDEX = {"ee_bb": 0, "mumu_bb": 1}
SIGNALS = {"ee_bb": {500: "42267", 700: "42281"}, "mumu_bb": {500: "42411", 700: "42425"}}
NPE = 100


def signal_events(S, rid, fs_key, scale):
    sev = {c: S[f"s{rid}|{fs_key}|{c}"] for c in C.COLS}
    sev["w"] = S[f"s{rid}|{fs_key}|w"] * scale
    assert np.all(sev["w"] >= 0)
    return sev


def draw(sev, seedseq):
    """Yesterday's assemble.py draw, verbatim: returns (N, pseudo-events dict)."""
    mu = float(sev["w"].sum())
    rng = np.random.default_rng(seedseq)
    n = int(rng.poisson(mu))
    idx = rng.choice(len(sev["w"]), size=n, replace=True, p=sev["w"] / sev["w"].sum())
    pe = {c: sev[c][idx] for c in C.COLS}
    pe["w"] = np.ones(n)
    return n, pe


def seed_of(fs_key, mass, i=None):
    if i is None:
        return np.random.SeedSequence(SEED_YDAY, spawn_key=(FS_INDEX[fs_key], mass))
    return np.random.SeedSequence(SEED, spawn_key=(FS_INDEX[fs_key], mass, i))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    raw, out = Path(a.raw).expanduser(), Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    S = np.load(raw / "inputs/signal_events.npz")
    H = np.load(raw / "assembled/bbll_histograms.npz")
    Y = np.load(raw / "assembled/bumpnet_inputs.npz")
    info = json.loads((raw / "assembled/info.json").read_text())
    inp, exp_in = {}, {}
    log = {"seed_rule": f"default_rng(SeedSequence({SEED}, spawn_key=(fs_index, mass, i))), i = 0..{NPE - 1}",
           "yesterday_seed_rule": f"default_rng(SeedSequence({SEED_YDAY}, spawn_key=(fs_index, mass)))",
           "fs_index": FS_INDEX, "cases": {}, "checks": {}}
    yday_equal, n_yday = 0, 0
    for fs_key, (fs, lep) in C.FINAL_STATES.items():
        data1 = {c: H[f"{fs_key}|data_only|1D|{c}|w"] for c in C.HISTS}
        for c in C.HISTS:
            name = C.bumpnet_name(c, fs)
            assert np.array_equal(Y[f"data_only@{fs_key}|{name}"], data1[c])
            inp[f"data_only@{fs_key}|{name}"] = data1[c]
            exp_in[f"{fs_key}|{c}|data"] = data1[c]
        for mass, rid in SIGNALS[fs_key].items():
            scale = info["signals"][rid]["scale_applied"]
            sev = signal_events(S, rid, fs_key, scale)
            mu = float(sev["w"].sum())
            mu_yday = info["pseudo_experiments"][f"{fs_key}|M{mass}"]["expected_events_mu"]
            for c in C.HISTS:
                s1 = H[f"{fs_key}|LQ{mass}_signal|1D|{c}|w"]
                exp_in[f"{fs_key}|M{mass}|{c}|signal"] = s1
            # control: yesterday's draw
            n0, pe0 = draw(sev, seed_of(fs_key, mass))
            assert n0 == info["pseudo_experiments"][f"{fs_key}|M{mass}"]["drawn_events_N"]
            for c in C.HISTS:
                name = C.bumpnet_name(c, fs)
                v = data1[c] + C.hist1d_from_events(pe0, c, use_w=False)[0]
                n_yday += 1
                yday_equal += int(np.array_equal(v, Y[f"data_plus_LQ{mass}@{fs_key}|{name}"]))
                inp[f"yday_LQ{mass}@{fs_key}|{name}"] = v
            ns, sig_tot = [], {c: [] for c in C.HISTS}
            for i in range(NPE):
                n, pe = draw(sev, seed_of(fs_key, mass, i))
                ns.append(n)
                for c in C.HISTS:
                    name = C.bumpnet_name(c, fs)
                    p1 = C.hist1d_from_events(pe, c, use_w=False)[0]
                    sig_tot[c].append(float(p1.sum()))
                    v = data1[c] + p1
                    assert np.all(v - data1[c] >= 0) and np.array_equal(v, np.round(v))
                    inp[f"pe{i:03d}_LQ{mass}@{fs_key}|{name}"] = v
            log["cases"][f"{fs_key}|M{mass}"] = {
                "record": rid, "scale": scale, "expected_events_mu": mu, "expected_events_mu_yesterday": mu_yday,
                "mu_equal_yesterday": mu == mu_yday, "drawn_N": ns, "median_N": float(np.median(ns)),
                "mean_N": float(np.mean(ns)), "min_N": int(min(ns)), "max_N": int(max(ns)),
                "median_injected_in_histogram": {c: float(np.median(v)) for c, v in sig_tot.items()},
                "expected_in_histogram": {c: float(exp_in[f"{fs_key}|M{mass}|{c}|signal"].sum()) for c in C.HISTS}}
    log["checks"]["yesterday_draw_inputs_bit_identical"] = f"{yday_equal}/{n_yday}"
    log["checks"]["expected_mu_equal_yesterday"] = all(v["mu_equal_yesterday"] for v in log["cases"].values())
    log["n_inputs"] = len(inp)
    np.savez_compressed(out / "pe100_inputs.npz", **inp)
    np.savez_compressed(out / "expected_inputs.npz", **exp_in)
    (out / "pe100_draws.json").write_text(json.dumps(log, indent=1))
    print(json.dumps(log["checks"]), len(inp))
    for k, v in log["cases"].items():
        print(k, "mu %.2f (yesterday %.2f)" % (v["expected_events_mu"], v["expected_events_mu_yesterday"]),
              "N median %.1f mean %.1f range %d-%d" % (v["median_N"], v["mean_N"], v["min_N"], v["max_N"]))
    return 0 if yday_equal == n_yday and log["checks"]["expected_mu_equal_yesterday"] else 1


if __name__ == "__main__":
    sys.exit(main())
