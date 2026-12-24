"""Reads from an OpenStreetMap extract (.osm.pbf) what the city map draws:
streets, water, woods, parks, buildings and the names people go by. Standard
library only; build_map.py turns it into tiles.

Everything comes out already joined and cut to size: (kind, tags, shape), where
kind is "line", "area" or "point" and the coordinates are degrees.
"""
import json
import zlib
from concurrent.futures import ProcessPoolExecutor

from osm_pbf import BOX, blobs, deltas, fields, packed

# South, west, north, east. The camera stays over the network (BOX), but from
# there it sees this far when it backs off.
WIDE = (-0.85, -79.05, 0.45, -77.85)

KEYS = {
    "highway", "waterway", "natural", "landuse", "leisure", "amenity", "building", "place", "tourism",
    "historic", "shop", "aeroway", "boundary", "public_transport", "office", "railway",
}
KEEP = KEYS | {
    "name", "name:es", "alt_name", "ele", "tunnel", "bridge", "covered", "layer", "footway", "service", "access",
    "population", "wikidata", "wikipedia", "height", "building:levels", "building:part", "bus", "psv", "area",
    "religion", "water", "intermittent", "government", "protect_class", "station", "ref", "sport", "parking",
    "capital", "admin_level", "disused", "abandoned", "min_height", "indoor", "location", "type",
}


def _strings(buf):
    return [s.decode("utf-8", "replace") for _, s in fields(buf)]


def _tags(part, strings, a=2, b=3):
    if a not in part:
        return {}
    out = {}
    for k, v in zip(packed(part[a]), packed(part[b])):
        key = strings[k]
        if key in KEEP:
            out[key] = strings[v]
    return out


def _block(path, offset, size):
    with open(path, "rb") as f:
        f.seek(offset)
        blob = dict(fields(f.read(size)))
    raw = zlib.decompress(blob[3]) if 3 in blob else blob[1]
    strings, groups, meta = [], [], {17: 100, 19: 0, 20: 0}
    for k, v in fields(raw):
        if k == 1:
            strings = _strings(v)
        elif k == 2:
            groups.append(v)
        elif k in meta:
            meta[k] = v if v < 1 << 63 else v - (1 << 64)
    return strings, groups, meta


def relations(job):
    """Areas made of several ways: {id: (tags, [(way, inner)])}."""
    strings, groups, _ = _block(*job)
    out = {}
    for group in groups:
        for k, v in fields(group):
            if k != 4:
                break
            part = dict(fields(v))
            tags = _tags(part, strings)
            if tags.get("type") != "multipolygon" or not KEYS & tags.keys() or 9 not in part:
                continue
            out[part[1]] = (tags, [
                (ref, strings[role] == "inner")
                for ref, kind, role in zip(deltas(part[9]), packed(part[10]), packed(part[8])) if kind == 1
            ])
    return out


def rest(job):
    """Nodes inside WIDE, the ones with a name of their own, and every way
    that is drawn or is the edge of an area."""
    path, offset, size, members = job
    strings, groups, meta = _block(path, offset, size)
    s, w, n, e = WIDE
    nodes, points, ways = {}, [], {}
    for group in groups:
        for k, v in fields(group):
            if k == 2:
                part = dict(fields(v))
                inside = {}
                for i, (id_, la, lo) in enumerate(zip(deltas(part[1]), deltas(part[8]), deltas(part[9]))):
                    lat, lon = (meta[19] + la * meta[17]) * 1e-9, (meta[20] + lo * meta[17]) * 1e-9
                    if s <= lat <= n and w <= lon <= e:
                        nodes[id_] = inside[i] = (round(lon, 7), round(lat, 7))
                if inside and 10 in part:
                    points += _tagged(packed(part[10]), strings, inside)
            elif k == 3:
                part = dict(fields(v))
                if 8 not in part:
                    continue
                tags = _tags(part, strings)
                if KEYS & tags.keys() or part[1] in members:
                    ways[part[1]] = (tags, list(deltas(part[8])))
            else:
                break
    return nodes, points, ways


def _tagged(flat, strings, inside):
    at = index = 0
    while at < len(flat):
        tags = {}
        while flat[at]:
            tags[strings[flat[at]]] = strings[flat[at + 1]]
            at += 2
        at += 1
        if index in inside and "name" in tags and KEYS & tags.keys():
            yield {k: v for k, v in tags.items() if k in KEEP}, inside[index]
        index += 1


def rings(parts):
    """Closed rings out of loose pieces that share their ends."""
    done, loose = [], [p for p in parts if len(p) > 1]
    while loose:
        ring = loose.pop()
        while ring[0] != ring[-1]:
            for i, other in enumerate(loose):
                if other[0] == ring[-1]:
                    ring = ring + other[1:]
                elif other[-1] == ring[-1]:
                    ring = ring + other[-2::-1]
                else:
                    continue
                loose.pop(i)
                break
            else:
                break
        if ring[0] == ring[-1] and len(ring) > 3:
            done.append(ring)
    return done


def inside(p, ring):
    """Whether a point is inside a closed ring."""
    odd = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:]):
        if (ay > p[1]) != (by > p[1]) and p[0] < ax + (p[1] - ay) / (by - ay) * (bx - ax):
            odd = not odd
    return odd


def read(source):
    """Every feature of the map; an area is its edge and then its holes."""
    jobs = [(source, at, size) for at, size in blobs(source)]
    with ProcessPoolExecutor(6) as pool:
        areas = {}
        for found in pool.map(relations, jobs, chunksize=8):
            areas.update(found)
        members = {w for _, parts in areas.values() for w, _ in parts}
        nodes, points, ways = {}, [], {}
        for n, p, w in pool.map(rest, [(*j, members) for j in jobs], chunksize=8):
            nodes.update(n)
            points += p
            ways.update(w)

    for tags, at in points:
        yield "point", tags, at
    for tags, refs in ways.values():
        if not KEYS & tags.keys():
            continue
        if refs[0] == refs[-1] and len(refs) > 3 and is_area(tags):
            if all(r in nodes for r in refs):
                yield "area", tags, [[nodes[r] for r in refs]]
            continue
        run = []
        for r in [*refs, None]:
            if r in nodes:
                run.append(nodes[r])
                continue
            if len(run) > 1:
                yield "line", tags, run
            run = []
    for tags, parts in areas.values():
        outer, inner = [], []
        for way, hole in parts:
            if way in ways and all(r in nodes for r in ways[way][1]):
                (inner if hole else outer).append([nodes[r] for r in ways[way][1]])
        edges, holes = rings(outer), rings(inner)
        for edge in edges:
            mine = holes if len(edges) == 1 else [h for h in holes if inside(h[0], edge)]
            yield "area", tags, [edge, *mine]


def is_area(tags):
    if "highway" in tags or "waterway" in tags and tags["waterway"] != "riverbank":
        return tags.get("area") == "yes"
    return "railway" not in tags or "building" in tags
