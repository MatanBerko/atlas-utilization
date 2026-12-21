#!/usr/bin/env python
"""Write samples_bele.json: the plain LQToBEle pair UL16 NanoAODv9 records at M = 500 and 700 GeV (21 Dec 2026),
from the CERN Open Data portal API, with the checks of ../lq_signals_20261212/make_samples.py (exact plain title,
RunIISummer20UL16NanoAODv9, no APV, file index complete). OPENDATA_IP pins the portal address if the Mac DNS is flaky.
"""
from __future__ import annotations

import json
import os
import pathlib
import socket
import sys
import urllib.request

SAMPLES = [(500, "pair", 42267), (700, "pair", 42281)]
TITLE = ("/LQToBEle_M-{m}_{mode}_TuneCP2_13TeV-madgraph-pythia8/"
         "RunIISummer20UL16NanoAODv9-106X_mcRun2_asymptotic_v17-v1/NANOAODSIM")


def pin():
    ip = os.environ.get("OPENDATA_IP")
    if ip:
        orig = socket.getaddrinfo
        socket.getaddrinfo = lambda h, *a, **k: orig(ip if h == "opendata.cern.ch" else h, *a, **k)


def main() -> int:
    pin()
    out = {"what": "LQToBEle signal samples, 21 Dec 2026 (studies/ariel_bbll_20261221)",
           "source": "https://opendata.cern.ch/api/records/<id>", "records": {}}
    for mass, mode, rid in SAMPLES:
        with urllib.request.urlopen(f"https://opendata.cern.ch/api/records/{rid}", timeout=60) as r:
            md = json.load(r)["metadata"]
        want = TITLE.format(m=mass, mode=mode)
        if md["title"] != want or "APV" in md["title"]:
            raise SystemExit(f"STOP: record {rid} title {md['title']!r} != {want!r}")
        files = [f for idx in md["_file_indices"] for f in idx["files"]]
        if len(files) != md["distribution"]["number_files"]:
            raise SystemExit(f"STOP: record {rid}: {len(files)} files listed, "
                             f"distribution says {md['distribution']['number_files']}")
        sample = f"LQToBEle_M-{mass}_{mode}"
        out["records"][str(rid)] = {
            "sample": sample, "mass_gev": mass, "production": mode, "title": md["title"],
            "n_events_portal": md["distribution"]["number_events"],
            "n_files_portal": md["distribution"]["number_files"],
            "files": [{"uri": f["uri"], "size": f["size"], "checksum": f["checksum"]} for f in files],
            "cross_section_in_record_metadata": md.get("cross_section"),
            "out_stem": f"CMS_2016GH_{sample}_signal",
        }
    path = pathlib.Path(__file__).with_name("samples_bele.json")
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
