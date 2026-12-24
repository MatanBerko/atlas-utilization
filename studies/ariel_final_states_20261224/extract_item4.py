#!/usr/bin/env python
"""Item 4 of Ariel's list (24 Dec 2026): m(mu, b, j, j) in events with 2 muons + 2 b-jets + >= 2 light jets.

The pipeline keeps at most 4 objects per event (upstream40): such events are delivered in 0e_2m_0j_2b and their jets
are dropped. But the per-file production shards (25 Oct data, 12 Dec LQ) store EXACT labels before that regrouping,
with every 4-object combination, among them m0j0j1b0 = m(mu1, j1, j2, b1) etc. (j0, j1 = the two leading jets).
This script reads them; nothing is produced anew, no shard is modified (node-local copies only).

Category for item 4 = the pipeline's own capping rule with 6 slots instead of 4
(limit_particles_in_fs(label, 6)): exact labels 0e_2m_<k>j_2b with k >= 2, i.e. 2 muons + exactly 2 b-jets +
>= 2 light jets, the two leading light jets used. No Z cut (one muon per mass), 10 TeV cap, 10 GeV grid.

DATA: the 25 Oct builder's pooling (75b399e gather_shard_paths, version rare4, five datasets, DoubleMuon inclusive +
      the others exclusive), read directly (no regrouping).
LQ:   LQToBMu 42411 / 42425 production shards: copy, build_mc_delivery.write_mcw_siblings(copy, 1.0) (as lq_build.py /
      ../ariel_bbll_20261221/extract_signal.py), MC union mask on _mcraw_acc, weight _mcw (not normalised here).
VALIDATION (same reader): m0b0 summed over ALL exact labels 0e_2m_<k>j_2b (k >= 0) is the delivered mumu+bb
      m(mu1, b1): data must equal the zcut_on_peak_off histogram bin for bin, LQ x scale the 13 Dec histogram (Mac).

    python extract_item4.py --repo75 R75 --repolq LQR --data-runs LOCAL_COPY --lq-runs LQRUNS --work DIR --out DIR
"""
from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import sqlite3
import sys
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
FIVE = ["DoubleMuon", "SingleMuon", "DoubleEG", "MuonEG", "SingleElectron"]
IMS = ("m0j0j1b0", "m0j0j1b1", "m1j0j1b0", "m1j0j1b1")
VALID_IM = "m0b0"
FS_RE = re.compile(r"^(?P<base>.*_FS_(?P<fs>0e_2m_(?P<k>\d+)j_2b))_IM_(?P<im>[0-9a-z]+)(?P<sib>_mcw|_mcraw_[a-z0-9]+)?$")
SIBS = ("_mcraw_acc", "_mcraw_l1pf", "_mcraw_genw", "_mcw")
UNION_BITS = 1 | 2 | 4 | 8 | 64
LQ = {"42411": 500, "42425": 700}


def deserialize(payload):
    return np.load(io.BytesIO(zlib.decompress(payload)), allow_pickle=False)


def fill_1d(m, w=None):     # = ../ariel_bbll_20261221/bbll_core.fill_1d (validated 21 Dec)
    import math
    m = np.asarray(m, dtype=np.float64)
    w = np.ones(len(m)) if w is None else np.asarray(w, dtype=np.float64)
    sw, sw2 = np.zeros(1000), np.zeros(1000)
    fin = np.isfinite(m)
    m, w = m[fin], w[fin]
    m = np.where(m == 10000.0, math.nextafter(10000.0, 0.0), m)
    ok = (m >= 0) & (m < 10000.0)
    idx = np.clip(np.floor(m[ok] / 10.0).astype(np.int64), 0, 999)
    np.add.at(sw, idx, w[ok])
    np.add.at(sw2, idx, w[ok] * w[ok])
    return sw, sw2


def read(shard):
    """{base: {(im, sib): [chunks]}} for exact labels 0e_2m_<k>j_2b, read only."""
    conn = sqlite3.connect(f"file:{shard}?mode=ro", uri=True)
    out = defaultdict(lambda: defaultdict(list))
    try:
        for sig, payload in conn.execute("SELECT signature, payload FROM array_chunks WHERE signature LIKE "
                                         "'%\\_FS\\_0e\\_2m\\_%j\\_2b\\_IM\\_%' ESCAPE '\\' ORDER BY id"):
            m = FS_RE.match(sig)
            if not m or m["im"] not in IMS + (VALID_IM,):
                continue
            out[m["base"]][(m["im"], m["sib"] or "")].append(deserialize(payload))
    finally:
        conn.close()
    return out


def collect(shards, weighted, acc):
    """Fill acc: per IM (sum w, sum w2), raw counts, per exact label counts; alignment checked."""
    for p in shards:
        for base, d in read(p).items():
            k = int(FS_RE.match(base + "_IM_x")["k"])
            label = f"0e_2m_{k}j_2b"
            ims = (VALID_IM,) + (IMS if k >= 2 else ())
            missing = [im for im in ims if (im, "") not in d]
            if missing:
                raise SystemExit(f"STOP: {base} missing {missing}")
            lens = {im: [len(c) for c in d[(im, "")]] for im in ims}
            if any(v != lens[VALID_IM] for v in lens.values()):
                raise SystemExit(f"STOP: {base}: chunk lengths differ: NOT ALIGNED")
            n = sum(lens[VALID_IM])
            if weighted:
                for s in SIBS:
                    ref = np.concatenate(d[(VALID_IM, s)])
                    for im in ims[1:]:
                        if not np.array_equal(ref, np.concatenate(d[(im, s)])):
                            raise SystemExit(f"STOP: {base}: sibling {s} differs: NOT ALIGNED")
                w = np.concatenate(d[(VALID_IM, "_mcw")]).astype(np.float64)
                keep = (np.concatenate(d[(VALID_IM, "_mcraw_acc")]).astype(np.int64) & UNION_BITS) != 0
            else:
                w, keep = np.ones(n), np.ones(n, dtype=bool)
            acc["labels"][label]["n_read"] += n
            acc["labels"][label]["n_kept"] += int(keep.sum())
            acc["labels"][label]["sum_w"] += float(w[keep].sum())
            for im in ims:
                key = im if im != VALID_IM else "validation_m0b0_all_k"
                m = np.concatenate([np.asarray(c, dtype=np.float64) for c in d[(im, "")]])[keep]
                sw, sw2 = fill_1d(m, w[keep])
                acc["h"][key][0] += sw
                acc["h"][key][1] += sw2
                acc["n_entries"][key] += int(keep.sum())


def new_acc():
    return {"labels": defaultdict(lambda: {"n_read": 0, "n_kept": 0, "sum_w": 0.0}),
            "h": defaultdict(lambda: [np.zeros(1000), np.zeros(1000)]), "n_entries": defaultdict(int)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo75", required=True)
    ap.add_argument("--repolq", required=True)
    ap.add_argument("--data-runs", required=True)
    ap.add_argument("--lq-runs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if Path(a.data_runs).resolve().is_relative_to("/storage"):
        raise SystemExit("STOP: --data-runs is on /storage; pass a node-local copy")
    out, work = Path(a.out), Path(a.work)
    out.mkdir(parents=True, exist_ok=False)
    work.mkdir(parents=True, exist_ok=False)
    arrays, rep = {}, {"definition": __doc__}

    # ---- data
    sys.path.insert(0, a.repo75)
    from studies.cms_datasets.deliver import build_four_dataset_delivery as b4
    b4.check_priority_order(FIVE)
    paths = b4.gather_shard_paths(Path(a.data_runs), "rare4", FIVE)
    shards = [p for d in FIVE for p in paths[d]]
    acc = new_acc()
    collect(shards, weighted=False, acc=acc)
    rep["data"] = {"n_shards": len(shards), "labels": dict(acc["labels"]), "n_entries": dict(acc["n_entries"])}
    for k, (sw, _) in acc["h"].items():
        arrays[f"data|{k}"] = sw
    sys.path.remove(a.repo75)
    for mod in [m for m in sys.modules if m.startswith("studies")]:
        del sys.modules[mod]

    # ---- LQ
    sys.path.insert(0, a.repolq)
    from studies.cms_mc_weights_v3.deliver import build_mc_delivery as bmd
    for rid, mass in LQ.items():
        jobs = bmd.discover_jobs(Path(a.lq_runs), {int(rid)}, None)[rid]
        sw_ = bmd.sigma_w_for_sample(rid, jobs)
        if sw_["n_files_excluded"]:
            raise SystemExit(f"STOP: {rid}: Sigma-w check failed")
        rw = work / rid
        rw.mkdir()
        copies = []
        for job in sw_["surviving"]:
            dst = rw / f"job_{job['file_index']}_{bmd.SHARD_NAME}"
            shutil.copy2(job["shard"], dst)
            caps = bmd.read_cap_scales(str(dst))
            if caps:
                raise SystemExit(f"STOP: {rid} capped signatures")
            bmd.write_mcw_siblings(str(dst), 1.0, caps)
            copies.append(str(dst))
        acc = new_acc()
        collect(copies, weighted=True, acc=acc)
        rep[f"LQ{mass}"] = {"record": rid, "n_files": len(copies), "sum_genweight": float(sum(
            x["file_sum_genweight"] for x in sw_["per_file"])), "labels": dict(acc["labels"]),
            "n_entries": dict(acc["n_entries"])}
        for k, (sw, sw2) in acc["h"].items():
            arrays[f"LQ{mass}|{k}|w"] = sw
            arrays[f"LQ{mass}|{k}|w2"] = sw2
        shutil.rmtree(rw)
    np.savez_compressed(out / "item4_hists.npz", **arrays)
    (out / "item4_report.json").write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({k: v for k, v in rep.items() if k != "definition"}, default=str)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
