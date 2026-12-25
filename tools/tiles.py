"""Vector tiles in one file, with the standard library only: clips and encodes
shapes as Mapbox Vector Tiles and writes them as a PMTiles archive.

Coordinates are whole numbers on a world 2^28 wide (Web Mercator): four per unit
of a zoom 14 tile, 0.15 m in Quito, so every zoom is a shift away.

Formats: https://github.com/mapbox/vector-tile-spec/tree/master/2.1 and
https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md
"""
import gzip
import json
import math
import struct

WORLD = 28
EXTENT = 12  # a tile is 4096 units wide
EDGE = 80  # units a shape goes on past its tile, so no seam shows


def project(lon, lat):
    s = math.sin(math.radians(lat))
    return (
        round((lon + 180) / 360 * (1 << WORLD)),
        round((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * (1 << WORLD)),
    )


def simplify(line, slack):
    """Douglas-Peucker, without recursion."""
    if len(line) < 3:
        return line
    keep = bytearray(len(line))
    keep[0] = keep[-1] = 1
    stack = [(0, len(line) - 1)]
    limit = slack * slack
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        ax, ay = line[a]
        bx, by = line[b]
        dx, dy = bx - ax, by - ay
        n = dx * dx + dy * dy
        worst, at = limit, 0
        for i in range(a + 1, b):
            px, py = line[i]
            px -= ax
            py -= ay
            if n:
                t = (px * dx + py * dy) / n
                if t > 0:
                    if t > 1:
                        t = 1
                    px -= t * dx
                    py -= t * dy
            d = px * px + py * py
            if d > worst:
                worst, at = d, i
        if at:
            keep[at] = 1
            stack += [(a, at), (at, b)]
    return [p for p, k in zip(line, keep) if k]


def simplify_ring(ring, slack):
    """A closed ring: its two farthest halves apart, so it cannot collapse."""
    far = max(range(len(ring)), key=lambda i: (ring[i][0] - ring[0][0]) ** 2 + (ring[i][1] - ring[0][1]) ** 2)
    out = simplify(ring[: far + 1], slack)[:-1] + simplify(ring[far:], slack)
    return out if len(out) > 3 else []


def area2(ring):
    """Twice the area; positive when it turns clockwise on a screen."""
    return sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(ring, ring[1:]))


def join(lines):
    """Joins pieces that share an end into lines as long as possible: smaller,
    and a street name needs a long line to be written on."""
    ends = {}
    lines = [list(x) for x in lines]
    for i, x in enumerate(lines):
        ends.setdefault(x[0], []).append(i)
        ends.setdefault(x[-1], []).append(i)
    used, out = bytearray(len(lines)), []
    for i in range(len(lines)):
        if used[i]:
            continue
        used[i] = 1
        x = lines[i]
        for _ in range(2):
            while x[0] != x[-1]:
                j = straightest(x, [j for j in ends[x[-1]] if not used[j]], lines)
                if j is None:
                    break
                used[j] = 1
                y = lines[j]
                x += y[1:] if y[0] == x[-1] else y[-2::-1]
            x.reverse()
        out.append(x)
    return out


def straightest(x, options, lines):
    """Which piece goes on from the end of a line without a sharp turn."""
    (ax, ay), (bx, by) = x[-2], x[-1]
    best, at = 0.3, None
    for j in options:
        y = lines[j]
        cx, cy = y[1] if y[0] == x[-1] else y[-2]
        n = math.hypot(bx - ax, by - ay) * math.hypot(cx - bx, cy - by)
        turn = ((bx - ax) * (cx - bx) + (by - ay) * (cy - by)) / n if n else 0
        if turn > best:
            best, at = turn, j
    return at


def clip_line(line, x0, y0, x1, y1):
    """The pieces of a line inside a box."""
    out, run = [], []
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        if (ax < x0 and bx < x0) or (ax > x1 and bx > x1) or (ay < y0 and by < y0) or (ay > y1 and by > y1):
            if run:
                out.append(run)
                run = []
            continue
        dx, dy = bx - ax, by - ay
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
            if p < 0:
                t0 = max(t0, q / p)
            elif p > 0:
                t1 = min(t1, q / p)
            elif q < 0:
                t0 = 2
        if t0 > t1:
            if run:
                out.append(run)
                run = []
            continue
        if not run or t0 > 0:
            if run:
                out.append(run)
            run = [(ax + t0 * dx, ay + t0 * dy) if t0 > 0 else (ax, ay)]
        run.append((ax + t1 * dx, ay + t1 * dy) if t1 < 1 else (bx, by))
        if t1 < 1:
            out.append(run)
            run = []
    if run:
        out.append(run)
    return out


def clip_ring(ring, x0, y0, x1, y1):
    """The part of a closed ring inside a box (Sutherland-Hodgman)."""
    ring = ring[:-1]
    for axis, limit, side in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        if not ring:
            return []
        out = []
        a = ring[-1]
        inside = (a[axis] - limit) * side >= 0
        for b in ring:
            now = (b[axis] - limit) * side >= 0
            if now != inside:
                t = (limit - a[axis]) / (b[axis] - a[axis])
                other = a[1 - axis] + t * (b[1 - axis] - a[1 - axis])
                out.append((limit, other) if axis == 0 else (other, limit))
            if now:
                out.append(b)
            a, inside = b, now
        ring = out
    return [*ring, ring[0]] if ring else []


def varint(n):
    out = bytearray()
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    out.append(n)
    return bytes(out)


def _zig(n):
    return n << 1 if n >= 0 else (-n << 1) - 1


def _path(points, at, closed):
    out = [9, _zig(points[0][0] - at[0]), _zig(points[0][1] - at[1]), (len(points) - 1) << 3 | 2]
    x, y = points[0]
    for px, py in points[1:]:
        out += (_zig(px - x), _zig(py - y))
        x, y = px, py
    if closed:
        out.append(15)
    return out, (x, y)


POINT, LINE, AREA = 1, 2, 3


def encode(kind, parts):
    """The drawing commands of a shape already in tile units, or None if nothing
    of it is left at this size."""
    out, at = [], (0, 0)
    if kind == POINT:
        (x, y), = parts
        return b"".join(map(varint, (9, _zig(x), _zig(y))))
    for i, part in enumerate(parts):
        pts = [p for j, p in enumerate(part) if j == 0 or p != part[j - 1]]
        if kind == AREA:
            size = area2(pts)
            if len(pts) < 4 or not size:
                if i == 0:
                    return None
                continue
            if (size > 0) != (i == 0):
                pts.reverse()
            pts = pts[:-1]
        elif len(pts) < 2:
            continue
        cmds, at = _path(pts, at, kind == AREA)
        out += cmds
    return b"".join(map(varint, out)) if out else None


def _field(number, kind, body):
    head = varint(number << 3 | kind)
    return head + body if kind == 0 else head + varint(len(body)) + body


def _value(v):
    if isinstance(v, str):
        return _field(1, 2, v.encode())
    return _field(5, 0, varint(v))


def tile(layers):
    """A tile from {layer: [(kind, commands, tags)]}."""
    out = b""
    for name, features in sorted(layers.items()):
        keys, values, body = {}, {}, b""
        for kind, cmds, tags in features:
            pairs = b"".join(
                varint(keys.setdefault(k, len(keys))) + varint(values.setdefault(v, len(values))) for k, v in tags
            )
            body += _field(2, 2, (_field(2, 2, pairs) if pairs else b"") + _field(3, 0, varint(kind)) + _field(4, 2, cmds))
        out += _field(3, 2, b"".join((
            _field(1, 2, name.encode()), body,
            *(_field(3, 2, k.encode()) for k in keys),
            *(_field(4, 2, _value(v)) for v in values),
            _field(5, 0, varint(1 << EXTENT)), _field(15, 0, varint(2)),
        )))
    return out


def hilbert(z, x, y):
    """The number of a tile in a PMTiles archive."""
    n, d = 1 << z, 0
    s = n >> 1
    while s:
        rx, ry = int(x & s > 0), int(y & s > 0)
        d += s * s * ((3 * rx) ^ ry)
        if not ry:
            if rx:
                x, y = n - 1 - x, n - 1 - y
            x, y = y, x
        s >>= 1
    return ((1 << 2 * z) - 1) // 3 + d


def write(path, tiles, box, metadata, pictures=False):
    """Writes {(z, x, y): bytes} as one PMTiles file. The same tiles give the
    same bytes, so a rebuild without changes is not a change. Pictures are PNG,
    which is packed already."""
    entries, data, seen = [], bytearray(), {}
    for id_, raw in sorted((hilbert(*k), v) for k, v in tiles.items()):
        if raw not in seen:
            packed = raw if pictures else gzip.compress(raw, 9, mtime=0)
            seen[raw] = (len(data), len(packed))
            data += packed
        at = seen[raw]
        last = entries[-1] if entries else None
        if last and last[1] == at and last[0] + last[2] == id_:
            last[2] += 1
        else:
            entries.append([id_, at, 1])

    root = varint(len(entries))
    before = 0
    for id_, _, _ in entries:
        root += varint(id_ - before)
        before = id_
    root += b"".join(varint(run) for _, _, run in entries)
    root += b"".join(varint(size) for _, (_, size), _ in entries)
    after = -1
    for _, (at, size), _ in entries:
        root += varint(0) if at == after else varint(at + 1)
        after = at + size
    root = gzip.compress(root, 9, mtime=0)
    if len(root) > 16384 - 127:
        raise ValueError("too many tiles for a single directory")
    meta = gzip.compress(json.dumps(metadata, ensure_ascii=False).encode(), 9, mtime=0)

    zooms = [z for z, _, _ in tiles]
    s, w, n, e = box
    start = 127 + len(root) + len(meta)
    head = b"PMTiles\x03" + struct.pack(
        "<11Q4B2B4iB2i",
        127, len(root), 127 + len(root), len(meta), start, 0, start, len(data),
        len(tiles), len(entries), len(seen), 1, 2, *((1, 2) if pictures else (2, 1)), min(zooms), max(zooms),
        *(round(v * 1e7) for v in (w, s, e, n)), 12, round((w + e) / 2 * 1e7), round((s + n) / 2 * 1e7),
    )
    with open(path, "wb") as f:
        f.write(head + root + meta + data)
    return len(head) + len(root) + len(meta) + len(data)
