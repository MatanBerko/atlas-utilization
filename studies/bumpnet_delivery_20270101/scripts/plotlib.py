"""Plot style of the 26 Dec delivery (../../realdata_delivery_20261226/make_delivery.py on its branch), plus smooth background, LQ area and Z_LR."""
import re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
INK, INK2, ORANGE, GREY, BLUE, LQC = '#191919', '#666666', '#f47230', '#d9d9d9', '#2a78d6', '#1baf7a'
WORD = ['electron', 'muon', 'jet', 'b-jet']; SYM = {'e': 'e', 'm': 'μ', 'j': 'j', 'b': 'b'}; FILE = {'e': 'e', 'm': 'mu', 'j': 'j', 'b': 'b'}
LUMI = '16.4 fb⁻¹'
used0 = lambda n: int(np.floor(.2 * n))


def info(name, single_plain=False):
    m = re.fullmatch(r'(?:ROI_)?mass_([a-z0-9]+)_cat_(\d+)ex_(\d+)mx_(\d+)jx_(\d+)bx_width_10\.0', name); c = tuple(int(m.group(k)) for k in range(2, 6))
    cnt = dict(zip('emjb', c)); p = [(k, int(d) + 1) for k, d in re.findall(r'([a-z])(\d+)', m.group(1))]
    lab = lambda s: [s[k] + ('' if single_plain and cnt[k] == 1 else str(d)) for k, d in p]
    folder = '{}e_{}mu_{}j_{}b'.format(*c)
    return dict(name=name, fs=' + '.join(f'{n} {w}' + ('' if n == 1 else 's') for n, w in zip(c, WORD) if n), mass='m(' + ', '.join(lab(SYM)) + ')', folder=folder,
                file=f'{folder}__mass_' + '_'.join(lab(FILE)), sort=(c, len(p), [('emjb'.index(k), d) for k, d in p]))


def draw(path, name, e, d, z, subtitle, b=None, sig=None, zlr=None, lq=None, circle=None, head=None, single_plain=False, label='data (error bars: √N)'):
    """circle: bin to circle (default: highest Z of the used bins); head: (large, small) text at the top right"""
    q = info(name, single_plain); n = len(d); e0 = used0(n); cent = (e[:-1] + e[1:]) / 2; k = e0 + int(np.argmax(z[e0:])) if circle is None else circle
    head = head or (f'max Z = {z[k]:.2f}', f'at {cent[k]:.0f} GeV')
    fig, (ax, az) = plt.subplots(2, 1, figsize=(12.8, 8.0), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1], hspace=0.05))
    fig.subplots_adjust(left=0.075, right=0.97, top=0.87, bottom=0.085)
    t = [fig.text(0.075, 0.94, q['fs'], fontsize=18, weight='bold', color=INK), fig.text(0.075, 0.895, f"{q['mass']}  ·  {subtitle}", fontsize=13, color=INK)]
    t += [fig.text(0.97, 0.94, head[0], ha='right', fontsize=18, weight='bold', color=ORANGE), fig.text(0.97, 0.895, head[1], ha='right', fontsize=13 if len(head[1]) < 20 else 11, color=INK)]
    for a in (ax, az):
        a.axvspan(e[0], e[e0], color=GREY, alpha=0.7, lw=0, zorder=0); a.grid(axis='y', color='#ececec', lw=0.6, zorder=0); a.tick_params(labelsize=11)
    H = [Line2D([], [], marker='o', ls='none', color=INK, ms=4, label=label)]
    top = d.max()
    if b is not None: H.append(Line2D([], [], color=BLUE, lw=1.6, label='smooth background')); ax.stairs(b, e, color=BLUE, lw=1.6, zorder=2, baseline=None)
    if sig is not None:
        ax.fill_between(e, np.append(b, b[-1]), np.append(b + sig, (b + sig)[-1]), step='post', color=LQC, alpha=0.3, lw=0, zorder=1); top = max(top, (b + sig).max())
        H += [Patch(color=LQC, alpha=0.3, label='smooth background + LQ'), Line2D([], [], color=LQC, ls='--', lw=1.5, label=f'LQ mass: {lq} GeV' + ('' if lq < e[-1] else ' (right of this range)'))]
    H.append(Patch(color=GREY, alpha=0.7, label='first 20%: not scanned'))
    p = d > 0; ax.errorbar(cent[p], d[p], yerr=np.sqrt(d[p]), fmt='o', ms=2.6, color=INK, ecolor=INK, elinewidth=0.8, capsize=0, zorder=3)
    ax.set_yscale('log'); ax.set_ylim(0.5, 4 * top); ax.set_ylabel('events / 10 GeV', fontsize=12)
    # the legend needs room above the points under it: raise the top of the axis if necessary
    leg = ax.legend(handles=H, loc='upper right', fontsize=11, frameon=False); fig.canvas.draw(); x = [u.get_window_extent() for u in t]; assert x[0].x1 + 15 < x[2].x0 and x[1].x1 + 15 < x[3].x0, ('header text overlaps', path)
    bb = leg.get_window_extent().transformed(ax.transAxes.inverted())
    xl = e[0] + bb.x0 * (e[-1] - e[0]); under = cent > xl - 10; hi = (d + np.sqrt(d))[under].max() if under.any() else 0
    if b is not None and under.any(): hi = max(hi, (b + (0 if sig is None else sig))[under].max())
    if hi > 0.5: need = (np.log10(hi) - np.log10(0.5)) / max(bb.y0 - 0.03, .2); ax.set_ylim(0.5, max(4 * top, 0.5 * 10 ** need))
    if lq and e[0] < lq < e[-1]:      # dashed line, stopped below a legend that is in its way
        ax.axvline(lq, ymax=bb.y0 - 0.01 if lq > xl - 0.01 * (e[-1] - e[0]) else 1, color=LQC, ls='--', lw=1.5, zorder=2); az.axvline(lq, ymax=0.8, color=LQC, ls='--', lw=1.5, zorder=2)
    zz = [z[e0:]]
    if zlr is not None: az.stairs(zlr[e0:], e[e0:], color=INK, lw=0.8, zorder=3, baseline=None); zz.append(zlr[e0:])
    az.stairs(z[e0:], e[e0:], color=ORANGE, lw=1.4, zorder=4, baseline=None); az.axhline(5, color=INK, ls=':', lw=1.3, zorder=2); az.axhline(0, color=INK2, lw=0.6, zorder=1)
    zz = np.concatenate(zz); lo, up = min(-1.0, zz.min() - 0.4), max(6.2, zz.max() * 1.05 + 0.5)
    if zlr is not None: up += 0.28 * (up - lo)        # a free strip for the legend
    az.set_ylim(lo, up)
    az.text(e[0] + 0.006 * (e[-1] - e[0]), 5 + 0.012 * (up - lo), 'Z = 5', ha='left', va='bottom', fontsize=11, color=INK)
    az.plot(cent[k], z[k], 'o', ms=10, mfc='none', mec=INK, mew=1.4, zorder=5, clip_on=False)
    if zlr is not None: az.legend(handles=[Line2D([], [], color=INK, lw=0.8, label='Z_LR (exact, background known)'), Line2D([], [], color=ORANGE, lw=1.4, label='BumpNet Z')], loc='upper right', ncol=2, fontsize=10.5, frameon=False, borderaxespad=0.1)
    az.set_ylabel('local Z', fontsize=12); az.set_xlabel('mass [GeV]', fontsize=12); az.set_xlim(e[0], e[-1]); fig.align_ylabels((ax, az))
    fig.savefig(path, dpi=125, facecolor='white'); plt.close(fig); return path


def draw_check(path, e, d, z, zlr, b, sig, peak, title, note, sub='The pseudo-experiment closest to the median of 100'):
    """The same three panels as Maryna's plot (part 5)"""
    n = len(d); e0 = used0(n); cent = (e[:-1] + e[1:]) / 2
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(12.8, 11), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1.2, 1.2], hspace=0.06)); fig.subplots_adjust(left=0.08, right=0.97, top=0.9, bottom=0.06)
    fig.text(0.08, 0.955, title, fontsize=18, weight='bold', color=INK); fig.text(0.08, 0.92, sub, fontsize=13, color=INK); fig.text(0.97, 0.955, note, fontsize=14, color=INK, ha='right')
    for a, y in ((a1, 1), (a2, 0.72), (a3, 0.8)): a.axvline(cent[peak], ymax=y, color=LQC, ls='--', lw=1.5, zorder=2); a.grid(axis='y', color='#ececec', lw=0.6, zorder=0); a.tick_params(labelsize=11); a.axvspan(e[0], e[e0], color=GREY, alpha=0.5, lw=0, zorder=0)
    a1.fill_between(e, np.append(b, b[-1]), np.append(b + sig, (b + sig)[-1]), step='post', color=LQC, alpha=0.3, lw=0, zorder=1); a1.stairs(b, e, color=BLUE, lw=1.6, baseline=None, zorder=2)
    p = d > 0; a1.errorbar(cent[p], d[p], yerr=np.sqrt(d[p]), fmt='o', ms=3, color=INK, elinewidth=0.8, zorder=3); a1.set_yscale('log'); a1.set_ylim(0.5, 4 * d.max()); a1.set_ylabel('events / 10 GeV', fontsize=12)
    a1.legend(handles=[Line2D([], [], marker='o', ls='none', color=INK, ms=4, label='pseudo-experiment (error bars: √N)'), Line2D([], [], color=BLUE, lw=1.6, label='smooth background'), Patch(color=LQC, alpha=0.3, label='smooth background + LQ'),
                       Line2D([], [], color=LQC, ls='--', lw=1.5, label=f'expected peak: {cent[peak]:.0f} GeV'), Patch(color=GREY, alpha=0.5, label='first 20%: not scanned')], loc='upper right', fontsize=11, frameon=False)
    r = d - b; a2.bar(cent, r, width=10, color=INK2, alpha=0.35, lw=0, zorder=2); a2.stairs(sig, e, color=LQC, lw=2, baseline=None, zorder=3); a2.axhline(0, color=INK2, lw=0.6)
    m = 1.3 * max(np.abs(r[peak - 20:]).max(), sig.max()); a2.set_ylim(-m, 2.2 * m); a2.set_ylabel('events / 10 GeV', fontsize=12)
    a2.legend(handles=[Patch(color=INK2, alpha=0.35, label='pseudo-experiment − background (tall bars at low mass are cut off)'), Line2D([], [], color=LQC, lw=2, label='injected signal')], loc='upper right', fontsize=11, frameon=False)
    a3.stairs(zlr[e0:], e[e0:], color=INK, lw=0.9, baseline=None, zorder=3); a3.stairs(z[e0:], e[e0:], color=ORANGE, lw=1.6, baseline=None, zorder=4); a3.axhline(5, color=INK, ls=':', lw=1.3); a3.axhline(0, color=INK2, lw=0.6)
    zz = np.concatenate([z[e0:], zlr[e0:]]); a3.set_ylim(zz.min() - .5, max(6.2, zz.max() + .5) + 2.5); a3.text(e[0] + 5, 5.25, 'Z = 5', fontsize=11); a3.set_ylabel('local Z', fontsize=12)
    a3.legend(handles=[Line2D([], [], color=INK, lw=0.9, label='Z_LR (exact, background known)'), Line2D([], [], color=ORANGE, lw=1.6, label='BumpNet Z')], loc='upper right', ncol=2, fontsize=11, frameon=False)
    a3.set_xlabel('mass [GeV]', fontsize=12); a3.set_xlim(e[0], e[-1]); fig.align_ylabels((a1, a2, a3)); fig.savefig(path, dpi=125, facecolor='white'); plt.close(fig)
