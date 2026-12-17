#!/usr/bin/env python3
"""Fetch the generator settings ("cards") of chosen CERN Open Data records: small text files only, never ROOT files.

For each record id: the record JSON (one API call) and, from its LHE/GEN step, the embedded generator or
hadronizer fragment plus the linked MadGraph/POWHEG input cards (proc_card, customizecards, param_card, ...),
which the portal serves as plain text. Files ending in .root, .tar, .tgz, .tar.xz or .gz are never fetched.

Usage: python fetch_cards.py OUTDIR RECID [RECID ...]
Writes OUTDIR/<recid>/record_steps.json and OUTDIR/<recid>/<card name>.
"""
import json
import os
import re
import sys
import time
import urllib.request

SITE = 'https://opendata.cern.ch'
NEVER = ('.root', '.tar', '.tgz', '.tar.xz', '.gz', '.xz')
MAX_BYTES = 400_000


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


def get(url, as_json=False, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'opendata-catalogue-survey/1.0'})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read(MAX_BYTES + 1)
            return json.loads(data) if as_json else data[:MAX_BYTES].decode('utf-8', 'replace')
        except Exception as e:
            wait = 20 * 2 ** i
            print(f'  retry {i + 1} after {wait}s: {e}', file=sys.stderr, flush=True)
            time.sleep(wait)
    return None


def main(outdir, recids):
    for recid in recids:
        d = f'{outdir}/{recid}'
        if os.path.exists(f'{d}/record_steps.json'):
            continue
        os.makedirs(d, exist_ok=True)
        rec = get(f'{SITE}/api/records/{recid}', as_json=True)
        time.sleep(1.5)
        if rec is None:
            print('FAILED record', recid, flush=True)
            continue
        m = rec['metadata']
        steps = [{k: v for k, v in st.items() if k != 'configuration_files'} |
                 {'configuration_files': [{k: v for k, v in c.items() if k != 'script'} | {'has_script': bool(c.get('script'))}
                                          for c in st.get('configuration_files', [])]}
                 for st in m.get('methodology', {}).get('steps', [])]
        for st in m.get('methodology', {}).get('steps', [])[:1]:
            for c in st.get('configuration_files', []):
                title = c.get('title', '')
                name = re.sub(r'[^A-Za-z0-9_.-]', '_', title)[:120]
                if c.get('script') and title != 'Production script':
                    open(f'{d}/{name}.txt', 'w').write(c['script'])
                url = c.get('url') or ''
                if title.startswith('Generator parameters:') and url.startswith('/eos/') and not url.endswith(NEVER):
                    txt = get(SITE + url)
                    time.sleep(1.5)
                    if txt is not None:
                        open(f'{d}/{os.path.basename(url)}', 'w').write(txt)
        json.dump({'recid': recid, 'title': m.get('title'), 'distribution': m.get('distribution'),
                   'cross_section': m.get('cross_section'), 'steps': steps}, open(f'{d}/record_steps.json', 'w'), indent=1)
        print('done', recid, m.get('title'), flush=True)


if __name__ == '__main__':
    pin_portal_address()
    main(sys.argv[1], sys.argv[2:])
