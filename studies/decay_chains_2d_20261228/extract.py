#!/usr/bin/env python
"""Per-event masses of the five final states, from the kept intermediates, read only (28 Dec 2026).

Method of ../ariel_bbll_20261221 (extract_data.py, extract_mc.py), generalised to any four-object final state.
  data : the 541 per-file rare4 shards of the 25 Oct production (DoubleMuon inclusive, every other dataset exclusive
         = the delivered duplicate removal). Exact labels are mapped with the delivery's own cap_label. Masses are read
         under the exact label, so extra light jets are known. --shards = node-local copies.
  mc   : the 77 records of the 29 Nov build scratch (already relabelled, >=100 rule applied, weights _mcw); events
         kept if they pass the five-flag trigger union, as in the delivered histograms.
Within one label every mass holds one entry per event in the same order. CHECKED for every label:
  equal lengths; MC: weights, trigger flags etc. identical between all masses; and for every event
  sum of pair masses^2 - (3- or 4-object mass)^2 = (1 or 2) * sum of object masses^2 >= 0 for all larger masses
  (1e_0m_3j_0b, where some pairs are not stored: m(ejjj)^2 - m(ej0j1)^2 - m(jjj)^2 + m(j0j1)^2 = 2 p(e).p(j2) >= 0).
"""
import argparse
import io
import json
import re
import shutil
import sqlite3
import sys
import time
import zlib
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chains as C  # noqa: E402

UNION_BITS = 1 | 2 | 4 | 8 | 64
SIG = re.compile(r"^(?P<base>.*_FS_(?P<fs>[0-9a-z_]+))_IM_(?P<im>[0-9a-z]+)(?P<sib>_mcw|_mcraw_[a-z0-9]+)?$")
SIBS = ("_mcraw_acc", "_mcraw_l1pf", "_mcraw_genw", "_mcw")
CAP = None


def arr(p):
    return np.load(io.BytesIO(zlib.decompress(p)), allow_pickle=False)


def read_shard(path, cap):
    """[(capped fs, exact fs, base, {im: masses}, {sib: values} or None)], alignment checked."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        want = {}
        for (sig,) in con.execute("SELECT DISTINCT signature FROM array_chunks"):
            m = SIG.match(sig)
            if not m:
                raise SystemExit(f"STOP: unexpected signature {sig}")
            fs = cap(m["fs"])
            if fs in C.FS and m["im"] in C.combos(fs) and (m["sib"] or "_mcw") in SIBS:
                want[sig] = (fs, m["fs"], m["base"], m["im"], m["sib"] or "")
        parts = defaultdict(list)
        ids = [r for r in con.execute("SELECT id, signature FROM array_chunks ORDER BY id") if r[1] in want]
        for i, sig in ids:
            parts[sig].append(arr(con.execute("SELECT payload FROM array_chunks WHERE id=?", (i,)).fetchone()[0]))
    finally:
        con.close()
    groups = defaultdict(dict)
    for sig, (fs, ex, base, im, sib) in want.items():
        groups[(fs, ex, base)][(im, sib)] = np.concatenate(parts[sig])
    out = []
    for (fs, ex, base), d in sorted(groups.items()):
        ims = C.combos(fs)
        if any((im, "") not in d for im in ims):
            raise SystemExit(f"STOP: {base}: a mass is missing")
        cols = {im: d[(im, "")] for im in ims}
        n = len(cols[ims[0]])
        if any(len(v) != n for v in cols.values()):
            raise SystemExit(f"STOP: {base}: lengths differ, not aligned")
        sib = None
        if any(s for _, s in d):
            for s in SIBS:
                for im in ims:
                    if not np.array_equal(d[(im, s)], d[(ims[0], s)]):
                        raise SystemExit(f"STOP: {base}: {s} differs between masses, not aligned")
            sib = {s: d[(ims[0], s)] for s in SIBS}
        sq = {im: v.astype(np.float64) ** 2 for im, v in cols.items()}
        for big in (x for x in ims if len(x) > 4):
            objs = re.findall(r"[a-z]\d", big)
            pairs = [a + b for i, a in enumerate(objs) for b in objs[i + 1:]]
            m2 = sq[big]
            if all(x in sq for x in pairs):
                r = sum(sq[x] for x in pairs) - m2
            elif big == "e0j0j1j2":
                r = m2 - sq["e0j0j1"] - sq["j0j1j2"] + sq["j0j1"]
            else:           # j0j1j2: enters the check of e0j0j1j2
                continue
            if not np.isfinite(r).all():
                raise SystemExit(f"STOP: {base} {big}: non-finite mass")
            if (r < -1 - 1e-6 * m2).any():
                raise SystemExit(f"STOP: {base} {big}: identity fails ({r.min()}), not aligned")
        out.append((fs, ex, base, cols, sib))
    return out


def do_data(job):
    path, ds, rec, idx = job
    from studies.cms_datasets.common.multiplicity import cap_label
    return [(fs, ex, ds, rec, idx, cols) for fs, ex, _b, cols, _s in read_shard(path, cap_label)]


def do_mc(job):
    recdir, local = job
    dst = Path(local) / recdir.name
    dst.mkdir(parents=True)
    keep = defaultdict(list)
    need = {fs: sorted({im for p in C.PAIRS.values() if p[1] == fs for im in (p[2], p[4])}) for fs in C.FS}
    nread = 0
    for f in sorted(recdir.glob("*.sqlite")):
        for g in [f] + [Path(str(f) + x) for x in ("-wal", "-shm")]:
            if g.exists():
                shutil.copyfile(g, dst / g.name)
        for fs, _ex, _b, cols, sib in read_shard(dst / f.name, lambda x: x):
            ok = (sib["_mcraw_acc"].astype(np.int64) & UNION_BITS) != 0
            nread += len(ok)
            keep[fs, "w"].append(sib["_mcw"][ok].astype(np.float64))
            for im in need[fs]:
                keep[fs, im].append(cols[im][ok])
        for g in dst.iterdir():
            g.unlink()
    return int(recdir.name.split("_")[1]), {k: np.concatenate(v) for k, v in keep.items()}, nread


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("data", "mc"))
    ap.add_argument("--input", required=True)
    ap.add_argument("--repo", help="clean 75b399e checkout (data)")
    ap.add_argument("--local", help="node-local folder (mc)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="first N shards / records only (test)")
    a = ap.parse_args()
    t0, out, log = time.time(), {}, {"mode": a.mode}
    if a.mode == "data":
        sys.path.insert(0, a.repo)
        jobs = []
        for ds in ("DoubleMuon", "SingleMuon", "DoubleEG", "MuonEG", "SingleElectron"):
            index = json.load(open(f"{a.input}/{ds}_index.json"))
            for k, v in sorted(index.items(), key=lambda kv: int(kv[0])):
                kind = "inclusive" if ds == "DoubleMuon" else "exclusive"
                jobs.append((f"{a.input}/{ds}/job_{k}/dataset_shard_rare4_{kind}.sqlite", ds, v["record_id"], v["file_index"]))
        log["n_shards"] = len(jobs)
        jobs = jobs[:a.limit] if a.limit else jobs
        acc = defaultdict(list)
        with ProcessPoolExecutor(a.procs) as ex:
            for res in ex.map(do_data, jobs, chunksize=4):
                for fs, exact, ds, rec, idx, cols in res:
                    n = len(next(iter(cols.values())))
                    for im, v in cols.items():
                        acc[fs, im].append(v)
                    acc[fs, "record"].append(np.full(n, rec, np.int32))
                    acc[fs, "file"].append(np.full(n, idx, np.int32))
                    acc[fs, "njets"].append(np.full(n, int(re.search(r"(\d+)j", exact)[1]), np.int16))
        out = {f"{fs}|{c}": np.concatenate(v) for (fs, c), v in acc.items()}
        log["events"] = {fs: int(len(out[f"{fs}|record"])) for fs in C.FS if f"{fs}|record" in out}
    else:
        recs = sorted(p for p in Path(a.input).iterdir() if p.is_dir() and p.name.startswith("record_"))
        log["n_records"] = len(recs)
        # largest first: better load balance; the order in the output is by record number
        recs.sort(key=lambda p: -sum(f.stat().st_size for f in p.iterdir()))
        recs = recs[-a.limit:] if a.limit else recs
        with ProcessPoolExecutor(a.procs) as ex:
            res = sorted(ex.map(do_mc, [(r, a.local) for r in recs]), key=lambda x: x[0])
        acc = defaultdict(list)
        log["events_read"] = {}
        for rid, d, nread in res:
            log["events_read"][rid] = nread
            for (fs, c), v in d.items():
                acc[fs, c].append(v)
                if c == "w":
                    acc[fs, "record"].append(np.full(len(v), rid, np.int32))
        out = {f"{fs}|{c}": np.concatenate(v) for (fs, c), v in acc.items()}
        log["events"] = {fs: int(len(out[f"{fs}|w"])) for fs in C.FS if f"{fs}|w" in out}
    np.savez_compressed(a.out + ".npz", **out)
    log["alignment"] = "all checks passed"
    log["seconds"] = round(time.time() - t0, 1)
    json.dump(log, open(a.out + ".json", "w"), indent=1)
    print(json.dumps(log))


if __name__ == "__main__":
    main()
