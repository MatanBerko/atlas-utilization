#!/usr/bin/env python
"""Unit checks for the CMS scale-variation code (run: PYTHONPATH=. python <this file>)."""
from __future__ import annotations

import pathlib
import sys
import tempfile

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from studies.cms_datasets.common.scale_weights import resolve_scale_indices  # noqa: E402
from studies.cms_mc_weights_v3.deliver import build_mc_delivery as bmd  # noqa: E402
from services.storage.sqlite_shards import SqliteArrayShardWriter  # noqa: E402

DOC8 = ('LHE scale variation weights (w_var / w_nominal); [0] is MUF="0.5" MUR="0.5"; [1] is MUF="1.0" '
        'MUR="0.5"; [2] is MUF="2.0" MUR="0.5"; [3] is MUF="0.5" MUR="1.0"; [4] is MUF="2.0" MUR="1.0"; '
        '[5] is MUF="0.5" MUR="2.0"; [6] is MUF="1.0" MUR="2.0"; [7] is MUF="2.0" MUR="2.0"')
DOC9P = ('LHE scale variation weights (w_var / w_nominal); [0] is renscfact=0.5d0 facscfact=0.5d0 ; '
         '[1] is renscfact=0.5d0 facscfact=1d0 ; [2] is renscfact=0.5d0 facscfact=2d0 ; [3] is '
         'renscfact=1d0 facscfact=0.5d0 ; [4] is renscfact=1d0 facscfact=1d0 ; [5] is renscfact=1d0 '
         'facscfact=2d0 ; [6] is renscfact=2d0 facscfact=0.5d0 ; [7] is renscfact=2d0 facscfact=1d0 ; '
         '[8] is renscfact=2d0 facscfact=2d0 ')
FAILS = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


r8, r9 = resolve_scale_indices(DOC8, 8), resolve_scale_indices(DOC9P, 9)
check("8-entry indices", r8["indices"] == {"GEN_muR_20_muF_10": 6, "GEN_muR_05_muF_10": 1,
                                           "GEN_muR_10_muF_20": 4, "GEN_muR_10_muF_05": 3})
check("8-entry kind", r8["order_kind"] == "standard-8-no-nominal")
check("9-entry powheg indices", r9["indices"] == {"GEN_muR_20_muF_10": 7, "GEN_muR_05_muF_10": 1,
                                                  "GEN_muR_10_muF_20": 5, "GEN_muR_10_muF_05": 3})
check("9-entry kind", r9["order_kind"] == "standard-9")
e = resolve_scale_indices("LHE scale variation weights (w_var / w_nominal)", 0)
check("empty doc -> all missing", all(v is None for v in e["indices"].values()))
check("index beyond length refused", resolve_scale_indices(DOC9P, 5)["indices"]["GEN_muR_20_muF_10"] is None)
dup = DOC9P + "; [9] is renscfact=2d0 facscfact=1d0 ;"
check("duplicated pair refused", resolve_scale_indices(dup, 10)["indices"]["GEN_muR_20_muF_10"] is None)


def job(fi, idx, sumw=None, gsw=None):
    info = {"indices": {"GEN_muR_20_muF_10": idx}, "order_kind": "standard-9", "n_entries": 9}
    if sumw is not None:
        info["runs_lhe_scale_sumw"], info["runs_gen_event_sumw_per_entry"] = sumw, gsw
    return {"file_index": fi, "metadata": {"mc_scale_weights": info}}


p = bmd.scale_variation_plan("1", [job(0, None), job(1, None)], "GEN_muR_20_muF_10", "rate+shape")
check("missing -> nominal, warning", not p["available"] and p["sibling"] is None and p["factor"] == 1.0)
try:
    bmd.scale_variation_plan("1", [job(0, 7), job(1, None)], "GEN_muR_20_muF_10", "rate+shape")
    check("mixed files STOP", False)
except SystemExit:
    check("mixed files STOP", True)
try:
    bmd.scale_variation_plan("1", [{"file_index": 0, "metadata": {}}], "GEN_muR_20_muF_10", "rate+shape")
    check("no --scale-weights metadata STOP", False)
except SystemExit:
    check("no --scale-weights metadata STOP", True)
s9 = [0.0] * 9
a, b = list(s9), list(s9)
a[7], b[7] = 0.8, 0.9
p = bmd.scale_variation_plan("1", [job(0, 7, [a], [100.0]), job(1, 7, [b], [300.0])],
                             "GEN_muR_20_muF_10", "shape-only")
check("shape-only factor = 1 / weighted mean of LHEScaleSumw",
      abs(p["factor"] - 1.0 / ((0.8 * 100 + 0.9 * 300) / 400)) < 1e-15)
p = bmd.scale_variation_plan("1", [job(0, 7, [a], [100.0])], "GEN_muR_20_muF_10", "rate+shape")
check("rate+shape factor = 1", p["factor"] == 1.0 and p["sibling"] == "_mcraw_sc20f10")

with tempfile.TemporaryDirectory() as d:
    sig = "MC_FS_0e_2m_0j_0b_IM_m0m1"
    path = str(pathlib.Path(d) / "s.sqlite")
    w = SqliteArrayShardWriter(path)
    w.append_array(sig, np.array([100.0, 200.0, 300.0]))
    w.append_array(sig + "_mcraw_genw", np.array([1.0, -2.0, 3.0]))
    w.append_array(sig + "_mcraw_l1pf", np.array([1.0, 0.5, 1.0], dtype=np.float32))
    w.append_array(sig + "_mcraw_sc20f10", np.array([0.9, 1.1, 1.0], dtype=np.float32))
    w.commit()
    w.close()
    import shutil
    path2 = str(pathlib.Path(d) / "s2.sqlite")
    shutil.copy2(path, path2)
    bmd.write_mcw_siblings(path, 2.0, {})
    bmd.write_mcw_siblings(path2, 2.0, {}, "_mcraw_sc20f10")
    nom = np.concatenate(bmd.read_shard_arrays(path)[sig + "_mcw"])
    var = np.concatenate(bmd.read_shard_arrays(path2)[sig + "_mcw"])
    check("nominal w = genw*l1pf*norm", np.array_equal(nom, np.array([2.0, -2.0, 6.0])))
    check("varied w = nominal * LHEScaleWeight[i]",
          np.array_equal(var, nom * np.array([0.9, 1.1, 1.0], dtype=np.float32).astype(np.float64)))

print(f"{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
