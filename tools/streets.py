"""Quito's street network, as read by osm_pbf.py, in local metres."""
import functools
import json
import math
import pathlib
import re
import unicodedata

DATA = pathlib.Path(__file__).resolve().parent.parent / "data" / "transit_uio.json"
LAT0 = -0.2
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110540

DRIVABLE = {
    "motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary",
    "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
}


def xy(p):
    return p[1] * KX, p[0] * KY


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def project(p, a, b):
    """Closest point of segment [a]-[b] to [p]: (distance, t, point)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    q = (a[0] + dx * t, a[1] + dy * t)
    return dist(p, q), t, q


@functools.lru_cache(1)
def read(path):
    """The file osm_pbf.py wrote."""
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def load(path):
    """(positions by node id, ways, barriers by node id)."""
    raw = read(path)
    return {int(i): xy(p) for i, p in raw["nodes"].items()}, raw["ways"], {int(i): g for i, g in raw["gates"].items()}


class Segments:
    """Finds the segments near a point."""

    def __init__(self, cell=100):
        self.cell, self.grid = cell, {}

    def add(self, a, b, item):
        c = self.cell
        for x in range(int(min(a[0], b[0]) // c), int(max(a[0], b[0]) // c) + 1):
            for y in range(int(min(a[1], b[1]) // c), int(max(a[1], b[1]) // c) + 1):
                self.grid.setdefault((x, y), []).append((a, b, item))

    def near(self, p, r):
        """(distance, t, point, a, b, item) within [r], nearest first."""
        c, out = self.cell, {}
        for x in range(int((p[0] - r) // c), int((p[0] + r) // c) + 1):
            for y in range(int((p[1] - r) // c), int((p[1] + r) // c) + 1):
                for a, b, item in self.grid.get((x, y), ()):
                    d, t, q = project(p, a, b)
                    if d <= r:
                        out[a, b, id(item)] = (d, t, q, a, b, item)
        return sorted(out.values(), key=lambda h: h[0])


# Spelling mistakes seen in OpenStreetMap names of Quito.
SPELLING = {
    "abdon": "Abdón", "aerea": "Aérea", "aguila": "Águila", "aguillera": "Aguilera", "agustin": "Agustín",
    "ajavi": "Ajaví", "alamos": "Álamos", "alangasi": "Alangasí", "alban": "Albán", "alcantara": "Alcántara",
    "alcazar": "Alcázar", "alegria": "Alegría", "alejando": "Alejandro", "aleman": "Alemán", "alfaroop": "Alfaro",
    "alvarez": "Álvarez", "alvaro": "Álvaro", "amagasi": "Amagasí", "americas": "Américas", "andres": "Andrés",
    "angel": "Ángel", "angeles": "Ángeles", "apostolica": "Apostólica", "aragon": "Aragón", "arbol": "Árbol",
    "asis": "Asís", "avila": "Ávila", "avionsito": "Avioncito", "balcon": "Balcón", "barbara": "Bárbara",
    "basica": "Básica", "batan": "Batán", "belgica": "Bélgica", "benalcazar": "Benalcázar",
    "benalcazár": "Benalcázar", "benitez": "Benítez", "biblica": "Bíblica", "bilingue": "Bilingüe", "bnco": "Banco",
    "bolivar": "Bolívar", "britanico": "Británico", "cajon": "Cajón", "calacali": "Calacalí", "calderon": "Calderón",
    "capitan": "Capitán", "capuli": "Capulí", "carcelen": "Carcelén", "carpinteria": "Carpintería",
    "carrion": "Carrión", "catolica": "Católica", "celula": "Célula", "cerveceria": "Cervecería", "cesar": "César",
    "chacon": "Chacón", "chaquinan": "Chaquiñán", "chavez": "Chávez", "chiviqui": "Chiviquí", "clinica": "Clínica",
    "cochasqui": "Cochasquí", "colibri": "Colibrí", "collaqui": "Collaquí", "comite": "Comité",
    "compania": "Compañía", "compañia": "Compañía", "condor": "Cóndor", "condores": "Cóndores",
    "coperativa": "Cooperativa", "corazon": "Corazón", "cordova": "Córdova", "cristobal": "Cristóbal",
    "cumanda": "Cumandá", "cumbaya": "Cumbayá", "cárcelèn": "Carcelén", "dario": "Darío", "davila": "Dávila",
    "defensoria": "Defensoría", "desvio": "Desvío", "dia": "Día", "dias": "Días", "direccion": "Dirección",
    "dominguez": "Domínguez", "echeverria": "Echeverría", "ecologico": "Ecológico", "ecovia": "Ecovía",
    "eden": "Edén", "educacion": "Educación", "educaión": "Educación", "ejercito": "Ejército",
    "electrica": "Eléctrica", "elias": "Elías", "enriquez": "Enríquez", "evangelica": "Evangélica",
    "evangelicas": "Evangélicas", "expocisiones": "Exposiciones", "fabian": "Fabián", "facultada": "Facultad",
    "felix": "Félix", "fernandez": "Fernández", "ferrea": "Férrea", "fiscalia": "Fiscalía", "futbol": "Fútbol",
    "garantias": "Garantías", "garces": "Garcés", "garcia": "García", "garzon": "Garzón", "genova": "Génova",
    "german": "Germán", "gomez": "Gómez", "gonzalez": "González", "guajalo": "Guajaló", "guamani": "Guamaní",
    "guzman": "Guzmán", "habitat": "Hábitat", "heroes": "Héroes", "historico": "Histórico", "ilalo": "Ilaló",
    "indoamerica": "Indoamérica", "ingenieria": "Ingeniería", "itchimbia": "Itchimbía", "jardin": "Jardín",
    "jarrin": "Jarrín", "jerrusalem": "Jerusalén", "jerusalen": "Jerusalén", "jesus": "Jesús",
    "jijon": "Jijón", "jimenez": "Jiménez",
    "joaquin": "Joaquín", "jose": "José", "juarez": "Juárez", "julian": "Julián", "leiton": "Leitón",
    "linea": "Línea", "lopez": "López", "lucia": "Lucía", "lumbisi": "Lumbisí", "magadalena": "Magdalena",
    "malaga": "Málaga", "manosca": "Mañosca", "maria": "María", "marin": "Marín", "marriot": "Marriott",
    "martin": "Martín", "mecanica": "Mecánica", "mejia": "Mejía", "mexico": "México", "mision": "Misión",
    "hosptial": "Hospital", "metroplitana": "Metropolitana",
    "monteserrin": "Monteserrín", "montufar": "Montúfar", "moran": "Morán", "mortinos": "Mortiños",
    "musica": "Música", "napoleon": "Napoleón", "nayon": "Nayón", "nicolas": "Nicolás", "ninio": "Niño",
    "nuñez": "Núñez", "obstetrico": "Obstétrico", "octubre": "Octubre", "odontologica": "Odontológica",
    "orion": "Orión", "orquideas": "Orquídeas", "pacifico": "Pacífico", "paez": "Páez", "panaderia": "Panadería",
    "panama": "Panamá", "paraiso": "Paraíso", "perdo": "Pedro", "perez": "Pérez", "pintag": "Píntag", "pio": "Pío",
    "pisuli": "Pisulí", "placido": "Plácido", "policia": "Policía", "polit": "Pólit", "politecnica": "Politécnica",
    "politecnico": "Politécnico", "porton": "Portón", "practica": "Práctica", "providemcia": "Providencia",
    "publica": "Pública", "pucara": "Pucará", "puengasi": "Puengasí", "punin": "Punín", "purisimo": "Purísimo",
    "pusuqui": "Pusuquí", "quiropractica": "Quiropráctica", "ramon": "Ramón", "raul": "Raúl", "rene": "René",
    "replica": "Réplica", "republica": "República", "revisison": "Revisión", "rincon": "Rincón", "rio": "Río",
    "rita": "Rita", "rocio": "Rocío", "rodriguez": "Rodríguez", "roldos": "Roldós", "rosaspamba": "Rosapamba",
    "ruminahui": "Rumiñahui", "saenz": "Sáenz", "sangolqui": "Sangolquí", "santisima": "Santísima",
    "sebastian": "Sebastián", "secretaria": "Secretaría", "semaforo": "Semáforo", "septima": "Séptima",
    "simon": "Simón", "sinai": "Sinaí", "suarez": "Suárez", "tablon": "Tablón", "tecnico": "Técnico",
    "tecnologica": "Tecnológica", "tecnologico": "Tecnológico", "telegrafo": "Telégrafo", "teran": "Terán",
    "tipan": "Tipán", "tomas": "Tomás", "transito": "Tránsito", "trebol": "Trébol", "triangulo": "Triángulo",
    "tufino": "Tufiño", "ultimos": "Últimos", "union": "Unión", "urbanizacion": "Urbanización", "vasquez": "Vásquez",
    "via": "Vía", "vidrieria": "Vidriería", "vina": "Viña", "yanez": "Yánez", "yaruqui": "Yaruquí",
    "zambiza": "Zámbiza", "zoologico": "Zoológico",
    # Slips of the map, not only missing accents.
    "balconcesto": "Baloncesto", "intituto": "Instituto", "naciónal": "Nacional", "socail": "Social",
    "técnologico": "Tecnológico", "técnológico": "Tecnológico",
}
# Spanish only leans its accents one way: "Sucumbìos" is a slip of the keyboard.
ACUTE = str.maketrans("àèìòùÀÈÌÒÙ", "áéíóúÁÉÍÓÚ")
SMALL = {"cerca", "de", "del", "la", "las", "los", "el", "y", "e", "al", "a", "en"}


def spell(s):
    """Only the spelling: 'Colegio Mejia' -> 'Colegio Mejía', 'educacion' -> 'educación'."""
    def fix(m):
        word = m[0]
        good = SPELLING.get(word.lower(), word)
        return good.lower() if word.islower() else good.upper() if word.isupper() else good
    return re.sub(r"[^\W\d_]+", fix, s)


def title(s):
    """'casa de la cultura' -> 'Casa de la Cultura'; codes stay as they are,
    and so does an article already in capitals ('Entrada a La Tolita')."""
    s = s.translate(ACUTE)
    s = re.sub(r"\b[^\W\d_]{5,}\b", lambda m: m[0].capitalize() if m[0].isupper() and m[0] != "CATAR" else m[0], s)
    s = re.sub(r"[^\W\d_]+", lambda m: SPELLING.get(m[0].lower(), m[0]), s)
    s = re.sub(r"\b([Dd]e) (Los|Las|La)\b", lambda m: f"{m[1]} {m[2].lower()}", s)
    return " ".join(
        w.lower() if i and w in ("De", "Del", "DE", "DEL")
        else w if any(c.isdigit() for c in w) or (w.isupper() and len(w) > 1)
        else w if i and w in SMALL
        else w[:1].upper() + w[1:]
        for i, w in enumerate(s.split())
    )


def street(name):
    """The name people use: 'Avenida 10 de Agosto' -> 'Av. 10 de Agosto'."""
    name = re.sub(r"\s+", " ", name.split(";")[0]).strip()
    name = re.sub(r"^(calle|c\.) ", "", name, flags=re.I)
    name = re.sub(r"^(avenida|avda\.?|ave?\.?) ", "Av. ", name, flags=re.I)
    name = re.sub(r"^Av\. (la|el) ", lambda m: f"Av. {m[1].capitalize()} ", name)
    name = re.sub(r"^(pasaje|pje\.?|psje\.?) ", "Pasaje ", name, flags=re.I)
    return title(name)


def key(name):
    """Two spellings of one street give the same key."""
    s = unicodedata.normalize("NFD", street(name).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"^(av\.|pasaje) ", "", s)
    return re.sub(r"^(de los|de las|de la|del|de|los|las|la|el) ", "", s)


def is_code(name):
    """'N65F', 'Oe5', 'G': on the sign, but nobody says it."""
    return len(key(name)) < 2 or bool(re.match(r"^(av\. |pasaje )?(n|s|e|oe|sn|no )?\d+[ -]?[a-z]{0,3}$", street(name).lower()))
