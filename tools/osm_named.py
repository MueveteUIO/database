"""Everything with a name in an OpenStreetMap extract (.osm.pbf), inside the box
of osm_pbf.py: what it says, where it is, how big, and the day it was last
edited. Used by build_known.py and build_sites.py.
"""
import math
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from functools import partial

from osm_pbf import BOX, blobs, deltas, fields, packed


def tags_of(part, strings):
    if 2 not in part:
        return {}
    return {strings[k].decode(): strings[v].decode() for k, v in zip(packed(part[2]), packed(part[3]))}


def day(seconds):
    return time.strftime("%Y-%m-%d", time.gmtime(seconds))


def read_block(wants, args):
    """What [wants] says yes to in a block, or the shape of the ways in [parts]."""
    path, offset, size, parts = args
    with open(path, "rb") as f:
        f.seek(offset)
        blob = dict(fields(f.read(size)))
    raw = zlib.decompress(blob[3]) if 3 in blob else blob[1]
    strings, groups, grain, tick = [], [], 100, 1000
    for k, v in fields(raw):
        if k == 1:
            strings = [s for _, s in fields(v)]
        elif k == 2:
            groups.append(v)
        elif k == 17:
            grain = v
        elif k == 18:
            tick = v
        elif k in (19, 20) and v:
            raise ValueError("block with an offset: not in Geofabrik extracts")
    points, ways, areas, shapes, nodes = [], [], [], {}, {}

    def edited(part):
        return day(dict(fields(part[4])).get(2, 0) * tick // 1000)

    for group in groups:
        for k, v in fields(group):
            if k == 2:
                dense(wants, v, strings, grain, tick, points, nodes, parts)
            elif k == 3:
                part = dict(fields(v))
                if parts is not None:
                    if part[1] in parts[0]:
                        shapes[part[1]] = list(deltas(part[8]))
                elif 8 in part and wants(t := tags_of(part, strings)):
                    ways.append((t, list(deltas(part[8])), edited(part)))
            elif k == 4 and parts is None:
                part = dict(fields(v))
                if 9 in part and wants(t := tags_of(part, strings)):
                    refs = zip(deltas(part[9]), packed(part[10]), packed(part[8]))
                    areas.append((t, [r for r, how, role in refs if how == 1 and strings[role] != b"inner"], edited(part)))
    return points, ways, areas, shapes, nodes


def dense(wants, buf, strings, grain, tick, points, nodes, parts):
    part = dict(fields(buf))
    s, w, n, e = BOX
    at = {}
    for i, (id_, la, lo) in enumerate(zip(deltas(part[1]), deltas(part[8]), deltas(part[9]))):
        if parts is not None:
            if id_ in parts[1]:
                nodes[id_] = (la * grain * 1e-9, lo * grain * 1e-9)
            continue
        lat, lon = la * grain * 1e-9, lo * grain * 1e-9
        if s <= lat <= n and w <= lon <= e:
            at[i] = (lat, lon)
    if not at or 10 not in part:
        return
    edits = list(deltas(dict(fields(part[5]))[2]))
    tags, j, index = packed(part[10]), 0, 0
    while j < len(tags):
        kv = {}
        while tags[j]:
            kv[tags[j]] = tags[j + 1]
            j += 2
        j += 1
        if kv and index in at:
            t = {strings[k].decode(): strings[v].decode() for k, v in kv.items()}
            if wants(t):
                points.append((t, at[index], day(edits[index] * tick // 1000)))
        index += 1


def middle(ring):
    """Middle of the box of a shape: near enough to walk to, and always stable."""
    lats, lons = [p[0] for p in ring], [p[1] for p in ring]
    return (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2


def across(ring):
    lats, lons = [p[0] for p in ring], [p[1] for p in ring]
    return math.hypot((max(lats) - min(lats)) * 110574, (max(lons) - min(lons)) * 111320)


def metres(a, b):
    return math.hypot((a[0] - b[0]) * 110574, (a[1] - b[1]) * 111320)


def named(source, wants):
    """(tags, (lat, lon), metres across, day of the last edit) of what [wants]
    says yes to. Shapes may stick out of the box."""
    points, drawn = shapes_of(source, wants)
    found = [(t, p, 0, d) for t, p, d in points]
    for t, lines, d in drawn:
        if ring := [p for line in lines for p in line]:
            found.append((t, middle(ring), across(ring), d))
    return found


def outlines(source, wants):
    """(tags, lines) of the areas [wants] says yes to: each line is one way of
    the boundary, a list of (lat, lon)."""
    return [(t, [line for line in lines if len(line) > 1]) for t, lines, _ in shapes_of(source, wants)[1]]


def shapes_of(source, wants):
    at = blobs(source)
    read = partial(read_block, wants)
    points, ways, areas, shapes, nodes = [], [], [], {}, {}
    with ProcessPoolExecutor(5) as pool:
        for p, w, a, _, _ in pool.map(read, [(source, *x, None) for x in at], chunksize=8):
            points += p
            ways += w
            areas += a
        # Ways come before relations and nodes before ways: ask again for the parts.
        need = {r for _, refs, _ in areas for r in refs}
        for *_, s, _ in pool.map(read, [(source, *x, (need, set())) for x in at], chunksize=8):
            shapes.update(s)
        need = {r for _, refs, _ in ways for r in refs} | {r for refs in shapes.values() for r in refs}
        for *_, n in pool.map(read, [(source, *x, (set(), need)) for x in at], chunksize=8):
            nodes.update(n)
    drawn = [(t, [refs], d) for t, refs, d in ways] + [(t, [shapes.get(r, []) for r in refs], d) for t, refs, d in areas]
    return points, [(t, [[nodes[r] for r in refs if r in nodes] for refs in lines], d) for t, lines, d in drawn]
