"""Gives every stop a name a rider can find.

151 stops have no name in OpenStreetMap and a few carry one that says nothing
("NA", "Bus", "R14"). In Quito a stop without a name is its corner, so this
script reads the street the bus runs on and the nearest cross street: "Av.
Mariscal Sucre y Machala". Names that exist are kept, tidied: capitals,
accents, "Y" -> "y", and the marks mappers add to tell directions apart.

On a long road many corners would read the same. The ones we named then say what
is next to them: "Antisana, cerca de Escuela San Juan", or the neighbourhood.

Ids never change. Idempotent.

Usage: python -I tools/name_stops.py <streets.json> [--write]
"""
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # -I drops it
import streets as st  # noqa: E402

# Names no rule gets right: what riders call the place.
CALLED = {
    "corr_parada": "La Ofelia", "ali_parada": "La Ofelia", "corr_parada_2": "Seminario Mayor", "ali_aki": "Akí",
    "inter_aki": "Akí", "inter_aki_2": "Akí", "inter_espe_2": "ESPE", "inter_espe_3": "ESPE", "inter_la_y_2": "La Y",
    "bus_parada_cci": "CCI", "bus_q10_cotocollao": "Cotocollao", "bus_r3_setramas": "Setramas",
    "inter_oyacoto_sector_1_integrado_trole_termina": "Oyacoto Sector 1", "inter_2km_ofelia": "La Ofelia",
    "bus_issac_barrero": "Isaac Barrera", "inter_lizardo_berrera": "Lizardo Becerra", "bus_amuru_nan_trole": "Amaru Ñan",
    "trole_terminal_terrestre_quitumbe": "Quitumbe", "trole_ecovia_el_recreo": "El Recreo",
    "eco_sur_el_recreo": "El Recreo", "eco_sur_guamani": "Guamaní", "eco_de_las_universidades": "Las Universidades",
    "inter_neptal_y_godoy": "Neptaly Godoy", "inter_colegio_san_vicente_paul": "Colegio San Vicente de Paúl",
    # 1,7 km past the monument: who got off here would have missed it.
    "ali_mitad_del_mundo": "Rumicucho", "inter_carapungo": "Calle Carapungo",
    "ali_av_simon_bolivar_san_antonio_de_pichinch_2": "Av. Simón Bolívar, cerca de las Grosellas",
    "ali_av_simon_bolivar_san_antonio_de_pichinch_3": "Av. Simón Bolívar, cerca de las Grosellas",
}

AREAS = {"Barrio", "Sector", "Urbanización"}
# What is still there in ten years, and big enough to see from a bus.
SIGHTS = {"Balneario", "Bomberos", "Cancha", "Casa comunal", "Cementerio", "Centro comercial",
          "Colegio", "Coliseo", "Estadio", "Gasolinera", "Hacienda", "Hospital", "Iglesia", "Instituto", "Mercado", "Mirador",
          "Monumento", "Museo", "Parque", "Plaza", "Policía", "Recinto militar", "Terminal", "Universidad"}

NAMELESS = re.compile(
    r"^(parada s/n.*|la joya - cutuglagua - .*|parada|no hay parada|na|bus|bus r?\d+|r?\d+|e8g|sn\d*|sin nombre( \d+)?|parada final|final|terminal|parada \d+|parada buses|parada de bus|parada sin nombre|parque de xxx"
    r"|parada cerca de .*|para de bus .*|trole bus stop|encador ?\d|q17 alimentador .*|\d+ km .*)$", re.I)
MAIN = {"trunk", "primary", "secondary"}


def tidy(name):
    name = name.split(";")[0].strip()
    name = re.sub(r",? \(?sentido .*$", "", name, flags=re.I)
    name = re.sub(r"^Estación (.+) Metro de Quito$", r"Metro \1", name)
    name = re.sub(r"[ /]+$", "", name)
    name = re.sub(r"[ -]+(s-n|n-s|e-[o0]|o-e)$", "", name, flags=re.I)
    name = re.sub(r"^parada,? ?(de )?(auto)?(bus(es)?|bús)?,? +(?=\S{1,3} \S|\S{4})", "", name, flags=re.I)
    name = re.sub(r"(?<=\D)(\d)$", r" \1", name) if re.match(r"^puente\d$", name, re.I) else name
    # "La Y" is a place; " Y " between two streets is just a conjunction.
    name = re.sub(r"(?<!\bLa) Y (?=\S)", " y ", name)
    # Corners written with a dash: "12 de octubre - Cordero".
    name = re.sub(r"^avda\. ", "Av. ", name, flags=re.I)
    corner = re.match(r"^((?:av\. américa|republica|\d+ de \w+|patria|universitaria|naciones unidas|juan león mera)) ?- ?(.+)$", name, re.I)
    if corner:
        name = f"{corner[1]} y {corner[2]}"
    if " y " in name:
        name = re.sub(r"(?<! y)(?<! No) \(?\d\)?$", "", name)
    name = re.sub(r"\bE (?=I|Hi)", "e ", name)
    name = re.sub(r"\s*-\s+", " - ", name)
    return st.title(name)


def heading(a, b):
    return math.atan2(b[1] - a[1], b[0] - a[0])


class Corners:
    def __init__(self, path, data):
        self.pos, ways, _ = st.load(path)
        self.named = st.Segments()
        self.at = {}  # node -> [(key, name, class)]
        self.nodes = {}  # street key -> nodes
        for w in ways:
            t = w["tags"]
            if t["highway"] not in st.DRIVABLE and t["highway"] not in ("pedestrian", "steps") or "name" not in t:
                continue
            if t["name"].lower() == "camino existente":
                continue
            k = st.key(t["name"])
            for n in w["nodes"]:
                self.at.setdefault(n, []).append((k, t["name"], t["highway"]))
                self.nodes.setdefault(k, set()).add(n)
            if t["highway"] in st.DRIVABLE:
                for a, b in zip(w["nodes"], w["nodes"][1:]):
                    self.named.add(self.pos[a], self.pos[b], w)
        self.places = []  # (position, name, whether it is an area)
        for file in ("known_uio.json", "sites_uio.json"):
            known = json.loads((st.DATA.parent / file).read_text(encoding="utf-8"))
            for name, kind, lat, lng, *_ in known["places"]:
                kind = known["kinds"][kind][0]
                if kind in AREAS | SIGHTS:
                    self.places.append((st.xy((lat / 1e5, lng / 1e5)), name, kind in AREAS))
        self.routes = {}
        for line in data["lines"]:
            if line.get("shapeInferred"):
                continue
            for ids, shape in (("stopIds", "shape"), ("returnStopIds", "returnShape")):
                pts = [st.xy(p) for p in line.get(shape) or ()]
                for s in line.get(ids, ()) if pts else ():
                    self.routes.setdefault(s, []).append(pts)

    def name(self, stop):
        """'Street y cross street' for a stop."""
        here = st.xy((stop["lat"], stop["lng"]))
        # Where the bus passes, and which way: more telling than the pin.
        ref, course = here, None
        passes = [(*st.project(here, a, b), a, b) for pts in self.routes.get(stop["id"], ()) for a, b in zip(pts, pts[1:])]
        if passes:
            d, _, q, a, b = min(passes, key=lambda h: h[0])
            if d < 70:
                ref, course = q, heading(a, b)
        best = None
        for d, _, _, a, b, w in self.named.near(ref, 130):
            turn = 0 if course is None else abs(math.sin(heading(a, b) - course))
            cost = d + 45 * turn + (25 if st.is_code(w["tags"]["name"]) else 0)
            if best is None or cost < best[0]:
                best = cost, w["tags"]["name"]
        if best is None:
            return self.village(stop, ref)
        main, k = best[1], st.key(best[1])
        cross = None
        for n in self.nodes[k]:
            d = st.dist(self.pos[n], ref)
            if d > 280:
                continue
            for k2, name2, kind in self.at[n]:
                if k2 == k or name2 == main:
                    continue
                cost = d + (70 if st.is_code(name2) else 0) - (25 if kind in MAIN else 0) + (30 if kind == "steps" else 0)
                if cross is None or cost < cross[0]:
                    cross = cost, name2
        if cross is None and st.is_code(main):
            return self.village(stop, ref)
        if cross is None:
            parish = re.sub(r" \(.*", "", stop.get("parish") or "")
            return ", ".join(filter(None, [st.street(main), parish]))
        a, b = st.street(main), st.street(cross[1])
        return st.title(f"{a} {'e' if re.match(r'^(i|hi)[^aeo]', b, re.I) else 'y'} {b}")

    def beside(self, stop):
        """The same corner told by what is next to it, best first."""
        here = st.xy((stop["lat"], stop["lng"]))
        street = re.split(r" [ye] |, ", stop["name"])[0]
        near = sorted((st.dist(here, at) * (1 if area else 1.5), name, area) for at, name, area in self.places
                      if st.dist(here, at) < 500 and len(name) < 34)
        for _, name, area in near:
            if st.key(name) != st.key(street):
                yield f"{street}, {name}" if area else f"{street}, cerca de {name}"
        for d, *_, w in self.named.near(here, 500):
            if not st.is_code(w["tags"]["name"]) and st.key(w["tags"]["name"]) != st.key(street):
                other = re.sub(r"^de (?=las? |los )", "", st.street(w["tags"]["name"]), flags=re.I)
                yield f"{street}, cerca de {other}"

    def village(self, stop, ref):
        """Where the streets have no name: the closest one that has."""
        parish = re.sub(r" \(.*", "", stop.get("parish") or "")
        far = (h[-1]["tags"]["name"] for h in self.named.near(ref, 700))
        far = next((n for n in far if not st.is_code(n)), None)
        return f"{parish}, cerca de {st.street(far)}" if far else parish


def tell_apart(corners, stops):
    """Two corners 150 m apart or more do not share a name if we gave it."""
    taken = {}
    for s in stops:
        taken.setdefault(s["name"], []).append(st.xy((s["lat"], s["lng"])))
    told = 0
    for s in stops:
        here = st.xy((s["lat"], s["lng"]))
        free = lambda name: all(st.dist(here, o) < 150 for o in taken.get(name, ()))
        if free(s["name"]) or not s.get("approx") and corners.name(s) != s["name"]:
            continue
        new = next(filter(free, corners.beside(s)), None)
        if new:
            taken[s["name"]].remove(here)
            taken.setdefault(new, []).append(here)
            s["name"] = new
            told += 1
    return told


def main(path, write):
    data = json.loads(st.DATA.read_text(encoding="utf-8"))
    corners = Corners(path, data)
    named = tidied = 0
    for s in data["stops"]:
        new = old = s["name"]
        if s["id"] in CALLED:
            new = CALLED[s["id"]]
        elif NAMELESS.match(old):
            new = corners.name(s)
            named += 1
        elif ", cerca de " not in old:  # ours already, with its capitals
            new = tidy(old)
            tidied += new != old
        if new != old:
            print(f"{s['id']:34} {old:45} {new}")
        s["name"] = new
    told = tell_apart(corners, data["stops"])
    print(f"\n{named} con esquina, {tidied} corregidas, {told} repetidas con una seña")
    if write:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        st.DATA.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
