#!/usr/bin/env python
"""
Local test of lq_build.py on SYNTHETIC MC jobs (no network, no cluster).

The fake jobs come from the background builder's own end-to-end test
(write_fake_job). Checks:
  * weights are genWeight * L1PreFiringWeight_Nom exactly (no normalisation);
  * standard = main + tail of the background chain, and its main part equals
    build_mc_delivery.py's output / its normalisation factor (cross-check);
  * nopeakcut equals standard in every bin standard keeps, and standard is
    zero exactly where peak removal cut;
  * the Z cut is applied in both versions; files are TH1D with Sumw2.

Run:  python studies/lq_signals_20261212/test_lq_build.py
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import uproot

HERE = pathlib.Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "studies" / "cms_mc_weights_v3" / "tests"))

from test_builder_end_to_end import write_fake_job  # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  -- {detail}" if detail else ""))


def run(cmd):
    r = subprocess.run([sys.executable, *cmd], cwd=REPO_ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f"command failed: {cmd[0]}")
    return r


def main() -> int:
    rng = np.random.default_rng(7)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lq_test_"))
    runs = tmp / "runs"
    # Two signal-like samples: a narrow peak, a broad tail, and some masses
    # below the Z cut (2m final state = dilepton, so the Z cut applies).
    records = {}
    for rid, mass in (("90001", 700.0), ("90002", 1500.0)):
        n1, n2 = 3000, 400
        m_peak = rng.normal(mass, 0.05 * mass, size=n1)
        m_tail = np.concatenate([rng.uniform(40.0, 105.0, 50), rng.uniform(150, 3 * mass, n2 - 50),
                                 [9000.0, 12000.0]])
        write_fake_job(runs / f"record{rid}" / "job_0", rid, 0, 1000.0, 1000.0, 50000,
                       {"0e_2m_0j_1b": n1, "0e_2m_0j_0b": n2 + 2},
                       masses_by_fs={"0e_2m_0j_1b": m_peak, "0e_2m_0j_0b": m_tail})
        title = (f"/LQToBMu_M-{int(mass)}_pair_TuneCP2_13TeV-madgraph-pythia8/"
                 "RunIISummer20UL16NanoAODv9-106X_mcRun2_asymptotic_v17-v1/NANOAODSIM")
        records[rid] = {"sample": f"LQtest_{rid}", "title": title,
                        "out_stem": f"CMS_2016GH_LQtest_{rid}_signal"}
    samples = tmp / "samples.json"
    samples.write_text(json.dumps({"records": records}))

    out, mainonly = tmp / "out", tmp / "mainonly"
    for rid, info in records.items():
        run([str(HERE / "lq_build.py"), "--runs-dir", str(runs), "--record", rid,
             "--sample", info["sample"], "--title", info["title"], "--out-dir", str(out),
             "--out-stem", info["out_stem"], "--date", "2026-12-12",
             "--scratch-dir", str(tmp / "scratch"), "--diagnostic-main-only", str(mainonly)])

    reg = tmp / "registry.json"
    run([str(HERE / "cross_check_background.py"), "make-registry",
         "--samples-json", str(samples), "--out", str(reg)])
    bg = tmp / "bg"
    run(["studies/cms_mc_weights_v3/deliver/build_mc_delivery.py", "--runs-dir", str(runs),
         "--out-dir", str(bg), "--out-prefix", "lqxcheck", "--registry", str(reg),
         "--peak-scope", "per-sample", "--output-mode", "per-sample",
         "--min-events-per-fs", "1", "--scratch-dir", str(tmp / "bgscratch")])
    xc = tmp / "xcheck.json"
    r = subprocess.run([sys.executable, str(HERE / "cross_check_background.py"), "compare",
                        "--samples-json", str(samples), "--out", str(xc), "--bg-dir", str(bg),
                        "--main-only-dir", str(mainonly)], cwd=REPO_ROOT,
                       capture_output=True, text=True)
    res = json.loads(xc.read_text())
    check("cross-check vs build_mc_delivery.py (main part, / norm)", res["all_pass"] and r.returncode == 0,
          json.dumps({k: (v["max_rel_diff_contents"], v["same_names"]) for k, v in res["per_record"].items()}))

    n_outliers_seen = []
    for rid, info in records.items():
        rep = json.loads((out / f"{info['out_stem']}_build_report.json").read_text())
        std = out / f"{info['out_stem']}_standard_2026-12-12.root"
        nop = out / f"{info['out_stem']}_nopeakcut_2026-12-12.root"
        with uproot.open(std) as fs, uproot.open(nop) as fn:
            ks = {k.split(";")[0] for k in fs.keys()}
            kn = {k.split(";")[0] for k in fn.keys()}
            check(f"[{rid}] same names in both versions", ks == kn, str(sorted(ks)))
            check(f"[{rid}] TH1D", all(fs[k].classname == "TH1D" for k in ks))
            for k in sorted(ks):
                vs, vn = fs[k].values(), fn[k].values()
                es, en = fs[k].variances(), fn[k].variances()
                kept = vs != 0
                check(f"[{rid}] {k}: nopeakcut == standard where standard is filled",
                      np.array_equal(vs[kept], vn[kept]) and np.array_equal(es[kept], en[kept]))
                edges = fs[k].axis().edges()
                first = edges[np.nonzero(vs)[0][0]]
                pk = rep["versions"]["standard"]["per_histogram"][k.replace("ROI_", "").replace("_width_10.0", "")]["peak_mass"]
                check(f"[{rid}] {k}: standard starts at its peak bin", first == pk, f"{first} vs {pk}")
                if k.endswith("0bx_width_10.0"):  # the tail sample: low masses and 9, 12 TeV
                    lo = edges[np.nonzero(vn)[0][0]]
                    check(f"[{rid}] {k}: Z cut in nopeakcut (first filled >= 110)", lo >= 110.0, str(lo))
                    check(f"[{rid}] {k}: 10 TeV cap (12 TeV entry gone, 9 TeV kept)",
                          vn[edges[:-1] >= 9000].sum() > 0 and fn[k].values(flow=True)[-1] == 0)
        # weights: the m0b0-like histogram holds sum(genW * l1pf) of its entries.
        hist = rep["versions"]["nopeakcut"]["per_histogram"]
        check(f"[{rid}] normalisation factor is 1.0", rep["options"]["normalisation_factor"] == 1.0)
        check(f"[{rid}] no final state pruned at min_events_per_fs 1",
              rep["prune"]["n_final_states_removed"] == 0)
        n_out = sum(v.get("n_outliers", 0) for v in rep["versions"]["standard"]["per_histogram"].values())
        n_outliers_seen.append(n_out)
        for k, v in rep["versions"]["standard"]["per_histogram"].items():
            if v.get("kept"):
                check(f"[{rid}] {k}: standard entries = main + tail",
                      v["n_raw_entries"] == v["n_main"] + v["n_outliers"])
        _ = hist
    check("a tail exists somewhere, so the merge is exercised", max(n_outliers_seen) > 0, str(n_outliers_seen))
    # explicit weight arithmetic on one sample, against the raw siblings
    import sqlite3
    from services.storage.sqlite_shards import _deserialize_array
    con = sqlite3.connect(str(runs / "record90001" / "job_0" / "dataset_shard_rare4_inclusive.sqlite"))
    rows = dict(con.execute("SELECT signature, payload FROM array_chunks").fetchall())
    con.close()
    sig = [s for s in rows if s.endswith("FS_0e_2m_0j_0b_IM_m0m1")][0]
    m = _deserialize_array(rows[sig]).astype(np.float64)
    w = (_deserialize_array(rows[sig + "_mcraw_genw"]).astype(np.float64)
         * _deserialize_array(rows[sig + "_mcraw_l1pf"]).astype(np.float64))
    keep = (m >= 110.0) & (m <= 10000.0)
    with uproot.open(out / "CMS_2016GH_LQtest_90001_signal_nopeakcut_2026-12-12.root") as f:
        k = [x for x in f.keys() if "0bx" in x][0]
        got = f[k].values().sum()
        got_w2 = f[k].variances().sum()
    check("nopeakcut sum = sum(genW * L1PF) after Z and 10 TeV cuts", abs(got - w[keep].sum()) <= 1e-9 * abs(got),
          f"{got} vs {w[keep].sum()}")
    check("nopeakcut variance = sum((genW * L1PF)^2)", abs(got_w2 - (w[keep] ** 2).sum()) <= 1e-9 * got_w2)

    n_fail = RESULTS.count(False)
    print(f"\n{len(RESULTS) - n_fail}/{len(RESULTS)} checks pass  (work dir {tmp})")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
