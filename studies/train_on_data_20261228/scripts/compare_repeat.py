"""10 MC histograms smoothed again vs the 14 Dec result. python compare_repeat.py NEW.npz SMOOTHED_14DEC_DIR"""
import sys
import numpy as np
n = np.load(sys.argv[1], allow_pickle=True); d = sys.argv[2]
old = {str(np.ravel(a)[0]): np.asarray(b, float) for a, b in zip(np.load(d + '/names.npy', allow_pickle=True), np.load(d + '/background.npy', allow_pickle=True))}
same = 0
for name, b in zip(n['names'], n['background']):
    eq = b is not None and np.array_equal(b, old[name]); same += eq
    if not eq:
        print('differs', name, None if b is None or len(b) != len(old[name]) else 'max relative %.2e' % np.max(np.abs(b / old[name] - 1)))
print(f'repeat of 14 Dec: {same} of {len(n["names"])} bit-identical')
