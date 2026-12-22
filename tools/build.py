"""Build transit_uio.json from OSM API relation dumps (f<id>.json) + curated line metadata.
usage: python -I build.py <osm_dir> <lines_meta.json> <out.json>
"""
import json, math, sys, os, re, unicodedata

osm_dir, meta_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
META = json.load(open(meta_path, encoding='utf-8'))
K = 111320.0


def hav(a, b):
    R = 6371000.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(d))


def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^a-zA-Z0-9]+', '_', s.lower()).strip('_')
    return s[:40] or 'x'


def seg_proj(p, a, b):
    """distance (m) from p to segment ab and t in [0,1] (planar approx; Quito is on the equator)."""
    ax, ay, bx, by, px, py = a[1] * K, a[0] * K, b[1] * K, b[0] * K, p[1] * K, p[0] * K
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy)), t


def dp(pts, eps):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        dmax, idx = 0, -1
        for k in range(i + 1, j):
            d, _ = seg_proj(pts[k], pts[i], pts[j])
            if d > dmax:
                dmax, idx = d, k
        if dmax > eps:
            keep[idx] = True
            stack += [(i, idx), (idx, j)]
    return [p for p, kk in zip(pts, keep) if kk]


def simplify(pts, maxn=150):
    eps = 6.0
    out = dp(pts, eps)
    while len(out) > maxn:
        eps *= 1.4
        out = dp(pts, eps)
    return [[round(p[0], 6), round(p[1], 6)] for p in out]


def chain(ways):
    """Greedy nearest-endpoint chaining (OSM relations here are often unsorted/incomplete).
    Starts at the first member way; then always appends the remaining way whose endpoint is closest.
    Afterwards, pieces separated by jumps > 1.5 km and shorter than 0.8 km are dropped (stray ways)."""
    ways = [list(w) for w in ways if len(w) >= 2]
    if not ways:
        return []
    rem = set(range(1, len(ways)))
    line = ways[0]
    if rem:
        def near(pt):
            return min(min(hav(pt, ways[i][0]), hav(pt, ways[i][-1])) for i in rem)
        if near(line[0]) < near(line[-1]):
            line.reverse()
    while rem:
        end = line[-1]
        best = None
        for i in rem:
            w = ways[i]
            dd = min(hav(end, w[0]), hav(end, w[-1]))
            if best is None or dd < best[0]:
                best = (dd, i)
        rem.discard(best[1])
        w = ways[best[1]]
        if hav(end, w[-1]) < hav(end, w[0]):
            w = w[::-1]
        line += w[1:] if hav(end, w[0]) < 1 else w
    pieces, cur = [], [line[0]]
    for a_, b_ in zip(line, line[1:]):
        if hav(a_, b_) > 1500:
            pieces.append(cur)
            cur = []
        cur.append(b_)
    pieces.append(cur)
    kept = [pc for pc in pieces if length(pc) >= 800] or pieces
    out = []
    for pc in kept:
        out += pc
    return out


def length(pts):
    return sum(hav(a, b) for a, b in zip(pts, pts[1:]))


# ---------------- parishes (approx centroids; label only) ----------------
PARISHES = [
    ("Calderón", -0.098, -78.423), ("Carapungo (Calderón)", -0.112, -78.452), ("Carcelén", -0.095, -78.470),
    ("Ponceano", -0.117, -78.480), ("Comité del Pueblo", -0.118, -78.462), ("El Condado", -0.104, -78.498),
    ("Cotocollao", -0.112, -78.497), ("Kennedy", -0.142, -78.482), ("Concepción", -0.150, -78.490),
    ("Jipijapa", -0.163, -78.478), ("Iñaquito", -0.178, -78.482), ("Rumipamba", -0.180, -78.500),
    ("Belisario Quevedo", -0.195, -78.505), ("Mariscal Sucre", -0.203, -78.492), ("Itchimbía", -0.214, -78.500),
    ("Centro Histórico", -0.222, -78.513), ("San Juan", -0.212, -78.515), ("La Libertad", -0.232, -78.528),
    ("Puengasí", -0.238, -78.505), ("La Magdalena", -0.243, -78.525), ("Chimbacalle", -0.245, -78.513),
    ("La Mena", -0.258, -78.545), ("Solanda", -0.268, -78.535), ("La Argelia", -0.275, -78.520),
    ("San Bartolo", -0.258, -78.530), ("La Ferroviaria", -0.255, -78.510), ("Chillogallo", -0.282, -78.555),
    ("Quitumbe", -0.295, -78.545), ("La Ecuatoriana", -0.305, -78.558), ("Turubamba", -0.318, -78.548),
    ("Guamaní", -0.330, -78.553), ("Cumbayá", -0.200, -78.430), ("Tumbaco", -0.212, -78.400),
    ("Conocoto", -0.290, -78.477), ("Sangolquí (Rumiñahui)", -0.330, -78.450), ("Nayón", -0.165, -78.440),
    ("Zámbiza", -0.148, -78.440), ("Llano Chico", -0.128, -78.440), ("Pomasqui", -0.054, -78.455),
    ("Puembo", -0.180, -78.355), ("Pifo", -0.233, -78.340), ("Tababela", -0.120, -78.360),
    ("Alangasí", -0.305, -78.410), ("San Rafael (Rumiñahui)", -0.305, -78.452), ("Cochapamba", -0.150, -78.508),
    ("El Inca", -0.145, -78.470), ("San Isidro del Inca", -0.135, -78.455),
]


def parish(lat, lng):
    return min(PARISHES, key=lambda p: hav((lat, lng), (p[1], p[2])))[0]


# ---------------- OSM bus stops (for lines whose relation lacks stops) ----------------
BUS = []
bp = os.path.join(osm_dir, 'busstops.json')
if os.path.exists(bp):
    seen = set()
    for e in json.load(open(bp, encoding='utf-8'))['elements']:
        if e['type'] == 'node' and e['id'] not in seen:
            seen.add(e['id'])
            BUS.append(e)
CELL = 0.0025


def grid_index(pts):
    g = {}
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        for cx in range(int(math.floor(min(a[0], b[0]) / CELL)) - 1, int(math.floor(max(a[0], b[0]) / CELL)) + 2):
            for cy in range(int(math.floor(min(a[1], b[1]) / CELL)) - 1, int(math.floor(max(a[1], b[1]) / CELL)) + 2):
                g.setdefault((cx, cy), []).append(i)
    return g


def locate(p, pts, g, cum):
    best = (1e9, 0)
    for i in g.get((int(math.floor(p[0] / CELL)), int(math.floor(p[1] / CELL))), []):
        d, t = seg_proj(p, pts[i], pts[i + 1])
        if d < best[0]:
            best = (d, cum[i] + t * (cum[i + 1] - cum[i]))
    return best


# ---------------- build ----------------
stops = {}
stop_list = []
PREFIX = {'metro': 'metro', 'trolebus': 'trole', 'ecovia': 'eco', 'corredor': 'corr',
          'bus_urbano': 'bus', 'alimentador': 'ali', 'interparroquial': 'inter'}
BUSLIKE = ('bus_urbano', 'alimentador', 'interparroquial')


def clean_name(nm, mode):
    nm = (nm or '').replace('"', '').replace('“', '').replace('”', '').strip()
    nm = re.sub(r'\s+', ' ', nm)
    if mode in ('metro', 'trolebus', 'ecovia', 'corredor'):
        nm = re.sub(r'^(Estaci[oó]n|Parada)\s+(Multimodal\s+)?', '', nm, flags=re.I).strip() or nm
    if nm and nm == nm.lower():
        nm = ' '.join(w if w in ('de', 'del', 'la', 'las', 'los', 'y', 'el') and i else w[:1].upper() + w[1:] for i, w in enumerate(nm.split(' ')))
    return nm


def find_or_add(name, lat, lng, mode, merge_m):
    for s in stop_list:
        d = hav((lat, lng), (s['lat'], s['lng']))
        if d > merge_m:
            continue
        smodes = set(s['modes'])
        if mode == 'metro' and smodes != {'metro'}:
            continue
        if mode != 'metro' and 'metro' in smodes:
            continue
        # trunk stations of different systems stay separate unless very close
        trunk = {'trolebus', 'ecovia', 'corredor'}
        if mode in trunk and mode not in smodes and (smodes & trunk) and d > 40:
            continue
        if mode in BUSLIKE and (smodes & trunk) and not (smodes & set(BUSLIKE)) and d > 40:
            continue
        if name and s['_named'] and slug(name) != slug(s['name']) and d > 25 and (mode in smodes):
            continue
        if mode not in s['modes']:
            s['modes'].append(mode)
        if name and not s['_named']:
            s['name'] = name
            s['_named'] = True
        return s['id']
    base = f"{PREFIX[mode]}_{slug(name) if name else 'parada'}"
    sid, n = base, 2
    while sid in stops:
        sid = f"{base}_{n}"
        n += 1
    s = {'id': sid, 'name': name or '', 'lat': round(lat, 6), 'lng': round(lng, 6),
         'modes': [mode], 'parish': parish(lat, lng), '_named': bool(name)}
    stops[sid] = s
    stop_list.append(s)
    return sid


lines_out, report = [], []
for lm in META['lines']:
    rid = lm['osmRelation']
    fp = os.path.join(osm_dir, f"f{rid}.json")
    if not os.path.exists(fp):
        report.append(f"MISSING f{rid} for {lm['id']}")
        continue
    d = json.load(open(fp, encoding='utf-8'))
    rel = next(e for e in d['elements'] if e['type'] == 'relation' and e['id'] == rid)
    nodes = {e['id']: e for e in d['elements'] if e['type'] == 'node'}
    ways = {e['id']: e for e in d['elements'] if e['type'] == 'way'}
    mem = rel['members']
    mode = lm['mode']

    wl = []
    for m in mem:
        if m['type'] == 'way' and not m['role'].startswith('platform') and m['ref'] in ways:
            wl.append([(nodes[n]['lat'], nodes[n]['lon']) for n in ways[m['ref']]['nodes'] if n in nodes])
    raw = chain(wl)

    def tagged_stop(n):
        t = n.get('tags', {})
        return t.get('highway') == 'bus_stop' or t.get('public_transport') in ('stop_position', 'platform', 'station') or t.get('railway') in ('stop', 'station')

    sn = [m for m in mem if m['type'] == 'node' and m['role'].lower().startswith('stop') and m['ref'] in nodes]
    if len(sn) < 2:
        sn = [m for m in mem if m['type'] == 'node' and m['role'].lower().startswith('platform') and m['ref'] in nodes]
    if len(sn) < 2:
        sn = [m for m in mem if m['type'] == 'node' and m['ref'] in nodes and tagged_stop(nodes[m['ref']])]
    cand = [(clean_name(nodes[m['ref']].get('tags', {}).get('name'), mode), nodes[m['ref']]['lat'], nodes[m['ref']]['lon'], True) for m in sn]

    km = length(raw) / 1000 if raw else 0
    gaps = [round(hav(x, y)) for x, y in zip(raw, raw[1:]) if hav(x, y) > 1000]
    infer_src = raw
    if gaps and max(gaps) > 3000:
        _pcs, _cur = [], [raw[0]]
        for x, y in zip(raw, raw[1:]):
            if hav(x, y) > 3000:
                _pcs.append(_cur)
                _cur = []
            _cur.append(y)
        _pcs.append(_cur)
        infer_src = max(_pcs, key=length)
    inferred = False
    if mode in BUSLIKE and raw and (len(cand) < 4 or km / max(len(cand), 1) > 1.2):
        # add OSM bus stops lying within 25 m of the route, ordered along the route
        cum = [0.0]
        for a, b in zip(infer_src, infer_src[1:]):
            cum.append(cum[-1] + hav(a, b))
        g = grid_index(infer_src)
        located = []
        for c in cand:
            dd, pos = locate((c[1], c[2]), infer_src, g, cum)
            located.append((pos, c))
        for e in BUS:
            dd, pos = locate((e['lat'], e['lon']), infer_src, g, cum)
            if dd <= 25:
                located.append((pos, (clean_name(e.get('tags', {}).get('name'), mode), e['lat'], e['lon'], False)))
        located.sort(key=lambda x: x[0])
        chosen = []
        for pos, c in located:
            if chosen and pos - chosen[-1][0] < 300:
                # keep relation stop over inferred; else keep named over unnamed
                if c[3] and not chosen[-1][1][3]:
                    chosen[-1] = (pos, c)
                elif not chosen[-1][1][3] and c[0] and not chosen[-1][1][0]:
                    chosen[-1] = (pos, c)
                continue
            chosen.append((pos, c))
        if len(chosen) > len(cand):
            inferred = True
            cand = [c for _, c in chosen]
    reordered = False
    if mode in BUSLIKE and not inferred and infer_src and len(cand) > 2:
        cum2 = [0.0]
        for a, b in zip(infer_src, infer_src[1:]):
            cum2.append(cum2[-1] + hav(a, b))
        g2 = grid_index(infer_src)
        loc = [locate((c[1], c[2]), infer_src, g2, cum2) + (c,) for c in cand]
        if all(x[0] <= 200 for x in loc):
            new = [x[2] for x in sorted(loc, key=lambda x: x[1])]
            reordered = new != cand
            cand = new
    merge_m = 150 if mode == 'metro' else (60 if mode in ('trolebus', 'ecovia', 'corredor') else 30)
    stop_ids, last = [], None
    for nm, la, lo, _ in cand:
        sid = find_or_add(nm, la, lo, mode, merge_m)
        if sid != last and sid not in stop_ids[-3:]:
            stop_ids.append(sid)
        last = sid
    verified = lm['verified'] and not inferred
    notes = lm.get('notes', '')
    if reordered:
        notes += ' Orden de paradas recalculado según su posición a lo largo del trazado OSM.'
    if inferred:
        notes = ("Trazado tomado de OpenStreetMap (relación %d), pero la relación no lista paradas: se infirieron paradas "
                 "OSM (highway=bus_stop) a ≤25 m del trazado, separadas ≥300 m. verified=false hasta validar en campo. " % rid) + \
                notes.split(').', 1)[-1].strip()
    shape_src = raw
    if gaps and max(gaps) > 3000:
        pieces, cur = [], [raw[0]]
        for x, y in zip(raw, raw[1:]):
            if hav(x, y) > 3000:
                pieces.append(cur)
                cur = []
            cur.append(y)
        pieces.append(cur)
        longest = max(pieces, key=length)
        if length(longest) >= 0.7 * sum(length(pc) for pc in pieces):
            shape_src = longest
            notes += ' Trazado OSM con tramos sueltos/duplicados: se conservó el tramo continuo más largo (%.1f km).' % (length(longest) / 1000)
        else:
            shape_src = []
            notes += ' Trazado OSM fragmentado: se omite shape y el mapa debe unir las paradas en orden.'
        gaps = [g for g in gaps if g <= 3000] if shape_src else []
    if gaps:
        notes += ' Trazado OSM incompleto: %d tramo(s) faltante(s) unidos en línea recta (%s m).' % (len(gaps), ', '.join(map(str, gaps)))
    line = {'id': lm['id'], 'code': lm['code'], 'name': lm['name'], 'mode': mode, 'operator': lm['operator'],
            'color': lm['color'], 'stopIds': stop_ids, 'oneWay': False}
    for k in ('popularName', 'badge', 'sign'):
        if lm.get(k):
            line[k] = lm[k]
    if shape_src:
        line['shape'] = simplify(shape_src)
        km = length(shape_src) / 1000
    line.update({'avgSpeedKmh': lm['avgSpeedKmh'], 'headwayMin': lm['headwayMin'], 'schedule': lm['schedule'],
                 'verified': verified, 'source': f"https://www.openstreetmap.org/relation/{rid}",
                 'lastVerified': lm['lastVerified'], 'notes': notes, 'lengthKm': round(km, 1)})
    lines_out.append(line)
    report.append(f"{lm['id']:34s} stops={len(stop_ids):3d} shape={len(line.get('shape', [])):3d} km={km:5.1f} inferred={inferred} verified={verified} gaps={gaps}")

for s in stop_list:
    if not s['_named']:
        s['name'] = 'Parada s/n – ' + s['parish']

out = {'meta': META['meta'], 'fares': META['fares'],
       'stops': [{k: v for k, v in s.items() if not k.startswith('_')} for s in stop_list],
       'lines': lines_out}
json.dump(out, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('\n'.join(report))
print('stops', len(stop_list), 'lines', len(lines_out), 'bytes', os.path.getsize(out_path))
