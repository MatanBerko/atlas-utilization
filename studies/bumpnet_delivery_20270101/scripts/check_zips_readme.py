"""Zip = folder (SHA-256 of every file, .DS_Store ignored), and the README numbers recounted from the per-bin / INDEX files.  python check_zips_readme.py DELIVERIES_ROOT"""
import csv, hashlib, os, re, sys, zipfile
O = sys.argv[1]; h = lambda b: hashlib.sha256(b).hexdigest()
for x in ('delivery', 'for_Ariel', 'check_against_Maryna'):
    n = f'BumpNet_CMS2016_{x}_2027-01-01'; z = zipfile.ZipFile(f'{O}/{n}.zip'); assert z.testzip() is None
    a = {i: h(z.read(i)) for i in z.namelist() if not i.endswith('/')}
    b = {os.path.relpath(f'{d}/{f}', O): h(open(f'{d}/{f}', 'rb').read()) for d, _, fs in os.walk(f'{O}/{n}') for f in fs if f != '.DS_Store'}
    assert a == b; print(n, 'zip = folder:', len(a), 'files,', os.path.getsize(f'{O}/{n}.zip'), 'bytes, sha256', h(open(f'{O}/{n}.zip', 'rb').read()))
M = f'{O}/BumpNet_CMS2016_delivery_2027-01-01'; t = open(f'{M}/README.md').read(); k = 0
for part, n, a, b, c, m in re.findall(r'^\| `([^`]+)` \|[^|]+\|[^|]+\| (\d+) \| (\d+) \| (\d+) \| (\d+) \| ([\d.]+) \|', t, re.M):
    z = [float(r['max_Z']) for r in csv.DictReader(open(f'{M}/{part}/INDEX.csv'))]; assert [int(n), int(a), int(b), int(c)] == [len(z)] + [sum(x >= q for x in z) for q in (3, 4, 5)] and abs(float(m) - max(z)) <= .00501; k += 1
    top = [f for f in os.listdir(next(f'{M}/{part}/{d}' for d in os.listdir(f'{M}/{part}') if d.startswith('highest'))) if f.endswith('.png')]; assert len(top) == (int(a) if part[0] in '12' else int(c))
D = list(csv.DictReader(open(f'{M}/3_LQ_on_MC/detection_rate.csv'))); j = 0
for r in D:
    if int(r['found_of_100_with_LQ']): assert f"| {r['LQ_mass']} GeV | {r['final_state']} | {r['mass']} | {r['expected_peak_GeV']} GeV | {r['expected_Z_LR']} | {r['median_Z']} | {r['found_of_100_with_LQ']} | {r['found_of_100_without_LQ']} |" in t; j += 1
assert k == 5; print(f'README = CSV: {k} part rows, {j} detection rows')
