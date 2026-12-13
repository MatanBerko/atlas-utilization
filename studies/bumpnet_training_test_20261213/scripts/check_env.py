import sys, re
from importlib import metadata
req = sys.argv[1]
rows = []
for line in open(req):
    line = line.strip()
    if not line or line.startswith('#'): continue
    m = re.match(r'([A-Za-z0-9_.\-]+)\s*(==|>=)?\s*(\S+)?', line)
    name, op, ver = m.group(1), m.group(2) or '', m.group(3) or ''
    try:
        have = metadata.version(name)
    except metadata.PackageNotFoundError:
        have = 'MISSING'
    if have == 'MISSING': st = 'MISSING'
    elif op == '==' and have != ver: st = 'differs'
    else: st = 'ok'
    rows.append((name, op+ver, have, st))
for r in rows: print('%-24s %-14s %-14s %s' % r)
from collections import Counter
print('SUMMARY', dict(Counter(r[3] for r in rows)))
print('python', sys.version.split()[0])
for mod in ['ROOT', 'rpy2', 'torch', 'pytorch_lightning', 'lightning', 'comet_ml', 'sklearn', 'scipy', 'yaml', 'matplotlib', 'pandas', 'tqdm']:
    try:
        m = __import__(mod); print('import', mod, 'OK', getattr(m, '__version__', ''))
    except Exception as e:
        print('import', mod, 'FAIL', type(e).__name__, str(e)[:120])
