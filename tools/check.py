"""Checks data/transit_uio.json, the streets around its stops
(data/walk_uio.bin), the places people know (data/known_uio.json), the map
(data/map_uio.pmtiles) and its relief (data/relief_uio.pmtiles): fails if the
app could not use them.

    python -I tools/check.py [transit.json]

Prints what is odd but allowed: long stretches without stops.
"""
import collections
import gzip
import json
import math
import pathlib
import re
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import trust  # noqa: E402
from osm_map import WIDE  # noqa: E402
from osm_pbf import BOX as CUT  # noqa: E402
from tiles import WORLD, hilbert, project  # noqa: E402

DATA = pathlib.Path(__file__).resolve().parent.parent / "data" / "transit_uio.json"
MODES = {"metro", "trolebus", "ecovia", "corredor", "bus_urbano", "alimentador", "interparroquial"}
BOX = (-0.45, 0.10, -78.65, -78.20)  # Amaguaña to Calacalí, Lloa to El Quinche
KY, KX = 110574.0, 111320.0  # metres per degree at the equator
PLURAL = {"confirmada": "confirmadas", "respaldada": "respaldadas", "debil": "débiles"}
EDGE = 1500  # metres; a line this close to where the map was cut may go on past it


def xy(p):
    return p[1] * KX, p[0] * KY


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def off(p, pts):
    """Metres from a point to a line."""
    best = math.inf
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = dx * dx + dy * dy
        t = 0 if n == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))
        best = min(best, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy))
    return best


def to_edge(p):
    """Metres from [lat, lng] to where osm_pbf.py cuts the map."""
    s, w, n, e = CUT
    return min((p[0] - s) * KY, (n - p[0]) * KY, (p[1] - w) * KX, (e - p[1]) * KX)


def streets(raw, stops):
    """What is wrong with the streets file (format in build_walk.py)."""
    if raw[:5] != b"WALK\x04":
        return ["walk_uio.bin: no es un archivo de calles"]
    at = 5

    def number():
        nonlocal at
        v = shift = 0
        while True:
            b = raw[at]
            at += 1
            v |= (b & 127) << shift
            if b < 128:
                return v
            shift += 7

    def signed():
        v = number()
        return v >> 1 if v % 2 == 0 else -(v >> 1) - 1

    size = number()
    at += size  # the date
    nodes, edges, names = number(), number(), number()
    bad, lat, lng, high, cells = [], 0, 0, 0, collections.defaultdict(list)
    for _ in range(names):
        size = number()
        name = raw[at:at + size].decode()
        at += size
        if not name.strip() or name != name.strip():
            bad.append(f"walk_uio.bin: una calle se llama «{name}»")
    for _ in range(nodes):
        lat, lng, high = lat + signed(), lng + signed(), high + signed()
        cells[lat // 200, lng // 200].append((lat, lng))
        if not 5000 < high < 50000:  # decimetres above the sea
            bad.append(f"walk_uio.bin: altura {high / 10} m")
    a = 0
    for _ in range(edges):
        a += number()
        b = a + signed()
        if not (a < nodes and 0 <= b < nodes) or number() > 31 or number() > names:
            return bad + ["walk_uio.bin: un tramo no tiene sentido"]
        for _ in range(2 * number()):
            signed()
    marks = number()
    for _ in range(marks):
        size = number()
        words = raw[at:at + size].decode()
        at += size
        if not words.startswith(("el ", "la ", "los ", "las ", "Mi ")) or words != words.strip():
            bad.append(f"walk_uio.bin: nadie dice «junto a {words}»")
    a = 0
    corners = number()
    for _ in range(corners):
        a += number()
        if a >= nodes or number() >= marks:
            return bad + ["walk_uio.bin: una esquina con señas no tiene sentido"]
    if at != len(raw):
        bad.append(f"walk_uio.bin: sobran {len(raw) - at} bytes")
    for s in stops:  # a new stop needs the file built again
        y, x = round(s["lat"] * 1e5), round(s["lng"] * 1e5)
        if not any(math.hypot(p - y, q - x) < 200 for i in (-1, 0, 1) for j in (-1, 0, 1)
                   for p, q in cells.get((y // 200 + i, x // 200 + j), ())):
            bad.append(f"{s['id']}: sin calles cerca; repite build_walk.py")
    print(f"{nodes} esquinas, {edges} tramos, {names} nombres de calle y {marks} señas en {corners} esquinas")
    return bad


def sections(l):
    """What is wrong with the prices by section (format in section_fares.py)."""
    s, n = l["sections"], len(l["sections"]["points"])
    bad = []
    for way, ids, order in (("stops", "stopIds", 1), ("returnStops", "returnStopIds", -1)):
        if (way in s) != (ids in l):
            bad.append(f"{way} sin {ids}, o al revés")
        elif way in s:
            at = s[way]
            if len(at) != len(l[ids]):
                bad.append(f"{len(at)} {way} para {len(l[ids])} paradas; repite section_fares.py")
            if set(at) != set(range(n)) and way == "stops" or not set(at) <= set(range(n)):
                bad.append(f"{way} no usa sus {n} puntos")
            if at != sorted(at, reverse=order < 0):
                bad.append(f"{way} va y vuelve")
    for k in ("full", "reduced"):
        m = s[k]
        if len(m) != n or any(len(row) != n for row in m):
            bad.append(f"{k} no es de {n} por {n}")
            continue
        for i in range(n):
            for j in range(n):
                if m[i][j] != m[j][i]:
                    bad.append(f"{k}: {s['points'][i]} – {s['points'][j]} cambia según el sentido")
                if i < j and m[i][j] < max(m[i][j - 1], m[i + 1][j]):
                    bad.append(f"{k}: {s['points'][i]} – {s['points'][j]} cuesta menos que un tramo suyo")
    if not bad and not all(0.4 <= f <= 2.5 and 0.4 * f <= r <= f / 2 + 0.0051
                           for a, b in zip(s["full"], s["reduced"]) for f, r in zip(a, b)):
        bad.append("un precio fuera de rango")
    return [f"{l['id']}: tarifa por tramo: {b}" for b in bad]


def hours(l):
    """A day without service is null; a day with it opens and closes, and some day has it."""
    week = dict(l.get("schedule") or {})
    if week.pop("cityHolidays", True) is not True:
        return [f"{l['id']}: cityHolidays solo se escribe si es verdadero"]
    if set(week) != {"weekday", "saturday", "sunday"} or not any(week.values()):
        return [f"{l['id']}: horario a medias"]
    return [f"{l['id']}: horario de {day} {w}" for day, w in week.items() if w is not None and not (
        set(w) == {"start", "end"} and all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t) for t in w.values())
        and w["start"] != w["end"])]


def known(d, file, needed):
    """What is wrong with a list of places (format in build_known.py and
    build_sites.py, whose places may be on no street)."""
    bad, seen = [], set()
    for row in d["places"]:
        name, kind, lat, lng, fame, zone, *also = row
        if not (0 <= kind < len(d["kinds"]) and 0 <= fame <= 100):
            bad.append(f"{file}: {name}: tipo {kind}, fama {fame}")
        if not (BOX[0] < lat / 1e5 < BOX[1] and BOX[2] < lng / 1e5 < BOX[3]):
            bad.append(f"{file}: {name}: fuera de Quito")
        said = (name, *also) if zone == "" and file == "sites_uio.json" else (name, zone, *also)
        if not all(isinstance(x, str) and x.strip() for x in said):
            bad.append(f"{file}: {row}: texto vacío")
        if (name, lat, lng) in seen:
            bad.append(f"{file}: {name}: repetido")
        seen.add((name, lat, lng))
    missing = needed - {n for n, *_ in seen}
    if missing:
        bad.append(f"{file}: faltan {sorted(missing)}")
    print(f"{len(seen)} lugares en {file}")
    return bad


def archive(raw):
    """The tiles of a PMTiles file (see tiles.py), as {number: bytes}."""
    if raw[:8] != b"PMTiles\x03":
        raise ValueError("no es un mapa")
    root, size, _, _, _, _, data, length = struct.unpack_from("<8Q", raw, 8)
    if data + length != len(raw):
        raise ValueError("está cortado")
    buf, at = gzip.decompress(raw[root : root + size]), 0

    def number():
        nonlocal at
        v = shift = 0
        while True:
            b = buf[at]
            at += 1
            v |= (b & 127) << shift
            if b < 128:
                return v
            shift += 7

    n = number()
    ids, last = [], 0
    for _ in range(n):
        last += number()
        ids.append(last)
    runs = [number() for _ in range(n)]
    sizes = [number() for _ in range(n)]
    found, end = {}, 0
    for id_, run, long in zip(ids, runs, sizes):
        here = number()
        here = end if here == 0 else here - 1
        end = here + long
        found.update((id_ + i, raw[data + here : data + end]) for i in range(run))
    return found


def number_at(z, lat, lng):
    """The number of the tile of a zoom where a point is."""
    x, y = project(lng, lat)
    return hilbert(z, x >> WORLD - z, y >> WORLD - z)


def basemap(raw, stops):
    """What is wrong with the map: every stop has to have streets around it up
    close."""
    try:
        found = archive(raw)
    except ValueError as e:
        return [f"map_uio.pmtiles: {e}"]
    if raw[98:100] != b"\x02\x01":  # gzip, vector
        return ["map_uio.pmtiles: no son calles"]
    near = raw[101]  # the closest zoom
    bad, streets_in = [], {}
    for s in stops:
        tile = number_at(near, s["lat"], s["lng"])
        if tile not in streets_in:
            streets_in[tile] = tile in found and b"\x0etransportation" in gzip.decompress(found[tile])
        if not streets_in[tile]:
            bad.append(f"{s['id']}: el mapa no tiene calles ahí")
    return bad


def relief(raw, stops):
    """What is wrong with the relief: every stop has to have it up close, and
    from afar it goes on as far as the map does."""
    try:
        found = archive(raw)
    except ValueError as e:
        return [f"relief_uio.pmtiles: {e}"]
    if raw[98:100] != b"\x01\x02" or not all(t[:8] == b"\x89PNG\r\n\x1a\n" for t in found.values()):
        return ["relief_uio.pmtiles: no son imágenes PNG"]
    far, near = raw[100], raw[101]
    s, w, n, e = WIDE
    bad = [f"relief_uio.pmtiles: falta el borde {at}" for at in ((s, w), (s, e), (n, w), (n, e))
           if number_at(far, *at) not in found]
    return bad + [f"{p['id']}: no hay relieve ahí" for p in stops if number_at(near, p["lat"], p["lng"]) not in found]


def believed(line):
    """What is wrong with who backs a line (trust.py)."""
    t = line.get("trust")
    if not t:
        return ["nadie dice quién la respalda; corre trust.py"]
    bad, kinds = [], {w["kind"] for w in t["by"]}
    if t["level"] not in PLURAL:
        bad.append(f"nivel {t['level']}")
    if kinds - trust.WEIGHT.keys():
        bad.append(f"fuentes desconocidas {sorted(kinds - trust.WEIGHT.keys())}")
    if kinds <= {"pasajeros", "app"}:
        bad.append("solo la respaldan comentarios u otras apps: no puede estar en la red")
    if t["hours"] not in ("municipio", "operadora", "estimado"):
        bad.append(f"horario según {t['hours']}")
    if line["verified"] != (t["level"] == "confirmada"):
        bad.append("verified no dice lo mismo que trust")
    return bad


def main(path):
    d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    bad, gaps = [], {}
    stops = {s["id"]: s for s in d["stops"]}
    lines = {l["id"]: l for l in d["lines"]}
    if len(stops) != len(d["stops"]):
        bad.append("ids de parada repetidos")
    if len(lines) != len(d["lines"]):
        bad.append("ids de línea repetidos")
    for s in d["stops"]:
        if re.search(r"^[^\w¿¡(]|[^\w).\"°]$|[^\W\d_]{3,}\d", s["name"]):
            bad.append(f"{s['id']}: nombre raro, {s['name']!r}")

    served = collections.defaultdict(set)
    for l in d["lines"]:
        i = l["id"]
        if l["mode"] not in MODES:
            bad.append(f"{i}: modo {l['mode']}")
        for k in ("code", "name", "operator", "color", "popularName", "sign"):
            if not l.get(k):
                bad.append(f"{i}: falta {k}")
        if l["mode"] in ("bus_urbano", "interparroquial", "alimentador") and not l.get("badge"):
            bad.append(f"{i}: falta badge")
        if " – " not in l.get("sign", ""):
            bad.append(f"{i}: el letrero no dice de dónde a dónde va")
        if ("returnStopIds" in l) != ("returnShape" in l):
            bad.append(f"{i}: vuelta a medias")
        if l["oneWay"] and "returnShape" in l:
            bad.append(f"{i}: es de un solo sentido y tiene vuelta")
        bad += hours(l)
        bad += [f"{i}: {b}" for b in believed(l)]
        if "sections" in l:
            bad += sections(l)
        for ids, shape in (("stopIds", "shape"), ("returnStopIds", "returnShape")):
            if ids not in l:
                continue
            seq, pts = l[ids], [xy(p) for p in l.get(shape) or ()]
            missing = [s for s in seq if s not in stops]
            if missing:
                bad.append(f"{i}: {ids} usa paradas que no existen {missing[:3]}")
                continue
            if len(seq) < 2:
                bad.append(f"{i}: {ids} tiene {len(seq)} paradas")
            if any(a == b for a, b in zip(seq, seq[1:])):
                bad.append(f"{i}: {ids} repite una parada seguida")
            for s in seq:
                served[s].add(l["mode"])
            if not pts:
                bad.append(f"{i}: sin {shape}")
                continue
            here = [xy((stops[s]["lat"], stops[s]["lng"])) for s in seq]
            far = [(round(m), s) for m, s in ((off(p, pts), s) for p, s in zip(here, seq)) if m > 250]
            if far:
                bad.append(f"{i}: paradas lejos de {shape} {far[:3]}")
            edge = min(map(to_edge, l[shape]))
            if edge < EDGE:
                bad.append(f"{i}: {shape} llega a {edge:.0f} m del borde del mapa; amplía BOX en osm_pbf.py")
            jump = max(dist(a, b) for a, b in zip(pts, pts[1:]))
            if jump > 4000:  # Amazonas runs dead straight for 3.5 km
                bad.append(f"{i}: {shape} salta {jump:.0f} m")
            gap = max(dist(a, b) for a, b in zip(here, here[1:]))
            if gap > 3000 and l["mode"] != "interparroquial":
                gaps[i] = max(gap, gaps.get(i, 0))

    names = collections.Counter((l["mode"], l.get("badge") or l["code"]) for l in d["lines"])
    bad += [f"rótulo repetido {k}" for k, n in names.items() if n > 1]
    for s in d["stops"]:
        i = s["id"]
        if not (BOX[0] < s["lat"] < BOX[1] and BOX[2] < s["lng"] < BOX[3]):
            bad.append(f"{i}: fuera de Quito ({s['lat']}, {s['lng']})")
        if set(s["modes"]) != served[i]:
            bad.append(f"{i}: modos {s['modes']} y la sirven {sorted(served[i])}")
        if not s["name"].strip() or re.match(r"(?i)parada s/n|sin nombre", s["name"]):
            bad.append(f"{i}: sin nombre")
    for f in d["fares"]:
        if f["mode"] not in MODES:
            bad.append(f"tarifa de {f['mode']}")

    bad += streets(DATA.with_name("walk_uio.bin").read_bytes(), d["stops"])
    for file, needed in (
        ("known_uio.json", {"Quicentro Shopping", "Terminal Terrestre Quitumbe", "Aeropuerto de Quito", "Tumbaco"}),
        ("sites_uio.json", {"Administración Zonal Quitumbe", "Cuerpo de Bomberos - Comandancia General", "Colegio de Arquitectos del Ecuador"}),
    ):
        bad += known(json.loads(DATA.with_name(file).read_text(encoding="utf-8")), file, needed)
    bad += basemap(DATA.with_name("map_uio.pmtiles").read_bytes(), d["stops"])
    bad += relief(DATA.with_name("relief_uio.pmtiles").read_bytes(), d["stops"])

    count = collections.Counter(l["mode"] for l in d["lines"])
    back = sum("returnShape" in l for l in d["lines"])
    print(f"{len(lines)} líneas, {len(stops)} paradas, {back} líneas con ida y vuelta propias, "
          f"{sum(l.get('shapeInferred', False) for l in d['lines'])} con recorrido estimado, "
          f""
          + ", ".join(f"{n} {PLURAL[k]}" for k, n in collections.Counter(l["trust"]["level"] for l in d["lines"] if "trust" in l).most_common()))
    print(", ".join(f"{m} {n}" for m, n in count.most_common()))
    print(f"{sum('sections' in l for l in d['lines'])} líneas con tarifa por tramo")
    far = sorted(gaps, key=gaps.get, reverse=True)
    print(f"{len(far)} líneas con más de 3 km sin paradas: " + ", ".join(f"{i} {gaps[i] / 1000:.1f}" for i in far))
    for b in bad:
        print("  MAL:", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else DATA))
