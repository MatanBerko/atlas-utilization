"""Wall time of every workflow step from Snakemake's own logs (.snakemake/log/*.snakemake.log).
A step starts at the time stamp before 'localrule <name>:' / 'rule <name>:' (with its 'jobid: N') and ends at the
time stamp before 'Finished jobid: N'. Prints one line per step and the total per rule.
Usage: python smk_log_times.py <log> [<log> ...]"""
import re, sys
from collections import defaultdict
from datetime import datetime

TS = re.compile(r'^\[(\w{3} \w{3} +\d+ \d\d:\d\d:\d\d \d{4})\]$')
for path in sys.argv[1:]:
    lines = [l.rstrip('\n') for l in open(path)]
    ts = None; start = {}; rule = {}; wild = {}; done = {}; cur = None; nothing = False
    for l in lines:
        m = TS.match(l.strip())
        if m:
            ts = datetime.strptime(' '.join(m.group(1).split()), '%a %b %d %H:%M:%S %Y'); continue
        m = re.match(r'^(?:local)?rule (\w+):$', l.strip())
        if m: cur = m.group(1); continue
        m = re.match(r'^\s+jobid: (\d+)$', l)
        if m and cur:
            j = int(m.group(1)); start[j] = ts; rule[j] = cur; continue
        m = re.match(r'^\s+wildcards: (.*)$', l)
        if m and cur: wild[j] = m.group(1); continue
        m = re.match(r'^Finished jobid: (\d+)', l.strip())
        if m: done[int(m.group(1))] = ts; cur = None
        if 'Nothing to be done' in l: nothing = True
    print(f'== {path}')
    if nothing: print('   Snakemake: "Nothing to be done"')
    per = defaultdict(float); cnt = defaultdict(int)
    for j in sorted(start, key=lambda k: start[k]):
        end = done.get(j); sec = (end - start[j]).total_seconds() if end else None
        print(f'   {rule[j]:<20} jobid {j:>3}  {start[j]:%H:%M:%S} -> {end:%H:%M:%S}  {sec:>7.0f} s  {wild.get(j, "")}' if end else
              f'   {rule[j]:<20} jobid {j:>3}  {start[j]:%H:%M:%S} -> (not finished)  {wild.get(j, "")}')
        if sec is not None: per[rule[j]] += sec; cnt[rule[j]] += 1
    for r in per: print(f'   total {r:<20} {cnt[r]:>3} steps  {per[r]:>7.0f} s')
    if start: print(f'   first start {min(start.values()):%H:%M:%S}, last end {max(done.values()):%H:%M:%S}' if done else '')
