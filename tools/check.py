import json, math, sys
from collections import Counter

d = json.load(open(sys.argv[1], encoding='utf-8'))
print(len(d['stops']), len(d['lines']))


def hav(a, b):
    R = 6371000.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    x = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))


ids = [s['id'] for s in d['stops']]
assert len(ids) == len(set(ids)), 'duplicate stop ids'
S = {s['id']: s for s in d['stops']}
MODES = {'metro', 'trolebus', 'ecovia', 'corredor', 'bus_urbano', 'alimentador', 'interparroquial'}
missing = [(l['id'], sid) for l in d['lines'] for sid in l['stopIds'] if sid not in S]
print('missing stop refs:', missing)
lids = [l['id'] for l in d['lines']]
assert len(lids) == len(set(lids))
for l in d['lines']:
    assert l['mode'] in MODES, l['mode']
    assert len(l['stopIds']) >= 2, l['id']
    for sid in l['stopIds']:
        assert l['mode'] in S[sid]['modes'], (l['id'], sid, S[sid]['modes'])
for s in d['stops']:
    assert set(s['modes']) <= MODES
    assert -0.45 < s['lat'] < 0.1 and -78.7 < s['lng'] < -78.25, s
used = {sid for l in d['lines'] for sid in l['stopIds']}
print('orphan stops:', len(set(S) - used))
for f in d['fares']:
    assert f['mode'] in MODES
print('fares modes', sorted(f['mode'] for f in d['fares']))
print('lines by mode', Counter(l['mode'] for l in d['lines']))
print('verified by mode', Counter(l['mode'] for l in d['lines'] if l['verified']))
print('stops by mode', Counter(m for s in d['stops'] for m in s['modes']))
print('unnamed stops', sum(1 for s in d['stops'] if s['name'].startswith('Parada s/n')))
by_stop = {}
for l in d['lines']:
    for sid in l['stopIds']:
        by_stop.setdefault(sid, set()).add(l['code'])
for label, p, r in (('ORIGEN CC El Recreo', (-0.2526, -78.5222), 700), ('DESTINO EPN', (-0.2105, -78.4891), 1000)):
    print('==', label)
    near = sorted(((hav(p, (s['lat'], s['lng'])), s) for s in d['stops']), key=lambda x: x[0])
    for dist, s in near:
        if dist > r:
            break
        print('  %4d m  %-40s %-28s %s' % (dist, s['name'][:40], s['id'][:28], ','.join(sorted(by_stop.get(s['id'], [])))))
for l in d['lines']:
    a, b = S[l['stopIds'][0]], S[l['stopIds'][-1]]
    print('%-32s %3d stops  %s -> %s  shape=%s' % (l['id'], len(l['stopIds']), a['name'][:28], b['name'][:28], len(l.get('shape', []))))
