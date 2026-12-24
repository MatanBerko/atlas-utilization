"""Shared definitions for Ariel's corrected LQ test and new final states (24 Dec 2026).

Only the b-mu leptoquark (LQToBMu, records 42411 = M500, 42425 = M700, pair production) is injected.
Categories are the pipeline's (upstream40: at most 4 objects; leptons and b-jets fill the slots first, light jets
only the slots left, services/calculations/physics_calcs.py::limit_particles_in_fs). Histogram names are the
pipeline's BumpNet names (index 0 = leading in pT). Item 4 (mumu b b j j) is not a pipeline category: see
extract_item4.py.
"""
from __future__ import annotations

import re

import numpy as np

EDGES = np.linspace(0, 10000, 1001)
CENT = 0.5 * (EDGES[:-1] + EDGES[1:])
SEED = 20261224
NPE = 100
MASSES = (500, 700)
RECORDS = {500: "42411", 700: "42425"}
SCALES = {500: 0.126782, 700: 0.125892}      # approved 13 Dec (normalise_lq_nopeakcut.py), = sigma x L / Sigma genW
MIN_EXPECTED = 1.0                            # below this many expected LQ events: no injected plot
# Ariel's correction (24 Dec): the b-mu LQ is injected ONLY in the mu mu + b final states; all others data alone only
INJECT_ITEMS = ("5_mumub", "6_mumubb")

# (item folder, pipeline category, plain title, [(IM, file stem, axis label)])
ITEMS = [
    ("1_emubb", "1e_1m_0j_2b", "1 electron + 1 muon + 2 b-jets",
     [("e0b0", "1D_e_b1", "m(e, b1)"), ("e0b1", "1D_e_b2", "m(e, b2)"),
      ("m0b0", "1D_mu_b1", "m(μ, b1)"), ("m0b1", "1D_mu_b2", "m(μ, b2)")]),
    ("2_mumubj", "0e_2m_1j_1b", "2 muons + 1 b-jet + 1 jet",
     [("m0b0", "1D_mu1_b", "m(μ1, b)"), ("m1b0", "1D_mu2_b", "m(μ2, b)"),
      ("m0j0", "1D_mu1_j", "m(μ1, j)"), ("m1j0", "1D_mu2_j", "m(μ2, j)")]),
    ("3_mumujj", "0e_2m_2j_0b", "2 muons + 2 jets (no b-jet)",
     [("m0j0", "1D_mu1_j1", "m(μ1, j1)"), ("m0j1", "1D_mu1_j2", "m(μ1, j2)"),
      ("m1j0", "1D_mu2_j1", "m(μ2, j1)"), ("m1j1", "1D_mu2_j2", "m(μ2, j2)")]),
    ("5_mumub", "0e_2m_0j_1b", "2 muons + 1 b-jet",
     [("m0b0", "1D_mu1_b", "m(μ1, b)"), ("m1b0", "1D_mu2_b", "m(μ2, b)")]),
    ("6_mumubb", "0e_2m_0j_2b", "2 muons + 2 b-jets",
     [("m0m1", "1D_mumu", "m(μ1, μ2)"), ("b0b1", "1D_bb", "m(b1, b2)"),
      ("m0m1b0b1", "1D_mumubb", "m(μ1, μ2, b1, b2)")]),
]
ITEM4 = ("4_mumubbjj", "0e_2m_2j_2b (cap 6)", "2 muons + 2 b-jets + 2 jets",
         [("m0j0j1b0", "1D_mu1_b1_jj", "m(μ1, b1, j1, j2)"), ("m0j0j1b1", "1D_mu1_b2_jj", "m(μ1, b2, j1, j2)"),
          ("m1j0j1b0", "1D_mu2_b1_jj", "m(μ2, b1, j1, j2)"), ("m1j0j1b1", "1D_mu2_b2_jj", "m(μ2, b2, j1, j2)")])


def bumpnet_name(im: str, cat: str) -> str:
    parts = re.findall(r"(\d+)([emjb])", cat)
    return f"ROI_mass_{im}_cat_" + "_".join(f"{n}{p}x" for n, p in parts) + "_width_10.0"


def signal_region(s):
    """(first, last) bin index, inclusive: contiguous bins around argmax(s) with s >= 0.5 max(s) (22 Dec rule)."""
    k = int(np.argmax(s))
    half = 0.5 * s[k]
    lo, hi = k, k
    while lo > 0 and s[lo - 1] >= half:
        lo -= 1
    while hi < len(s) - 1 and s[hi + 1] >= half:
        hi += 1
    return lo, hi


def seed_of(hist_index: int, mass: int):
    return np.random.SeedSequence(SEED, spawn_key=(hist_index, mass))
