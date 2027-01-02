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
import pathlib
import re
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osm_named import metres, named  # noqa: E402
from osm_pbf import BOX  # noqa: E402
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
    ("amenity", "school"): ("Colegio", "educacion", 55, "colegio|unidad educativa|^u ?e |escuela|liceo|academia"),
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

# In the map only as areas kilometres wide, as a street, as somewhere else with
# the same name, or without saying what they are.
PLACED = [
    ("La Y", ("Sector", "barrio"), (-0.1675, -78.4871), 84),  # 10 de Agosto, América and La Prensa
    ("La Ronda", ("Lugar turístico", "cultura"), (-0.2243, -78.5138), 86, "Calle La Ronda", "Calle de la Ronda"),
    ("El Quinche", ("Parroquia", "barrio"), (-0.1111, -78.2961), 88),
    ("San Antonio de Pichincha", ("Parroquia", "barrio"), (-0.0085, -78.4477), 88),
    ("Comité del Pueblo", ("Sector", "barrio"), (-0.1218, -78.4663), 82),
    ("La Bota", ("Barrio", "barrio"), (-0.1168, -78.4578), 72),
    ("Plaza Foch", ("Plaza", "cultura"), (-0.2028, -78.4908), 86),
    ("Colegio Montúfar", ("Colegio", "educacion"), (-0.2399, -78.5088), 68),
    ("Centro Comercial Caracol", ("Centro comercial", "compras"), (-0.1765, -78.4860), 82),
    ("Plaza de Toros Quito", ("Lugar turístico", "cultura"), (-0.1630, -78.4841), 78, "Plaza de Toros Iñaquito", "Plaza Monumental"),
    ("Mercado Mayorista", ("Mercado", "compras"), (-0.2713, -78.5349), 86, "Mercado Mayorista de Quito"),
    ("Banco Central del Ecuador", ("Oficina pública", "gobierno"), (-0.2156, -78.5049), 78, "BCE"),
    ("Cemexpo", ("Centro de convenciones", "cultura"), (-0.0315, -78.4542), 76, "Centro de Exposiciones Cemexpo"),
    ("EPMAPS", ("Oficina pública", "gobierno"), (-0.1902, -78.4905), 76, "EPMAPS Agua de Quito", "Empresa de Agua Potable", "EMAAP"),
    ("Prefectura de Pichincha", ("Oficina pública", "gobierno"), (-0.2132, -78.5038), 86, "Consejo Provincial de Pichincha", "Gobierno Provincial de Pichincha"),
    ("Cancillería", ("Oficina pública", "gobierno"), (-0.2025, -78.4976), 84, "Ministerio de Relaciones Exteriores y Movilidad Humana"),
    ("Tribunal Contencioso Electoral", ("Oficina pública", "gobierno"), (-0.1744, -78.4747), 70, "TCE"),
    ("Templo de la Patria", ("Museo", "cultura"), (-0.2193, -78.5273), 76, "Cima de la Libertad", "Museo Templo de la Patria"),
    ("Monumento al Choclo", ("Monumento", "cultura"), (-0.3340, -78.4404), 78, "El Choclo", "Choclo de Sangolquí"),
    ("Peaje de la Autopista General Rumiñahui", ("Referencia", "barrio"), (-0.2436, -78.4853), 76, "El Peaje"),
    ("SRI Salinas", ("Oficina pública", "gobierno"), (-0.2079, -78.5008), 76, "Servicio de Rentas Internas"),
    ("UDLA Queri", ("Universidad", "educacion"), (-0.1674, -78.4709), 84, "Universidad de las Américas"),
    ("Puente del Guambra", ("Referencia", "barrio"), (-0.2064, -78.4994), 76, "El Guambra"),
    ("Redondel del Ciclista", ("Referencia", "barrio"), (-0.1631, -78.4628), 76, "El Ciclista"),
    ("La Concepción", ("Sector", "barrio"), (-0.1505, -78.4908), 80),
    ("El Inca", ("Sector", "barrio"), (-0.1544, -78.4768), 82, "Plaza El Inca", "Redondel de El Inca"),
]

# Neighbourhoods people name every day and the map does not mark as such. Each
# one is where at least two things that carry its name are together: a stop of
# ours, a health centre, a police post, a church, a park.
SECTORS = """
Pisulí -0.0900 -78.5185
La Roldós -0.0842 -78.5096 |Jaime Roldós
Colinas del Norte -0.0950 -78.5110
La Planada -0.0960 -78.5182
San Enrique de Velasco -0.1020 -78.5095 |Velasco
San Vicente de la Florida -0.1459 -78.5080
La Pulida -0.1390 -78.5045
Andalucía -0.1396 -78.4965
Quito Tenis -0.1645 -78.4900
Los Sauces -0.1704 -78.4762
Dammer -0.1488 -78.4749
Amagasí del Inca -0.1370 -78.4577
Collaloma -0.1265 -78.4778
La Delicia -0.1152 -78.4925
Ponceano -0.0994 -78.4808 |Ponceano Alto
Balcón del Norte -0.0941 -78.4815
Carcelén Alto -0.0881 -78.4699
Carcelén Bajo -0.0767 -78.4628
Los Mastodontes -0.0809 -78.4587
Pusuquí -0.0676 -78.4629
Marianas -0.0883 -78.4267 |Marianas de Calderón
Luz y Vida -0.0730 -78.4400
La Comuna -0.1882 -78.5163 |Santa Clara de San Millán
La Gasca -0.1940 -78.5079
Toctiuco -0.2080 -78.5232
El Placer -0.2130 -78.5205
El Tejar -0.2144 -78.5168
La Colmena -0.2252 -78.5273
La Loma Grande -0.2253 -78.5115 |Loma Grande
El Dorado -0.2175 -78.4925
El Trébol -0.2328 -78.5040
Luluncoto -0.2329 -78.5073
Monjas -0.2318 -78.4912
Obrero Independiente -0.2465 -78.4884
Collacoto -0.2472 -78.4828 |San Miguel de Collacoto
Alpahuasi -0.2443 -78.5103
Chiriyacu -0.2487 -78.5183
La Forestal -0.2548 -78.5044
Marcopamba -0.2456 -78.5361
La Raya -0.2527 -78.5265
Ciudadela Atahualpa -0.2500 -78.5275
El Pintado -0.2460 -78.5343
La Santiago -0.2505 -78.5400 |Ciudadela Santiago
Ciudadela Tarqui -0.2557 -78.5527 |Tarqui
La Gatazo -0.2626 -78.5471
La Biloxi -0.2575 -78.5437
Ciudadela La Internacional -0.2650 -78.5315
La Clemencia -0.2638 -78.5219
Oriente Quiteño -0.2770 -78.5159
Lucha de los Pobres -0.2862 -78.5320
Guajaló -0.2880 -78.5373
Las Cuadras -0.2867 -78.5489
Ciudadela Ibarra -0.2962 -78.5650
Quitumbe -0.2960 -78.5475 |Ciudad Quitumbe
Martha Bucaram -0.3048 -78.5655
Pueblo Unido -0.2987 -78.5312
El Conde -0.3041 -78.5397
Ciudadela del Ejército -0.3062 -78.5530 |Ejército Nacional
La Bretaña -0.3117 -78.5471
Tréboles del Sur -0.3120 -78.5354
El Beaterio -0.3185 -78.5400
Caupicho -0.3288 -78.5368
Ontaneda -0.2988 -78.5087
La Hospitalaria -0.2793 -78.4737
El Triángulo -0.3000 -78.4598
Capelo -0.3086 -78.4558
Fajardo -0.3417 -78.4665
El Tingo -0.2871 -78.4400
La Morita -0.2142 -78.3844
El Arenal -0.2047 -78.3780
Rumihuaico -0.2218 -78.3968
"""
for line in SECTORS.strip().splitlines():
    name, lat, lng, more = re.fullmatch(r"(.+?) (-\S+) (-\S+) ?(.*)", line).groups()
    PLACED.append((name, ("Sector", "barrio"), (float(lat), float(lng)), 74, *filter(None, more.split("|"))))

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
    ("norte de Quito", -0.085, -78.468), ("norte de Quito", -0.105, -78.495), ("norte de Quito", -0.14, -78.48),
    ("norte de Quito", -0.18, -78.485),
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
    "Parque Bicentenario": (None, "Aeropuerto viejo|Antiguo aeropuerto|Viejo aeropuerto", 20),
    "Hospital Oncológico de Solca": ("Hospital de Solca", "Hospital Oncológico|Solca", 8),
    "Instituto Tecnológico Superior Cordillera": (None, "ITSCO|Instituto Cordillera", 10),
    "Mena 2": (None, "Mena Dos|La Mena Dos", 8),
    "Venceremos I": (None, "Venceremos", 0),
    "Universidad UTE": (None, "UTE|Universidad Tecnológica Equinoccial", 0),
    "Iglesia El Carmen Alto": (None, "Convento del Carmen Alto|Monasterio del Carmen Alto|Museo del Carmen Alto", 18),
    "Estación Flota Imbabura": ("Flota Imbabura", "Cooperativa Flota Imbabura", 0),
    "Casa de la Cultura Ecuatoriana": (None, "Teatro Nacional|Ágora de la Casa de la Cultura|CCE", 10),
    "Iglesia Católica Santa Teresita del Niño Jesús": ("Iglesia de Santa Teresita", "", 14),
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


def main(source, date):
    stops = [(x["lat"], x["lng"]) for x in json.loads(OUT.with_name("transit_uio.json").read_text(encoding="utf-8"))["stops"]]
    places = tidy([(t, at, size) for t, at, size, _ in named(source, kind)], stops)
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


def tidy(found, stops):
    """One entry per place, with the name people use and where it is."""
    s, w, n, e = BOX
    out, said = [], set()
    spelled = {fold(p): p for p in PARISHES}
    for t, at, size in found:
        what, group, fame = kind(t)
        name = " ".join(t["name"].split("|")[0].replace('"', " ").split())
        show, more, extra = SPOKEN.get(name, (None, "", 0))
        full = re.sub(r"^U\.? ?E\.? (?=\w)", "Unidad Educativa ", name)
        words = fold(show or full).split()
        if not (s <= at[0] <= n and w <= at[1] <= e) or name not in SPOKEN and EMPTY.issuperset(words) or words[0] in ("manzana", "lote", "bloque"):
            continue
        if what == "Teleférico" and at[1] < -78.525:
            continue  # the station at the top: no bus gets there
        if group == "gobierno" and CLOSED.search(fold(name)):
            continue
        if fold(name).startswith("metro estacion "):
            continue  # the network has its own stops, and only one of them came in
        # The whole district as if it were one more neighbourhood, a corner shop,
        # a lot without buildings.
        if fold(name) == "quito" and what != "Ciudad" or what == "Mercado" and re.match("(micro|mini) ?m|bar ", fold(name)) \
                or words[0] == "terrenos":
            continue
        also = [x.strip() for k in OTHER for x in t.get(k, "").split(";")]
        # The café inside the building is not another name of the building.
        also = [x for x in also if not fold(x).startswith("cafe ")]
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
        elif full != name:
            name = full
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
    out += [{"name": n, "kind": k, "at": at, "fame": f, "also": also, "size": 0} for n, k, at, f, *also in PLACED]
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
    # Of two neighbourhoods with the same name, the one with the buses comes first.
    called = {}
    for p in kept:
        if p["kind"][1] == "barrio" and p["kind"][0] not in ("Parroquia", "Ciudad"):
            called.setdefault(key(p["name"]), []).append((sum(metres(p["at"], x) < 900 for x in stops), p))
    for twins in called.values():
        (most, best), (first, known) = max(twins, key=lambda t: t[0]), max(twins, key=lambda t: t[1]["fame"])
        if best is not known and most >= max(10, 3 * first):
            best["fame"] = known["fame"] + 2
    hubs = [(p["name"], *p["at"]) for p in kept if p["kind"][0] == "Parroquia" or p["name"] == "Sangolquí"] + CITY
    for p in kept:
        p["zone"] = min((h for h in hubs if h[0] != p["name"]), key=lambda h: metres(p["at"], h[1:]))[0]
    return sorted(kept, key=lambda p: (-p["fame"], fold(p["name"]), p["at"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
