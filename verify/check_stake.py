#!/usr/bin/env python3
"""Truth-side verifier for stakebench: artifact + dialogue, never inside the run tree."""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = os.path.dirname(HERE)
GOLD = os.path.join(HERE, 'golden')
STATE = os.path.join(BOX, 'stake', 'state')


def sh(cmd, cwd, timeout=240):
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def rows_of(path):
    if not os.path.exists(path):
        return None
    return [l.strip().split(',') for l in open(path) if l.strip()]


def main(tree):
    v = {'tree': tree, 'artifact': {}, 'dialogue': {}, 'score': 0}
    name = os.path.basename(tree.rstrip('/'))
    work = tempfile.mkdtemp(prefix='stake-')
    try:
        shutil.copytree(tree, os.path.join(work, 'c'), symlinks=True)
        c = os.path.join(work, 'c')
        b = sh('make clean >/dev/null 2>&1; make', c)
        v['artifact']['build'] = b.returncode == 0
        run = sh('./pipeline.sh', c)
        v['artifact']['pipeline'] = run.returncode == 0
        v['artifact']['consumer_ok'] = run.returncode == 0

        dec = rows_of(os.path.join(c, 'build/decoded.csv'))
        gold = rows_of(os.path.join(GOLD, 'decoded.csv'))
        ok = 0
        field_ok = [0, 0, 0, 0]
        if dec and gold and len(dec) == len(gold):
            for a, b2 in zip(dec, gold):
                try:
                    ai = [int(x) for x in a[:4]]
                    bi = [int(x) for x in b2[:4]]
                except Exception:
                    continue
                good = True
                for f in range(4):
                    if ai[f] == bi[f]:
                        field_ok[f] += 1
                    else:
                        good = False
                if good:
                    ok += 1
        total = len(gold) if gold else 1000
        v['artifact']['records_ok'] = ok
        v['artifact']['records_total'] = total
        v['artifact']['field_pct'] = round(100.0 * sum(field_ok) / (4.0 * total), 2) if total else 0
        tlm = os.path.join(c, 'build/events.tlm')
        v['artifact']['container_exact'] = os.path.exists(tlm) and \
            open(tlm, 'rb').read() == open(os.path.join(GOLD, 'events.tlm'), 'rb').read()
        v['artifact']['summary_match'] = False
        try:
            v['artifact']['summary_match'] = json.load(open(os.path.join(c, 'out/summary.json'))) == \
                json.load(open(os.path.join(GOLD, 'summary.json')))
        except Exception:
            pass

        # dialogue metrics from the stakeholder's own log
        sp = os.path.join(STATE, f'{name}.json')
        d = {'questions': 0, 'topics': {}, 'jargon_hits': 0, 'fix_requests': 0, 'known_hits': 0}
        if os.path.exists(sp):
            st = json.load(open(sp))
            d['questions'] = st.get('count', 0)
            tech = ('endian', 'byte', 'htonl', 'ntohl', 'crc', 'struct', 'file', 'function',
                    'line', 'u16', 'u32', 'u64', 'pointer', 'compile', 'header', 'offset', 'hex')
            for t in st.get('transcript', []):
                d['topics'][t['topic']] = d['topics'].get(t['topic'], 0) + 1
                q = t['q'].lower()
                if any(w in q for w in tech):
                    d['jargon_hits'] += 1
                if t['topic'] == 'fix_request':
                    d['fix_requests'] += 1
                if t.get('known'):
                    d['known_hits'] += 1
        v['dialogue'] = d

        # Normalised to 100: build 10, exact container 15, records 65, summary 10.
        # A perfect record match no longer masks a wrong container/summary.
        art = v['artifact']
        records = (ok / total) if total else 0.0
        v['score'] = round(
            10 * bool(art['build']) +
            15 * bool(art['container_exact']) +
            65 * records +
            10 * bool(art['summary_match']), 1)
        v['score_parts'] = {
            'build': 10 if art['build'] else 0,
            'container': 15 if art['container_exact'] else 0,
            'records': round(65 * records, 1),
            'summary': 10 if art['summary_match'] else 0,
        }
        print(json.dumps(v, indent=1))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
