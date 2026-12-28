"""Builds data/sites_uio.json: the concrete places of Quito that OpenStreetMap
knows and nobody else has. Buildings and towers by name, housing estates,
public offices, notaries, police posts, schools, churches, sports grounds,
monuments, and the shops that somebody has checked lately.

known_uio.json has the places everybody knows; this file has the rest, so the
app can take you to the very door. What lasts (a building, a school) is taken
whatever its date. A shop only if it was edited since SHOPS_SINCE: most of the
map's shops come from one import of 2016, and many have closed since.

Data (c) OpenStreetMap contributors, ODbL. It has its own file, apart from the
businesses of places_uio.json, so that each one keeps its source.

Usage: python -I tools/build_sites.py <ecuador.osm.pbf> <calles.json> <yyyy-mm-dd>
       (calles.json is what osm_pbf.py writes)
"""
import collections
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import streets  # noqa: E402
from build_known import CLOSED, fold  # noqa: E402
from osm_named import metres, named  # noqa: E402
from osm_pbf import BOX  # noqa: E402
from place_names import clean_name  # noqa: E402
from towns import Towns  # noqa: E402

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "sites_uio.json"
SHOPS_SINCE = "2022"

# tag -> (what it is, icon group, how likely it is what you mean 0-100). An
# empty value is any other value of the key. The first that fits decides.
LASTING = {
    "amenity": {
        "police": ("Policía", "gobierno", 46), "fire_station": ("Bomberos", "gobierno", 48),
        "townhall": ("Oficina pública", "gobierno", 48), "courthouse": ("Juzgado", "gobierno", 48),
        "embassy": ("Embajada", "gobierno", 48),
        "hospital": ("Hospital", "salud", 52), "university": ("Universidad", "educacion", 50),
        "college": ("Instituto", "educacion", 44), "school": ("Colegio", "educacion", 44),
        "kindergarten": ("Guardería", "educacion", 36), "library": ("Biblioteca", "cultura", 46),
        "research_institute": ("Instituto", "educacion", 40), "place_of_worship": ("Iglesia", "culto", 40),
        "monastery": ("Convento", "culto", 44), "community_centre": ("Casa comunal", "servicios", 42),
        "social_facility": ("Centro social", "servicios", 38), "marketplace": ("Mercado", "compras", 48),
        "theatre": ("Teatro", "cultura", 48), "arts_centre": ("Centro cultural", "cultura", 46),
        "conference_centre": ("Centro de convenciones", "cultura", 48), "exhibition_centre": ("Centro de convenciones", "cultura", 48),
        "grave_yard": ("Cementerio", "servicios", 46),
        "bus_station": ("Terminal", "transporte", 48), "public_building": ("Oficina pública", "gobierno", 44),
        "prison": ("Cárcel", "gobierno", 40), "public_bath": ("Balneario", "ocio", 44),
        "fountain": ("Fuente", "cultura", 34), "crematorium": ("Cementerio", "servicios", 40),
    },
    "office": {
        "government": ("Oficina pública", "gobierno", 48), "diplomatic": ("Embajada", "gobierno", 48),
        "notary": ("Notaría", "gobierno", 44), "educational_institution": ("Instituto", "educacion", 38),
        "ngo": ("Fundación", "servicios", 34), "foundation": ("Fundación", "servicios", 34),
        "association": ("Asociación", "servicios", 34), "religion": ("Iglesia", "culto", 34),
        "administrative": ("Oficina pública", "gobierno", 46), "union": ("Asociación", "servicios", 34),
        "political_party": ("Asociación", "servicios", 30), "water_utility": ("Oficina pública", "gobierno", 44),
        "energy_supplier": ("Oficina pública", "gobierno", 44),
    },
    "leisure": {
        "stadium": ("Estadio", "deporte", 50), "sports_centre": ("Centro deportivo", "deporte", 42),
        "sports_hall": ("Coliseo", "deporte", 44), "pitch": ("Cancha", "deporte", 34),
        "park": ("Parque", "naturaleza", 44), "garden": ("Parque", "naturaleza", 36),
        "nature_reserve": ("Reserva", "naturaleza", 44), "swimming_pool": ("Piscina", "deporte", 34),
        "water_park": ("Balneario", "ocio", 46), "playground": ("Parque", "naturaleza", 34),
        "recreation_ground": ("Parque", "naturaleza", 38), "golf_course": ("Club de golf", "deporte", 42),
        "horse_riding": ("Centro deportivo", "deporte", 36), "track": ("Pista", "deporte", 34),
        "ice_rink": ("Pista de hielo", "deporte", 40), "bowling_alley": ("Bolera", "ocio", 38),
    },
    "tourism": {
        "museum": ("Museo", "cultura", 50), "gallery": ("Galería", "cultura", 40),
        "attraction": ("Lugar turístico", "cultura", 46), "viewpoint": ("Mirador", "naturaleza", 44),
        "artwork": ("Monumento", "cultura", 34), "zoo": ("Zoológico", "ocio", 50),
        "theme_park": ("Parque de diversiones", "ocio", 48), "camp_site": ("Camping", "naturaleza", 32),
        "picnic_site": ("Parque", "naturaleza", 32),
    },
    "historic": {
        "monument": ("Monumento", "cultura", 46), "memorial": ("Monumento", "cultura", 38),
        "church": ("Iglesia", "culto", 44), "archaeological_site": ("Sitio arqueológico", "cultura", 44),
        "building": ("Edificio histórico", "cultura", 40), "house": ("Edificio histórico", "cultura", 36),
        "monastery": ("Convento", "culto", 44), "manor": ("Hacienda", "cultura", 38),
        "ruins": ("Sitio arqueológico", "cultura", 36), "castle": ("Edificio histórico", "cultura", 40),
        "railway_station": ("Estación de tren", "cultura", 42),
    },
    "railway": {"station": ("Estación de tren", "cultura", 42)},
    "place": {"square": ("Plaza", "cultura", 46)},
    "landuse": {
        "residential": ("Conjunto residencial", "barrio", 34), "cemetery": ("Cementerio", "servicios", 48),
        "commercial": ("Centro empresarial", "servicios", 44), "retail": ("Centro comercial", "compras", 46),
        "industrial": ("Zona industrial", "servicios", 38), "military": ("Recinto militar", "gobierno", 40),
        "religious": ("Iglesia", "culto", 38), "recreation_ground": ("Parque", "naturaleza", 38),
        "education": ("Colegio", "educacion", 42), "institutional": ("Oficina pública", "gobierno", 40),
    },
    "shop": {"mall": ("Centro comercial", "compras", 50)},
}

# A shop, office or restaurant: only if somebody has looked at it lately.
SHOPS = {
    "amenity": {
        "restaurant": ("Restaurante", "comida", 34), "fast_food": ("Comida rápida", "comida", 34),
        "food_court": ("Patio de comidas", "comida", 46), "cafe": ("Cafetería", "comida", 34),
        "bar": ("Bar", "ocio", 32), "pub": ("Bar", "ocio", 32), "nightclub": ("Discoteca", "ocio", 34),
        "ice_cream": ("Heladería", "comida", 32), "bank": ("Banco", "servicios", 38), "pharmacy": ("Farmacia", "salud", 36),
        "clinic": ("Centro médico", "salud", 42), "doctors": ("Centro médico", "salud", 36),
        "dentist": ("Dentista", "salud", 32), "veterinary": ("Veterinaria", "salud", 32),
        "cinema": ("Cine", "ocio", 42), "fuel": ("Gasolinera", "servicios", 38),
        "driving_school": ("Escuela de conducción", "educacion", 34), "language_school": ("Escuela de idiomas", "educacion", 34),
        "music_school": ("Escuela de música", "educacion", 34), "coworking_space": ("Oficina compartida", "servicios", 34),
        "post_office": ("Correos", "servicios", 38), "events_venue": ("Salón de eventos", "ocio", 32),
        "car_wash": ("Lavadora de autos", "servicios", 26), "studio": ("Estudio", "servicios", 30),
    },
    "tourism": {
        "hotel": ("Hotel", "hospedaje", 40), "hostel": ("Hostal", "hospedaje", 36),
        "guest_house": ("Hostal", "hospedaje", 34), "motel": ("Motel", "hospedaje", 28),
    },
    "leisure": {"fitness_centre": ("Gimnasio", "deporte", 34), "dance": ("Escuela de baile", "deporte", 32)},
    "healthcare": {
        "laboratory": ("Laboratorio", "salud", 34), "clinic": ("Centro médico", "salud", 40),
        "": ("Centro médico", "salud", 32),
    },
    "shop": {
        "supermarket": ("Supermercado", "compras", 40), "convenience": ("Tienda", "compras", 28),
        "bakery": ("Panadería", "comida", 32), "department_store": ("Almacén", "compras", 38),
        "hardware": ("Ferretería", "compras", 32), "doityourself": ("Ferretería", "compras", 34),
        "car_repair": ("Taller", "servicios", 28), "car": ("Concesionario", "servicios", 34),
        "hairdresser": ("Peluquería", "servicios", 28), "beauty": ("Belleza", "servicios", 28),
        "books": ("Librería", "compras", 34), "stationery": ("Papelería", "compras", 28),
        "clothes": ("Ropa", "compras", 28), "": ("Tienda", "compras", 28),
    },
    "office": {"": ("Oficina", "servicios", 34)},
    "craft": {"": ("Taller", "servicios", 28)},
}

# Until SHOPS_SINCE these tags were often a mistake (a butcher's as a shopping
# centre): the name must say it too.
SAYS = {
    "educacion": r"colegio|escuela|^esc |educa|jardin|instituto|liceo|academia|univers|facultad|infantil|guarderia|centro|campus|biblioteca|auditorio|seminario",
    "salud": r"hospital|centro de|clinica|dispensario|patronato|cruz roja|maternidad|unidad",
    "compras": r"mercado|feria|centro comercial|^c c |mall|shopping|plaza|paseo|multicentro|galeria",
    "culto": r"iglesia|capilla|templo|parroquia|salon del reino|santuario|convento|monasterio|catedral|basilica|asamblea|cristian|evangel|adventista|testigos|san |santa |virgen",
    "servicios": r"casa|centro|fundacion|hogar|cementerio|camposanto|jardines|asociacion|federacion|sindicato|colegio de|camara|club|parque|bodega|industria|planta|fabrica",
}
# Public offices move and change their name: only if checked since then.
OFFICES_SINCE = "2020"

# A building is one because its name says so, or because it is tall.
BUILDING = re.compile(
    r"\b(edificios?|torres?|conjuntos?|condominios?|residenci\w*|urbanizacion|multifamiliar\w*|altos de|jardines|portal(es)?|plaza|balcones"
    r"|park|parc|terrazas?|villas?|suites?|towers?|business center|corporativo|empresarial|palacio|centro comercial|c c|mall|shopping"
    r"|facultad|coliseo|auditorio|teatro|matriz)\b")
# A building drawn with a name and nothing else, when the name says what it is.
# The last says whether an old entry still holds: an office moves, a shop closes.
NAMED = [(re.compile(rf"^({words})\b"), found, lasting) for words, found, lasting in [
    (r"administracion zonal|junta parroquial|gad parroquial|gobierno parroquial|casa (barrial|comunal|de la cultura)", ("Oficina pública", "gobierno", 46), True),
    (r"unidad judicial|corte|consejo de la judicatura|complejo judicial", ("Juzgado", "gobierno", 46), False),
    (r"instituto (geografico|nacional|ecuatoriano)|registro civil|direccion (nacional|general|distrital)|agencia (nacional|metropolitana)"
     r"|servicio (de rentas|nacional)|superintendencia|defensoria|contraloria|procuraduria", ("Oficina pública", "gobierno", 46), False),
    (r"colegio de (abogados|arquitectos|contadores|economistas|enfermeras|ingenieros|medicos|odontologos|periodistas|quimicos)|camara de"
     r"|fundacion|corporacion|federacion|asociacion|club de leones|hogar de", ("Organización", "servicios", 40), True),
    (r"instituto (superior|tecnologico|tecnico)|unidad educativa|colegio|escuela", ("Colegio", "educacion", 42), True),
    (r"salon del reino|salon de asambleas|iglesia|capilla|convento|monasterio", ("Iglesia", "culto", 40), True),
    (r"clinica (?!dental|odonto|veterinaria)|hospital|centro (de salud|medico)", ("Centro médico", "salud", 42), False),
    (r"mercado", ("Mercado", "compras", 44), True),
    (r"paseo|pasaje comercial|galerias?", ("Edificio", "servicios", 42), True),
    (r"hostal|hosteria|hotel", ("Hotel", "hospedaje", 38), False),
    (r"solares|parques? de|terrazas|portal|rincon|altos|mirador", ("Conjunto residencial", "barrio", 38), True),
]]
TOWN = {"apartments", "residential", "commercial", "office", "yes", "public", "civic", "government", "retail", "industrial", "warehouse",
        "university", "college", "school", "hospital", "church", "hotel", "stadium", "sports_hall", "dormitory", "service", "mixed_use",
        "construction", "clinic", "train_station", "transportation", "cathedral", "chapel", "parking", "sports_centre", "museum"}
OF = {
    "university": ("Universidad", "educacion", 42), "college": ("Instituto", "educacion", 40), "school": ("Colegio", "educacion", 40),
    "hospital": ("Hospital", "salud", 46), "clinic": ("Centro médico", "salud", 40), "church": ("Iglesia", "culto", 40),
    "chapel": ("Iglesia", "culto", 38), "cathedral": ("Iglesia", "culto", 46), "public": ("Oficina pública", "gobierno", 44),
    "civic": ("Oficina pública", "gobierno", 44), "government": ("Oficina pública", "gobierno", 46), "retail": ("Tienda", "compras", 36),
    "stadium": ("Estadio", "deporte", 46), "sports_hall": ("Coliseo", "deporte", 44), "sports_centre": ("Centro deportivo", "deporte", 42),
    "museum": ("Museo", "cultura", 46), "hotel": ("Hotel", "hospedaje", 42),
}

# Names that are not one: a lot, a block, a code, what the thing is.
NOT_A_NAME = re.compile(
    r"^(casas?|lotes?|bloques?|blq|manzana|mz|fam|familia|vivienda|departamentos?|dpto|local|etapa|fase|grupo|mod|modulo|nave|galpon|bodega|piso|aula"
    r"|laboratorio|parqueaderos?|estacionamiento|garage|garaje|guardiania|garita|bano|banos|cancha|canchas|piscina|terreno|lavanderia"
    r"|entrada|salida|acceso|puerta|porteria|sala comunal|area comunal|area verde|areas verdes|tanque|torre|edificio|conjunto|sm\w?|calle|pasaje|av|avenida)"
    r"((?: |(?=\d))(no|n|num|numero|de|la|el|los|y|e|\d+\w?|[a-z]\d*|i{1,3}|iv|v|vi{1,3})\b)*$"
    r"|^(casa|lote|familia|fam|departamentos?|manzana|mz|bloque|se vende|se arrienda|arriendo|terreno|abandonad\w|sin nombre|prueba|test) "
    r"|^(prueba|test|edificacion|construccion|en construccion|abandonado|privado|privada|propiedad privada|particular|desconocido|varios|comercio"
    r"|comercial|oficinas?|tienda|abarrotes|upc|policia|notaria|iglesia|escuela|colegio|parque|plaza|plazoleta|estadio|liga barrial|liga|casa comunal"
    r"|casa barrial|jardin|centro comercial|mercado|capilla|iglesia (catolica|evangelica|cristiana)|parque infantil|parque barrial|juegos infantiles"
    r"|consultorio( medico)?|farmacia|restaurante?|panaderia|hotel|hostal|ferreteria|gasolinera|peluqueria|papeleria|gimnasio|gym|cafeteria"
    r"|vulcanizadora|licoreria|carpinteria|mecanica|taller|belleza|sala de belleza|minimarket|viveres|fruteria|carniceria|cevicheria|dental"
    r"|consultorio dental|eventos|bazar|internet|copias|lavanderia|rectificadora|zapateria|floristeria|optica|ropa|muebles|cerrajeria|fabrica|pollos"
    r"|embajada|coliseo|planetario|biblioteca|panaderia y pasteleria|sala de belleza y peluqueria|escuela de conduccion|preuniversitario|columnas"
    r"|garita de guardiania|unidad de policia comunitaria|instituto|hospital|centro de salud|subcentro de salud|conjunto residencial"
    r"|conjunto habitacional|edificio de departamentos|zona segura.*|punto de encuentro.*|escombrera|quebrada|bosque|reservorio)$"
    r"|^(canchas?|areas? verdes?|piscina|parque)( (de|sintetica|deportivas?|y|juegos|infantiles|futbol|futboll?|basquet|basquetbol|basketball|basket|boley|voley"
    r"|volley|ecuavoley|ecuavolley|tenis|padel|usos multiples|multiple|cubierta|comunal|barrial|mz|manzana|\d+))+$"
    r"|^(mzn?|manzana|lote)\b|\b(en construccion|lote \d+)\b|^laboratorio clinico$|^guardiania"
    r"|^(la |el )?tienda de |^\d+ \w+$|^\w?\d[\w ]*$|^[nseo]e?\d+")
CODE = re.compile(r"^[A-Z]{0,3}[\d\s\-./]+[A-Z]?$|^[A-Z]{1,3}\d+(-\d+)?$")
GONE = re.compile(r"\b(antigu[oa]|ex|abandonad[oa]|cerrad[oa]|clausurad[oa]|demolid[oa])\b")
PEOPLE = re.compile(r"^(sr|sra|don|dona|ing|arq|dr|dra|lic|abg)\b")


def wanted(t):
    """Everything with a name that may be a place. Which it is comes later."""
    return "name" in t and "highway" not in t and "waterway" not in t and ("building" in t or any(k in t for k in {**LASTING, **SHOPS}))


def kind(t, size, edited):
    """(what it is, icon group, how likely) of a place, or None to leave it out."""
    if t.get("access") == "private" and t.get("leisure") or t.get("station") == "subway":
        return None  # nobody may go in; the app has the stations of the Metro
    name, use = fold(t["name"]), t.get("building")
    for k, values in LASTING.items():
        if t.get(k) in values:
            found = values[t[k]]
            return found if edited >= SHOPS_SINCE and found[0] != "Centro comercial" or lasts(name, found) else None
    for k, values in SHOPS.items():
        if k in t and t[k] not in ("no", "vacant") and (found := values.get(t[k]) or values.get("")):
            return found if edited >= SHOPS_SINCE else None
    if any(k in t for k in SHOPS):
        return None
    if use not in TOWN:
        return None
    if re.search(r"\b(centro comercial|c c|mall|shopping|plaza comercial)\b" + (r"|^(plaza|paseo|galerias?)\b" if use == "retail" else ""), name):
        return "Centro comercial", "compras", 48
    if use in OF:
        return OF[use] if edited >= OFFICES_SINCE or lasts(name, OF[use]) else None
    floors = int(re.match(r"\d*", t.get("building:levels", ""))[0] or 0)
    if re.search(r"\b(ministerio|secretaria|direccion general|corte|judicial|registro civil|fiscalia|agencia de regulacion)\b", name):
        return ("Oficina pública", "gobierno", 46) if edited >= OFFICES_SINCE and not CLOSED.search(name) else None
    for says, found, lasting in NAMED:
        if says.search(name) and not CLOSED.search(name) and (lasting or edited >= OFFICES_SINCE):
            return found
    # A shop drawn as a building says nothing of being one.
    if not BUILDING.search(name) and floors < (4 if use in ("apartments", "residential") and floors else 0 if use in ("apartments", "residential") else 6):
        return None
    if re.search(r"\b(conjunto|urbanizacion|condominios?|multifamiliar\w*|villas?)\b", name):
        return "Conjunto residencial", "barrio", 38
    return "Edificio", "servicios", 40 + (floors >= 6) * 4 + (floors >= 12) * 4


def lasts(name, found):
    """Whether an old entry can still be believed."""
    what, group, _ = found
    if what == "Oficina pública":
        return bool(re.search(r"^(casa|centro de desarrollo|gad|municipio|administracion zonal|junta parroquial|gobierno)", name))
    return bool(re.search(SAYS.get(group, ""), name))


def is_name(name):
    said = fold(name)
    return len(said) > 2 and sum(c.isalpha() for c in said) > 2 and not (
        NOT_A_NAME.search(said) or CODE.match(name) or GONE.search(said) or PEOPLE.match(said))


ABBREVIATIONS = [
    (r"^(edif?\.?|edf\.?|ed[ie]fi?c?i?o?) (?=\S)", "Edificio "), (r"^(conj\.?|conjuto) (?=\S)", "Conjunto "), (r"^(urb\.|urbanizacion) ?(?=\S)", "Urbanización "),
    (r"^c\. ?c\.? (?=\S)", "Centro Comercial "), (r"^u\.? ?e\.? (?=\S)", "Unidad Educativa "), (r"^dpto\.? de (?=\S)", "Departamento de "),
]


def show(name):
    """The name as it should be read."""
    name = " ".join(name.split("|")[0].split(";")[0].replace('"', " ").split())
    for short, long in ABBREVIATIONS:
        name = re.sub(short, long, name, flags=re.I)
    return streets.spell(clean_name(name))


class Streets:
    """The street a door gives on to."""

    def __init__(self, path):
        at, ways, _ = streets.load(path)
        self.near = streets.Segments()
        for w in ways:
            name = w["tags"].get("name", "")
            if not name or streets.is_code(name) or w["tags"]["highway"] in ("footway", "path", "steps", "motorway", "service", "cycleway", "track"):
                continue
            for a, b in zip(w["nodes"], w["nodes"][1:]):
                if a in at and b in at:
                    self.near.add(at[a], at[b], streets.street(name))

    def of(self, t, at, size):
        """'Av. Amazonas N39-123', or the nearest street with a name, or ''."""
        said = re.sub(r"^((n|s|e|oe|0e)\d+\w* ?)+(y )?", "", t.get("addr:street", "").split(" y ")[0].strip(), flags=re.I)
        if len(said) > 3 and not streets.is_code(said):
            number = t.get("addr:housenumber", "").strip()
            return streets.street(said) + (f" {number}" if re.fullmatch(r"[\w\-]{1,9}", number) else "")
        found = self.near.near(streets.xy(at), 60 + min(size, 300) / 2)
        return found[0][-1] if found else ""


def businesses():
    """Names of places_uio.json by cell, and those of known_uio.json."""
    grid = collections.defaultdict(list)
    path = DATA.parents[1] / "mobile" / "assets" / "data" / "places_uio.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    rows, said = [], collections.defaultdict(list)
    for p in d["places"]:
        # Of a building that is only known by the addresses of its shops, the
        # map's own drawing is better; the name, whichever is whole.
        if d["categories"][p[1]] == "Edificio":
            said[bare(p[0])].append((p[0], p[2] / 1e5, p[3] / 1e5))
        else:
            rows.append((p[0], p[2] / 1e5, p[3] / 1e5, 250))
    for p in json.loads((DATA / "known_uio.json").read_text(encoding="utf-8"))["places"]:
        rows += [(n, p[2] / 1e5, p[3] / 1e5, 700) for n in (p[0], *p[6:])]
    for name, lat, lon, reach in rows:
        grid[bare(name)].append((lat, lon, reach))
    return grid, said


def bare(name):
    """What makes two names the same: without what it is nor small words."""
    said = re.sub(r"^((edificio|conjunto|residencial|habitacional|urbanizacion|torre|condominio|restaurante?|hotel|farmacia|cafeteria|unidad educativa"
                  r"|escuela|colegio|iglesia|parque|centro comercial|c c|ferreteria|de) )+(?=\S)", "", fold(name))
    return " ".join(w for w in said.split() if w not in ("de", "del", "la", "el", "los", "las", "y", "quito", "ecuador"))


def main(source, calles, date):
    road = Streets(calles)
    taken, said = businesses()
    s, w, n, e = BOX
    found = []
    for t, at, size, edited in named(source, wanted):
        if not (s <= at[0] <= n and w <= at[1] <= e) or not is_name(t["name"]):
            continue
        k = kind(t, size, edited)
        if k is None or size > 4000:
            continue
        name = show(t["name"])
        if not 3 <= len(name) <= 70:
            continue
        fame = k[2] + ("wikidata" in t) * 6 + (edited >= "2024") * 2
        also = [x.strip() for o in ("alt_name", "short_name", "official_name", "old_name", "loc_name") for x in t.get(o, "").split(";")]
        found.append((fame, size, name, k[:2], at, t, also))
    found.sort(key=lambda p: (-p[0], -p[1], p[2], p[4]))
    rows, kinds, towns = [], sorted({p[3] for p in found}), Towns(calles)
    for fame, size, name, k, at, t, also in found:
        same = bare(name)
        for longer, *q in said[same]:
            if len(longer) > len(name) and metres(at, q) < 250:
                name = longer
        reach = max(size, 150)
        if not same or any(metres(at, q) < max(r, reach) for *q, r in taken[same]):
            continue
        taken[same].append((*at, 700 if k[1] == "barrio" else 150))
        names = {fold(name)}
        also = [a for a in also if 2 < len(a) < 60 and not (fold(a) in names or names.add(fold(a)))]
        rows.append([name, kinds.index(k), round(at[0] * 1e5), round(at[1] * 1e5), fame, towns.address(road.of(t, at, size), *at, name), *also])
    rows.sort(key=lambda r: (-r[4], fold(r[0]), r[2:4]))
    head = {"version": date, "source": "OpenStreetMap contributors, ODbL 1.0", "kinds": kinds}
    body = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows)
    OUT.write_text(json.dumps(head, ensure_ascii=False)[:-1] + ', "places": [\n' + body + "\n]}\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} lugares, {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main(*sys.argv[1:])
