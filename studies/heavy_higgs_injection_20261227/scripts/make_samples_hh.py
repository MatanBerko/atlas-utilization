"""Write samples_hh.json: records 43165 (M_A 500) and 43225 (M_A 800), gg -> A -> mu mu, tan beta 10 (27 Dec 2026).
Same checks as ../../lq_signals_20261212/make_samples.py: exact title, RunIISummer20UL16NanoAODv9, no APV, file index
complete; plus the event and file counts of the task."""
import json
import pathlib
import urllib.request

EXPECT = {43165: (500, 4600, 2), 43225: (800, 4600, 1)}
TITLE = ("/MSSMGluGluToAToMuMu_MA-{m}_Tanb-10_TuneCP5_13TeV-powheg-pythia8/"
         "RunIISummer20UL16NanoAODv9-106X_mcRun2_asymptotic_v17-v2/NANOAODSIM")
out = {"source": "https://opendata.cern.ch/api/records/<id>", "records": {}}
for rid, (m, nev, nf) in EXPECT.items():
    with urllib.request.urlopen(f"https://opendata.cern.ch/api/records/{rid}", timeout=60) as r:
        md = json.load(r)["metadata"]
    files = [f for i in md["_file_indices"] for f in i["files"]]
    d = md["distribution"]
    assert md["title"] == TITLE.format(m=m) and "APV" not in md["title"], md["title"]
    assert (d["number_events"], d["number_files"], len(files)) == (nev, nf, nf), d
    s = f"MSSMGluGluToAToMuMu_MA-{m}_Tanb-10"
    out["records"][str(rid)] = {"sample": s, "mass_gev": m, "title": md["title"], "n_events_portal": nev,
                                "n_files_portal": nf, "out_stem": f"CMS_2016GH_{s}_signal",
                                "files": [{k: f[k] for k in ("uri", "size", "checksum")} for f in files]}
p = pathlib.Path(__file__).with_name("samples_hh.json")
p.write_text(json.dumps(out, indent=2) + "\n")
print("wrote", p)
