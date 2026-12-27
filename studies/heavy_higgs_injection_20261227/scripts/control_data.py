"""CONTROL (16 Dec 2026, required before anything else): the real-data background of the LQ-into-data injection.

Background = the CMS 2016 G+H data built with the peak removal OFF and the Z cut ON
(cms_nocuts_20261215/data_builds/zcut_on_peak_off/fullrun_bumpnet.root, 0-10 TeV, 1000 bins of 10 GeV).
Processing the data ALONE with the same steps that are later applied to data + signal (lq_common.peak_and_crop:
keep bins from the rightmost highest bin on, then crop to first..last bin != 0) must reproduce the standard
13 Dec BumpNet data histograms (CMS_delivary_13_Dec/BumpNet/..._data_bumpnet_cropped.root) bin for bin:
same names, same first and last edges, identical contents. Exit code 1 (STOP) on any difference.

    python control_data.py PEAKOFF_DATA.root CROPPED_13DEC_DATA.root OUT.json
"""
import json
import sys

import numpy as np
import uproot

sys.dont_write_bytecode = True
import lq_common as C  # noqa: E402


def read(path):
    out = {}
    with uproot.open(path) as f:
        for k in f.keys(cycle=False):
            h = f[k]
            out[k] = (np.asarray(h.values(), dtype=float), np.asarray(h.axis().edges(), dtype=float),
                      h.classname)
    return out


src, ref = read(sys.argv[1]), read(sys.argv[2])
res = {'source': sys.argv[1], 'reference': sys.argv[2], 'n_source': len(src), 'n_reference': len(ref),
       'names_equal': sorted(src) == sorted(ref)}
e_all = {tuple(e) for _, e, _ in src.values()}
res['source_grid_0_10TeV_1000x10GeV'] = all(len(e) == 1001 and e[0] == 0 and np.allclose(np.diff(e), 10) for e in
                                            (np.array(x) for x in e_all))
res['source_classes'] = sorted({c for *_, c in src.values()})
res['source_all_integer_nonneg'] = bool(all(np.all(v >= 0) and np.all(v == np.round(v)) for v, _, _ in src.values()))
same, diff = 0, []
for n in sorted(ref):
    if n not in src:
        diff.append((n, 'missing in source'))
        continue
    v, e, _ = src[n]
    s0, e0 = C.peak_and_crop(v)
    rv, re_, _ = ref[n]
    if len(rv) == e0 - s0 and np.allclose(re_, e[s0:e0 + 1]) and np.array_equal(rv, v[s0:e0]):
        same += 1
    else:
        diff.append((n, f'window {e[s0]}-{e[e0]} vs {re_[0]}-{re_[-1]}, n {e0 - s0} vs {len(rv)}'))
res['identical_window_and_contents'] = same
res['different'] = diff[:30]
res['n_different'] = len(diff)
res['PASS'] = bool(res['names_equal'] and same == len(ref) and not diff)
json.dump(res, open(sys.argv[3], 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'different'}, indent=1))
print('first differences:', diff[:5])
sys.exit(0 if res['PASS'] else 1)
