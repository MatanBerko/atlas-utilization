"""DIRECT run of BumpNet on the real data alone (reference for the N = 0 control): the histograms and windows are what
BumpNet's own load_ATLAS(cuts=raw_cuts) returns for the 13 Dec cropped data; one histogram at a time, no injection code.
Also asserts that lq_common.process() of the peak-off data gives the same windows and contents (as on 16 Dec).
    python data_alone.py BUMPNET CONFIG CKPT DATA_PEAKOFF DATA13 OUT.npz [part nparts]"""
import json
import sys

import numpy as np
import yaml

bn, cfg, ckpt, fdata, f13, out = sys.argv[1:7]
part, nparts = (int(sys.argv[7]), int(sys.argv[8])) if len(sys.argv) > 7 else (0, 1)
import hh_net as H  # noqa: E402
import lq_common as C  # noqa: E402
run, meta = H.load_net(bn, ckpt)
from utilities.data_loading import load_ATLAS, apply_histogram_cuts  # noqa: E402

raw = yaml.safe_load(open(cfg))['raw_cuts']
assert all(raw[k] == C.RAW_CUTS[k] for k in ('min_num_bins', 'min_total_events', 'min_num_events', 'min_first_last_drop'))
D = H.read(fdata)
names = sorted(D)
d = load_ATLAS(f13, cuts=raw, MC=False)
ref = {str(n): (np.asarray(e, float), np.asarray(c, float)) for n, e, c in zip(d['names'], d['bin_edges'], d['bin_content'])}
key = lambda n: n if n in ref else (n[4:] if n.startswith('ROI_') else n)  # noqa: E731
z, st, en, ok = [None] * len(names), np.full(len(names), -1), np.full(len(names), -1), np.zeros(len(names), bool)
for i, n in enumerate(names):
    v, e = D[n]
    w = C.process(v, n, apply_histogram_cuts)
    assert w['pass'] == (key(n) in ref), n
    if not w['pass']:
        continue
    r = ref[key(n)]
    ok[i], st[i], en[i] = True, w['start'], w['end']
    assert np.array_equal(r[0], e[st[i]:en[i] + 1]) and np.array_equal(r[1], v[st[i]:en[i]]), n
    if i % nparts == part:
        z[i] = run(r[1][None, :])[0][0].astype(np.float32)
assert ok.sum() == len(ref)
np.savez(out, names=np.array(names), passed=ok, start=st, end=en, z=H.obj(z), meta=json.dumps(meta, default=float))
print('data alone, direct:', int(ok.sum()), 'windows equal to load_ATLAS; predicted here', sum(x is not None for x in z), meta)
