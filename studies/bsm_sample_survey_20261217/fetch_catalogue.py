#!/usr/bin/env python3
"""Download the CERN Open Data catalogue metadata of ALL CMS NANOAODSIM records (catalogue JSON only, no ROOT files).

The search API refuses results beyond 10,000 per query, so the set is split by the portal's number-of-events facet;
the one bucket above 10,000 records is read twice, sorted by title ascending and descending, and de-duplicated by
record id. Only the fields needed for the survey are kept (title, categories, distribution, DOI, cross section,
generator fragment, ...).

Polite and resumable: one request at a time with a pause in between, long back-off on errors, and every page is
appended to OUTDIR/pages.jsonl at once and recorded in OUTDIR/done.json, so a restart skips what is already read.
A page that keeps failing is re-read in smaller pages. At the end OUTDIR/nanoaodsim_all_slim.jsonl holds one line
per unique record.

Usage: python fetch_catalogue.py OUTDIR
"""
import json
import os
import sys
import time
import urllib.request

API = 'https://opendata.cern.ch/api/records/'
BASE = 'experiment=CMS&file_type=nanoaodsim'
PARTS = ['1000--9999', '10000--99999', '100000--999999', '1000000--9999999', '10000000--', '0--999']
SIZE, SMALL = 50, 10
CAP = 10000
PAUSE = 2.0


def pin_portal_address():
    """Optional work-around for a flaky local DNS resolver: if OPENDATA_IP is set, resolve opendata.cern.ch to that
    address inside this process only (TLS still checks the certificate against the host name)."""
    import os
    import socket
    ip = os.environ.get('OPENDATA_IP')
    if not ip:
        return
    real = socket.getaddrinfo

    def getaddrinfo(host, *a, **k):
        return real(ip if host == 'opendata.cern.ch' else host, *a, **k)
    socket.getaddrinfo = getaddrinfo


def get(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'opendata-catalogue-survey/1.0',
                                                       'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=240) as r:
                return json.load(r)
        except Exception as e:  # network error, time-out or rate limit: back off politely
            wait = 15 * 2 ** i
            print(f'  retry {i + 1}/{tries} after {wait}s: {e}', file=sys.stderr, flush=True)
            time.sleep(wait)
    return None


def slim(m):
    gen = {}
    for st in (m.get('methodology') or {}).get('steps', []):
        if st.get('type') == 'GEN' or 'generators' in st:
            gen['generators'] = st.get('generators')
            gen['gen_global_tag'] = st.get('global_tag')
            for c in st.get('configuration_files', []):
                if c.get('title') == 'Generator parameters':
                    gen['fragment'] = (c.get('script') or '')[:12000]
                    gen['fragment_url'] = c.get('url')
            break
    return {'recid': m.get('recid'), 'title': m.get('title'), 'categories': m.get('categories'),
            'distribution': m.get('distribution'), 'doi': m.get('doi'), 'cross_section': m.get('cross_section'),
            'run_period': m.get('run_period'), 'date_created': m.get('date_created'),
            'collision_information': m.get('collision_information'),
            'type': m.get('type'), 'relations': m.get('relations'), **gen}


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    pages_path, done_path = f'{outdir}/pages.jsonl', f'{outdir}/done.json'
    done = set(json.load(open(done_path))) if os.path.exists(done_path) else set()

    def fetch_unit(q, order, offset, size):
        """Records [offset, offset+size) of query q in this order; True when read and saved."""
        key = f'{q}|{order}|{offset}|{size}'
        if key in done:
            return True
        d = get(f'{API}?{q}&size={size}&page={offset // size + 1}&sort={order}')
        time.sleep(PAUSE)
        if d is None:
            return False
        with open(pages_path, 'a') as f:
            for h in d['hits']['hits']:
                f.write(json.dumps(slim(h['metadata'])) + '\n')
        done.add(key)
        json.dump(sorted(done), open(done_path + '.tmp', 'w'))
        os.replace(done_path + '.tmp', done_path)
        return True

    total = None
    while total is None:
        d = get(f'{API}?{BASE}&size=1')
        total = d['hits']['total'] if d else None
    print('total NANOAODSIM records', total, flush=True)
    for part in PARTS:
        q = f'{BASE}&number_events={part}'
        d = get(f'{API}?{q}&size=1')
        n = d['hits']['total']
        print(f'part {part}: {n}', flush=True)
        orders = [('title', min(n, CAP))] if n <= CAP else [('title', CAP), ('-title', n - CAP + 2 * SIZE)]
        for order, want in orders:
            for offset in range(0, want, SIZE):
                # a block already read in one page of SIZE is skipped; otherwise it is read in pages of SMALL
                # (17 Dec: the server timed out on large pages of the biggest bucket, small pages go through)
                if f'{q}|{order}|{offset}|{SIZE}' in done:
                    continue
                for off2 in range(offset, offset + SIZE, SMALL):
                    if not fetch_unit(q, order, off2, SMALL):
                        raise SystemExit(f'STOP: cannot read {q} {order} offset {off2}; rerun later to resume')
            print(f'  {order} done', flush=True)
    seen = {}
    for line in open(pages_path):
        r = json.loads(line)
        seen[r['recid']] = r
    with open(f'{outdir}/nanoaodsim_all_slim.jsonl', 'w') as f:
        for r in seen.values():
            f.write(json.dumps(r) + '\n')
    print('unique records written', len(seen), 'expected', total, flush=True)


if __name__ == '__main__':
    pin_portal_address()
    main(sys.argv[1])
