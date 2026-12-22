"""Selects one OSM relation per private bus route (operator + route number).

Input: an Overpass dump of `rel["route"="bus"](bbox); out tags;` over Quito.
Output: tools/osm_routes.json, the list mkmeta.py turns into lines.

Municipal systems (Trole, Ecovía, Central Norte feeders) are curated by hand
in mkmeta.py, so they are skipped here.

With an <osm_dir> of full relation dumps (f<id>.json), each route keeps the
direction whose geometry is most complete: OSM often has one direction
mapped and the other half-done. The preferred direction below wins when it
is at least 70 % as long as the best one. Routes under 3 km are dropped.

Usage: python -I tools/select_osm_routes.py <osm_bus_tags.json> [osm_dir]
"""
import json
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SKIP = {"TROLEBUS", "CENTRAL NORTE", "AN", "MV", "Q", "ECOVIA"}

# Direction riders use most (outer neighbourhood -> centre) when we know it.
PREFER = {
    ("ALBORADA", 22): 6426000,  # Comité del Pueblo -> La Marín (pasa cerca de la EPN)
    ("GUADALAJARA", 9): 6425381,  # Pueblo Blanco -> Parlamento (Asamblea)
    ("CATAR", 113): 6423664,  # Marín -> Carcelén (6423480 is incomplete, 4.9 km)
    ("CATAR", 61): 6422901,
    ("QUITENO LIBRE", 119): 6422605,
}


def way_km(osm_dir, rid):
    """Length of the route ways of relation `rid` (km), 0 if not downloaded."""
    fp = pathlib.Path(osm_dir) / ("f%d.json" % rid)
    if not fp.exists():
        return 0.0
    d = json.loads(fp.read_text(encoding="utf-8"))
    nodes = {e["id"]: e for e in d["elements"] if e["type"] == "node"}
    ways = {e["id"]: e for e in d["elements"] if e["type"] == "way"}
    rel = next(e for e in d["elements"] if e["type"] == "relation" and e["id"] == rid)
    total = 0.0
    for m in rel["members"]:
        if m["type"] != "way" or m["role"].startswith("platform") or m["ref"] not in ways:
            continue
        ns = [nodes[n] for n in ways[m["ref"]]["nodes"] if n in nodes]
        for a, b in zip(ns, ns[1:]):
            k = math.cos(math.radians(a["lat"]))
            total += math.hypot(a["lat"] - b["lat"], (a["lon"] - b["lon"]) * k) * 111.32
    return total


def main(path, osm_dir=None):
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    groups = {}
    for e in data["elements"]:
        t = e.get("tags", {})
        m = re.match(r"^([A-ZÑÁÉÍÓÚ .]+?)[- ]+Q?0*(\d{1,3})\b", t.get("ref") or "")
        if not m:
            continue
        op = m.group(1).strip().replace("CALDERÓN", "CALDERON")
        if op in SKIP:
            continue
        groups.setdefault((op, int(m.group(2))), []).append(e)
    out = []
    for (op, num), rels in sorted(groups.items()):
        rels.sort(key=lambda e: e["id"])
        pick = next((e for e in rels if e["id"] == PREFER.get((op, num))), rels[0])
        km = None
        if osm_dir:
            kms = {e["id"]: way_km(osm_dir, e["id"]) for e in rels}
            best = max(rels, key=lambda e: kms[e["id"]])
            if kms[pick["id"]] < 0.7 * kms[best["id"]]:
                pick = best
            km = round(kms[pick["id"]], 1)
            if km < 3:
                print("drop %s %d: only %.1f km mapped" % (op, num, km))
                continue
        t = pick["tags"]
        name = re.sub(r"\s+0*%d$" % num, "", t.get("name", "")).strip()
        out.append({
            "rid": pick["id"], "operator": op, "num": num, "name": name,
            "from": t.get("from"), "to": t.get("to"),
            "allRelations": [e["id"] for e in rels], "wayKm": km,
        })
    dest = HERE / "osm_routes.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "routes ->", dest)


if __name__ == "__main__":
    main(*sys.argv[1:3])
