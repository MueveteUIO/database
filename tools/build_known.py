"""Builds data/known_uio.json: the places everybody in Quito knows by name.

Neighbourhoods, parishes, hospitals, universities, malls, markets, terminals,
parks and sights, with the other names people give them. The app looks here
before it looks among businesses, so "Tumbaco" is the parish and not a shop
called Tumbaco Motors.

Data (c) OpenStreetMap contributors, ODbL. It stays in its own file, apart from
the businesses of places_uio.json, which have another licence.

Usage: python -I tools/build_known.py <ecuador.osm.pbf> <yyyy-mm-dd>
"""
import json
import math
import pathlib
import re
import sys
import unicodedata
import zlib
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osm_pbf import BOX, blobs, deltas, fields, packed  # noqa: E402
from streets import spell  # noqa: E402

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "known_uio.json"

# tag -> (what it is, icon group, how well known it is 0-100, what its name must
# say; without it the tag is usually a mistake, like a shop marked as a market)
KINDS = {
    ("place", "city"): ("Ciudad", "barrio", 90, ""),
    ("place", "municipality"): ("Sector", "barrio", 84, ""),
    ("place", "town"): ("Sector", "barrio", 85, ""),
    ("place", "county"): ("Sector", "barrio", 82, ""),
    ("place", "village"): ("Sector", "barrio", 84, ""),
    ("place", "suburb"): ("Sector", "barrio", 82, ""),
    ("place", "quarter"): ("Barrio", "barrio", 72, ""),
    ("place", "neighbourhood"): ("Barrio", "barrio", 66, ""),
    ("place", "hamlet"): ("Barrio", "barrio", 60, ""),
    ("landuse", "residential"): ("Urbanización", "barrio", 50, ""),
    ("aeroway", "terminal"): ("Aeropuerto", "transporte", 100, "aeropuerto"),
    ("amenity", "bus_station"): ("Terminal", "transporte", 80, "terminal|estacion|playon|intercambiador"),
    ("aerialway", "station"): ("Teleférico", "transporte", 85, "teleferi"),
    ("amenity", "hospital"): ("Hospital", "salud", 85, "^hospital|maternidad"),
    ("building", "hospital"): ("Hospital", "salud", 80, "^hospital|maternidad|^cruz roja"),
    ("amenity", "clinic"): ("Clínica", "salud", 60, "^clinica|^centro de salud"),
    ("amenity", "university"): ("Universidad", "educacion", 82, "univers|politecnic|udla|uide|umet|unibe|flacso|facultad latino|altos estudios|espe"),
    ("amenity", "college"): ("Instituto", "educacion", 60, "institu|colegio|univers|conservatorio|unidad educativa|escuela"),
    ("amenity", "school"): ("Colegio", "educacion", 55, "colegio|unidad educativa|escuela|liceo|academia"),
    ("shop", "mall"): ("Centro comercial", "compras", 82, "centro comercial|mall|plaza|shopping|paseo|portal|quicentro|bosque|vergel|vittoria|c c "),
    ("amenity", "marketplace"): ("Mercado", "compras", 75, "mercado|plaza|cuadras|san roque|feria"),
    ("leisure", "stadium"): ("Estadio", "deporte", 78, "estadio|coliseo"),
    ("tourism", "zoo"): ("Zoológico", "ocio", 78, ""),
    ("tourism", "museum"): ("Museo", "cultura", 68, "museo|casa|capilla|centro|yaku|convento"),
    ("amenity", "theatre"): ("Teatro", "cultura", 66, "teatro|casa de la|centro cultural"),
    ("amenity", "courthouse"): ("Juzgado", "gobierno", 66, "judicial|corte|tribunal|palacio"),
    ("amenity", "townhall"): ("Oficina pública", "gobierno", 66, "municipio|administracion|plataforma|registro civil|gobierno|gad|agencia"),
    ("office", "government"): ("Oficina pública", "gobierno", 64, ""),
    ("office", "administrative"): ("Oficina pública", "gobierno", 60, "ministerio|secretaria"),
    ("amenity", "embassy"): ("Embajada", "gobierno", 70, "embajada|consulado"),
    ("office", "diplomatic"): ("Embajada", "gobierno", 70, "embajada|consulado"),
    ("tourism", "attraction"): ("Lugar turístico", "cultura", 68, "monumento|mitad del mundo|parque|balneario|reserva|pululahua|templo|arco"),
    ("tourism", "viewpoint"): ("Mirador", "naturaleza", 62, "^mirador|panecillo"),
    ("leisure", "park"): ("Parque", "naturaleza", 60, "parque|^plaza"),
    ("leisure", "garden"): ("Jardín botánico", "naturaleza", 72, "^jardin botanico"),
    ("place", "square"): ("Plaza", "cultura", 64, "^plaza"),
    ("leisure", "nature_reserve"): ("Reserva", "naturaleza", 60, ""),
    ("amenity", "place_of_worship"): ("Iglesia", "culto", 50, "iglesia|basilica|catedral|capilla|santuario|convento|templo|parroquia"),
}
KEYS = sorted({k for k, _ in KINDS})
OTHER = ("alt_name", "short_name", "official_name", "old_name", "loc_name", "name:es")

# Known places that OpenStreetMap only has as a building or an area.
NAMED = [
    ("^(mall|centro comercial|quicentro|c c) .+|.+ shopping$", ("Centro comercial", "compras", 84)),
    ("^(ministerio del?|secretaria|senescyt|plataforma gubernamental) ", ("Oficina pública", "gobierno", 70)),
    ("^centro de convenciones", ("Centro de convenciones", "cultura", 68)),
]

# The rural parishes of Quito and those next to it, spelled right. The map has
# some twice, as a dot and as an area; the dot is on the main square.
PARISHES = """Alangasí, Amaguaña, Atahualpa, Calacalí, Calderón, Chavezpamba, Checa, Conocoto, Cumbayá, El Quinche,
Gualea, Guangopolo, Guayllabamba, La Merced, Llano Chico, Lloa, Nanegal, Nanegalito, Nayón, Nono, Pacto, Perucho, Pifo,
Píntag, Pomasqui, Puéllaro, Puembo, San Antonio de Pichincha, San José de Minas, Tababela, Tumbaco, Yaruquí, Zámbiza,
Cotogchoa""".replace("\n", " ").split(", ")

# In the map only as areas kilometres wide, or without saying what they are.
PLACED = [
    ("El Quinche", ("Parroquia", "barrio"), (-0.1111, -78.2961), 88),
    ("San Antonio de Pichincha", ("Parroquia", "barrio"), (-0.0085, -78.4477), 88),
    ("Comité del Pueblo", ("Sector", "barrio"), (-0.1218, -78.4663), 82),
    ("La Bota", ("Barrio", "barrio"), (-0.1168, -78.4578), 72),
    ("Plaza Foch", ("Plaza", "cultura"), (-0.2028, -78.4908), 86),
    ("Colegio Montúfar", ("Colegio", "educacion"), (-0.2399, -78.5088), 68),
    ("Centro Comercial Caracol", ("Centro comercial", "compras"), (-0.1765, -78.4860), 82),
]

# Offices that the State closed or merged; the map still has them.
CLOSED = re.compile("coordinador|coordinacion|recursos renovables|relaciones labora|justicia derechos|industrias y prod|"
                    "trabajo y empleo|obras publicas com|senagua|toda una vida|politica$|desarrollo urbano y vivienda|setec|socio empleo")

# Offices everybody calls by their initials.
INITIALS = {"agencia nacional de transito": "ANT", "servicio de rentas internas": "SRI", "instituto ecuatoriano de seguridad social": "IESS"}

# Words that name nothing on their own: "Parque infantil", "Teatro".
EMPTY = set("""parque parques infantil infantiles juegos deportivo barrial teatro al aire libre iglesia iglesias capilla
catolica cristiana evangelica colegio escuela embajada consulado museo mercado hospital clinica dental centro de salud
prueba comercial estadio coliseo cancha futbol instituto universidad terminal estacion conjunto residencial habitacional
urbanizacion barrio casa comunal oficina municipio en proyecto central la el del""".split())

# A dot in each part of the city, to say where a neighbourhood is.
CITY = [
    ("norte de Quito", -0.105, -78.495), ("norte de Quito", -0.14, -78.48), ("norte de Quito", -0.18, -78.485),
    ("centro de Quito", -0.215, -78.508), ("centro de Quito", -0.227, -78.512),
    ("sur de Quito", -0.25, -78.528), ("sur de Quito", -0.28, -78.548), ("sur de Quito", -0.32, -78.555),
    ("Tababela", -0.124, -78.36),
]

# How people say it: name on the map -> (name to show, or None to keep it, other
# names, points it gets for being the one people mean). Fails if a name is gone.
SPOKEN = {
    "Quicentro Shopping": (None, "Quicentro Norte|Quicentro", 10),
    "Quicentro Sur": (None, "Quicentro Shopping Sur", 10),
    "Centro Comercial Iñaquito": (None, "CCI", 8),
    "Mall El Jardin": ("Mall El Jardín", "El Jardín|Centro Comercial El Jardín", 8),
    "Centro Comercial El Bosque": (None, "Mall El Bosque", 8),
    "Centro Comercial El Recreo": (None, "Mall El Recreo|Ciudad Comercial El Recreo", 10),
    "Centro Comercial Atahualpa": (None, "Atahualpa Mall", 0),
    "Aeropuerto Mariscal Sucre": ("Aeropuerto de Quito", "Aeropuerto Internacional Mariscal Sucre|Aeropuerto de Tababela|UIO", 0),
    "Hospital Carlos Andrade Marin IESS": ("Hospital Carlos Andrade Marín", "HCAM|Hospital del IESS|Seguro Social", 10),
    "Hospital Gineco Obstetrico Isidro Ayora": ("Maternidad Isidro Ayora", "Hospital Gineco Obstétrico Isidro Ayora", 10),
    "Hospital del Sur (Enrique Garcés)": ("Hospital Enrique Garcés", "Hospital del Sur", 8),
    "Hospital Pablo Arturo Suarez": ("Hospital Pablo Arturo Suárez", "", 8),
    "Hospital Eugenio Espejo": (None, "HEE", 10),
    "Hospital San Francisco de Quito IESS": (None, "IESS Carcelén", 5),
    "Escuela Politécnica Nacional (EPN)": ("Escuela Politécnica Nacional", "EPN|Politécnica|La Poli", 10),
    "Pontificia Universidad Católica del Ecuador (PUCE)": ("Universidad Católica (PUCE)", "Pontificia Universidad Católica del Ecuador|La Católica", 10),
    "Universidad San Francisco de Quito": (None, "USFQ", 10),
    "Universidad Politécnica Salesiana de Quito (UPS-Q)": ("Universidad Salesiana, campus El Girón", "UPS Girón|Universidad Politécnica Salesiana", 8),
    "Universidad Politécnica Salesiana Campus Sur": ("Universidad Salesiana, campus Sur", "UPS Sur|Universidad Politécnica Salesiana", 6),
    "Universidad Particular Internacional SEK Ecuador": ("Universidad SEK", "UISEK|Universidad Internacional SEK", 6),
    "Universidad Andina Simón Bolívar": (None, "UASB|La Andina", 8),
    "UDLA Granados": (None, "Universidad de las Américas", 8),
    "UDLA Park": (None, "Universidad de las Américas", 6),
    "Colegio Sebastian de Benalcazar": ("Colegio Benalcázar", "Colegio Sebastián de Benalcázar", 10),
    "Universidad De Las Fuerzas Armadas": ("Universidad de las Fuerzas Armadas (ESPE)", "ESPE|Escuela Politécnica del Ejército", 8),
    "Instituo de Altos Estudios Nacionales": ("Instituto de Altos Estudios Nacionales", "IAEN", 0),
    "Embajada de los Estados Unidos de América": (None, "Embajada Americana|Embajada de EEUU|Embajada USA", 10),
    "Senescyt Quito": ("Senescyt", "Secretaría de Educación Superior", 6),
    "Plataforma Gubernamental de Desarrollo Social": (None, "Plataforma Social|Plataforma Gubernamental Sur", 6),
    "Plataforma Gubernamental de Gestión Financiera": (None, "Plataforma Financiera|Plataforma Gubernamental Norte", 6),
    "Complejo judicial Norte": ("Complejo Judicial Norte", "Palacio de Justicia|Función Judicial", 6),
    "Municipio de Quito": (None, "Alcaldía|Palacio Municipal", 10),
    "Basílica Católica del Voto Nacional - Parroquia Sagrado Corazón de Jesús": ("Basílica del Voto Nacional", "La Basílica", 25),
    "TelefériQo": ("Teleférico de Quito", "TelefériQo|Cruz Loma", 5),
    "Monumento a la Mitad del Mundo": ("Mitad del Mundo", "Ciudad Mitad del Mundo|Monumento a la Mitad del Mundo", 25),
    "Mirador Panecillo": ("El Panecillo", "Panecillo|Virgen del Panecillo|Mirador del Panecillo", 25),
    "Terminal Playón de la Marin": ("Playón de La Marín", "La Marín", 12),
    "Terminal Terrestre Urbano e Interprovincial Quitumbe": ("Terminal Terrestre Quitumbe", "", 6),
    "Terminal Terrestre Carcelen": ("Terminal Terrestre Carcelén", "", 6),
    "Estadio Rodrigo Paz Delgado": (None, "Casa Blanca|Estadio de Liga", 8),
    "Estadio Banco Guayaquil": (None, "Estadio de Independiente del Valle", 4),
    "Estadio Gonzalo Pozo Ripalda": (None, "Estadio de Aucas", 6),
    "Parque Metropolitano Guangüiltangua": ("Parque Metropolitano Guangüiltagua", "Parque Metropolitano", 12),
    "Zoo de Quito": ("Zoológico de Guayllabamba", "Zoo de Quito", 6),
    "Plaza de la Independencia": ("Plaza Grande", "Plaza de la Independencia|Centro Histórico", 26),
    "Plaza San Francisco": (None, "San Francisco", 26),
    "Plaza Santo Domingo": (None, "Santo Domingo", 24),
    "Mariscal Sucre": ("La Mariscal", "Mariscal Sucre|La Zona", 20),
    "Mercado Central": (None, "", 10),
    "Hospital General de las Fuerzas Armadas del Ecuador": (
        "Hospital Militar", "Hospital de las Fuerzas Armadas|Hospital General de las Fuerzas Armadas del Ecuador (hospital militar)", 5),
    "Terminal Río Coca": (None, "Río Coca|Estación Río Coca|Bus Terminal Rio Coca", 10),
    "Jardin Botánico de Quito": ("Jardín Botánico de Quito", "Jardín Botánico", 6),
    "Sangolqui": ("Sangolquí", "", 0),
}


def fold(s):
    s = unicodedata.normalize("NFD", s.lower())
    return " ".join(re.findall("[a-z0-9]+", "".join(c for c in s if not unicodedata.combining(c))))


def key(s):
    """What makes two names the same: "C.C. Recreo", "Centro Comercial El Recreo"."""
    return re.sub("^((c c|centro comercial|el|la) )+", "", fold(s))


def title(s):
    """SHOUTED NAMES, as anybody would write them."""
    words = s.lower().split()
    return " ".join(w if i and w in ("de", "del", "la", "las", "los", "el", "y", "e", "en", "a", "al") else "GAD" if w == "gad" else w[:1].upper() + w[1:]
                    for i, w in enumerate(words))


def kind(t):
    """(what it is, icon group, how well known) of a place, or None if it is not one."""
    if "name" not in t or "highway" in t:
        return None
    name = fold(t["name"])
    tagged = (KINDS[k, t[k]] for k in KEYS if (k, t.get(k)) in KINDS)
    found = [k[:3] for k in tagged if re.search(k[3], name)]
    if t.get("building") or t.get("office"):
        found += [k for rule, k in NAMED if re.search(rule, name)]
    return max(found, key=lambda k: k[2], default=None)


def tags_of(part, strings):
    if 2 not in part:
        return {}
    return {strings[k].decode(): strings[v].decode() for k, v in zip(packed(part[2]), packed(part[3]))}


def read_block(args):
    """Named places of a block, and the shape of the ways in [wanted]."""
    path, offset, size, wanted = args
    with open(path, "rb") as f:
        f.seek(offset)
        blob = dict(fields(f.read(size)))
    raw = zlib.decompress(blob[3]) if 3 in blob else blob[1]
    strings, groups, grain = [], [], 100
    for k, v in fields(raw):
        if k == 1:
            strings = [s for _, s in fields(v)]
        elif k == 2:
            groups.append(v)
        elif k == 17:
            grain = v
        elif k in (19, 20) and v:
            raise ValueError("block with an offset: not in Geofabrik extracts")
    points, ways, areas, shapes, nodes = [], [], [], {}, {}
    for group in groups:
        for k, v in fields(group):
            if k == 2:
                dense(v, strings, grain, points, nodes, wanted)
            elif k == 3:
                part = dict(fields(v))
                if wanted is not None:
                    if part[1] in wanted[0]:
                        shapes[part[1]] = list(deltas(part[8]))
                elif 8 in part and kind(t := tags_of(part, strings)):
                    ways.append((t, list(deltas(part[8]))))
            elif k == 4 and wanted is None:
                part = dict(fields(v))
                if 9 in part and kind(t := tags_of(part, strings)):
                    refs = zip(deltas(part[9]), packed(part[10]), packed(part[8]))
                    areas.append((t, [r for r, how, role in refs if how == 1 and strings[role] != b"inner"]))
    return points, ways, areas, shapes, nodes


def dense(buf, strings, grain, points, nodes, wanted):
    part = dict(fields(buf))
    s, w, n, e = BOX
    at = {}
    for i, (id_, la, lo) in enumerate(zip(deltas(part[1]), deltas(part[8]), deltas(part[9]))):
        if wanted is not None:
            if id_ in wanted[1]:
                nodes[id_] = (la * grain * 1e-9, lo * grain * 1e-9)
            continue
        lat, lon = la * grain * 1e-9, lo * grain * 1e-9
        if s <= lat <= n and w <= lon <= e:
            at[i] = (lat, lon)
    if not at or 10 not in part:
        return
    tags, j, index = packed(part[10]), 0, 0
    while j < len(tags):
        kv = {}
        while tags[j]:
            kv[tags[j]] = tags[j + 1]
            j += 2
        j += 1
        if kv and index in at:
            t = {strings[k].decode(): strings[v].decode() for k, v in kv.items()}
            if kind(t):
                points.append((t, at[index]))
        index += 1


def middle(ring):
    """Middle of the box of a shape: near enough to walk to, and always stable."""
    lats, lons = [p[0] for p in ring], [p[1] for p in ring]
    return (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2


def across(ring):
    lats, lons = [p[0] for p in ring], [p[1] for p in ring]
    return math.hypot((max(lats) - min(lats)) * 110574, (max(lons) - min(lons)) * 111320)


def metres(a, b):
    return math.hypot((a[0] - b[0]) * 110574, (a[1] - b[1]) * 111320)


def main(source, date):
    at = blobs(source)
    points, ways, areas, shapes, nodes = [], [], [], {}, {}
    with ProcessPoolExecutor(5) as pool:
        for p, w, a, _, _ in pool.map(read_block, [(source, *x, None) for x in at], chunksize=8):
            points += p
            ways += w
            areas += a
        # Ways come before relations and nodes before ways: ask again for the parts.
        need = {r for _, refs in areas for r in refs}
        for *_, s, _ in pool.map(read_block, [(source, *x, (need, set())) for x in at], chunksize=8):
            shapes.update(s)
        need = {r for _, refs in ways for r in refs} | {r for refs in shapes.values() for r in refs}
        for *_, n in pool.map(read_block, [(source, *x, (set(), need)) for x in at], chunksize=8):
            nodes.update(n)
    found = [(t, p, 0) for t, p in points]
    for t, refs in ways + [(t, [n for r in refs for n in shapes.get(r, [])]) for t, refs in areas]:
        ring = [nodes[r] for r in refs if r in nodes]
        if ring:
            found.append((t, middle(ring), across(ring)))
    places = tidy(found)
    kinds = sorted({p["kind"] for p in places})
    rows = [
        [p["name"], kinds.index(p["kind"]), round(p["at"][0] * 1e5), round(p["at"][1] * 1e5), p["fame"], p["zone"], *p["also"]]
        for p in places
    ]
    head = {"version": date, "source": "OpenStreetMap contributors, ODbL 1.0", "kinds": kinds}
    body = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows)
    OUT.write_text(json.dumps(head, ensure_ascii=False)[:-1] + ', "places": [\n' + body + "\n]}\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} lugares, {OUT.stat().st_size / 1024:.0f} KB")


def same(p, q):
    """Whether two places of the same name are one."""
    area = p["kind"][1] == "barrio"
    if area != (q["kind"][1] == "barrio"):
        return False
    if p["kind"][0] == q["kind"][0] == "Parroquia":
        return True
    return metres(p["at"], q["at"]) < (2500 if area else 600)


def tidy(found):
    """One entry per place, with the name people use and where it is."""
    s, w, n, e = BOX
    out, said = [], set()
    spelled = {fold(p): p for p in PARISHES}
    for t, at, size in found:
        what, group, fame = kind(t)
        name = " ".join(t["name"].split("|")[0].replace('"', " ").split())
        show, more, extra = SPOKEN.get(name, (None, "", 0))
        words = fold(show or name).split()
        if not (s <= at[0] <= n and w <= at[1] <= e) or name not in SPOKEN and EMPTY.issuperset(words) or words[0] in ("manzana", "lote", "bloque"):
            continue
        if what == "Teleférico" and at[1] < -78.525:
            continue  # the station at the top: no bus gets there
        if group == "gobierno" and CLOSED.search(fold(name)):
            continue
        # The whole district as if it were one more neighbourhood, a corner shop,
        # a lot without buildings.
        if fold(name) == "quito" and what != "Ciudad" or what == "Mercado" and re.match("(micro|mini) ?m|bar ", fold(name)) \
                or words[0] == "terrenos":
            continue
        also = [x.strip() for k in OTHER for x in t.get(k, "").split(";")]
        if what == "Sector" and t["place"] != "suburb" and fold(name) in spelled:
            what, name, fame = "Parroquia", spelled[fold(name)], 88
        elif what == "Urbanización" and size < 150 or what == "Parque" and size < 60 and "wikidata" not in t:
            continue
        elif what in ("Colegio", "Instituto") and words[0] in ("colegio", "unidad", "escuela"):
            what = "Colegio"
        # Big or in Wikidata: more people look for it.
        if group != "barrio":
            fame += ("wikidata" in t) * 6 + (size > 250) * 4
        if name in SPOKEN:
            said.add(name)
            also = [name, *more.split("|"), *also] if show else [*more.split("|"), *also]
            name, fame = show or name, fame + extra
        elif name.islower() or len(name) > 6 and sum(c.isupper() for c in name) > 0.7 * sum(c.isalpha() for c in name):
            name = title(name)
        else:  # "Hospital COMITE DEL PUEBLO"
            name = re.sub(r"\b(?:[^\W\d_a-z]{2,} )+[^\W\d_a-z]{5,}\b", lambda m: title(m[0]) if m[0].isupper() else m[0], name)
        name = re.sub(r"(?<=\w )(?<!La )(?:De|Del|Y|En)(?= \w)", lambda m: m[0].lower(), name)
        if what == "Parque" and words[0] == "plaza":
            what, group = "Plaza", "cultura"
        elif what == "Mercado" and not re.search("mercado|feria|plaza|centro", fold(name)):
            name = f"Mercado {name}"
        also += [short for long, short in INITIALS.items() if long in fold(t["name"])]
        out.append({"name": spell(name), "kind": (what, group), "at": at, "fame": min(fame, 100), "also": also, "size": size})
    if gone := SPOKEN.keys() - said:
        raise SystemExit(f"ya no están en el mapa: {sorted(gone)}")
    out += [{"name": n, "kind": k, "at": at, "fame": f, "also": [], "size": 0} for n, k, at, f in PLACED]
    # The same place drawn twice: keep the best known one, and the biggest; of a
    # parish, the dot on its square.
    out.sort(key=lambda p: (-p["fame"], p["size"] if p["kind"][0] == "Parroquia" else -p["size"], p["name"], p["at"]))
    grid, kept = {}, []
    for p in out:
        if any(same(p, q) for q in grid.get(key(p["name"]), [])):
            continue
        names = {fold(p["name"])}
        p["also"] = [a for a in p["also"] if fold(a) and not (fold(a) in names or names.add(fold(a)))]
        for x in {*map(key, names)}:
            grid.setdefault(x, []).append(p)
        kept.append(p)
    hubs = [(p["name"], *p["at"]) for p in kept if p["kind"][0] == "Parroquia" or p["name"] == "Sangolquí"] + CITY
    for p in kept:
        p["zone"] = min((h for h in hubs if h[0] != p["name"]), key=lambda h: metres(p["at"], h[1:]))[0]
    return sorted(kept, key=lambda p: (-p["fame"], fold(p["name"]), p["at"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
