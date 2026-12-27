"""Network loading and call, identical to ../../lq_injection_data_20261216/scripts/inject_data.py; plus file reading."""
import sys

import numpy as np
import torch


def load_net(bumpnet, ckpt):
    sys.dont_write_bytecode = True
    for p in (f'{bumpnet}/ml_scripts', bumpnet):
        if p not in sys.path:
            sys.path.insert(0, p)
    from models.Znet3 import Znet
    net = Znet()
    ck = torch.load(ckpt, map_location=torch.device('cpu'))
    sd = {k.replace('net.', ''): v for k, v in ck['state_dict'].items()}
    res = net.load_state_dict(sd, strict=False)
    assert not res.missing_keys and not res.unexpected_keys, res
    net.eval()

    def run_batch(X):
        with torch.no_grad():
            z, b = net(torch.from_numpy(np.asarray(X, dtype=np.float32)))
        return z.numpy(), b.numpy()
    return run_batch, {'epoch': ck.get('epoch'), 'anscombe': float(net.anscombe), 'torch': torch.__version__}


def read(path):
    import uproot
    out = {}
    with uproot.open(path) as f:
        for k in f.keys(cycle=False):
            out[k] = (np.asarray(f[k].values(), float), np.asarray(f[k].axis().edges(), float))
    return out


def obj(xs):
    xs = list(xs)
    r = np.empty(len(xs), dtype=object)
    for i, x in enumerate(xs):
        r[i] = x
    return r
