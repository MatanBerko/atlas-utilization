"""
CMS NanoAOD muR/muF scale-variation weights (cms-scale-variations, 17 Dec 2026).

The CMS counterpart of upstream PR #46's ATLAS `mc_weighting_config.weight_variation`
(Yuval, commits 724929f/1273e21, NOT merged here): the same four-name interface, but the
weight is found in the NanoAOD branch `LHEScaleWeight` (per event, w_var / w_nominal) and
its position is read from that branch's OWN doc string (its ROOT title), per file. Indices
are never hard-coded: some samples store 9 entries, some 8 (nominal left out, so the later
entries shift down), and generators spell the factors differently, e.g.

  [1] is MUF="1.0" MUR="0.5";                       (MadGraph / aMC@NLO)
  [1] is renscfact=0.5d0 facscfact=1d0 ;           (Powheg)

Names, as in PR #46 (muR x factor, muF x factor; 20 = 2.0, 05 = 0.5, 10 = 1.0):
  GEN_muR_20_muF_10, GEN_muR_05_muF_10   (PR #46's two)
  GEN_muR_10_muF_20, GEN_muR_10_muF_05   (the two muF ones, same naming)

Each variation is stored by the driver as one extra per-entry sibling of every mass
signature (suffix `_mcraw_sc<R><F>`, e.g. `_mcraw_sc20f10`; the sibling regex is
`_mcraw_[a-z0-9]+`), holding LHEScaleWeight[i] (float32 as in the file). A file without
the branch, or whose doc string does not name the variation, gets NO scale siblings and is
recorded as "missing"; the builder then uses the nominal weight with a warning (PR #46's
fallback) and lists the sample.
"""
from __future__ import annotations

import re

SCALE_BRANCH = "LHEScaleWeight"
SCALE_SUMW_BRANCH = "LHEScaleSumw"   # Runs tree: sum(genWeight * LHEScaleWeight[i]) / genEventSumw

# name -> (muR factor, muF factor)
SCALE_VARIATIONS = {
    "GEN_muR_20_muF_10": (2.0, 1.0),
    "GEN_muR_05_muF_10": (0.5, 1.0),
    "GEN_muR_10_muF_20": (1.0, 2.0),
    "GEN_muR_10_muF_05": (1.0, 0.5),
}

# name -> shard sibling suffix (must match multiplicity.py / cms_shard_pruning.py's
# `_mcraw_[a-z0-9]+`, so the existing regroup and prune carry it like any sibling).
SCALE_SIBLING_BY_VARIATION = {
    "GEN_muR_20_muF_10": "_mcraw_sc20f10",
    "GEN_muR_05_muF_10": "_mcraw_sc05f10",
    "GEN_muR_10_muF_20": "_mcraw_sc10f20",
    "GEN_muR_10_muF_05": "_mcraw_sc10f05",
}
SCALE_SIBLING_SUFFIXES = tuple(SCALE_SIBLING_BY_VARIATION.values())

_ENTRY = re.compile(r"\[(\d+)\]\s*is\s*([^;\[]*)")
_FACTOR = r"\s*=\s*\"?\s*([0-9]*\.?[0-9]+(?:[eEdD][+-]?[0-9]+)?)\"?"
_MUR = re.compile(r"(?:MUR|muR|mur|renscfact)" + _FACTOR)
_MUF = re.compile(r"(?:MUF|muF|muf|facscfact)" + _FACTOR)


def _num(text: str) -> float:
    """Fortran '1d0' / '0.20000E+01' / '0.5' -> float."""
    return float(text.replace("d", "e").replace("D", "e"))


def parse_scale_doc(doc: str) -> dict:
    """{index: (muR, muF)} from an LHEScaleWeight doc string. Entries whose factors
    cannot both be read are left out (and so can never be selected)."""
    out = {}
    for m in _ENTRY.finditer(doc or ""):
        idx, text = int(m.group(1)), m.group(2)
        r, f = _MUR.search(text), _MUF.search(text)
        if r and f:
            out[idx] = (_num(r.group(1)), _num(f.group(1)))
    return out


def resolve_scale_indices(doc: str, n_entries: int | None = None) -> dict:
    """Per variation name: its index in this file's LHEScaleWeight, or None.

    Also returns the parsed table and whether the order is the standard one
    (9 entries: muR-major, [k] = (muR, muF) over 0.5, 1, 2; or the same with the
    nominal (1, 1) removed for 8 entries). A doc string listing a factor pair twice,
    or an index beyond n_entries, is refused (None for that variation)."""
    table = parse_scale_doc(doc)
    grid = [0.5, 1.0, 2.0]
    std9 = {i: (r, f) for i, (r, f) in enumerate((r, f) for r in grid for f in grid)}
    std8 = {i: rf for i, rf in enumerate(v for v in std9.values() if v != (1.0, 1.0))}
    pairs = list(table.values())
    duplicated = len(pairs) != len(set(pairs))
    indices = {}
    for name, rf in SCALE_VARIATIONS.items():
        hits = [i for i, v in table.items() if v == rf]
        ok = len(hits) == 1 and not duplicated and (n_entries is None or hits[0] < n_entries)
        indices[name] = hits[0] if ok else None
    return {
        "indices": indices,
        "parsed": {str(k): list(v) for k, v in sorted(table.items())},
        "n_parsed": len(table),
        "standard_order": table == std9 or table == std8,
        "order_kind": "standard-9" if table == std9 else "standard-8-no-nominal" if table == std8
        else "non-standard",
        "doc_entries_match_length": n_entries is None or len(table) == n_entries,
    }
