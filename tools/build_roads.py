"""Builds assets/data/roads_uio.json: Quito's main road network for the
traffic layer (estimated traffic when no live provider key is configured).

Input: an Overpass dump (out tags geom) of
    way["highway"~"^(motorway|trunk|primary|secondary|motorway_link|trunk_link)$"]
       (-0.40,-78.62,0.05,-78.32);
fetched from https://maps.mail.ru/osm/tools/overpass/api/interpreter.

Each way is simplified (Douglas-Peucker, 8 m), rounded to 5 decimals and
stored as a flat [lat, lng, lat, lng, ...] list with:
  n: index in `names` (-1 unnamed)
  k: class 0 trunk/motorway, 1 primary, 2 secondary, 3 link
  o: 1 when one-way
  w: congestion weight (0-1.3): road class x known hot corridor

Data (c) OpenStreetMap contributors, ODbL.

Usage: python -I tools/build_roads.py <roads_overpass.json>
"""
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEST = HERE.parent.parent / "assets" / "data" / "roads_uio.json"

CLASS = {"motorway": 0, "trunk": 0, "primary": 1, "secondary": 2,
         "motorway_link": 3, "trunk_link": 3}
BASE = {0: 1.0, 1: 0.85, 2: 0.62, 3: 0.7}

# Corridors that saturate first at rush hour (Secretaría de Movilidad /
# press coverage 2025-2026). Matched as substrings of the OSM name.
HOT = ["Simón Bolívar", "Mariscal Sucre", "10 de Agosto", "6 de Diciembre",
       "América", "Eloy Alfaro", "Shyris", "Río Amazonas", "Maldonado",
       "Napo", "Rumiñahui", "Interoceánica", "Ruta Viva", "Galo Plaza",
       "de la Prensa", "Naciones Unidas", "Patria", "12 de Octubre",
       "Oswaldo Guayasamín", "Córdova Galarza", "Panamericana Norte",
       "Morán Valverde", "Hugo Ortiz", "De los Granados", "Gaspar de Villarroel",
       "Mariana de Jesús", "Pichincha", "Colón"]


def _xy(p, lat0):
    k = math.cos(math.radians(lat0))
    return (p[1] * 111320 * k, p[0] * 110540)


def simplify(pts, tol=8.0):
    if len(pts) < 3:
        return pts
    lat0 = pts[0][0]
    xy = [_xy(p, lat0) for p in pts]
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = xy[a]
        bx, by = xy[b]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1e-9
        best, idx = 0.0, -1
        for i in range(a + 1, b):
            px, py = xy[i]
            d = abs(dy * px - dx * py + bx * ay - by * ax) / L
            if d > best:
                best, idx = d, i
        if best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def main(src):
    data = json.loads(pathlib.Path(src).read_text(encoding="utf-8"))
    names, idx, roads = [], {}, []
    for e in data["elements"]:
        t = e.get("tags", {})
        k = CLASS.get(t.get("highway"))
        g = e.get("geometry")
        if k is None or not g or len(g) < 2:
            continue
        pts = simplify([(n["lat"], n["lon"]) for n in g])
        name = t.get("name") or t.get("ref") or ""
        n = -1
        if name:
            n = idx.setdefault(name, len(names))
            if n == len(names):
                names.append(name)
        hot = any(h.lower() in name.lower() for h in HOT)
        w = round(BASE[k] * (1.25 if hot else 1.0), 2)
        flat = []
        for la, lo in pts:
            flat += [round(la, 5), round(lo, 5)]
        roads.append({"n": n, "k": k, "o": 1 if t.get("oneway") == "yes" else 0,
                      "w": w, "p": flat})
    out = {
        "version": data.get("osm3s", {}).get("timestamp_osm_base", "")[:10],
        "attribution": "© colaboradores de OpenStreetMap (ODbL)",
        "names": names,
        "roads": roads,
    }
    DEST.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    print(len(roads), "ways,", sum(len(r["p"]) // 2 for r in roads), "points ->",
          DEST, "%.0f KB" % (DEST.stat().st_size / 1024))


if __name__ == "__main__":
    main(sys.argv[1])
