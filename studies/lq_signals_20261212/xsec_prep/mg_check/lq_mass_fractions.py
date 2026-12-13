"""Fractions of generated LQs (N = number of LQs: 1 per single event, 2 per pair event) by the generated LQ (pdg +-9000007) mass, relative to the nominal mass M."""
import gzip, sys, math
path, M = sys.argv[1], float(sys.argv[2])
ms = []
with gzip.open(path, 'rt') as f:
    inev = False; first = True
    for line in f:
        if line.startswith('<event'): inev, first = True, True; continue
        if line.startswith('</event'): inev = False; continue
        if inev:
            if first: first = False; continue
            p = line.split()
            if len(p) >= 11 and abs(int(p[0])) == 9000007:
                ms.append(float(p[10]))
n = len(ms)
def frac(c): return sum(1 for m in ms if c(m)) / n
print(f"{path.split('/')[-2]}: N={n}  median m={sorted(ms)[n//2]:.0f}  "
      f"|m-M|<50: {frac(lambda m: abs(m-M)<50):.3f}  m<M-200: {frac(lambda m: m<M-200):.3f}  "
      f"m<M-500: {frac(lambda m: m<M-500):.3f}  m>M+200: {frac(lambda m: m>M+200):.3f}")
