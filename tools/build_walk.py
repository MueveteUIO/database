"""Builds data/walk_uio.bin: the streets and paths a rider can walk around the
stops, with their height, for the app to find real walks without a network.

Only geography goes in: junctions with their height, and the pieces of street
between them. How fast somebody walks them is the app's business
(mobile, lib/features/routing/domain/walking.dart).

Input: the streets file of osm_pbf.py and a folder of Terrain Tiles
(terrarium PNG, zoom 13, named 13_<x>_<y>.png) from
https://registry.opendata.aws/terrain-tiles/.

Format, little by little (all numbers are LEB128 varints; signed ones zigzag):
  "WALK" 1, date (length, ascii yyyy-mm-dd), nodes, edges
  per node:  latitude, longitude (1e-5 degrees) and height (dm), each as the
             difference with the node before
  per edge:  first node (difference with the edge before), second node
             (signed difference with the first), kind, inner points, and per
             inner point its latitude and longitude as differences
  kind: 0 street or path, 1 steps, 2 highway without pavement, 3 private

Data (c) OpenStreetMap contributors, ODbL.

Usage: python -I tools/build_walk.py <streets.json> <tiles folder> <yyyy-mm-dd>
"""
import collections
import json
import math
import pathlib
import struct
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from streets import DATA, KX, KY, dist, read, xy  # noqa: E402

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

REACH = 2000  # metres around a stop
PIECE = 150  # longest piece of street: its two ends give the slope
SLACK = 1.5  # metres a drawn walk may cut a corner


def kind_of(tags):
    """How a way is walked, or None if it is not."""
    road, foot = tags.get("highway"), tags.get("foot")
    if foot == "no" or (road not in WALKABLE and not (road == "motorway" and foot in FEET)):
        return None
    if foot in SHUT or (tags.get("access") in SHUT and foot not in FEET):
        return PRIVATE
    if road == "steps":
        return STEPS
    pavement = any(tags.get(k, "no") not in ("no", "none") for k in ("sidewalk", "sidewalk:both", "sidewalk:left", "sidewalk:right"))
    if road in ("trunk", "trunk_link", "motorway") and foot not in FEET and not pavement:
        return HIGHWAY
    return STREET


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


class Terrain:
    """Height of the ground, smoothed: a satellite sees roofs and noise."""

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


def pieces(raw):
    """Pieces of street between junctions: (kind, on a bridge, node ids)."""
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
        ways.append((kind, t.get("bridge", "no") != "no" or t.get("tunnel", "no") not in ("no", "building_passage"), ids))
        uses.update(set(ids))
        uses.update((ids[0], ids[-1]))
        if len(set(ids)) < len(ids):  # a loop: where it touches itself is a junction
            uses.update(i for i, n in collections.Counter(ids).items() if n > 1)
    shut = {int(i) for i, (_, access) in raw["gates"].items() if access in SHUT}
    out = []
    for kind, up, ids in ways:
        run, length = [ids[0]], 0.0
        for a, b in zip(ids, ids[1:]):
            if a == b:
                continue
            step = dist(at[a], at[b])
            if len(run) > 1 and length + step > PIECE:
                out.append((kind, up, run))
                run, length = [a], 0.0
            run.append(b)
            length += step
            if uses[b] > 1:
                out.append((kind, up, run))
                run, length = [b], 0.0
        if len(run) > 1:
            out.append((kind, up, run))
    return [(PRIVATE if shut & set(run) else k, up, run) for k, up, run in out], at


def largest(edges):
    """The edges of the biggest connected part."""
    boss = {}

    def find(i):
        while boss.setdefault(i, i) != i:
            boss[i] = i = boss[boss[i]]
        return i
    for _, _, run in edges:
        boss[find(run[0])] = find(run[-1])
    size = collections.Counter(find(run[0]) for _, _, run in edges)
    top, count = size.most_common(1)[0]
    print(f"{count} of {len(edges)} pieces hang together; the next part has {size.most_common(2)[-1][1]}")
    return [e for e in edges if find(e[2][0]) == top]


def heights(edges, at, terrain):
    """Height of each junction. On a bridge the ground is not the way: its
    inner junctions take the height between those of its ends."""
    ground, links = set(), collections.defaultdict(list)
    for _, up, run in edges:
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


def main(streets, tiles, date):
    raw = read(streets)
    edges, at = pieces(raw)
    edges = largest(edges)
    high, lifted = heights(edges, at, Terrain(tiles))
    e5 = {i: (round(p[1] / KY * 1e5), round(p[0] / KX * 1e5)) for i, p in at.items()}
    south, west = min(e5[i][0] for i in high), min(e5[i][1] for i in high)
    order = sorted(high, key=lambda i: (morton(e5[i][1] - west, e5[i][0] - south), i))
    index = {i: n for n, i in enumerate(order)}

    # Two pieces between the same junctions are both kept unless they are the
    # same street; a loop is cut at its middle by pieces() only if it is long,
    # so a short one (a turning circle) goes nowhere and is left out.
    rows = set()
    for kind, _, run in edges:
        a, b = index[run[0]], index[run[-1]]
        if a == b:
            continue
        if a > b:
            a, b, run = b, a, run[::-1]
        kept = simplify([at[i] for i in run], SLACK)[1:-1]
        rows.add((a, b, kind, tuple(e5[run[k]] for k in kept)))

    out = bytearray(b"WALK\x01")
    varint(out, len(date))
    out += date.encode("ascii")
    varint(out, len(order))
    varint(out, len(rows))
    last = (0, 0, 0)
    for i in order:
        now = (*e5[i], round(high[i] * 10))
        for v, w in zip(now, last):
            signed(out, v - w)
        last = now
    prev = 0
    for a, b, kind, inner in sorted(rows):
        varint(out, a - prev)
        signed(out, b - a)
        varint(out, kind)
        varint(out, len(inner))
        p = e5[order[a]]
        for q in inner:
            signed(out, q[0] - p[0])
            signed(out, q[1] - p[1])
            p = q
        prev = a
    OUT.write_bytes(out)
    print(f"{len(order)} junctions ({lifted} on bridges), {len(rows)} pieces "
          f"{dict(sorted(collections.Counter(r[2] for r in rows).items()))}, "
          f"heights {min(high.values()):.0f}-{max(high.values()):.0f} m -> {OUT.name}, "
          f"{len(out) / 1024:.0f} KB ({len(zlib.compress(bytes(out), 9)) / 1024:.0f} KB zipped)")


if __name__ == "__main__":
    main(*sys.argv[1:])
