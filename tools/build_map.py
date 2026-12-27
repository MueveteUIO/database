"""Builds data/map_uio.pmtiles: the map of Quito the app carries inside, so it
opens at once and works without signal.

Streets, ravines, woods, parks and buildings come from OpenStreetMap; the names
of neighbourhoods and landmarks, from data/known_uio.json, so the map says the
same as the search. The layers follow the OpenMapTiles schema as far as the app
draws them (https://openmaptiles.org/schema/), so its style also works with an
online map of that kind; what they add is listed in ADDED.

Zooms 8 to 14 (the app stretches the last one): the whole of the bus network
with every street and building, and around it, only as far as the screen sees
when it backs off, the main ones.

Data (c) OpenStreetMap contributors, ODbL.

Usage: python -I tools/build_map.py <ecuador.osm.pbf> <yyyy-mm-dd>
"""
import collections
import json
import math
import pathlib
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import osm_map  # noqa: E402
import tiles as mvt  # noqa: E402
from built_up import built_up  # noqa: E402
from osm_pbf import BOX  # noqa: E402
from streets import spell, street  # noqa: E402

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "map_uio.pmtiles"
LOW, HIGH = 8, 14

ADDED = """landuse class 'industrial' for any kind of works; poi class 'clinic', 'market',
'plaza', 'terminal', 'church', 'embassy' and 'viewpoint'; place class 'estate' (urbanización);
building 'landmark' for the ones people find their way by; landuse class 'city', the built-up
area, instead of the 'residential' land that is only drawn here and there"""

# Degrees around the network each zoom keeps: what a screen shows past the edge.
AROUND = {12: 0.10, 13: 0.06, 14: 0.03}

ROADS = {  # highway: (class, first zoom)
    "motorway": ("motorway", 8), "trunk": ("trunk", 8), "primary": ("primary", 9),
    "secondary": ("secondary", 11), "tertiary": ("tertiary", 11),
    "motorway_link": ("motorway", 12), "trunk_link": ("trunk", 12), "primary_link": ("primary", 12),
    "secondary_link": ("secondary", 13), "tertiary_link": ("tertiary", 13),
    "unclassified": ("minor", 13), "residential": ("minor", 13), "living_street": ("minor", 13), "road": ("minor", 13),
    "busway": ("busway", 13), "service": ("service", 14), "track": ("track", 14),
    "pedestrian": ("path", 14), "footway": ("path", 14), "path": ("path", 14), "steps": ("path", 14),
    "cycleway": ("path", 14), "bridleway": ("path", 14),
}
# Pavements and crossings are drawn as part of the street.
NOISE = {"sidewalk", "crossing", "traffic_island", "access_aisle", "link"}

# The streets that say where the city is, and the size of the cells they are
# counted in: 153 metres.
STREETS = {"primary", "secondary", "tertiary", "minor"}
CELL = 1 << mvt.WORLD - 18

LANDUSE = {
    "industrial": ("industrial", 12), "commercial": ("commercial", 12),
    "retail": ("commercial", 12), "cemetery": ("cemetery", 12), "military": ("military", 12), "quarry": ("quarry", 12),
}
GREEN = {
    "wood": "wood", "forest": "wood", "scrub": "scrub", "heath": "scrub", "grassland": "grass", "meadow": "grass",
    "grass": "grass", "village_green": "grass", "recreation_ground": "grass", "farmland": "farmland",
    "orchard": "farmland", "plant_nursery": "farmland", "wetland": "wetland", "bare_rock": "rock", "scree": "rock",
    "glacier": "ice", "sand": "sand",
}
CAMPUS = {"university": "university", "college": "college", "school": "school", "hospital": "hospital"}
LANDMARKS = {"hospital", "university", "marketplace", "bus_station", "theatre", "townhall", "place_of_worship"}

# kind in known_uio.json: (layer, class)
KNOWN = {
    "Ciudad": ("place", "city"), "Parroquia": ("place", "town"), "Sector": ("place", "suburb"),
    "Barrio": ("place", "quarter"), "Urbanización": ("place", "estate"),
    "Aeropuerto": ("poi", "airport"), "Centro comercial": ("poi", "mall"), "Centro de convenciones": ("poi", "attraction"),
    "Clínica": ("poi", "clinic"), "Colegio": ("poi", "school"), "Embajada": ("poi", "embassy"),
    "Estadio": ("poi", "stadium"), "Hospital": ("poi", "hospital"), "Iglesia": ("poi", "church"),
    "Instituto": ("poi", "school"), "Jardín botánico": ("poi", "park"), "Juzgado": ("poi", "town_hall"),
    "Lugar turístico": ("poi", "attraction"), "Mercado": ("poi", "market"), "Mirador": ("poi", "viewpoint"),
    "Monumento": ("poi", "attraction"), "Referencia": ("poi", "attraction"),
    "Museo": ("poi", "museum"), "Oficina pública": ("poi", "town_hall"), "Parque": ("poi", "park"),
    "Plaza": ("poi", "plaza"), "Reserva": ("poi", "park"), "Teatro": ("poi", "theatre"),
    "Teleférico": ("poi", "attraction"), "Terminal": ("poi", "terminal"), "Universidad": ("poi", "college"),
    "Zoológico": ("poi", "park"),
}


def written(name):
    """A name in letters the app's map typeface has, or nothing."""
    name = re.sub(r"\s+", " ", name.translate({0x201C: '"', 0x201D: '"', 0x2018: "'", 0x2019: "'", 0x2022: " "})).strip()
    return name if name and all(32 <= ord(c) < 384 or c in "–—" for c in name) else ""


def number(text):
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)", text or "")
    return float(m[1].replace(",", ".")) if m else 0


def height(tags):
    """Metres, or 0 when nobody has written it down."""
    h = number(tags.get("height")) or number(tags.get("building:levels")) * 3.2
    return round(h) if 0 < h < 250 else 0


def drawn(kind, tags):
    """(layer, first zoom, tags) for each way a feature is drawn."""
    road = tags.get("highway")
    if road in ROADS and kind == "line":
        if tags.get("footway") in NOISE or tags.get("service") == "parking_aisle" or tags.get("indoor") == "yes":
            return
        class_, zoom = ROADS[road]
        out = [("class", class_)]
        if class_ == "path":
            out.append(("subclass", road))
        if tags.get("tunnel", "no") not in ("no", "culvert"):
            out.append(("brunnel", "tunnel"))
        elif tags.get("bridge", "no") != "no":
            out.append(("brunnel", "bridge"))
        yield "transportation", zoom, tuple(out)
        name = written(spell(street(tags.get("name", ""))))
        if name and not road.endswith("_link") and class_ != "track":
            yield "transportation_name", max(zoom, 12), (("class", class_), ("name", name))
        return
    if "building" in tags and tags["building"] != "no" and kind == "area":
        out = []
        if h := height(tags):
            out.append(("render_height", h))
        if LANDMARKS & {tags.get("amenity"), tags["building"]} or tags.get("shop") == "mall" \
                or tags.get("tourism") == "museum" or tags.get("leisure") == "stadium" or tags.get("aeroway") == "terminal" \
                or tags.get("public_transport") == "station":
            out.append(("landmark", 1))
        yield "building", 14, tuple(out)
        # A stadium or a campus can be one big building: it is that too.
    water = tags.get("waterway")
    if kind == "line":
        if water in ("river", "canal"):
            yield "waterway", 9 if water == "river" else 13, (("class", water),)
            if name := written(tags.get("name", "")):
                yield "water_name", 12, (("class", water), ("name", name))
        elif water in ("stream", "ditch", "drain") and tags.get("tunnel", "no") == "no":
            yield "waterway", 13, (("class", "stream"),)
        elif tags.get("aeroway") in ("runway", "taxiway"):
            yield "aeroway", 10 if tags["aeroway"] == "runway" else 13, (("class", tags["aeroway"]),)
        return
    if kind != "area":
        return
    nature, use, leisure = tags.get("natural"), tags.get("landuse"), tags.get("leisure")
    if nature == "water" or water == "riverbank" or use in ("reservoir", "basin"):
        yield "water", 8, (("class", "lake"),)
    elif leisure in ("park", "garden", "nature_reserve", "golf_course"):
        yield "park", 10, (("class", "park"),)
    elif leisure in ("pitch", "track"):
        yield "landuse", 14, (("class", "pitch"),)
    elif leisure in ("stadium", "sports_centre"):
        yield "landuse", 13, (("class", "stadium"),)
    elif tags.get("amenity") in CAMPUS:
        yield "landuse", 12, (("class", CAMPUS[tags["amenity"]]),)
    elif nature in GREEN or use in GREEN:
        yield "landcover", 9, (("class", GREEN.get(nature) or GREEN[use]),)
    elif use in LANDUSE:
        yield "landuse", LANDUSE[use][1], (("class", LANDUSE[use][0]),)
    elif tags.get("aeroway") in ("apron", "aerodrome"):
        yield "aeroway", 11, (("class", tags["aeroway"]),)
    elif road in ("pedestrian", "footway") or tags.get("place") == "square":
        yield "landuse", 14, (("class", "plaza"),)


def names(source):
    """Neighbourhoods, landmarks and peaks: (layer, first zoom, tags, place)."""
    known = json.loads((DATA / "known_uio.json").read_text(encoding="utf-8"))
    towns = collections.defaultdict(list)
    for name, kind, lat, lon, score, *_ in sorted(known["places"], key=lambda p: -p[4]):
        layer, class_ = KNOWN[known["kinds"][kind][0]]
        text = written(name)
        if not text:
            continue
        rank = 100 - score
        if layer == "place":
            # A town, its parish and its centre are three places with one name.
            if any(math.dist((lat, lon), at) < 8000 for at in towns[text]):
                continue
            towns[text].append((lat, lon))
            zoom = {"city": 8, "town": 9, "suburb": 10, "quarter": 12, "estate": 14}[class_]
        else:
            zoom = 12 if rank <= 12 else 13 if rank <= 25 else 14
        yield layer, zoom, (("class", class_), ("name", text), ("rank", rank)), mvt.project(lon / 1e5, lat / 1e5)
    peaks = []
    for kind, tags, at in source:
        if kind == "point" and tags.get("natural") in ("peak", "volcano") and (text := written(tags.get("name", ""))):
            # Not the second hump of a mountain, nor a quarry in capitals.
            if not text[-1].isdigit() and not text.isupper():
                peaks.append((round(number(tags.get("ele"))), text, at))
    seen = []
    for ele, text, at in sorted(peaks, key=lambda p: (-p[0], p[1], p[2])):
        # Drawn twice, a hill keeps its highest point.
        if any(text == t and math.dist(at, a) < 0.03 for t, a in seen):
            continue
        seen.append((text, at))
        out = [("name", text), ("rank", max(1, (6000 - ele) // 100))] + ([("ele", ele)] if ele else [])
        yield "mountain_peak", 9 if ele >= 4000 else 11, tuple(out), mvt.project(*at)


def features(source):
    """Everything there is to draw: (layer, first zoom, kind, tags, shape)."""
    lines = collections.defaultdict(list)
    for kind, tags, shape in source:
        if kind == "point":
            continue
        for layer, zoom, out in drawn(kind, tags):
            if kind == "line":
                lines[layer, zoom, out].append([mvt.project(*p) for p in shape])
            else:
                yield layer, zoom, mvt.AREA, out, [[mvt.project(*p) for p in ring] for ring in shape]
    for (layer, zoom, out), parts in sorted(lines.items()):
        for line in mvt.join(parts):
            yield layer, zoom, mvt.LINE, out, [line]
    streets = [line for (layer, _, out), parts in lines.items()
               if layer == "transportation" and dict(out)["class"] in STREETS and ("brunnel", "tunnel") not in out
               for line in parts]
    for town in built_up(streets, CELL):
        yield "landuse", 8, mvt.AREA, (("class", "city"),), town
    for layer, zoom, out, at in names(source):
        yield layer, zoom, mvt.POINT, out, [at]


def bounds(z):
    """First and last tile of a zoom: (x0, y0, x1, y1)."""
    s, w, n, e = osm_map.WIDE
    if z in AROUND:
        s, w, n, e = BOX[0] - AROUND[z], BOX[1] - AROUND[z], BOX[2] + AROUND[z], BOX[3] + AROUND[z]
    x0, y0 = mvt.project(w, n)
    x1, y1 = mvt.project(e, s)
    k = mvt.WORLD - z
    return x0 >> k, y0 >> k, x1 >> k, y1 >> k


def strip(job):
    """The tiles of some columns of a zoom."""
    z, first, last, items = job
    k = mvt.WORLD - z
    unit = k - mvt.EXTENT
    _, top, _, bottom = bounds(z)
    pad = mvt.EDGE << unit
    # Half a pixel, and nothing smaller than one: the eye does not miss it.
    slack = (1.5 if z == HIGH else 4) * (1 << unit)
    small = 0 if z == HIGH else (24 << unit) ** 2
    found = collections.defaultdict(lambda: collections.defaultdict(list))
    for layer, kind, tags, shape in items:
        if kind == mvt.POINT:
            (x, y), = shape
            tx, ty = x >> k, y >> k
            if first <= tx <= last and top <= ty <= bottom:
                at = (x - (tx << k)) >> unit, (y - (ty << k)) >> unit
                found[tx, ty][layer].append((kind, mvt.encode(kind, [at]), tags))
            continue
        if kind == mvt.AREA:
            if small and abs(mvt.area2(shape[0])) < small:
                continue
            fine = slack * 0.5 if layer == "building" else slack
            shape = [r for ring in shape if (r := mvt.simplify_ring(ring, fine))]
            if not shape:
                continue
        else:
            shape = [mvt.simplify(shape[0], slack)]
        xs, ys = [p[0] for p in shape[0]], [p[1] for p in shape[0]]
        for tx in range(max(first, (min(xs) - pad) >> k), min(last, (max(xs) + pad) >> k) + 1):
            for ty in range(max(top, (min(ys) - pad) >> k), min(bottom, (max(ys) + pad) >> k) + 1):
                x0, y0 = tx << k, ty << k
                box = x0 - pad, y0 - pad, x0 + (1 << k) + pad, y0 + (1 << k) + pad
                if kind == mvt.AREA:
                    parts = [mvt.clip_ring(ring, *box) for ring in shape]
                    if not parts[0]:
                        continue
                    parts = [p for p in parts if p]
                else:
                    parts = mvt.clip_line(shape[0], *box)
                parts = [[(round((x - x0) / (1 << unit)), round((y - y0) / (1 << unit))) for x, y in p] for p in parts]
                if cmds := mvt.encode(kind, parts):
                    found[tx, ty][layer].append((kind, cmds, tags))
    return {(z, *at): (mvt.tile(layers), {n: sum(len(c) for _, c, _ in f) for n, f in layers.items()})
            for at, layers in found.items()}


def jobs(everything):
    """The work, in pieces of about the same size."""
    for z in range(HIGH, LOW - 1, -1):
        k = mvt.WORLD - z
        x0, _, x1, _ = bounds(z)
        columns = collections.defaultdict(list)
        wide = 2 if z == HIGH else 4
        for layer, zoom, kind, tags, shape in everything:
            if zoom > z or layer == "building" and z < HIGH:
                continue
            xs = [shape[0][0]] if kind == mvt.POINT else [p[0] for p in shape[0]]
            for c in range(max(0, ((min(xs) - (mvt.EDGE << k - 12) >> k) - x0) // wide),
                           min(x1 - x0, (max(xs) + (mvt.EDGE << k - 12) >> k) - x0) // wide + 1):
                columns[c].append((layer, kind, tags, shape))
        for c, items in sorted(columns.items()):
            yield z, x0 + c * wide, min(x1, x0 + c * wide + wide - 1), items


def main(source, date):
    start = time.time()
    everything = list(features(list(osm_map.read(source))))
    print(f"{len(everything)} elementos, {time.time() - start:.0f} s")
    tiles, sizes = {}, collections.Counter()
    with ProcessPoolExecutor(6) as pool:
        for part in pool.map(strip, jobs(everything)):
            for at, (raw, size) in part.items():
                tiles[at] = raw
                sizes.update(size)
    layers = sorted({f[0] for f in everything})
    size = mvt.write(OUT, tiles, osm_map.WIDE, {
        "name": "MuéveteUIO", "version": date, "attribution": "© OpenStreetMap contributors",
        "description": "Quito and its valleys", "type": "baselayer", "format": "pbf",
        "vector_layers": [{"id": n, "fields": {}, "minzoom": LOW, "maxzoom": HIGH} for n in layers],
    })
    for name, n in sizes.most_common():
        print(f"  {name:20} {n / 1e6:6.2f} MB")
    print(f"{len(tiles)} cuadros, {size / 1e6:.1f} MB, {time.time() - start:.0f} s")


if __name__ == "__main__":
    main(*sys.argv[1:])
