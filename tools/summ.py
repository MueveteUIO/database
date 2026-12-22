import json, sys, glob, os, math

def hav(a, b):
    R = 6371000.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(d))

for fp in sorted(glob.glob(os.path.join(sys.argv[1], 'f*.json'))):
    d = json.load(open(fp, encoding='utf-8'))
    rid = int(os.path.basename(fp)[1:-5])
    nodes = {e['id']: e for e in d['elements'] if e['type'] == 'node'}
    ways = {e['id']: e for e in d['elements'] if e['type'] == 'way'}
    rel = next(e for e in d['elements'] if e['type'] == 'relation' and e['id'] == rid)
    roles = {}
    for m in rel['members']:
        roles[(m['type'], m['role'])] = roles.get((m['type'], m['role']), 0) + 1
    stopn = [m for m in rel['members'] if m['type'] == 'node' and m['role'].startswith('stop')]
    named = sum(1 for m in stopn if nodes.get(m['ref'], {}).get('tags', {}).get('name'))
    L = 0
    for m in rel['members']:
        if m['type'] == 'way' and m['ref'] in ways and not m['role'].startswith('platform'):
            ns = [nodes[n] for n in ways[m['ref']]['nodes'] if n in nodes]
            for a, b in zip(ns, ns[1:]):
                L += hav((a['lat'], a['lon']), (b['lat'], b['lon']))
    print(rid, rel['tags'].get('name'), '| stops', len(stopn), 'named', named, '| km %.1f' % (L / 1000), '|', roles)
