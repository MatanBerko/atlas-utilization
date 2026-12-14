"""Checks of the Snakemake test (14 Dec 2026) against the 13-14 Dec script results. Read-only on all inputs.

  A. smoothing: accepted / rejected counts and reasons; same histograms and same smoothed shapes as 13 Dec?
  B. analytic function shapes: count; same as 13 Dec?
  C. every merged set: number of histograms, share with a signal (mu > 0), share from CMS MC (name contains 'mass_');
     the same for the 13 Dec training/validation sets and the 14 Dec test sets
  D. training: epochs run, best validation loss and its epoch (BumpNet's metrics.csv); 14 Dec for comparison
  E. indicative numbers (INDICATIVE ONLY, as GPU_TIMING_20261214.md C6): max Z per histogram, first 10% of bins ignored;
     signal sets: predicted max Z - true max Z; background sets: fraction with predicted max Z > 5.
     For each of the workflow's 4 test sets, pooled MC+functions, and on the 14 Dec test sets (extra prediction).
Usage: python check_results_smk.py <run dir> <13 Dec work/cms> <14 Dec work/cms_20261214> <extra-pred dir> <out.json>
"""
import csv, glob, json, os, sys
import numpy as np

RUN, W13, W14, XP, OUT = sys.argv[1:6]
res = {}


def flat_names(names):
    return [str(n[0] if isinstance(n, (np.ndarray, list, tuple)) else n) for n in names]


# ---------------- A. smoothing ----------------
def smooth_summary(d):
    acc = flat_names(np.load(f'{d}/names.npy', allow_pickle=True))
    rej = flat_names(np.load(f'{d}/rejected/names.npy', allow_pickle=True))
    reasons = [str(r) for r in np.load(f'{d}/rejected/fail_reason.npy', allow_pickle=True)]
    return acc, rej, reasons

a_new, r_new, why_new = smooth_summary(f'{RUN}/smoothed/NOSYS')
a_old, r_old, why_old = smooth_summary(f'{W13}/smoothed')
bk_new = dict(zip(a_new, np.load(f'{RUN}/smoothed/NOSYS/background.npy', allow_pickle=True)))
bk_old = dict(zip(a_old, np.load(f'{W13}/smoothed/background.npy', allow_pickle=True)))
common = sorted(set(a_new) & set(bk_old))
maxrel = 0.0
n_identical = 0
for n in common:
    x, y = np.asarray(bk_new[n], float), np.asarray(bk_old[n], float)
    if x.shape != y.shape:
        maxrel = float('inf'); continue
    if np.array_equal(x, y):
        n_identical += 1
    maxrel = max(maxrel, float(np.max(np.abs(x - y) / np.maximum(np.abs(y), 1e-12))))
res['A_smoothing'] = {
    'accepted': len(a_new), 'rejected': len(r_new), 'total': len(a_new) + len(r_new),
    'accepted_13dec': len(a_old), 'rejected_13dec': len(r_old),
    'same_accepted_names_as_13dec': sorted(a_new) == sorted(a_old),
    'smoothed_shapes_bit_identical_to_13dec': n_identical, 'compared': len(common),
    'max_relative_difference_to_13dec': maxrel,
    'rejected_reasons_same_as_13dec': sorted(zip(r_new, why_new)) == sorted(zip(r_old, why_old)),
}
smooth_log = f'{RUN}/smoothed/NOSYS/cpu_seconds_per_histogram.txt'
if os.path.exists(smooth_log):
    c = np.array([float(l.split('\t')[0]) for l in open(smooth_log)])
    res['A_smoothing']['cpu_hours_sum_over_histograms'] = float(c.sum() / 3600)

# ---------------- B. functions ----------------
f_new = flat_names(np.load(f'{RUN}/functions/names.npy', allow_pickle=True))
f_old = flat_names(np.load(f'{W13}/functions/names.npy', allow_pickle=True))
b_new = np.load(f'{RUN}/functions/background.npy', allow_pickle=True)
b_old = np.load(f'{W13}/functions/background.npy', allow_pickle=True)
res['B_functions'] = {'n': len(f_new), 'n_13dec': len(f_old), 'same_names': f_new == f_old,
                      'bit_identical_to_13dec': len(b_new) == len(b_old) and all(
                          np.array_equal(np.asarray(x, float), np.asarray(y, float)) for x, y in zip(b_new, b_old))}


# ---------------- C. sets ----------------
def set_summary(d):
    names = flat_names(np.load(f'{d}/names.npy', allow_pickle=True))
    wz = np.load(f'{d}/wanted_z_and_mu.npy', allow_pickle=True)
    mu = np.array([float(x[1]) for x in wz])
    nb = [len(np.ravel(t)) for t in np.load(f'{d}/bin_edges.npy', allow_pickle=True)] if os.path.exists(f'{d}/bin_edges.npy') else []
    return {'n': len(names), 'with_signal': round(float((mu > 0).mean()), 4),
            'mc_share': round(sum('mass_' in n for n in names) / len(names), 4),
            'files': len(os.listdir(d))}

sets = {}
for s in ['train', 'val']:
    sets[f'{s} (snakemake)'] = set_summary(f'{RUN}/merged/{s}/percent_with_signal_0.5')
    sets[f'{s} (13 Dec script)'] = set_summary(f'{W13}/generated/{s}/percent_with_signal_0.5')
for src in ['mc', 'functions']:
    for p in ['1.0', '0.0']:
        sets[f'test {src} {p} (snakemake)'] = set_summary(f'{RUN}/merged/test/{src}/percent_with_signal_{p}')
for p in ['1.0', '0.0']:
    sets[f'test mixed {p} (14 Dec script)'] = set_summary(f'{W14}/testsets/percent_with_signal_{p}')
gen = {}
for d in sorted(glob.glob(f'{RUN}/generated/*/*/seed_*')) + sorted(glob.glob(f'{RUN}/generated/test/*/*/seed_*')):
    gen[d.replace(RUN + '/', '')] = len(np.load(f'{d}/names.npy', allow_pickle=True))
res['C_sets'] = sets
res['C_generation_jobs'] = gen


# ---------------- D. training ----------------
def train_summary(metrics):
    tr, va = {}, {}
    for r in csv.DictReader(open(metrics)):
        e = int(r['epoch'])
        if r.get('train/loss_epoch'): tr[e] = float(r['train/loss_epoch'])
        if r.get('val/loss'): va[e] = float(r['val/loss'])
    best = min(va, key=va.get)
    return {'epochs_run': max(va) + 1, 'best_epoch': best + 1, 'best_val_loss': round(va[best], 4),
            'last_val_loss': round(va[max(va)], 4), 'train_loss_at_best': round(tr.get(best, float('nan')), 4)}, tr, va

m_new = sorted(glob.glob(f'{RUN}/BumpNetModel_*/**/metrics.csv', recursive=True))
m_old = sorted(glob.glob(f'{W14}/gpu_train/model/BumpNetModel/**/metrics.csv', recursive=True))
res['D_training'] = {'metrics_file': m_new, 'snakemake': train_summary(m_new[0])[0] if m_new else None,
                     '14dec': train_summary(m_old[0])[0] if m_old else None}
ck = sorted(glob.glob(f'{RUN}/BumpNetModel_*'))
if ck:
    res['D_training']['model_folder_entries'] = sum(len(f) + len(d) for _, d, f in os.walk(ck[0]))
    res['D_training']['empty_folders'] = sum(1 for p, d, f in os.walk(ck[0]) if not d and not f)
try:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    BLUE, ORANGE, INK, INK2, GRID = '#257de0', '#f47230', '#191919', '#666666', '#e6e6e6'
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=130)
    for m, lab, col in [(m_old[0], '14 Dec script', BLUE), (m_new[0], 'Snakemake', ORANGE)]:
        s, tr, va = train_summary(m)
        ax.plot([e + 1 for e in sorted(va)], [va[e] for e in sorted(va)], color=col, lw=2,
                label=f'{lab}: validation loss (best {s["best_val_loss"]:.3f} at epoch {s["best_epoch"]}, stop after {s["epochs_run"]})')
        ax.plot([e + 1 for e in sorted(tr)], [tr[e] for e in sorted(tr)], color=col, lw=1, ls='--', alpha=0.7,
                label=f'{lab}: training loss')
    ax.set_yscale('log'); ax.set_xlabel('epoch', color=INK2); ax.set_ylabel('loss (MSE of Z per bin)', color=INK2)
    ax.set_title('BumpNet, one network, 1% CMS sample: 14 Dec script vs Snakemake workflow', color=INK, fontsize=11, loc='left')
    ax.grid(True, color=GRID, lw=0.8)
    for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
    for sp in ('left', 'bottom'): ax.spines[sp].set_color(GRID)
    ax.tick_params(colors=INK2); ax.legend(frameon=False, labelcolor=INK, fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(os.path.dirname(OUT), 'loss_curve_snakemake_vs_20261214.png'))
except Exception as e:
    print('plot failed:', e)


# ---------------- E. indicative numbers ----------------
def max_z(arrs):
    out = []
    for t in arrs:
        t = np.asarray(t, dtype=float).ravel()
        out.append(np.max(t[int(0.1 * len(t)):]))
    return np.array(out)

def load(test_dirs, pred_dirs):
    T, Q = [], []
    for td, pd in zip(test_dirs, pred_dirs):
        tz = np.load(f'{td}/true_z.npy', allow_pickle=True); pz = np.load(f'{pd}/pred_z.npy', allow_pickle=True)
        assert len(tz) == len(pz), (td, len(tz), len(pz))
        assert all(len(np.ravel(a)) == len(np.ravel(b)) for a, b in zip(tz, pz)), 'bin counts differ'
        T.append(max_z(tz)); Q.append(max_z(pz))
    return np.concatenate(T), np.concatenate(Q)

def sig_numbers(t, q):
    d = q - t; pc = np.percentile(d, [2.5, 16, 50, 84, 97.5])
    return {'n': int(len(d)), 'delta_median': round(float(pc[2]), 3), 'delta_16_84': [round(float(pc[1]), 3), round(float(pc[3]), 3)],
            'half_width_16_84': round(float((pc[3] - pc[1]) / 2), 3), 'delta_std': round(float(d.std()), 3),
            'delta_2p5_97p5': [round(float(pc[0]), 3), round(float(pc[4]), 3)],
            'true_max_z_median': round(float(np.median(t)), 2), 'pred_max_z_median': round(float(np.median(q)), 2)}

def bkg_numbers(t, q):
    return {'n': int(len(q)), 'pred_max_z_gt5': round(float((q > 5).mean()), 5), 'n_pred_max_z_gt5': int((q > 5).sum()),
            'true_max_z_gt5': round(float((t > 5).mean()), 5), 'pred_max_z_median': round(float(np.median(q)), 2),
            'true_max_z_median': round(float(np.median(t)), 2)}

E = {'label': 'INDICATIVE ONLY: one network trained on a 1% sample, tested on sets made from the same shapes'}
for src in ['mc', 'functions']:
    for p, fn in [('1.0', sig_numbers), ('0.0', bkg_numbers)]:
        td = f'{RUN}/merged/test/{src}/percent_with_signal_{p}'; pd = f'{RUN}/prediction/test/{src}/percent_with_signal_{p}'
        E[f'workflow test {src} {p}'] = fn(*load([td], [pd]))
for p, fn in [('1.0', sig_numbers), ('0.0', bkg_numbers)]:
    E[f'workflow test pooled mc+functions {p}'] = fn(*load([f'{RUN}/merged/test/{s}/percent_with_signal_{p}' for s in ['mc', 'functions']],
                                                         [f'{RUN}/prediction/test/{s}/percent_with_signal_{p}' for s in ['mc', 'functions']]))
    if os.path.isdir(f'{XP}/percent_with_signal_{p}'):
        E[f'14 Dec test set {p}, Snakemake-trained network'] = fn(*load([f'{W14}/testsets/percent_with_signal_{p}'], [f'{XP}/percent_with_signal_{p}']))
    E[f'14 Dec test set {p}, 14 Dec network (reference)'] = fn(*load([f'{W14}/testsets/percent_with_signal_{p}'],
                                                                   [f'{W14}/gpu_train/prediction/percent_with_signal_{p}']))
# the ensemble merge with one network must equal that network's own prediction
seedp = sorted(glob.glob(f'{RUN}/prediction_*/test/mc/percent_with_signal_1.0'))
if seedp:
    a = np.load(f'{seedp[0]}/pred_z.npy', allow_pickle=True); b = np.load(f'{RUN}/prediction/test/mc/percent_with_signal_1.0/pred_z.npy', allow_pickle=True)
    E['merged_equals_single_network_prediction'] = bool(all(np.allclose(np.asarray(x, float), np.asarray(y, float)) for x, y in zip(a, b)))
res['E_indicative'] = E

print(json.dumps(res, indent=1))
json.dump(res, open(OUT, 'w'), indent=1)
