import json, os, re, subprocess
W = "/storage/agrp/berkom/atlas-utilization/work/mcexp_20261103/nominal6_runs_20261128"
def hms(s):
    p = [float(x) for x in s.split(":")]
    return p[0]*3600+p[1]*60+p[2] if len(p) == 3 else p[0]*60+p[1]
out = {"records": {}, "problems": []}
for line in open(f"{W}/jobids.txt"):
    rid, job, n, wt = line.split(); n = int(n); lim = hms(wt)
    jid = job.split("[")[0]
    mp = [l.split() for l in open(f"{W}/mappings/mapping_{rid}.txt")]
    assert len(mp) == n and all(m[1] == rid for m in mp)
    r = {"job": job, "n": n, "walltime": wt, "ok": 0, "n_read": 0, "gen_event_count": 0, "sumw": 0.0,
         "max_wall_s": 0, "max_wall_file": None, "max_rss_gb": 0, "max_rss_file": None, "pbs_exit": {}}
    q = subprocess.run(["/opt/pbs/bin/qstat", "-xf", "-t", job], capture_output=True, text=True).stdout
    for blk in q.split("\nJob Id: "):
        m = re.search(r"\[(\d+)\]", blk.split("\n")[0]); e = re.search(r"Exit_status = (-?\d+)", blk)
        if m and e: r["pbs_exit"][m.group(1)] = int(e.group(1))
    for i, _, fi in mp:
        errf, outf, d = f"{W}/logs/{rid}/f_{i}.err", f"{W}/logs/{rid}/f_{i}.out", f"{W}/runs/record{rid}/job_{fi}"
        pr = []
        et = open(errf).read() if os.path.exists(errf) else ""
        ex = re.findall(r"Exit status: (\d+)", et)
        if ex != ["0"]: pr.append(f"log exit {ex}")
        if r["pbs_exit"].get(i) != 0: pr.append(f"pbs exit {r['pbs_exit'].get(i)}")
        ot = open(outf).read() if os.path.exists(outf) else ""
        if f"(record {rid} file {fi}) finished at" not in ot: pr.append("no finished line")
        files = sorted(os.listdir(d)) if os.path.isdir(d) else []
        if len(files) != 9: pr.append(f"{len(files)} files")
        try:
            md = json.load(open(f"{d}/job_metadata.json"))
            sc = md["mc_sigma_w_self_check"]
            if not (sc["passes"] and sc["event_count_matches"]): pr.append("sumw self-check fail")
            if md["git_commit"] != "6de9d3e605900a628bae372bdba4ea3308e9750f": pr.append("commit")
            if md["record_id"] != int(rid) or md["file_index"] != int(fi): pr.append("id")
            r["n_read"] += md["n_read"]; r["gen_event_count"] += md["mc_runs_tree"]["gen_event_count"]
            r["sumw"] += md["mc_runs_tree"]["gen_event_sumw"]
            if md.get("n_capped_signatures"): pr.append(f"capped {md['n_capped_signatures']}")
        except Exception as e:
            pr.append(f"metadata {e!r}")
        w = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): (\S+)", et)
        rss = re.search(r"Maximum resident set size \(kbytes\): (\d+)", et)
        if w and hms(w.group(1)) > r["max_wall_s"]: r["max_wall_s"], r["max_wall_file"] = hms(w.group(1)), int(fi)
        if rss and int(rss.group(1))/1e6 > r["max_rss_gb"]: r["max_rss_gb"], r["max_rss_file"] = int(rss.group(1))/1e6, int(fi)
        if pr: out["problems"].append({"record": rid, "index": i, "file": fi, "problems": pr})
        else: r["ok"] += 1
    r["wall_pct_of_limit"] = round(100*r["max_wall_s"]/lim, 1); r["rss_pct_of_6gb"] = round(100*r["max_rss_gb"]/6, 1)
    out["records"][rid] = r
out["total_ok"] = sum(r["ok"] for r in out["records"].values()); out["total"] = sum(r["n"] for r in out["records"].values())
print(json.dumps(out, indent=1))
