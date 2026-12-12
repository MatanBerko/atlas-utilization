"""Numbers for XSEC_PROPOSAL.md (PROPOSED, NOT APPLIED). Reads only:
  sources/nnllfast-lq-1.1_grid_NNPDF31.txt (NNLL-fast-LQ v1.1 grid, exact rows, no interpolation)
  ../delivery_20261212/CMS_2016GH_LQToBMu_signals_table_2026-12-12.csv (sum genWeight, N)
  cards/<sample>/*param_card.dat (yLL3x2, MS3, WS343)
Writes nothing; prints the tables. Run: python3 -I xsec_proposal_numbers.py  (from this folder)
"""
import csv, glob, math, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
LUMI_PB = 16.393e3  # 16.393 fb^-1 in pb^-1
grid = {}
for line in open(os.path.join(HERE, 'sources', 'nnllfast-lq-1.1_grid_NNPDF31.txt')):
    if line.startswith('#') or not line.strip():
        continue
    v = [float(x) for x in line.split()]
    grid[int(v[0])] = v
# columns (0-based): 1 NLO, 2-7 NLO scales 1..6, 8 NLO PDF(rel), 9 NLO_NNLO..., 16 NLO+NNLL, 17-22 NLO+NNLL scales 1..6, 23 NNLO-PDF PDF(rel)
def card(sample):
    t = open(glob.glob(os.path.join(HERE, 'cards', sample, '*param_card.dat'))[0]).read()
    y = float(re.search(r'^\s*3 2 (\S+) # yll3x2', t, re.M).group(1))
    m = float(re.search(r'^\s*9000007 (\S+) # ms3', t, re.M).group(1))
    w = float(re.search(r'^DECAY 9000007 (\S+) # ws343', t, re.M).group(1))
    ys = [float(x) for x in re.findall(r'^\s*\d \d (\S+) # yll\dx\d', t, re.M)]
    return y, m, w, ys
rows = list(csv.DictReader(open(os.path.join(HERE, '..', 'delivery_20261212',
                                              'CMS_2016GH_LQToBMu_signals_table_2026-12-12.csv'))))
print('sample | M | yLL3x2 | n nonzero yLL | width in card | y^2 M/(16 pi) | true Gamma(b mu)=2y^2M/(16pi) | ratio true/card | BR(b mu) literal card couplings')
for r in rows:
    y, m, w, ys = card(r['sample'])
    nz = [abs(a) for a in ys if a != 0]
    g = 2 * y * y * m / (16 * math.pi)
    print(r['sample'], m, y, len(nz), w, round(y*y*m/(16*math.pi), 3), round(g, 3), round(g / w, 4),
          f"{y*y/sum(a*a for a in nz):.4f}")
print()
print('sample | sumGW | N | sumGW/N [pb] | NLO-QCD [pb] | NLO+NNLL [pb] | scale+ | scale- | PDF(rel) | ratio sumGW/N / NLO+NNLL | sigma_prop [pb] | w_scale = sigma*L/sumGW')
for r in rows:
    s, n, sgw = r['sample'], int(r['events_generated']), float(r['sum_genWeight'])
    y, m, w, _ = card(s)
    mean = sgw / n
    if s.endswith('_pair'):
        v = grid[int(m)]
        c = v[16]; var = v[17:23]
        up = max(var) - c; dn = min(var) - c
        if up * dn > 0:  # same sign: symmetric max (as the NNLL-fast script does)
            up = dn = max(abs(up), abs(dn)); dn = -dn
        sig = c * 1.0 ** 2  # beta = 1 (option P1)
        print(s, sgw, n, f'{mean:.6g}', f'{v[1]:.5g}', f'{c:.5g}', f'{up:+.3g}', f'{dn:+.3g}', f'{v[23]:.4f}',
              f'{mean/c:.3f}', f'{sig:.5g}', f'{sig*LUMI_PB/sgw:.6g}')
    else:
        sig = mean / 2.0  # option S1: LO generator value with the width factor 2 removed
        print(s, sgw, n, f'{mean:.6g}', '-', '-', '-', '-', '-', '-', f'{sig:.5g}', f'{sig*LUMI_PB/sgw:.6g}')
