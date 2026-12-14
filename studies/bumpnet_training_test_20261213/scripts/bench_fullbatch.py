"""Our measurement script (14 Dec GPU test); it does NOT change BumpNet, it only imports it.

Why: in the 1% sample BumpNet's sampler makes one batch per histogram length (227 lengths -> 227 small
batches of median 70 histograms), while at 3 M histograms the same lengths give ~2,700 full batches of
1,028-2,055 histograms. Time per epoch therefore does not simply scale with the number of histograms.
This script times training steps on batches with the 3 M batch structure, using BumpNet's own dataset
class, collate function and Znet3 model with the training config, and the same loss as
DDPLightning.training_step (b_loss_type mse_err), AdamW, deterministic mode as the Trainer uses.

It also replays one epoch with the REAL 1% batch structure in the same manual loop, so that the
manual-loop time can be compared with the real Lightning epoch time measured in the same job
(the ratio is the Lightning overhead: logging, checkpointing, validation bookkeeping).

Outputs one JSON with: load time and memory per histogram, per-batch times, projected epoch times,
peak GPU memory.
"""
import argparse, json, os, sys, time, resource
import numpy as np
import yaml

os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')  # what Lightning sets for deterministic=True
p = argparse.ArgumentParser()
p.add_argument('--config', required=True)
p.add_argument('--bumpnet', required=True)
p.add_argument('--n_train', type=int, default=3_000_000)
p.add_argument('--n_val', type=int, default=300_000)
p.add_argument('--n_timed', type=int, default=150, help='full-size training batches to time')
p.add_argument('--n_timed_val', type=int, default=60)
p.add_argument('--out', required=True)
a = p.parse_args()
sys.path.insert(0, os.path.join(a.bumpnet, 'ml_scripts'))

import comet_ml  # noqa: F401  (BumpNet imports it before torch)
import torch
from torch.utils.data import DataLoader
from dataset import DDPDataset, DdpSampler, collate_fn
from models.Znet3 import Znet


def rss_gb():
    with open('/proc/self/status') as f:
        for line in f:
            if line.startswith('VmRSS'):
                return int(line.split()[1]) / 1024**2
    return float('nan')


cfg = yaml.safe_load(open(a.config))['train']
res = {'config': a.config}
torch.manual_seed(cfg['seed'])
torch.use_deterministic_algorithms(True)
torch.backends.cudnn.benchmark = False

# ---- 1. data loading: time and memory per histogram (train set only) ----
r0 = rss_gb(); t0 = time.time()
ds = DDPDataset(cfg, cfg['train_dir'], mode='train')
res['load_train_s'] = time.time() - t0
res['rss_before_gb'] = r0
res['rss_after_load_gb'] = rss_gb()
res['n_train_loaded'] = int(ds.n_example)
res['total_bins_loaded'] = int(ds.n_bins.sum())
res['rss_per_1000_hist_mb'] = (res['rss_after_load_gb'] - r0) * 1024 / ds.n_example * 1000
print(json.dumps(res, indent=1), flush=True)

dev = torch.device('cuda')
net = Znet(scale=ds.scale, anscombe=cfg.get('anscombe', False), dropout=cfg.get('dropout', 0.0)).to(dev)
opt = torch.optim.AdamW(net.parameters(), lr=cfg['learning_rate'])
res['n_parameters'] = int(sum(q.numel() for q in net.parameters() if q.requires_grad))
mse = torch.nn.MSELoss(reduction='none')


def step(x, z, b, train=True):
    """Same loss as DDPLightning.training_step / validation_step for b_loss_type 'mse_err', rel_mse false."""
    x, z, b = x.to(dev), z.to(dev), b.to(dev)
    if train:
        z_pred, b_pred = net(x)
    else:
        with torch.no_grad():
            z_pred, b_pred = net(x)
    z_loss = mse(z_pred, z).mean()
    b_err = torch.sqrt(torch.maximum(b, torch.ones_like(b)))
    b_loss = mse(b_pred / b_err, b / b_err).mean()
    loss = cfg['z_loss_wt'] * z_loss + cfg['b_loss_wt'] * b_loss
    if train:
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    loss.item()  # Lightning's self.log(loss.item()) synchronises every step as well
    return loss


# ---- 2. batch structure of a full-size epoch (same rule as BumpNet's DdpSampler) ----
rng = np.random.default_rng(1)
by_len = {L: np.where(ds.n_bins == L)[0] for L in np.unique(ds.n_bins)}


def target_batches(n_target):
    f = n_target / ds.n_example
    out = []
    for L, idx in by_len.items():
        n = int(round(len(idx) * f))
        nb = int(max(n / cfg['batch_size'], 1))        # np.array_split(x, n/batch_size) -> int sections
        sizes = [len(s) for s in np.array_split(np.arange(n), nb)]
        out += [(int(L), s) for s in sizes]
    return out


def as_index_batches(batches):
    # histograms of the wanted length, drawn with replacement from the 1% sample (fine for timing)
    return [rng.choice(by_len[L], size=s, replace=True).tolist() for L, s in batches]


def timed_loop(index_batches, train=True, warmup=5):
    loader = DataLoader(ds, num_workers=cfg['num_workers'], collate_fn=collate_fn,
                        batch_sampler=index_batches, pin_memory=False)
    times = []
    torch.cuda.synchronize(); t_prev = time.time()
    for i, (x, z, b) in enumerate(loader):
        step(x, z, b, train=train)
        torch.cuda.synchronize(); t = time.time()
        if i >= warmup:
            times.append(t - t_prev)
        t_prev = t
    return np.array(times)


full_train = target_batches(a.n_train)
full_val = target_batches(a.n_val)
sizes = np.array([s for _, s in full_train]); lens = np.array([L for L, _ in full_train])
res['full_train_batches_per_epoch'] = len(full_train)
res['full_val_batches_per_epoch'] = len(full_val)
res['full_train_batch_size_min_median_max'] = [int(sizes.min()), int(np.median(sizes)), int(sizes.max())]

# ---- 3. peak GPU memory: the largest batch (size x length) of a full-size epoch, train step ----
torch.cuda.reset_peak_memory_stats()
big = max(full_train, key=lambda t: t[0] * t[1])
timed_loop(as_index_batches([big] * 3), warmup=0)
res['largest_batch_len_size'] = list(big)
res['gpu_peak_allocated_gb_largest_batch'] = torch.cuda.max_memory_allocated() / 1024**3
res['gpu_peak_reserved_gb_largest_batch'] = torch.cuda.max_memory_reserved() / 1024**3

# ---- 4. time a random subset of full-size training batches and validation batches ----
pick = rng.choice(len(full_train), size=min(a.n_timed, len(full_train)), replace=False)
sub = [full_train[i] for i in pick]
t0 = time.time()
tt = timed_loop(as_index_batches(sub), train=True)
res['timed_train_batches'] = len(tt)
res['train_s_per_full_batch_mean_median'] = [float(tt.mean()), float(np.median(tt))]
res['train_hist_per_s'] = float(sum(s for _, s in sub[5:]) / tt.sum())
pickv = rng.choice(len(full_val), size=min(a.n_timed_val, len(full_val)), replace=False)
tv = timed_loop(as_index_batches([full_val[i] for i in pickv]), train=False)
res['val_s_per_full_batch_mean'] = float(tv.mean())
res['projected_full_epoch_train_s'] = float(tt.mean() * len(full_train))
res['projected_full_epoch_val_s'] = float(tv.mean() * len(full_val))
res['projected_full_epoch_s_manual_loop'] = res['projected_full_epoch_train_s'] + res['projected_full_epoch_val_s']
res['gpu_peak_allocated_gb_all'] = torch.cuda.max_memory_allocated() / 1024**3

# ---- 5. one epoch with the REAL 1% batch structure (train + val), same manual loop ----
real = list(DdpSampler(cfg, ds.n_bins, batch_size=cfg['batch_size'], shuffle=True))
t0 = time.time(); timed_loop(real, train=True, warmup=0); t_tr = time.time() - t0
dsv = DDPDataset(cfg, cfg['val_dir'], mode='val')
realv = list(DdpSampler(cfg, dsv.n_bins, batch_size=cfg['batch_size'], shuffle=False))
loader = DataLoader(dsv, num_workers=cfg['num_workers'], collate_fn=collate_fn, batch_sampler=realv)
t0 = time.time()
for x, z, b in loader:
    step(x, z, b, train=False)
torch.cuda.synchronize(); t_va = time.time() - t0
res['onepct_batches_train_val'] = [len(real), len(realv)]
res['onepct_epoch_manual_loop_s'] = t_tr + t_va
res['max_rss_gb_this_process'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2
print(json.dumps(res, indent=1), flush=True)
json.dump(res, open(a.out, 'w'), indent=1)
