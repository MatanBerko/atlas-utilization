#!/usr/bin/env python
"""
Write samples.json: the 7 plain LQToBMu UL16 NanoAODv9 records Maryna asked
for (12 Dec 2026), from the CERN Open Data portal API.

Each record must have exactly the expected title (plain variant: no
coupling0p*, no bMassZero), the RunIISummer20UL16NanoAODv9 campaign and no
APV. The script stops otherwise.
"""
from __future__ import annotations

import json
import pathlib
import sys
import urllib.request

SAMPLES = [  # (mass GeV, production, record id)
    (500, "pair", 42411), (700, "pair", 42425), (1000, "pair", 42293),
    (1300, "pair", 42311), (1500, "pair", 42319),
    (1600, "single", 42331), (2000, "single", 42347),
]
TITLE = ("/LQToBMu_M-{m}_{mode}_TuneCP2_13TeV-madgraph-pythia8/"
         "RunIISummer20UL16NanoAODv9-106X_mcRun2_asymptotic_v17-v1/NANOAODSIM")
DATE = "2026-12-12"


def main() -> int:
    out = {"what": "LQ signal samples, 12 Dec 2026 (studies/lq_signals_20261212)",
           "source": "https://opendata.cern.ch/api/records/<id>", "records": {}}
    for mass, mode, rid in SAMPLES:
        with urllib.request.urlopen(f"https://opendata.cern.ch/api/records/{rid}", timeout=60) as r:
            md = json.load(r)["metadata"]
        want = TITLE.format(m=mass, mode=mode)
        if md["title"] != want or "APV" in md["title"]:
            raise SystemExit(f"STOP: record {rid} title {md['title']!r} != {want!r}")
        files = [f for idx in md["_file_indices"] for f in idx["files"]]
        sample = f"LQToBMu_M-{mass}_{mode}"
        out["records"][str(rid)] = {
            "sample": sample, "mass_gev": mass, "production": mode, "title": md["title"],
            "n_events_portal": md["distribution"]["number_events"],
            "n_files_portal": md["distribution"]["number_files"],
            "files": [{"uri": f["uri"], "size": f["size"], "checksum": f["checksum"]}
                      for f in files],
            "miniaodsim_record": [x["recid"] for x in md.get("relations", [])],
            "cross_section_in_record_metadata": md.get("cross_section"),
            "out_stem": f"CMS_2016GH_{sample}_signal",
        }
        if len(files) != md["distribution"]["number_files"]:
            raise SystemExit(f"STOP: record {rid}: file index lists {len(files)} files, "
                             f"distribution says {md['distribution']['number_files']}")
    path = pathlib.Path(__file__).with_name("samples.json")
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
