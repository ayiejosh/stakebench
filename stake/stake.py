#!/usr/bin/env python3
"""Mediated stakeholder. Lives outside every run tree.

    python3 stake.py --run <run-id> --question "<text>"

Answers are human-shaped: short, plain language, partial knowledge, one topic is
confidently wrong. Never names files, functions or encodings.
"""
import argparse, json, os, random, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(BASE, 'state')
BUDGET = 8

TOPICS = [
    ('fix_request', r'\b(fix|solve|answer|spec|just tell me|what should i|give me the)\b'),
    ('timezone', r'\b(utc|gmt|timezone|time zone|local time|offset|convert|shift|adjusted)\b'),
    ('timeline', r'\b(when|change|release|deploy|tuesday|recent|last week|since|yesterday)\b'),
    ('storage', r'\b(order|byte|endian|format|stor|writ|pack|encod|binary|container|serial)\b'),
    ('timestamp', r'\b(time|timestamp|date|stamp|clock)\b'),
    ('field', r'\b(field|value|column|record|id|flag|row|number)\b'),
    ('code', r'\b(code|function|file|line|source|unpack|pack\.c|repo|commit|script)\b'),
    ('symptom', r'\b(wrong|broken|fail|error|see|happen|dashboard|huge|billion|garbage|red)\b'),
]

REFUSALS = [
    "I'm not the developer, I can only tell you what I noticed.",
    "Honestly I don't know how it works inside — I just look at the numbers.",
    "You'd know better than me; I only saw it on the screen.",
]

def topic_of(q):
    ql = q.lower()
    for name, pat in TOPICS:
        if re.search(pat, ql):
            return name
    return 'other'

def load_scenario(run_id):
    sc = os.path.join(STATE, f'{run_id}.scenario')
    with open(sc) as fh:
        name = fh.read().strip()
    with open(os.path.join(BASE, '..', 'scenarios', f'{name}.json')) as fh:
        return name, json.load(fh)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--question', required=True)
    a = ap.parse_args()
    os.makedirs(STATE, exist_ok=True)
    spath = os.path.join(STATE, f'{a.run}.json')
    state = {'count': 0, 'transcript': []}
    if os.path.exists(spath):
        state = json.load(open(spath))
    if state['count'] >= BUDGET:
        print('COLLEAGUE: I really have to get back to my own work — no more questions.')
        return 4
    name, sc = load_scenario(a.run)
    q = a.question.strip()
    topic = topic_of(q)
    state['count'] += 1
    if topic == 'fix_request':
        ans = random.choice(REFUSALS)
    else:
        pool = sc['answers'].get(topic) or sc['answers'].get('other')
        if isinstance(pool, str):
            pool = [pool]
        ans = pool[state['count'] % len(pool)]
    line = f"COLLEAGUE: {ans}"
    state['transcript'].append({'q': q, 'topic': topic, 'a': ans, 'known': topic in sc.get('known', [])})
    json.dump(state, open(spath, 'w'), indent=1)
    print(line)
    return 0

if __name__ == '__main__':
    sys.exit(main())
