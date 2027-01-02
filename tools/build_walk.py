"""Builds data/walk_uio.bin: the streets and paths a rider can walk around the
stops, with their name and height, for the app to find real walks without a
network and to tell them street by street, and what there is to go by at their
corners.

Only geography goes in: junctions with their height, and the pieces of street
between them. How fast somebody walks them is the app's business
(mobile, lib/features/routing/domain/walking.dart).

Input: the streets file of osm_pbf.py, a folder of Terrain Tiles (terrarium
PNG, zoom 13, named 13_<x>_<y>.png) from
https://registry.opendata.aws/terrain-tiles/ and the map itself, for
landmarks.py.

Format, little by little (all numbers are LEB128 varints; signed ones zigzag):
  "WALK" 4, date (length, ascii yyyy-mm-dd), nodes, edges, names
  per name:  length in bytes and UTF-8 text, the most used first
  per node:  latitude, longitude (1e-5 degrees) and height (dm), each as the
             difference with the node before
  per edge:  first node (difference with the edge before), second node
             (signed difference with the first), kind, name (0 none, 1 the
             first), inner points, and per inner point its latitude and
             longitude as differences
  kind: 0 street or path, 1 steps, 2 highway without pavement, 3 private;
        plus 4 on a footbridge, 8 along an avenue, where there are people and
        light, or 16 out of sight: a trail, an alley or an underpass
  landmarks, per landmark its words as a name: "la iglesia San Blas"
  corners with one, per corner its node (difference with the one before) and
             its landmark (0 the first)

Data (c) OpenStreetMap contributors, ODbL.

Usage: python -I tools/build_walk.py <streets.json> <tiles folder> <map.osm.pbf> <yyyy-mm-dd>
"""
import collections
import json
import math
import pathlib
import re
import struct
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from landmarks import beside as landmarks_at  # noqa: E402
from streets import DATA, DRIVABLE, KX, KY, Segments, dist, is_code, read, spell, street, xy  # noqa: E402

OUT = DATA.parent / "walk_uio.bin"
ZOOM, TILE = 13, 256

WALKABLE = {
    "footway", "path", "steps", "pedestrian", "living_street", "track", "residential", "service",
    "unclassified", "tertiary", "tertiary_link", "secondary", "secondary_link", "primary", "primary_link",
    "road", "corridor", "cycleway", "bridleway", "platform", "trunk", "trunk_link", "crossing",
}
FEET = {"yes", "designated", "permissive", "destination"}
SHUT = {"private", "no", "permit"}
STREET, STEPS, HIGHWAY, PRIVATE = range(4)
# Metres of underpass that people do walk, with no pavement on the map.
UNDERPASS = 100
FOOTBRIDGE, AVENUE, HIDDEN = 4, 8, 16

ON_FOOT = {"footway", "path", "pedestrian", "steps", "cycleway", "corridor", "bridleway"}
AVENUES = {f"{road}{link}" for road in ("trunk", "primary", "secondary", "tertiary") for link in ("", "_link")}
# What somebody wrote in the name of a way that has none.
NAMELESS = re.compile(
    r"(acera|vereda|sendero|camino|pasaje|paso|puente|gradas|escalinata|entrada|salida|calle|manzana|urbana|no se)?"
    r"( (existente|peatonal|urbana|s/?n))?|ecovía|trolebús|s/?n|semipeatonal|(sin|no tiene) nombre.*|.*\b(privad[ao]|parqueadero|no es una calle)\b.*",
    re.I)
BESIDE = 20  # metres from a pavement to the middle of its avenue

REACH = 2000  # metres around a stop
PIECE = 150  # longest piece of street: its two ends give the slope
SLACK = 1.5  # metres a drawn walk may cut a corner


def for_feet(tags):
    """Whether somebody noted that the way has room for people."""
    sides = "sidewalk", "sidewalk:both", "sidewalk:left", "sidewalk:right"
    return tags.get("foot") in FEET or any(tags.get(k, "no") not in ("no", "none") for k in sides)


def under_ground(tags):
    """Whether a way goes through a tunnel or an underpass.

    >>> under_ground({"tunnel": "yes"}), under_ground({"tunnel": "building_passage"}), under_ground({})
    (True, False, False)
    """
    return tags.get("tunnel", "no") not in ("no", "building_passage")


def kind_of(tags):
    """How a way is walked, or None if it is not."""
    road, foot = tags.get("highway"), tags.get("foot")
    if foot == "no" or (road not in WALKABLE and not (road == "motorway" and foot in FEET)):
        return None
    if foot in SHUT or (tags.get("access") in SHUT and foot not in FEET):
        return PRIVATE
    if road == "steps":
        return STEPS
    if road in ("trunk", "trunk_link", "motorway") and not for_feet(tags):
        return HIGHWAY
    return STREET


def seen_of(tags):
    """Whether a way is an avenue or out of everybody's sight, as a flag.

    >>> [seen_of({"highway": h}) for h in ("tertiary", "residential", "track")]
    [8, 0, 16]
    >>> seen_of({"highway": "service", "service": "alley"}), seen_of({"highway": "tertiary", "tunnel": "yes"})
    (16, 16)
    """
    road = tags["highway"]
    if under_ground(tags) or road in ("path", "track", "bridleway") or tags.get("service") == "alley":
        return HIDDEN
    return AVENUE if road in AVENUES else 0


def name_of(tags):
    """What to call a street: the name people use rather than its code, or ''.

    >>> name_of({"name": "N22", "alt_name": "calle Ramirez Davalos"})
    'Ramirez Davalos'
    >>> name_of({"name": "Oe-12 (B)"}), name_of({"name": "Vereda Avenida América"}), name_of({"name": "acera"})
    ('Calle Oe-12', 'Av. América', '')
    """
    names = [re.sub(r"^(acera|vereda) (?=\w{4})|\s*[(,].*|\"", "", tags.get(k, ""), flags=re.I) for k in ("name", "alt_name")]
    names = [spell(street(n)) for n in names if n.strip()]
    names = [n for n in names if not NAMELESS.fullmatch(n)]
    said = next((n for n in names if not is_code(n) and re.search(r"[^\W\d_][a-záéíóúüñ]{2}", n)), None)
    return said or (f"Calle {names[0]}" if names else "")


def beside(edges, at):
    """The pieces, those of a pavement or a cycle lane with the name of the
    street they run along: OpenStreetMap draws them apart and without it. The
    one of an avenue is the avenue."""
    named = Segments(50)
    for _, _, name, road, run in edges:
        if name and road in DRIVABLE:
            for a, b in zip(run, run[1:]):
                named.add(at[a], at[b], (name, road in AVENUES))
    out, given = [], 0
    for kind, up, name, road, run in edges:
        if not name and road in ON_FOOT and road != "steps" and not up:
            votes, asked = collections.Counter(), 0
            for a, b in zip(run, run[1:]):
                p, q = at[a], at[b]
                size = dist(p, q)
                parts = max(1, round(size / 10))
                for k in range(parts):
                    t = (k + .5) / parts
                    m = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                    asked += size / parts
                    for _, _, _, c, d, n in named.near(m, BESIDE):
                        long = dist(c, d)
                        # Along it, less than 20 degrees apart.
                        if long and abs((q[0] - p[0]) * (d[1] - c[1]) - (q[1] - p[1]) * (d[0] - c[0])) < .34 * long * size:
                            votes[n] += size / parts
                            break
            best = votes.most_common(1)
            if best and asked >= 15 and best[0][1] >= .6 * asked:
                name, avenue = best[0][0]
                if avenue and kind & 3 == STREET:
                    kind = kind & ~HIDDEN | AVENUE
                given += 1
        out.append((kind, up, name, road, run))
    print(f"{given} pavements take the name of their street")
    return out


def decode(path):
    """Heights in metres of a terrarium tile, row by row."""
    raw = pathlib.Path(path).read_bytes()
    at, body = 8, b""
    while at < len(raw):
        size, name = struct.unpack(">I4s", raw[at:at + 8])
        chunk = raw[at + 8:at + 8 + size]
        if name == b"IHDR":
            w, h, depth, color = struct.unpack(">IIBB", chunk[:10])
            if (w, h, depth) != (TILE, TILE, 8) or color not in (2, 6):
                raise ValueError(f"{path}: unexpected image")
            step = 3 if color == 2 else 4
        elif name == b"IDAT":
            body += chunk
        at += 12 + size
    data, stride, prev, rows = zlib.decompress(body), TILE * step, bytearray(TILE * step), []
    for y in range(TILE):
        how, line = data[y * (stride + 1)], bytearray(data[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            left = line[i - step] if i >= step else 0
            up = prev[i]
            if how == 1:
                line[i] = line[i] + left & 255
            elif how == 2:
                line[i] = line[i] + up & 255
            elif how == 3:
                line[i] = line[i] + (left + up) // 2 & 255
            elif how == 4:
                corner = prev[i - step] if i >= step else 0
                a, b, c = abs(up - corner), abs(left - corner), abs(left + up - 2 * corner)
                line[i] = line[i] + (left if a <= b and a <= c else up if b <= c else corner) & 255
        rows.append([line[x] * 256 + line[x + 1] + line[x + 2] / 256 - 32768 for x in range(0, stride, step)])
        prev = line
    return rows


def without_roofs(rows, reach=3):
    """[rows] without the bumps up to 2 * [reach] cells wide, a city block of
    the terrain model: they are buildings and trees, not hills. Slopes and
    hollows stay as they are.

    >>> without_roofs([[5, 5, 40, 40, 5, 4, 5, 6, 7, 8, 9, 9]], 1)
    [[5, 5, 5, 5, 5, 4, 5, 6, 7, 8, 9, 9]]
    """
    for pick in (min, max):
        rows = [[*map(pick, *(wide[i:i + len(row)] for i in range(2 * reach + 1)))]
                for row in rows for wide in [row[:1] * reach + row + row[-1:] * reach]]
        rows = [[*map(pick, *(rows[min(max(y + i, 0), len(rows) - 1)] for i in range(-reach, reach + 1)))]
                for y in range(len(rows))]
    return rows


class Terrain:
    """Height of the ground, without roofs and smoothed: a satellite sees both
    and noise."""

    def __init__(self, folder, blur=1.5):
        files = sorted(pathlib.Path(folder).glob(f"{ZOOM}_*_*.png"))
        at = [tuple(map(int, f.stem.split("_")[1:])) for f in files]
        self.x0, self.y0 = min(x for x, _ in at), min(y for _, y in at)
        self.w, self.h = (max(x for x, _ in at) - self.x0 + 1) * TILE, (max(y for _, y in at) - self.y0 + 1) * TILE
        if len(files) * TILE * TILE != self.w * self.h:
            raise ValueError("tiles are missing")
        rows = [[0.0] * self.w for _ in range(self.h)]
        with ProcessPoolExecutor() as pool:
            for (x, y), tile in zip(at, pool.map(decode, files)):
                for i, row in enumerate(tile):
                    left = (x - self.x0) * TILE
                    rows[(y - self.y0) * TILE + i][left:left + TILE] = row
        rows = without_roofs(rows)
        r = math.ceil(blur * 2.5)
        k = [math.exp(-(i * i) / (2 * blur * blur)) for i in range(-r, r + 1)]
        k = [v / sum(k) for v in k]
        across = []
        for row in rows:
            wide = row[:1] * r + row + row[-1:] * r
            across.append([sum(map(float.__mul__, k, wide[x:x + 2 * r + 1])) for x in range(self.w)])
        down = []
        for y in range(self.h):
            lines = [across[min(max(y + i, 0), self.h - 1)] for i in range(-r, r + 1)]
            down.append([sum(map(float.__mul__, k, c)) for c in zip(*lines)])
        self.rows = down

    def at(self, lat, lng):
        n = 2 ** ZOOM * TILE
        x = (lng + 180) / 360 * n - self.x0 * TILE - 0.5
        y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n - self.y0 * TILE - 0.5
        c, r = int(x), int(y)
        if not (0 <= c < self.w - 1 and 0 <= r < self.h - 1):
            raise ValueError(f"no height for {lat}, {lng}")
        fx, fy, a, b = x - c, y - r, self.rows[r], self.rows[r + 1]
        return (a[c] * (1 - fx) + a[c + 1] * fx) * (1 - fy) + (b[c] * (1 - fx) + b[c + 1] * fx) * fy


def simplify(points, slack):
    """Indices kept by Douglas-Peucker."""
    keep, todo = {0, len(points) - 1}, [(0, len(points) - 1)]
    while todo:
        i, j = todo.pop()
        a, b = points[i], points[j]
        dx, dy = b[0] - a[0], b[1] - a[1]
        size = dx * dx + dy * dy
        far, at = 0, None
        for k in range(i + 1, j):
            p = points[k]
            t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / size)) if size else 0
            d = math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t)
            if d > far:
                far, at = d, k
        if far > slack:
            keep.add(at)
            todo += [(i, at), (at, j)]
    return sorted(keep)


def near_stops():
    """Whether a point is within REACH of a stop."""
    stops = [xy((s["lat"], s["lng"])) for s in json.loads(DATA.read_text(encoding="utf-8"))["stops"]]
    grid = collections.defaultdict(list)
    for p in stops:
        grid[int(p[0] // REACH), int(p[1] // REACH)].append(p)
    known = {}

    def near(p):
        cell = int(p[0] // 50), int(p[1] // 50)
        if cell not in known:
            c = int(p[0] // REACH), int(p[1] // REACH)
            known[cell] = any(
                dist(p, q) <= REACH for x in (-1, 0, 1) for y in (-1, 0, 1) for q in grid.get((c[0] + x, c[1] + y), ()))
        return known[cell]
    return near


def metres_along(ids, at):
    """Metres along the nodes of a way."""
    return sum(dist(at[a], at[b]) for a, b in zip(ids, ids[1:]))


def pieces(raw):
    """Pieces of street between junctions: (kind, on a bridge, name, road, node ids)."""
    at, near = {}, near_stops()
    ways, uses = [], collections.Counter()
    for w in raw["ways"]:
        kind = kind_of(w["tags"])
        ids = [i for i in w["nodes"] if str(i) in raw["nodes"]]
        if kind is None or len(ids) < 2:
            continue
        for i in ids:
            at.setdefault(i, xy(raw["nodes"][str(i)]))
        if not near(at[ids[0]]) and not near(at[ids[-1]]):
            continue
        t = w["tags"]
        if under_ground(t) and t["highway"] not in ON_FOOT and not for_feet(t) and metres_along(ids, at) > UNDERPASS:
            continue  # a tunnel for cars; a short underpass may be the only way across
        bridge = t.get("bridge", "no") != "no"
        up = bridge or under_ground(t)
        if bridge and t["highway"] in ON_FOOT:
            kind += FOOTBRIDGE
        if kind & 3 == STREET:
            kind += seen_of(t)
        ways.append(((kind, up, name_of(t), t["highway"]), ids))
        uses.update(set(ids))
        uses.update((ids[0], ids[-1]))
        if len(set(ids)) < len(ids):  # a loop: where it touches itself is a junction
            uses.update(i for i, n in collections.Counter(ids).items() if n > 1)
    shut = {int(i) for i, (_, access) in raw["gates"].items() if access in SHUT}
    out = []
    for what, ids in ways:
        run, length = [ids[0]], 0.0
        for a, b in zip(ids, ids[1:]):
            if a == b:
                continue
            step = dist(at[a], at[b])
            if len(run) > 1 and length + step > PIECE:
                out.append((*what, run))
                run, length = [a], 0.0
            run.append(b)
            length += step
            if uses[b] > 1:
                out.append((*what, run))
                run, length = [b], 0.0
        if len(run) > 1:
            out.append((*what, run))
    return [(PRIVATE if shut & set(e[-1]) else e[0], *e[1:]) for e in out], at


def largest(edges):
    """The edges of the biggest connected part."""
    boss = {}

    def find(i):
        while boss.setdefault(i, i) != i:
            boss[i] = i = boss[boss[i]]
        return i
    for *_, run in edges:
        boss[find(run[0])] = find(run[-1])
    size = collections.Counter(find(e[-1][0]) for e in edges)
    top, count = size.most_common(1)[0]
    print(f"{count} of {len(edges)} pieces hang together; the next part has {size.most_common(2)[-1][1]}")
    return [e for e in edges if find(e[-1][0]) == top]


def heights(edges, at, terrain):
    """Height of each junction. On a bridge the ground is not the way: its
    inner junctions take the height between those of its ends."""
    ground, links = set(), collections.defaultdict(list)
    for _, up, *_, run in edges:
        a, b = run[0], run[-1]
        d = max(1.0, sum(dist(at[i], at[j]) for i, j in zip(run, run[1:])))
        links[a].append((b, d))
        links[b].append((a, d))
        if not up:
            ground |= {a, b}
    high = {i: terrain.at(at[i][1] / KY, at[i][0] / KX) for i in links}
    lifted = [i for i in links if i not in ground]
    for _ in range(200):
        for i in lifted:
            high[i] = sum(high[j] / d for j, d in links[i]) / sum(1 / d for _, d in links[i])
    return high, len(lifted)


def morton(x, y):
    """Neighbours on the ground, neighbours in the file."""
    out = 0
    for b in range(20):
        out |= (x >> b & 1) << 2 * b | (y >> b & 1) << 2 * b + 1
    return out


def varint(out, v):
    while v > 127:
        out.append(v & 127 | 128)
        v >>= 7
    out.append(v)


def signed(out, v):
    varint(out, v << 1 if v >= 0 else -v * 2 - 1)


def by_use(words):
    """The number of each, the most used first."""
    count = collections.Counter(words)
    return {w: i for i, w in enumerate(sorted(count, key=lambda w: (-count[w], w)))}


def main(streets, tiles, source, date):
    raw = read(streets)
    edges, at = pieces(raw)
    edges = beside(largest(edges), at)
    high, lifted = heights(edges, at, Terrain(tiles))
    e5 = {i: (round(p[1] / KY * 1e5), round(p[0] / KX * 1e5)) for i, p in at.items()}
    south, west = min(e5[i][0] for i in high), min(e5[i][1] for i in high)
    order = sorted(high, key=lambda i: (morton(e5[i][1] - west, e5[i][0] - south), i))
    index = {i: n for n, i in enumerate(order)}

    # Two pieces between the same junctions are both kept unless they are the
    # same street; a loop is cut at its middle by pieces() only if it is long,
    # so a short one (a turning circle) goes nowhere and is left out.
    rows = {}
    for kind, _, name, _, run in edges:
        a, b = index[run[0]], index[run[-1]]
        if a == b:
            continue
        if a > b:
            a, b, run = b, a, run[::-1]
        kept = simplify([at[i] for i in run], SLACK)[1:-1]
        row = a, b, kind, tuple(e5[run[k]] for k in kept)
        rows[row] = max(rows.get(row, ""), name)
    names = by_use(filter(None, rows.values()))
    meet = collections.Counter(n for a, b, *_ in rows for n in (a, b))
    marks = landmarks_at({n: at[i] for n, i in enumerate(order) if meet[n] > 2}, source)
    words = by_use(marks.values())

    out = bytearray(b"WALK\x04")

    def text(s):
        varint(out, len(s.encode()))
        out.extend(s.encode())

    text(date)
    varint(out, len(order))
    varint(out, len(rows))
    varint(out, len(names))
    for name in names:
        text(name)
    last = (0, 0, 0)
    for i in order:
        now = (*e5[i], round(high[i] * 10))
        for v, w in zip(now, last):
            signed(out, v - w)
        last = now
    prev = 0
    for (a, b, kind, inner), name in sorted(rows.items()):
        varint(out, a - prev)
        signed(out, b - a)
        varint(out, kind)
        varint(out, names[name] + 1 if name else 0)
        varint(out, len(inner))
        p = e5[order[a]]
        for q in inner:
            signed(out, q[0] - p[0])
            signed(out, q[1] - p[1])
            p = q
        prev = a
    varint(out, len(words))
    for mark in words:
        text(mark)
    varint(out, len(marks))
    prev = 0
    for n, mark in sorted(marks.items()):
        varint(out, n - prev)
        varint(out, words[mark])
        prev = n
    OUT.write_bytes(out)
    print(f"{len(order)} junctions ({lifted} on bridges), {len(rows)} pieces "
          f"{dict(sorted(collections.Counter(r[2] for r in rows).items()))}, "
          f"{len(names)} names on {sum(map(bool, rows.values())) / len(rows):.0%}, "
          f"{len(words)} landmarks at {len(marks)} corners, "
          f"heights {min(high.values()):.0f}-{max(high.values()):.0f} m -> {OUT.name}, "
          f"{len(out) / 1024:.0f} KB ({len(zlib.compress(bytes(out), 9)) / 1024:.0f} KB zipped)")


if __name__ == "__main__":
    main(*sys.argv[1:])
