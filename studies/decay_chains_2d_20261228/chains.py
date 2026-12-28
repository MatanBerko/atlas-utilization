"""Definitions for the decay-chain test (28 Dec 2026): final states, pairs, windows, verdict rule.
Everything here was fixed and committed BEFORE any box count was looked at. numpy only."""
import itertools
import math

ERA = {30521: "G", 30522: "G", 30528: "G", 30529: "G", 30530: "G",      # Run2016G records
       30554: "H", 30555: "H", 30561: "H", 30562: "H", 30563: "H"}      # Run2016H records
# pipeline final state -> its four objects (0 = leading in pT), in the pipeline's naming order e, m, j, b
FS = {"0e_1m_1j_2b": ("m0", "j0", "b0", "b1"), "1e_1m_1j_1b": ("e0", "m0", "j0", "b0"),
      "1e_0m_2j_1b": ("e0", "j0", "j1", "b0"), "1e_0m_1j_2b": ("e0", "j0", "b0", "b1"),
      "1e_0m_3j_0b": ("e0", "j0", "j1", "j2")}
# pair: candidate, final state, parent combination, parent mass, daughter combination, daughter mass, events in both 3-bin bumps
PAIRS = {
    "1":  (1, "0e_1m_1j_2b", "m0j0b0", 1105, "j0b0", 855, 17),
    "2a": (2, "1e_1m_1j_1b", "e0m0j0b0", 1755, "e0j0b0", 1235, 1),
    "2b": (2, "1e_1m_1j_1b", "e0j0b0", 1235, "e0j0", 925, 0),
    "2c": (2, "1e_1m_1j_1b", "e0m0j0b0", 1755, "e0j0", 925, 1),
    "3a": (3, "1e_0m_2j_1b", "e0j1b0", 1845, "e0b0", 775, 2),
    "3b": (3, "1e_0m_1j_2b", "e0j0b0", 1885, "e0b0", 775, 0),
    "4a": (4, "1e_0m_2j_1b", "e0j0j1b0", 2595, "e0j1b0", 1845, 0),
    "4b": (4, "1e_0m_2j_1b", "e0j1b0", 1845, "e0b0", 1455, 0),
    "4c": (4, "1e_0m_2j_1b", "e0j0j1b0", 2595, "e0b0", 1455, 0),
    "5":  (5, "1e_0m_3j_0b", "e0j0j1j2", 2645, "e0j1", 1465, 0),
}


def combos(fs):
    """The stored masses of a four-object final state: 6 pairs, 4 triples, 1 quadruple; with three light jets the
    pipeline stores only these 6 (no pair or triple that skips to the third jet)."""
    if fs == "1e_0m_3j_0b":
        return ["e0j0", "e0j1", "j0j1", "e0j0j1", "j0j1j2", "e0j0j1j2"]
    return ["".join(c) for n in (2, 3, 4) for c in itertools.combinations(FS[fs], n)]


def hist_name(im, fs):
    e, m, j, b = [p[:-1] for p in fs.split("_")]
    return f"ROI_mass_{im}_cat_{e}ex_{m}mx_{j}jx_{b}bx_width_10.0"


def _r10(x):
    return int(math.floor(x / 10 + 0.5)) * 10


def window(mass, pair=None, axis=None):
    """Signal window [lo, hi): mass +-10% rounded to 10 GeV; the parent of pair 1 is 1000-1200."""
    if pair == "1" and axis == "parent":
        return 1000, 1200
    return _r10(0.9 * mass), _r10(1.1 * mass)


def neighbours(w):
    lo, hi = w
    return (2 * lo - hi, lo), (hi, 2 * hi - lo)


# VERDICT RULE (fixed in advance)
#  not enough events to say : in BOTH directions, expected < 10 and observed < 10, or the background estimate has a
#                             relative uncertainty above 50%
#  blob                     : significance >= 3 in both directions A and B
#  no blob                  : everything else (a 2-3 sigma excess in both directions is mentioned as mild)
def verdict(obs, eA, sA, zA, eB, sB, zB):
    def weak(e, s):
        return (e < 10 and obs < 10) or s > 0.5 * e
    if zA >= 3 and zB >= 3:
        return "blob"
    if weak(eA, sA) and weak(eB, sB):
        return "not enough events to say"
    return "no blob"
