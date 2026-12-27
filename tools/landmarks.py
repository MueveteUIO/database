"""What people in Quito guide themselves by at a corner: the church, the park,
the market. Used by build_walk.py.

A place counts if somebody who does not know the street sees it and knows it is
that: it has a sign, or needs none. A consulting room or a shop does not.

    python -I -m doctest tools/landmarks.py
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osm_map import inside, read  # noqa: E402
from place_names import clean_name  # noqa: E402
from streets import KX, KY, Segments, dist, spell  # noqa: E402

LONG = 36  # letters of a name that is still read while walking
AREA, SIGN = 35, 28  # metres from a corner to its edge, or to its point
BIG, MALL = 900, 2500  # square metres of a park or a mall nobody misses

TAGS = {
    ("amenity", "place_of_worship"): "church", ("leisure", "park"): "park", ("amenity", "marketplace"): "market",
    ("amenity", "hospital"): "health", ("amenity", "clinic"): "clinic", ("shop", "mall"): "mall",
    ("leisure", "stadium"): "stadium", ("amenity", "fuel"): "fuel", ("tourism", "museum"): "museum",
    ("amenity", "theatre"): "theatre", ("amenity", "university"): "school", ("amenity", "college"): "school",
    ("amenity", "school"): "school", ("amenity", "police"): "police", ("amenity", "fire_station"): "firemen",
    ("amenity", "library"): "library", ("historic", "monument"): "monument", ("landuse", "cemetery"): "cemetery",
    ("amenity", "grave_yard"): "cemetery", ("place", "square"): "park", ("amenity", "bus_station"): "terminal",
    ("shop", "supermarket"): "shop", ("amenity", "pharmacy"): "shop", ("amenity", "bank"): "shop",
    ("amenity", "fast_food"): "shop",
}
# Metres that a place is worth less than a church at the same corner.
LESS = {"school": 8, "police": 8, "firemen": 8, "library": 8, "monument": 4, "shop": 20}

# How the name of each kind begins, and how it is said. The rest of the name
# goes where the star is.
SAID = {
    "church": (
        (r"iglesia(?: de)?(?= (?:san|santa|santo|la|el|nuestra)\b)", "la iglesia*"),
        (r"iglesia", "la iglesia*"), (r"capilla", "la capilla*"), (r"bas[ií]lica", "la basílica*"),
        (r"catedral", "la catedral*"), (r"santuario", "el santuario*"), (r"convento", "el convento*"),
        (r"monasterio", "el monasterio*"), (r"parroquia", "la parroquia*"),
        (r"sal[oó]n del reino.*", "el Salón del Reino"),
        (r"(?=(?:san|santa|santo|nuestra señora|el|la|cristo|divino|mar[ií]a)\b)", "la iglesia *"),
    ),
    "park": (
        (r"parque", "el parque*"), (r"plaza", "la plaza*"), (r"plazoleta", "la plazoleta*"),
        (r"redondel", "el redondel*"), (r"canchas.*", "las canchas"), (r"cancha.*", "la cancha"),
    ),
    "market": ((r"mercado", "el mercado*"),),
    "health": (
        (r"hospital", "el Hospital*"), (r"cl[ií]nica", "la Clínica*"), (r"cruz roja.*", "la Cruz Roja"),
        (r"(?:sub)?centro de salud", "el Centro de Salud*"),
    ),
    "clinic": ((r"(?:sub)?centro de salud", "el Centro de Salud*"),),
    "mall": (
        (r"(?:centro comercial|c\.? ?c\.?)(?= )", "el centro comercial*"), (r"(?=quicentro|mall |paseo )", "el *"),
        (r"plaza", "la Plaza*"), (r"(?=\w)", "el centro comercial *"),
    ),
    "stadium": ((r"estadio", "el estadio*"), (r"coliseo", "el coliseo*"), (r"canchas?.*", "la cancha")),
    "fuel": tuple(
        (rf"{brand}\b.*", f"la gasolinera {brand}")
        for brand in ("Petroecuador", "Primax", "Terpel", "Shell", "Mobil", "Masgas", "Petrocomercial")
    ),
    "museum": ((r"museo", "el Museo*"), (r"casa", "la Casa*")),
    "theatre": ((r"teatro", "el Teatro*"), (r"casa", "la Casa*")),
    "school": (
        (r"universidad", "la Universidad*"), (r"facultad", "la Facultad*"), (r"udla.*", "la UDLA"),
        (r"escuela|esc\.", "la Escuela*"), (r"unidad educativa|u\. ?e\.", "la Unidad Educativa*"),
        (r"colegio|col\.", "el Colegio*"), (r"liceo", "el Liceo*"),
    ),
    "police": ((r"(?:upc|unidad de polic[ií]a comunitaria|pai|ret[eé]n)\b.*", "la UPC"),),
    "firemen": ((r".*", "los bomberos"),),
    "library": ((r"biblioteca", "la Biblioteca*"),),
    "monument": ((r"monumento", "el monumento*"),),
    "cemetery": ((r".*", "el cementerio"),),
    "terminal": ((r"terminal", "el Terminal*"),),
    "shop": (
        (r"fybeca.*", "la Fybeca"), (r"sana ?sana.*", "la Sana Sana"),
        (r"(?:farmacias? )?cruz azul.*", "la farmacia Cruz Azul"), (r"(?:farmacias? )?medicity.*", "la farmacia Medicity"),
        (r"supermaxi.*", "el Supermaxi"), (r"megamaxi.*", "el Megamaxi"), (r"(?:gran )?ak[ií]\b.*", "el Akí"),
        (r"t[ií]a\b.*", "el Tía"), (r"(?:supermercados? )?santa mar[ií]a", "el Santa María"),
        (r"mi comisariato.*", "Mi Comisariato"), (r"kfc.*", "el KFC"), (r"mcdonald.*", "el McDonald's"),
        (r"produbanco.*", "el Produbanco"), (r"banco (?:del )?pichincha.*", "el Banco Pichincha"),
        (r"banco (?:de )?guayaquil.*", "el Banco Guayaquil"), (r"banco (?:del )?pac[ií]fico.*", "el Banco del Pacífico"),
        (r"banco internacional.*", "el Banco Internacional"), (r"banco (?:del )?austro.*", "el Banco del Austro"),
    ),
}
# What is left out of a name: the sign has it, nobody says it.
NOISE = {
    "church": r" (?:cat[oó]lica|parroquial|evang[eé]lica)\b", "school": r" (?:fiscal|fiscomisional|particular|mixt[ao])\b",
    "clinic": r" (?:# ?\d+|tipo [abc])\b", "health": r" (?:# ?\d+|tipo [abc])\b",
}
# A school of another kind, in a flat or on an upper floor.
LESSONS = re.compile(r"\b(?:f[uú]tbol|conducci[oó]n|manejo|idiomas|danza|baile|m[uú]sica|belleza|nataci[oó]n|cocina)\b", re.I)
# Said without a name when there is none, or it is too long.
PLAIN = {
    "church": "la iglesia", "park": "el parque", "market": "el mercado", "stadium": "el estadio",
    "fuel": "la gasolinera",
}
# The first of the words that a long name is cut down to.
SHORT = {"el Hospital": "el hospital", "la Escuela": "la escuela", "el Colegio": "el colegio",
         "la Unidad Educativa": "el colegio", "la Universidad": "la universidad", "la capilla": "la capilla",
         "el Centro de Salud": "el centro de salud", "la plaza": "la plaza", "el Teatro": "el teatro",
         "el Museo": "el museo", "el coliseo": "el coliseo", "el centro comercial": "el centro comercial"}


def said(kind, name):
    """How people call it, with its article; None if they would not find it.

    >>> said("church", "IGLESIA SAN BLAS"), said("church", "Iglesia Católica de San Francisco")
    ('la iglesia San Blas', 'la iglesia San Francisco')
    >>> said("church", "La Compañía"), said("church", None), said("church", "Gnosis")
    ('la iglesia La Compañía', 'la iglesia', 'la iglesia')
    >>> said("church", "Capilla Católica el Belén"), said("clinic", "Centro de Salud #4 Chimbacalle")
    ('la capilla El Belén', 'el Centro de Salud Chimbacalle')
    >>> said("park", "Parque La Carolina"), said("park", "Área verde"), said("park", "Plaza de San Francisco")
    ('el parque La Carolina', None, 'la plaza de San Francisco')
    >>> said("school", "Unidad Educativa Experimental Manuela Cañizares del Ecuador")
    'el colegio'
    >>> said("school", "Colegio Mejía"), said("school", "Dance Studio"), said("school", None)
    ('el Colegio Mejía', None, None)
    >>> said("school", "Escuela Fiscal Quito"), said("school", "Escuela de Fútbol La Y")
    ('la Escuela Quito', None)
    >>> said("fuel", "Primax La Y"), said("fuel", "Gasolinera"), said("shop", "Fybeca Colón")
    ('la gasolinera Primax', 'la gasolinera', 'la Fybeca')
    >>> said("shop", "Tienda Rosita"), said("police", "UPC La Floresta"), said("shop", None)
    (None, 'la UPC', None)
    >>> said("mall", "C.C. El Bosque"), said("mall", "Quicentro Shopping")
    ('el centro comercial El Bosque', 'el Quicentro Shopping')
    """
    name = spell(clean_name(name)).replace("è", "é") if name else ""
    name = re.sub(NOISE.get(kind, "$^"), "", name, flags=re.I)
    if kind == "school" and LESSONS.search(name):
        return None
    if kind == "park" and re.match(r"(?:área|area|eq\.|espacio|parterre|jard[ií]n|zona|lote)", name, re.I):
        return None
    for begins, how in SAID[kind] if name else ():
        found = re.match(begins, name, re.I)
        if not found:
            continue
        rest = name[found.end():]
        if rest and rest[0].isalnum() and not how.endswith(" *"):
            continue  # "Parquelandia"
        rest = re.sub(r"^ (?:el|la|los|las)(?= )", lambda m: m[0].title(), rest)
        words = how.replace("*", rest)
        if len(words) <= LONG and not re.search(r"[(),;:/\"]| - ", words):
            return re.sub(r"\s+", " ", words).strip()
        return SHORT.get(how.rstrip("* "), PLAIN.get(kind))
    return PLAIN.get(kind)


def surface(ring):
    """Square metres inside [ring]."""
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))) / 2


def landmarks(source):
    """(words, metres it is worth less, shape in metres, whether it is an area)."""
    for form, tags, shape in read(source):
        kind = next((k for (key, value), k in TAGS.items() if tags.get(key) == value), None)
        if kind is None or tags.keys() & {"disused", "abandoned"} or tags.get("indoor") == "yes" or form == "line":
            continue
        if kind == "church" and tags.get("religion", "christian") != "christian":
            continue
        area = form == "area"
        points = [(x * KX, y * KY) for x, y in (shape[0] if area else [shape])]
        size = surface(points) if area else 0
        if kind == "park" and size < BIG or kind == "mall" and size < MALL:
            continue
        if words := said(kind, tags.get("name")):
            # One with a name of its own says more than "la iglesia".
            yield words, LESS.get(kind, 0) + (6 if words in PLAIN.values() else 0), points, area


def beside(corners, source):
    """What there is to go by at each of [corners] (metres), by its index."""
    found, near, areas = [], Segments(), 0
    for words, less, points, area in landmarks(source):
        found.append((words, less, points, area))
        for a, b in zip(points, points[1:] or points):
            near.add(a, b, len(found) - 1)
    out = {}
    for i, p in corners.items():
        best = {}
        for d, *_, k in near.near(p, AREA):
            best.setdefault(k, d)
        options = [
            (d + found[k][1], found[k][0]) for k, d in best.items()
            if d <= (AREA if found[k][3] else SIGN)
            # In the middle of a park nobody says that they are next to it.
            and not (found[k][3] and d > 3 and inside(p, found[k][2]))
        ]
        if options:
            out[i] = min(options)[1]
    return out
