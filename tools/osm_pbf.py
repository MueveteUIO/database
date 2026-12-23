"""Reads what we need from an OpenStreetMap extract (.osm.pbf), with the
standard library only: the streets and paths inside a box, and the public
transport routes that use them with their stops.

Format: https://wiki.openstreetmap.org/wiki/PBF_Format. Blocks are
independent, so they are read in parallel; Ecuador takes well under a minute.

Usage: python -I tools/osm_pbf.py <ecuador.osm.pbf> <streets.json>
"""
import json
import struct
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from itertools import accumulate

# South, west, north, east: every line, whole, and the 2 km around its stops that
# build_walk.py wants. A line that leaves the box loses its end in update_lines.py.
BOX = (-0.436, -78.604, 0.0438, -78.267)

WAY_TAGS = {
    "highway", "name", "alt_name", "ref", "oneway", "foot", "access", "sidewalk",
    "sidewalk:both", "sidewalk:left", "sidewalk:right", "bridge", "tunnel",
    "service", "junction", "area", "indoor", "motor_vehicle", "bus", "psv",
}

ROUTES = {"bus", "trolleybus", "subway", "share_taxi", "minibus"}


def fields(buf):
    """(field number, value) pairs of a protobuf message."""
    i, n = 0, len(buf)
    while i < n:
        key = shift = 0
        while True:
            b = buf[i]
            i += 1
            key |= (b & 127) << shift
            if b < 128:
                break
            shift += 7
        kind = key & 7
        if kind == 2 or kind == 0:
            v = shift = 0
            while True:
                b = buf[i]
                i += 1
                v |= (b & 127) << shift
                if b < 128:
                    break
                shift += 7
            if kind == 2:
                yield key >> 3, buf[i:i + v]
                i += v
            else:
                yield key >> 3, v
        elif kind == 5:
            yield key >> 3, buf[i:i + 4]
            i += 4
        elif kind == 1:
            yield key >> 3, buf[i:i + 8]
            i += 8
        else:
            raise ValueError(f"protobuf wire type {kind}")


def packed(buf):
    out, v, shift = [], 0, 0
    for b in buf:
        if b < 128:
            out.append(v | b << shift)
            v = shift = 0
        else:
            v |= (b & 127) << shift
            shift += 7
    return out


def deltas(buf):
    """Packed sint64 with delta coding, as absolute values."""
    return accumulate((v >> 1) ^ -(v & 1) for v in packed(buf))


def blobs(path):
    """(offset, size) of every data block of the file."""
    out = []
    with open(path, "rb") as f:
        while head := f.read(4):
            header = dict(fields(f.read(struct.unpack(">I", head)[0])))
            size = header[3]
            if header[1] == b"OSMData":
                out.append((f.tell(), size))
            f.seek(size, 1)
    return out


def read_block(args):
    path, offset, size = args
    with open(path, "rb") as f:
        f.seek(offset)
        blob = dict(fields(f.read(size)))
    raw = zlib.decompress(blob[3]) if 3 in blob else blob[1]
    strings, groups, grain, lat0, lon0 = [], [], 100, 0, 0
    for k, v in fields(raw):
        if k == 1:
            strings = [s for _, s in fields(v)]
        elif k == 2:
            groups.append(v)
        elif k == 17:
            grain = v
        elif k == 19:
            lat0 = v if v < 1 << 63 else v - (1 << 64)
        elif k == 20:
            lon0 = v if v < 1 << 63 else v - (1 << 64)
    nodes, ways, gates, stops, routes = {}, [], {}, {}, {}
    for group in groups:
        for k, v in fields(group):
            if k == 2:
                dense(v, strings, grain, lat0, lon0, nodes, gates, stops)
            elif k == 3:
                way = read_way(v, strings)
                if way:
                    ways.append(way)
            elif k == 4:
                routes.update(read_route(v, strings))
    return nodes, ways, gates, stops, routes


def is_stop(t):
    return t.get(b"highway") == "bus_stop" or t.get(b"public_transport") in ("platform", "stop_position", "station")


def dense(buf, strings, grain, lat0, lon0, nodes, gates, stops):
    part = dict(fields(buf))
    s, w, n, e = BOX
    inside = []
    for i, (id_, la, lo) in enumerate(zip(deltas(part[1]), deltas(part[8]), deltas(part[9]))):
        lat, lon = (lat0 + la * grain) * 1e-9, (lon0 + lo * grain) * 1e-9
        if s <= lat <= n and w <= lon <= e:
            nodes[id_] = (round(lat, 6), round(lon, 6))
            inside.append((i, id_))
    if not inside or 10 not in part:
        return
    tags, at, index = packed(part[10]), 0, 0
    want = dict(inside)
    while at < len(tags):
        kv = {}
        while tags[at]:
            kv[tags[at]] = tags[at + 1]
            at += 2
        at += 1
        if kv and index in want:
            t = {strings[k]: strings[v].decode() for k, v in kv.items()}
            if b"barrier" in t:
                gates[want[index]] = [t[b"barrier"], t.get(b"foot") or t.get(b"access") or ""]
            if is_stop(t):
                stops[want[index]] = [*nodes[want[index]], t.get(b"name", "")]
        index += 1


def read_way(buf, strings):
    part = dict(fields(buf))
    if 2 not in part or 8 not in part:
        return None
    tags = {}
    for k, v in zip(packed(part[2]), packed(part[3])):
        key = strings[k].decode()
        if key in WAY_TAGS:
            tags[key] = strings[v].decode()
    if "highway" not in tags:
        return None
    return part[1], tags, list(deltas(part[8]))


def read_route(buf, strings):
    """A bus, trolleybus or metro route: its tags, and its ways and stops in order."""
    part = dict(fields(buf))
    if 2 not in part or 9 not in part:
        return {}
    tags = {strings[k].decode(): strings[v].decode() for k, v in zip(packed(part[2]), packed(part[3]))}
    if tags.get("type") != "route" or tags.get("route") not in ROUTES:
        return {}
    ways, stops = [], []
    for ref, kind, role in zip(deltas(part[9]), packed(part[10]), packed(part[8])):
        if kind == 1 and not strings[role].startswith(b"platform"):
            ways.append(ref)
        elif kind == 0:
            stops.append(ref)
    return {part[1]: {"tags": tags, "ways": ways, "stops": stops}}


def main(source, target):
    start = time.time()
    jobs = [(source, at, size) for at, size in blobs(source)]
    nodes, ways, gates, stops, routes = {}, [], {}, {}, {}
    with ProcessPoolExecutor(6) as pool:
        for n, w, g, s, r in pool.map(read_block, jobs, chunksize=8):
            nodes.update(n)
            ways += w
            gates.update(g)
            stops.update(s)
            routes.update(r)
    # Streets that touch the box, cut to the part we have.
    kept, used = [], set()
    for id_, tags, refs in ways:
        run = []
        for r in [*refs, None]:
            if r in nodes:
                run.append(r)
                continue
            if len(run) > 1:
                kept.append({"id": id_, "tags": tags, "nodes": run})
                used.update(run)
            run = []
    ids = {w["id"] for w in kept}
    out = {
        "source": source.replace("\\", "/").rsplit("/", 1)[-1],
        "box": BOX,
        "nodes": {str(i): nodes[i] for i in sorted(used)},
        "gates": {str(i): g for i, g in sorted(gates.items()) if i in used},
        "ways": kept,
        "stops": {str(i): p for i, p in sorted(stops.items())},
        "routes": {str(i): r for i, r in sorted(routes.items()) if ids.intersection(r["ways"])},
    }
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(jobs)} bloques, {len(kept)} calles, {len(used)} puntos, {len(stops)} paradas, {len(out['routes'])} rutas, {time.time() - start:.0f} s")


if __name__ == "__main__":
    main(*sys.argv[1:])
