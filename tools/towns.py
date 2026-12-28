"""The town a place is in, when it is not in the city of Quito.

"Av. de los Shyris" is in Quito and also in Sangolquí, 20 km away. Outside the
city, an address without its town sends people to the wrong end of the valley.

The boundaries of the parishes come from OpenStreetMap (ODbL). They are read
once, next to the street network, and build_places.py and build_sites.py find
them there:

    python -I tools/towns.py <ecuador.osm.pbf> <parroquias.json>
"""
import json
import pathlib
import re
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osm_named import outlines  # noqa: E402
from osm_pbf import BOX  # noqa: E402

FILE = "parroquias.json"

# The boundary's name on the map -> how people say it. The order matters: the
# canton of Rumiñahui has Cotogchoa inside, and the rest of it is Sangolquí.
TOWNS = {
    "Alangasi": "Alangasí", "Amaguaña": "Amaguaña", "Atahualpa (Babaspamba)": "Atahualpa", "Ascázubi": "Ascázubi",
    "Calacali": "Calacalí", "Calderon": "Calderón", "Chavezpamba": "Chavezpamba", "Checa - Chilpa": "Checa",
    "Conocoto": "Conocoto", "Cotogchoa": "Cotogchoa", "Cumbaya": "Cumbayá", "Cutuglagua": "Cutuglagua",
    "El Quinche": "El Quinche", "Guangopolo": "Guangopolo", "Guayllabamba": "Guayllabamba", "La Merced": "La Merced",
    "Llano Chico": "Llano Chico", "Lloa": "Lloa", "Malchingui": "Malchinguí", "Nayon": "Nayón", "Nono": "Nono",
    "Perucho": "Perucho", "Pifo": "Pifo", "Pintag": "Píntag", "Pomasqui": "Pomasqui", "Puellaro": "Puéllaro",
    "Puembo": "Puembo", "San Antonio": "San Antonio de Pichincha", "San Antonio de Pichincha": "San Antonio de Pichincha",
    "San José de Minas": "San José de Minas", "Tababela": "Tababela", "Tambillo": "Tambillo", "Tumbaco": "Tumbaco",
    "Uyumbicho": "Uyumbicho", "Yaruqui": "Yaruquí", "Yaruquí": "Yaruquí", "Zambiza": "Zámbiza", "Zámbiza": "Zámbiza",
    "Sangolqui": "Sangolquí",
}


def is_town(t):
    level = "6" if t.get("name") == "Sangolqui" else "8"
    return t.get("boundary") == "administrative" and t.get("admin_level") == level and t.get("name") in TOWNS


def inside(sides, lat, lng):
    """Whether a point is inside the sides of a shape, given in any order.

    >>> square = [(0, 0, 0, 2), (2, 2, 2, 0), (0, 2, 2, 2), (2, 0, 0, 0)]
    >>> inside(square, 1, 1), inside(square, 1, 3), inside(square, -1, 1)
    (True, False, False)
    """
    hit = False
    for a, b, c, d in sides:
        if (a > lat) != (c > lat) and lng < b + (lat - a) / (c - a) * (d - b):
            hit = not hit
    return hit


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))


_PLAIN = {plain(t) for t in TOWNS.values()}


def names_a_town(address):
    """Whether one of its parts is a town, whichever. Alone it may be a street.

    >>> names_a_town('Interoceánica E28c, Tumbaco'), names_a_town('Conocoto, calle Simón Bolívar 386')
    (True, True)
    >>> names_a_town('Abdón Calderón y Espejo'), names_a_town('Atahualpa')
    (False, False)
    """
    parts = [plain(x).strip() for x in re.split(r"[,.()]| - ", address)]
    return len(parts) > 1 and any(p in _PLAIN for p in parts)


class Towns:
    def __init__(self, network):
        """[network]: the street network; the boundaries are next to it."""
        self.shapes = []
        for name, lines in json.loads(pathlib.Path(network).with_name(FILE).read_text(encoding="utf-8")):
            sides = [(*a, *b) for line in lines for a, b in zip(line, line[1:])]
            lats, lngs = [s[0] for s in sides], [s[1] for s in sides]
            self.shapes.append((name, (min(lats), max(lats), min(lngs), max(lngs)), sides))

    def of(self, lat, lng):
        """'Sangolquí', or '' in the city and where nobody has drawn a boundary."""
        for name, (s, n, w, e), sides in self.shapes:
            if s <= lat <= n and w <= lng <= e and inside(sides, lat, lng):
                return name
        return ""

    def address(self, address, lat, lng, *said):
        """The address with its town at the end, unless it names one already or [said] does."""
        town = self.of(lat, lng)
        if not town or names_a_town(address) or any(plain(town) in plain(s) for s in (address, *said)):
            return address
        return f"{address}, {town}" if address else town


def main(source, target):
    found = {}
    for t, lines in outlines(source, is_town):
        lines = [[(round(a, 5), round(b, 5)) for a, b in line] for line in lines]
        if any(BOX[0] <= a <= BOX[2] and BOX[1] <= b <= BOX[3] for line in lines for a, b in line):
            found.setdefault(TOWNS[t["name"]], []).extend(lines)
    order = list(dict.fromkeys(TOWNS.values()))
    if lost := [n for n in order if n not in found]:
        print("sin límite en el mapa:", ", ".join(lost))
    # A boundary with a gap would say "inside" to half a province.
    for name, lines in list(found.items()):
        ends = {}
        for line in lines:
            for p in (line[0], line[-1]):
                ends[p] = ends.get(p, 0) ^ 1
        if any(ends.values()):
            print("límite abierto, no se usa:", name)
            del found[name]
    rows = [[name, found[name]] for name in order if name in found]
    pathlib.Path(target).write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"{len(rows)} parroquias")


if __name__ == "__main__":
    main(*sys.argv[1:])
