"""Step 5 of the LQ injection test: detection rates, false alarms, predicted vs true significance and position,
paper-Fig. 18- and Fig. 20-style figures. Every maximum uses bins [floor(0.1 n), n) (first 10% excluded).

Detection (per S+B pseudo-experiment of one histogram): predicted max Z > 5 AND its bin within +-2 bins of the true
signal peak (bin of the true per-bin max Z of the expected signal). False alarm (B-only pseudo-experiment of the same
histogram, same window): predicted max Z > 5 (anywhere; also reported: within +-2 bins of the true signal peak).
"""
import argparse
import json
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

import lq_common as C  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--build', required=True)
ap.add_argument('--pred', required=True)
ap.add_argument('--zlr', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()
os.makedirs(f'{a.out}/figures', exist_ok=True)

d = np.load(f'{a.build}/inputs.npz', allow_pickle=True)
summ = json.load(open(f'{a.build}/build_summary.json'))
ix = np.load(f'{a.build}/pe_index.npz')
bc = np.load(f'{a.build}/pe_input/bin_content.npy', allow_pickle=True)
pz = np.load(f'{a.pred}/pred_z.npy', allow_pickle=True)
zl = np.load(f'{a.zlr}/zlr.npz', allow_pickle=True)
assert len(pz) == len(bc) == len(ix['row'])
edges = d['edges']
centers = 0.5 * (edges[:-1] + edges[1:])
keys = list(d['sample_keys'])
masses = list(d['sample_mass'])

# ---- per pseudo-experiment maxima ----
npe = len(pz)
p_max = np.empty(npe)
p_pos = np.empty(npe, int)
for k in range(npe):
    z = np.asarray(pz[k], float).ravel()
    assert len(z) == len(bc[k])
    p_max[k], p_pos[k] = C.max_in_used(z)
row, kind, pe = ix['row'], ix['kind'], ix['pe']
pe_zlr_max = np.full(npe, np.nan)
pe_zlr_max[zl['pe_sel']] = zl['pe_max']
pe_zlr_pos = np.full(npe, -1)
pe_zlr_pos[zl['pe_sel']] = zl['pe_pos']
by_row = {}
for k in range(npe):
    by_row.setdefault((int(row[k]), int(kind[k])), []).append(k)

gev = lambda r, j: float(centers[d['start'][r] + j])


def q(x, p):
    return float(np.percentile(x, p)) if len(x) else float('nan')


res = {'definitions': __doc__, 'label': 'ALL NUMBERS VERIFIED BY RUNNING (this script, on the job outputs)', 'sets': {}}
lines = []
for si, key in enumerate(keys):
    for ki, strength in enumerate(C.STRENGTHS):
        rows = np.nonzero((d['sample'] == si) & (d['strength'] == ki))[0]
        top = sorted([r for r in rows if d['top10'][r]], key=lambda r: d['rank'][r])
        out = {'mass_gev': int(masses[si]), 'scale': float(d['scale'][si][ki]), 'n_hist': int(len(rows)), 'top10': []}
        lines.append(f'\n=== {key} {strength}: signal scale {out["scale"]:.4g}, {len(rows)} histograms pass the raw cuts ===')
        lines.append(f'{"rank":>4} {"histogram":44s} {"shape":7s} {"Ztrue":>6} {"ZLR_A":>6} {"pos_true":>8} | {"det%":>5} {"Z>5%":>5} '
                     f'{"Zpred mean±sd":>14} {"ZLR(PE) mean±sd":>15} {"pos_pred med[16,84]":>20} | {"FA%":>4} {"FA±2%":>5} {"ZpredB":>6} | {"b_peak":>7} {"b_±5bin":>7} {"s_peak":>7} {"b<=0":>3}')
        for r in top:
            tp = int(d['true_zpos'][r])
            sb, bo = by_row[(r, 0)], by_row[(r, 1)]
            det = (p_max[sb] > 5) & (np.abs(p_pos[sb] - tp) <= 2)
            fa = p_max[bo] > 5
            fa2 = fa & (np.abs(p_pos[bo] - tp) <= 2)
            pos_gev = np.array([gev(r, j) for j in p_pos[sb]])
            t = {'rank': int(d['rank'][r]) + 1, 'name': str(d['name'][r]),
                 'shape': next(x['shape'] for x in summ['samples'][key][strength]['top10'] if x['name'] == d['name'][r]),
                 'true_maxZ_perbin': float(d['true_zmax'][r]), 'true_pos_gev': gev(r, tp),
                 'zlr_asimov_max': float(zl['asimov_max'][r]), 'zlr_asimov_pos_gev': gev(r, int(zl['asimov_pos'][r])),
                 'n_bins': int(d['end'][r] - d['start'][r]), 'n_pe': len(sb),
                 'n_b_nonpos_in_window': int((d['b'][r] <= 0).sum()),
                 'b_at_true_peak': float(d['b'][r][tp]), 's_at_true_peak': float(d['s'][r][tp]),
                 'b_mean_pm5_at_true_peak': float(np.mean(d['b'][r][max(0, tp - 5):tp + 6])),
                 'detection_rate': float(det.mean()), 'rate_pred_gt5_anywhere': float((p_max[sb] > 5).mean()),
                 'pred_maxZ_mean': float(p_max[sb].mean()), 'pred_maxZ_std': float(p_max[sb].std()),
                 'zlr_pe_maxZ_mean': float(np.nanmean(pe_zlr_max[sb])), 'zlr_pe_maxZ_std': float(np.nanstd(pe_zlr_max[sb])),
                 'pred_minus_zlr_pe_mean': float(np.nanmean(p_max[sb] - pe_zlr_max[sb])),
                 'pred_pos_gev_median': q(pos_gev, 50), 'pred_pos_gev_p16': q(pos_gev, 16), 'pred_pos_gev_p84': q(pos_gev, 84),
                 'pos_within_2bins': float((np.abs(p_pos[sb] - tp) <= 2).mean()),
                 'false_alarm_rate': float(fa.mean()), 'false_alarm_within_2bins': float(fa2.mean()),
                 'bonly_pred_maxZ_mean': float(p_max[bo].mean()),
                 'bonly_zlr_pe_maxZ_mean': float(np.nanmean(pe_zlr_max[bo])),
                 'bonly_zlr_pe_gt5_rate': float(np.nanmean(pe_zlr_max[bo] > 5))}
            out['top10'].append(t)
            lines.append(f'{t["rank"]:>4} {t["name"][9:53]:44s} {t["shape"][:7]:7s} {t["true_maxZ_perbin"]:6.2f} {t["zlr_asimov_max"]:6.2f} '
                         f'{t["true_pos_gev"]:8.0f} | {100 * t["detection_rate"]:5.0f} {100 * t["rate_pred_gt5_anywhere"]:5.0f} '
                         f'{t["pred_maxZ_mean"]:6.2f}±{t["pred_maxZ_std"]:<5.2f}   {t["zlr_pe_maxZ_mean"]:6.2f}±{t["zlr_pe_maxZ_std"]:<5.2f}   '
                         f'{t["pred_pos_gev_median"]:6.0f} [{t["pred_pos_gev_p16"]:.0f},{t["pred_pos_gev_p84"]:.0f}] | '
                         f'{100 * t["false_alarm_rate"]:4.0f} {100 * t["false_alarm_within_2bins"]:5.0f} {t["bonly_pred_maxZ_mean"]:6.2f} | '
                         f'{t["b_at_true_peak"]:7.2f} {t["b_mean_pm5_at_true_peak"]:7.2f} {t["s_at_true_peak"]:7.2f} {t["n_b_nonpos_in_window"]:3d}')
        # per pseudo-experiment: found in any top-10 histogram / any alarm anywhere (all histograms)
        top_sb = np.zeros(C.N_PE, bool)
        for r in top:
            tp = int(d['true_zpos'][r])
            for k in by_row[(r, 0)]:
                if p_max[k] > 5 and abs(p_pos[k] - tp) <= 2:
                    top_sb[pe[k]] = True
        n_alarm = {0: np.zeros(C.N_PE), 1: np.zeros(C.N_PE)}
        pos_alarm = {0: [], 1: []}
        for r in rows:
            for kd in (0, 1):
                for k in by_row[(r, kd)]:
                    if p_max[k] > 5:
                        n_alarm[kd][pe[k]] += 1
                        pos_alarm[kd].append(gev(r, p_pos[k]))
        out['pe_fraction_detected_in_any_top10'] = float(top_sb.mean())
        out['mean_hist_with_predZ_gt5_per_pe_SB'] = float(n_alarm[0].mean())
        out['mean_hist_with_predZ_gt5_per_pe_B'] = float(n_alarm[1].mean())
        out['pe_fraction_any_alarm_SB'] = float((n_alarm[0] > 0).mean())
        out['pe_fraction_any_alarm_B'] = float((n_alarm[1] > 0).mean())
        win = lambda xs: float(np.mean([abs(x - masses[si]) <= 0.1 * masses[si] for x in xs])) if xs else float('nan')
        out['share_of_alarms_within_10pct_of_LQ_mass_SB'] = win(pos_alarm[0])
        out['share_of_alarms_within_10pct_of_LQ_mass_B'] = win(pos_alarm[1])
        out['mean_alarms_within_10pct_of_LQ_mass_per_pe_SB'] = sum(abs(x - masses[si]) <= 0.1 * masses[si] for x in pos_alarm[0]) / C.N_PE
        out['mean_alarms_within_10pct_of_LQ_mass_per_pe_B'] = sum(abs(x - masses[si]) <= 0.1 * masses[si] for x in pos_alarm[1]) / C.N_PE
        out['alarm_positions_gev'] = {'SB': pos_alarm[0], 'B': pos_alarm[1]}
        lines.append(f'pseudo-experiments with a detection in a top-10 histogram: {100 * out["pe_fraction_detected_in_any_top10"]:.0f}%; '
                     f'histograms with pred. max Z > 5 per pseudo-experiment: S+B {out["mean_hist_with_predZ_gt5_per_pe_SB"]:.2f}, '
                     f'B-only {out["mean_hist_with_predZ_gt5_per_pe_B"]:.2f}; of these within ±10% of {masses[si]} GeV: '
                     f'S+B {out["mean_alarms_within_10pct_of_LQ_mass_per_pe_SB"]:.2f}, B-only {out["mean_alarms_within_10pct_of_LQ_mass_per_pe_B"]:.2f}; '
                     f'pseudo-experiments with >= 1 histogram above 5: S+B {100 * out["pe_fraction_any_alarm_SB"]:.0f}%, B-only {100 * out["pe_fraction_any_alarm_B"]:.0f}%')
        res['sets'][f'{key}/{strength}'] = out

        # ---- Fig. 18-style: 3 best histograms, pseudo-experiment 0 ----
        fig, ax = plt.subplots(3, 3, figsize=(15, 9), sharex='col', gridspec_kw={'height_ratios': [2, 1, 1.4]})
        for c, r in enumerate(top[:3]):
            st, en = int(d['start'][r]), int(d['end'][r])
            x = centers[st:en]
            b, s = d['b'][r], d['s'][r]
            k0 = next(k for k in by_row[(r, 0)] if pe[k] == 0)
            ax[0, c].step(x, bc[k0], where='mid', color='k', lw=0.8, label='S+B pseudo-data (PE 0)')
            ax[0, c].plot(x, np.clip(b, 1e-3, None), color='tab:blue', label='expected background')
            ax[0, c].plot(x, np.clip(b + s, 1e-3, None), color='tab:red', lw=0.8, ls='--', label='expected S+B')
            ax[0, c].set_yscale('log')
            ax[0, c].set_title(f'{str(d["name"][r])[9:].replace("_width_10.0", "")}', fontsize=9)
            ax[1, c].step(x, s, where='mid', color='tab:red', label=f'injected LQ signal (x{out["scale"]:.3g})')
            ax[2, c].plot(x, C.zbin(s, b), color='tab:green', label='true per-bin Z (expected)')
            ax[2, c].plot(x, zl['asimov_scan'][r], color='tab:purple', lw=0.8, label='Z_LR 1-bin Gauss (expected)')
            ax[2, c].plot(x, np.asarray(pz[k0], float).ravel(), color='tab:orange', label='BumpNet Z (PE 0)')
            ax[2, c].axhline(5, color='gray', ls=':', lw=0.8)
            for rr in range(3):
                ax[rr, c].axvspan(x[0] - 5, x[C.first_used(len(x))] - 5, color='0.9', zorder=0)
                ax[rr, c].axvline(masses[si], color='0.5', ls='--', lw=0.7)
            ax[2, c].set_xlabel('mass [GeV]')
        ax[0, 0].set_ylabel('events / 10 GeV')
        ax[1, 0].set_ylabel('signal')
        ax[2, 0].set_ylabel('significance')
        for rr in range(3):
            ax[rr, 0].legend(fontsize=7)
        fig.suptitle(f'LQ {key} ({strength}, signal x{out["scale"]:.3g}): 3 histograms with the highest true max Z. '
                     f'Grey band: first 10% (excluded); dashed line: LQ mass', fontsize=10)
        fig.tight_layout()
        fig.savefig(f'{a.out}/figures/fig18_{key}_{strength}.png', dpi=80)
        plt.close(fig)

# ---- Fig. 20-style: number of histograms with predicted max Z > 5 vs predicted position ----
for si, key in enumerate(keys):
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
    for ki, strength in enumerate(C.STRENGTHS):
        o = res['sets'][f'{key}/{strength}']
        bins = np.arange(0, 4010, 50)
        for kd, lab, sty in ((0, 'S+B', dict(color='tab:red', alpha=0.5)), (1, 'B-only', dict(color='k', histtype='step'))):
            xs = o['alarm_positions_gev']['SB' if kd == 0 else 'B']
            ax[ki].hist(xs, bins=bins, weights=np.full(len(xs), 1 / C.N_PE), label=f'{lab}: {len(xs) / C.N_PE:.2f} per PE', **sty)
        ax[ki].axvline(masses[si], color='tab:blue', ls='--', lw=0.8, label=f'LQ mass {masses[si]} GeV')
        ax[ki].set_xlabel('position of predicted max Z [GeV] (any observable)')
        ax[ki].set_ylabel('histograms with pred. max Z > 5, per pseudo-experiment')
        ax[ki].set_title(f'{key}, {strength} (signal x{o["scale"]:.3g}); {o["n_hist"]} histograms', fontsize=10)
        ax[ki].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(f'{a.out}/figures/fig20_{key}.png', dpi=80)
    plt.close(fig)

# ---- summary figure: predicted vs true max Z for the top-10 histograms ----
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
cols = plt.cm.viridis(np.linspace(0, 0.9, len(keys)))
for si, key in enumerate(keys):
    for ki, strength in enumerate(C.STRENGTHS):
        t = res['sets'][f'{key}/{strength}']['top10']
        mk = 'o' if ki == 0 else 's'
        lab = key if ki == 0 else None
        ax[0].errorbar([x['true_maxZ_perbin'] for x in t], [x['pred_maxZ_mean'] for x in t], yerr=[x['pred_maxZ_std'] for x in t],
                       fmt=mk, ms=4, color=cols[si], lw=0.6, label=lab)
        ax[1].errorbar([x['zlr_pe_maxZ_mean'] for x in t], [x['pred_maxZ_mean'] for x in t], yerr=[x['pred_maxZ_std'] for x in t],
                       fmt=mk, ms=4, color=cols[si], lw=0.6, label=lab)
ax[2].bar(np.arange(len(keys)) - 0.2, [res['sets'][f'{k}/nominal']['top10'][0]['detection_rate'] for k in keys], 0.4, label='nominal σ, best histogram')
ax[2].bar(np.arange(len(keys)) + 0.2, [res['sets'][f'{k}/z5']['top10'][0]['detection_rate'] for k in keys], 0.4, label='true max Z = 5, best histogram')
for i in (0, 1):
    lim = [0, 60]
    ax[i].plot(lim, lim, 'k:', lw=0.8)
    ax[i].axhline(5, color='gray', lw=0.6)
    ax[i].set_xscale('symlog', linthresh=10)
    ax[i].set_yscale('symlog', linthresh=10)
    ax[i].set_ylabel('BumpNet predicted max Z (mean ± std over PEs)')
ax[0].set_xlabel('true max Z (per bin, expected s and b)')
ax[1].set_xlabel('BumpNet target Z_LR (1-bin Gaussian), mean over PEs')
ax[0].legend(fontsize=7, title='circles nominal, squares Z=5', title_fontsize=7)
ax[2].set_xticks(np.arange(len(keys)))
ax[2].set_xticklabels(keys, rotation=30, fontsize=8)
ax[2].set_ylabel('detection rate (pred > 5 within ±2 bins)')
h, l = ax[2].get_legend_handles_labels()
ax[2].legend(h[:2], l[:2], fontsize=8)
fig.tight_layout()
fig.savefig(f'{a.out}/figures/summary_pred_vs_true.png', dpi=80)
plt.close(fig)

res_small = {k: v for k, v in res.items()}
res_small['sets'] = {k: {kk: vv for kk, vv in v.items() if kk != 'alarm_positions_gev'} for k, v in res['sets'].items()}
json.dump(res_small, open(f'{a.out}/injection_results.json', 'w'), indent=1)
np.savez(f'{a.out}/alarm_positions.npz', **{f'{k.replace("/", "__")}__{kd}': np.array(v['alarm_positions_gev'][kd])
                                            for k, v in res['sets'].items() for kd in ('SB', 'B')})
open(f'{a.out}/injection_results.txt', 'w').write(
    'LQ injection test, network 152430741 (best_model.ckpt). ALL NUMBERS VERIFIED BY RUNNING.\n'
    'Columns: Ztrue = true per-bin max Z (expected s, b); ZLR_A = BumpNet target Z_LR on expected S+B; pos_true = bin centre of Ztrue [GeV];\n'
    'det% = predicted max Z > 5 within ±2 bins of pos_true (S+B PEs); Z>5% = predicted max Z > 5 anywhere; Zpred = predicted max Z;\n'
    'ZLR(PE) = Z_LR on each pseudo-experiment; pos_pred = position of predicted max Z [GeV] median [16%, 84%];\n'
    'FA% = B-only PEs with predicted max Z > 5 anywhere; FA±2% = same, within ±2 bins of pos_true; ZpredB = mean predicted max Z, B-only;\n'
    'b_peak, s_peak = expected background, signal in the true-peak bin; b_±5bin = mean expected background over ±5 bins around it\n'
    '(b_peak << b_±5bin means the true max Z sits on a downward MC fluctuation); b<=0 = window bins with expected background <= 0.\n'
    + '\n'.join(lines) + '\n')
print('\n'.join(lines))
