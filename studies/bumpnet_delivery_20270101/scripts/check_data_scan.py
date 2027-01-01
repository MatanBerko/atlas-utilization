"""Part 1 check: the new data scan against the saved scan of job 5962367.  python check_data_scan.py NEW.npz OLD.npz"""
import json, sys
import numpy as np
a, b = (np.load(f, allow_pickle=True) for f in sys.argv[1:3])
assert list(a['names']) == list(b['names']) and len(a['names']) == 289
d = []
for k in range(289):
    assert np.array_equal(a['data'][k], b['data'][k]) and np.array_equal(a['edges'][k], b['edges'][k]); d.append(np.abs(a['z_data'][k] - b['z_data'][k]).max())
m = [max(float(z[int(np.floor(.2 * len(z))):].max()) for z in [x]) for x in a['z_data']]
print('saved scan used network', json.loads(str(b['log']))['ckpt']); print(f'289 histograms: counts and edges identical; largest |Z difference| {max(d):.2g}; bit-identical {sum(x == 0 for x in d)}')
print('histograms with max Z >= 3, 4, 5:', [sum(x >= t for x in m) for t in (3, 4, 5)], 'highest', round(max(m), 3)); assert max(d) < 1e-3
