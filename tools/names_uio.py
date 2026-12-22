"""Rider-facing names for Quito's private bus routes.

Riders in Quito ask for the company painted on the bus ("Guadalajara",
"Alborada", "CATAR") and read the windshield sign (letrero), not the route
number. OSM tags are uppercase without accents ("QUITENO LIBRE-119",
"Comite del Pueblo - La Marin"), so this module restores the spelling riders
see and builds, per route:

* popularName: company name ("Quiteño Libre").
* badge: short chip label. The company alone when it runs one route; with
  a terminal as differentiator when it runs several ("CATAR Josefina").
* sign: windshield text ("Comité del Pueblo – La Marín").
"""
import re
import zlib

COMPANY = {
    "AGUILA DORADA": "Águila Dorada", "CONDOR MIRADOR": "Cóndor Mirador",
    "JUAN PABLO II": "Juan Pablo II", "QUITENO LIBRE": "Quiteño Libre",
    "QUITO": "Compañía Quito", "SAN CRISTOBAL": "San Cristóbal",
    "SAN FRANCISCO DE CHILLOGALLO": "San Francisco de Chillogallo",
    "SAN JUAN DE CALDERON": "San Juan de Calderón", "SEIS DE DICIEMBRE": "6 de Diciembre",
    "TRANSHEMISFERICOS": "Transhemisféricos", "TRANSMETROPOLI": "Transmetrópoli",
    "CATAR": "CATAR",
}
# Short company label for chips when the full name is long.
SHORT = {
    "Compañía Quito": "Cía. Quito", "Vencedores de Pichincha": "Vencedores",
    "San Francisco de Chillogallo": "San Francisco", "San Juan de Calderón": "San Juan",
}

# OSM spellings -> what is painted on the sign.
WORDS = {
    "comite": "Comité", "marin": "Marín", "carcelen": "Carcelén", "rio": "Río",
    "guamani": "Guamaní", "olimpico": "Olímpico", "hipodromo": "Hipódromo",
    "alegria": "Alegría", "roldos": "Roldós", "jardin": "Jardín", "colon": "Colón",
    "andalucia": "Andalucía", "puengasi": "Puengasí", "guapulo": "Guápulo",
    "orquideas": "Orquídeas", "historic": "Histórico", "ejercito": "Ejército",
    "trebol": "Trébol", "eden": "Edén", "union": "Unión", "musculos": "Músculos",
    "quiteno": "Quiteño", "indpendiente": "Independiente", "jose": "José",
    "martin": "Martín", "calderon": "Calderón", "maria": "María", "jesus": "Jesús",
    "cutuglagua": "Cutuglagua", "rocio": "Rocío", "uce": "UCE", "rita": "Rita", "carcelenbajo": "Carcelén Bajo",
}
SMALL = {"de", "del", "la", "las", "los", "el", "y"}
# Where most routes end; useless to tell routes of one company apart.
HUBS = {"La Marín", "Marín", "El Ejido", "Ejido", "Universidad Central", "UCE",
        "Estadio Olímpico", "San Roque", "Camal", "Camal Metropolitano"}

# Curated overrides from riders (the user knows these buses by name).
CURATED = {
    ("ALBORADA", 22): dict(id="bus_alborada_comite_marin", badge="Alborada",
                           sign="Comité del Pueblo – La Marín"),
    ("GUADALAJARA", 9): dict(id="bus_guadalajara_pueblo_blanco", badge="Guadalajara",
                             sign="Pueblo Blanco – Asamblea"),
    ("CATAR", 113): dict(id="bus_catar_carcelen_marin", badge="CATAR Marín",
                         sign="Carcelén – La Marín"),
    ("CATAR", 62): dict(badge="CATAR Josefina"),
    ("CATAR", 64): dict(badge="CATAR Cochapamba"),
    ("CATAR", 130): dict(badge="CATAR Pulida"),
    ("QUITENO LIBRE", 119): dict(badge="Quiteño Libre Comité", sign="Comité del Pueblo – La Marín"),
    ("QUITENO LIBRE", 118): dict(badge="Quiteño Libre Quintana"),
    ("SAN JUAN DE CALDERON", 245): dict(badge="San Juan Ofelia",
                                        sign="La Ofelia – Bellavista – Ana María"),
    ("SAN JUAN DE CALDERON", 246): dict(badge="San Juan Calderón"),
    ("SAN JUAN DE CALDERON", 247): dict(badge="San Juan San Roque"),
}

PALETTE = ["#8D4B2F", "#6D4C41", "#7B5E2A", "#5D4037", "#8A3D3D", "#4E5B31",
           "#2F5D62", "#5B3F6B", "#7A4A1E", "#3F5370"]


def company(op):
    return COMPANY.get(op) or " ".join(
        w if w in ("II",) else (w.lower() if w.lower() in SMALL and i else w.capitalize())
        for i, w in enumerate(op.split()))


def place(s):
    """'comite del pueblo' -> 'Comité del Pueblo'; bare 'Marin' -> 'La Marín'."""
    s = re.sub(r"\s+", " ", (s or "").strip())
    out = []
    for i, w in enumerate(s.split(" ")):
        k = w.lower().rstrip(".")
        if k in WORDS:
            out.append(WORDS[k])
        elif k in SMALL and i:
            out.append(k)
        elif w.isupper() and len(w) <= 3 and w != "S.":
            out.append(w)
        else:
            out.append(w[:1].upper() + w[1:].lower())
    r = " ".join(out).replace("S. Roque", "San Roque").replace("T. ", "Terminal ")
    return "La Marín" if r == "Marín" else r


def parts(name):
    return [place(p) for p in re.split(r"\s+-\s+", name) if p.strip()]


def sign_of(name):
    p = parts(name)
    if len(p) > 3:
        p = [p[0], p[1], p[-1]]
    return " – ".join(p)


def _short_place(p):
    """Drops a leading article and keeps at most three content words
    ("Cima de la Libertad" stays whole; it never ends on "de"/"la")."""
    w = p.split(" ")
    if len(w) > 1 and w[0].lower() in ("la", "el", "los", "las"):
        w = w[1:]
    out, content = [], 0
    for x in w:
        if x.lower() not in SMALL:
            if content == 3:
                break
            content += 1
        out.append(x)
    while out and out[-1].lower() in SMALL:
        out.pop()
    return " ".join(out)


def color_of(op):
    return PALETTE[zlib.crc32(op.encode()) % len(PALETTE)]


def rider_names(routes):
    """Adds id/popularName/badge/sign/color to each route dict (in place)."""
    by_op = {}
    for r in routes:
        by_op.setdefault(r["operator"], []).append(r)
    used = set()
    for r in routes:
        op, num = r["operator"], r["num"]
        comp = company(op)
        cur = CURATED.get((op, num), {})
        r["popularName"] = comp
        r["sign"] = cur.get("sign") or sign_of(r["name"])
        r["id"] = cur.get("id") or "bus_%s_%03d" % (re.sub(r"[^a-z0-9]+", "_", comp.lower()
                                                           .translate(str.maketrans("áéíóúñ", "aeioun"))).strip("_"), num)
        r["color"] = color_of(op)
        badge = cur.get("badge")
        if not badge:
            label = SHORT.get(comp, comp)
            if len(by_op[op]) == 1:
                badge = label
            else:
                ends = parts(r["name"])
                # Terminals shared by several routes of the same company
                # do not tell them apart either.
                shared = {e for o in by_op[op] if o is not r for e in parts(o["name"])}
                pick = next((e for e in ends if e not in HUBS and e not in shared),
                            next((e for e in ends if e not in HUBS), ends[0] if ends else str(num)))
                badge = "%s %s" % (label, _short_place(pick))
        if badge in used:
            badge = "%s %d" % (badge, num)
        used.add(badge)
        r["badge"] = badge
    return routes
