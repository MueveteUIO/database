"""How far each line can be believed: who says it runs, and how old that is.

    python -I tools/trust.py [--write]

A rider left at a stop by a bus that no longer runs does not come back. So
nothing is taken from one voice, and the less a voice has to lose, the harder it
is tested (docs/FUENTES.md tells it in full):

    the city or its own operator                3      enough alone
    the contract the city signed with it        2      enough, barely
    the company that runs the line              2      enough, barely
    the law that sets its price                 1.5    needs one more: a price is not a bus
    the press, a study, the map                 1      needs two more
    another app, an encyclopaedia               0      tells where to look
    a rider's comment                           1/3    never more than 1 in all

The contract says what the company has to run, not what it runs, so it weighs
less than a notice of the city. It is the city that publishes it: the two count
as one voice. Each publisher counts once, by its best witness, and what we published ourselves
never does, wherever a search finds it. Everything but a price or a contract in force ages:
whole for two years, half until the sixth, nothing after that. The date is the
one of the fact: a note of 2012 that a site shows with today's date is of 2012.
A witness against takes away.

>>> points([("municipio", "2026-11-18")], "2027-01-02")
3.0
>>> points([("mapa", "2026-08-01"), ("mapa", "2026-09-01")], "2027-01-02")  # one publisher
1.0
>>> points([("municipio", "2021-10-22"), ("mapa", "2026-08-01")], "2027-01-02")
2.5
>>> points([("operadora", "2013-06-30")], "2027-01-02")
0.0
>>> round(points([("pasajeros", "2026-04-01")] * 40, "2027-01-02"), 2)  # forty comments
1.0
>>> level(points([("pasajeros", "2026-04-01")] * 40 + [("app", "2026-12-01")], "2027-01-02"))
'debil'
>>> points([("contrato", "2025-10-21"), ("municipio", "2021-10-22"), ("mapa", "2026-08-01")], "2027-01-02")
3.0
>>> level(3), level(2.5), level(1.5)
('confirmada', 'respaldada', 'debil')
>>> level(points([("tarifa", "2026-09")], "2027-01-02"))  # priced, and nobody saw it
'debil'

Idempotent. Run it last: it reads what the others wrote.
"""
import collections
import datetime
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # -I drops it
import announced  # noqa: E402
import catalog  # noqa: E402
import contracts  # noqa: E402
import section_fares  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "transit_uio.json"

WEIGHT = {"municipio": 3, "contrato": 2, "operadora": 2, "tarifa": 1.5, "prensa": 1, "estudio": 1, "mapa": 1, "app": 0, "pasajeros": 1 / 3}
CROWD = 1  # all the riders together
CONFIRMED, BACKED = 3, 2
AGELESS = {"tarifa", "contrato"}
VOICE = {"contrato": "municipio"}  # who speaks


def age(kind, date, today):
    """How much is left of a witness of [date] (year, year-month or day)."""
    if kind in AGELESS:
        return 1
    y, m, d = (list(map(int, date.split("-"))) + [1, 1])[:3]
    years = (datetime.date.fromisoformat(today) - datetime.date(y, m, d)).days / 365.25
    return 1 if years <= 2 else 0.5 if years <= 6 else 0


def points(witnesses, today, against=0):
    best, crowd = collections.Counter(), 0.0
    for kind, date in witnesses:
        worth = WEIGHT[kind] * age(kind, date, today)
        if kind == "pasajeros":
            crowd += worth
        else:
            voice = VOICE.get(kind, kind)
            best[voice] = max(best[voice], worth)
    return float(sum(best.values()) + min(crowd, CROWD) - against)


def level(p):
    return "confirmada" if p >= CONFIRMED else "respaldada" if p >= BACKED else "debil"


# ------------------------------------------------------------- the witnesses

# Where each was read, for meta.sources.
SOURCES = [
    {"name": "Secretaría de Movilidad de Quito – Contratos de operación de las compañías, anexos 2-1 y 2-2 (21-oct-2025)",
     "url": contracts.FOLDERS},
    {"name": "Secretaría de Movilidad de Quito – Operadoras y rutas del transporte urbano (oct-2021, copia archivada)",
     "url": "https://web.archive.org/web/20211022033233/https://secretariademovilidad.quito.gob.ec/index.php/intracantonal-urbano"},
    {"name": "Quito Informa – El bus de Guápulo llega al Metro y a la Ecovía (2-dic-2025)",
     "url": "https://www.quitoinforma.gob.ec/2025/12/02/guapulo-ya-tiene-conexion-con-el-metro-y-ecovia-extension-de-ruta-de-transporte-acerca-a-mas-de-4-700-vecinos/"},
]

# The city's own list of urban routes, by company.
CITY_2021 = "2021-10-22"
LISTED_2021 = set("""
ali_carapungo_eloyalfaro ali_la_ofelia_atucucho ali_la_ofelia_calacali ali_la_ofelia_colinas_del_norte
ali_la_ofelia_la_pampa ali_la_ofelia_la_planada ali_la_ofelia_la_roldos ali_la_ofelia_pisuli ali_la_ofelia_zabala
ali_la_ofelia_mitad_del_mundo ali_q024_carcelen ali_q025_carapungo ali_q08_calderon ali_seminario_mayor_el_placer
bus_061_ejido_carcelen bus_144_guamani_marin bus_21_de_julio_109 bus_21_de_julio_109a bus_21_de_julio_109b
bus_6_de_diciembre_014 bus_6_de_diciembre_036 bus_7_de_mayo_033 bus_aguila_dorada_153 bus_aguila_dorada_156
bus_alborada_comite_marin bus_bellavista_002 bus_bellavista_006 bus_catar_062 bus_catar_064 bus_catar_130
bus_catar_carcelen_marin bus_central_norte_039 bus_central_norte_041 bus_central_norte_051 bus_colectrans_134
bus_compania_quito_021 bus_compania_quito_056 bus_condor_mirador_155 bus_disutran_032 bus_disutran_034
bus_disutran_r17 bus_disutran_r21 bus_disutran_r4 bus_disutran_r5 bus_guadalajara_pueblo_blanco
bus_juan_pablo_ii_038 bus_juan_pablo_ii_121 bus_juan_pablo_ii_126 bus_latina_068 bus_latina_r12
bus_llano_grande_248 bus_lujoturissa_075 bus_lujoturissa_076 bus_mariscal_sucre_084
bus_mariscal_sucre_085 bus_metrotrans_140 bus_metrotrans_141 bus_monserrat_031 bus_monserrat_063 bus_nacional_025
bus_paquisha_074 bus_paquisha_106 bus_pichincha_057 bus_pichincha_r2 bus_quiteno_libre_118 bus_quiteno_libre_119
bus_quitumbe_008 bus_quitumbe_050 bus_quitumbe_115 bus_quitumbe_137 bus_rapitrans_154 bus_reino_de_quito_093
bus_reino_de_quito_096 bus_san_carlos_051 bus_san_carlos_053 bus_san_carlos_088 bus_san_carlos_089
bus_san_cristobal_018 bus_san_cristobal_029 bus_san_francisco_de_chillogallo_027
bus_san_francisco_de_chillogallo_r10 bus_san_francisco_de_chillogallo_r11
bus_san_juan_de_calderon_245 bus_san_juan_de_calderon_246
bus_san_juan_de_calderon_247 bus_semgyllfor_069 bus_serviagosto_r18 bus_setramas_059 bus_setramas_r01
bus_setramas_r03 bus_transalfa_131 bus_transalfa_131a bus_transalfa_132 bus_transhemisfericos_066
bus_transhemisfericos_207 bus_transhemisfericos_208 bus_transheroica_044 bus_transheroica_044a bus_transheroica_049
bus_transheroica_146 bus_translatinos_135 bus_transmetropoli_082 bus_transmetropoli_083 bus_transplaneta_012
bus_transplaneta_040 bus_transplaneta_046 bus_transplaneta_046a bus_transplaneta_078 bus_transplaneta_078a
bus_transplaneta_078b bus_transplaneta_078c bus_transporsel_097 bus_transporsel_098 bus_transporsel_099
bus_transzeta_090 bus_transzeta_151 bus_transzeta_152 bus_vencedores_de_pichincha_005
bus_vencedores_de_pichincha_024 bus_vencedores_de_pichincha_028 bus_vencedores_de_pichincha_047
bus_vencedores_de_pichincha_054 bus_vencedores_de_pichincha_054a bus_victoria_002 bus_victoria_019
""".split())

# The routes the city said, in October 2025, it had changed and were running.
CITY_2025 = "2025-10-22"
LISTED_2025 = set("""
bus_reino_de_quito_096 bus_central_norte_051 ali_la_ofelia_atucucho bus_central_norte_039 bus_central_norte_041
bus_catar_130 bus_san_carlos_053 bus_disutran_r17 bus_disutran_r21
inter_argelia_hospitalaria
inter_lloa_quitumbe inter_termas_san_francisco inter_libvalle_san_francisco inter_expresantisana_san_francisco
corr_ccn corr_suroccidental
""".split())

# The notices of the operator name the circuits that run.
CIRCUITS, LINE_1 = "2026-12-02", "2026-12-23"
FEEDERS = "2025-01-23"  # announced.FEEDER_TOOL

# What the routes of announced.py rest on, besides the law.
ANNOUNCED = {
    announced.MARCO_POLO: ("operadora", "2026-12"),
    announced.LLOA: ("municipio", "2025-10-20"),
    announced.SOUTH: ("municipio", CITY_2025),
    announced.QUITUMBE: ("estudio", "2018"),
    announced.CHILLOS_MAPS: ("municipio", "2017-09-05"),
    announced.RUMINAHUI: ("municipio", "2018"),
    announced.SAN_FRANCISCO: ("prensa", "2025-07-07"),
    announced.FEEDER_TOOL: ("municipio", FEEDERS),
    announced.NOTICE: ("municipio", "2026-11-18"),
}
ALSO = {
    **dict.fromkeys(("inter_condorvall_albornoz", "inter_condorvall_fajardo", "inter_condorvall_tubos"), [("operadora", "2026-05")]),
    **dict.fromkeys(("inter_libvalle_marin_cuarteles", "inter_libvalle_san_pedro", "inter_libvalle_giron_conocoto"), [("operadora", "2026-12")]),
    "inter_transfloresta": [("prensa", "2024-01-07"), ("operadora", "2027-01-01")],
    "inter_vingala_giron": [("municipio", "2017-09-05")],
}

# What somebody says against a line: how much it takes away, and what the
# rider has to know, if anything.
WIKI = 0.5  # the encyclopaedia gives it for gone: too little to erase it
AGAINST = {
    **dict.fromkeys((
        "bus_transporsel_097", "bus_vencedores_de_pichincha_054", "bus_juan_pablo_ii_121", "bus_quiteno_libre_118",
        "bus_setramas_059", "bus_transmetropoli_083", "bus_6_de_diciembre_036", "bus_catar_064", "bus_transzeta_151",
        "bus_vencedores_de_pichincha_005", "bus_lujoturissa_075"), (WIKI, None)),
    "bus_setramas_r01": (1, "En octubre de 2025 el Municipio dijo que una ruta de Chillogallo al Estadio Olímpico ahora"
                            " termina en La Magdalena. Puede ser esta: pregunta al conductor si vas más al norte."),
    "bus_setramas_r03": (1, "En octubre de 2025 el Municipio la anunció de La Esperanza a Santa Rita. Pregunta al"
                            " conductor si vas más al norte."),
    "bus_reino_de_quito_096": (0, "El Municipio la anuncia desde Bella Aurora por Amagasí; nadie ha mapeado ese tramo."),
    "bus_central_norte_039": (0, "El Municipio la anuncia hasta la 6 de Diciembre por La Florida; nadie ha mapeado ese tramo."),
    "bus_central_norte_041": (0, "El Municipio la anuncia desde San José Obrero; nadie ha mapeado ese tramo."),
    "bus_san_carlos_053": (0, "El Municipio la anuncia hasta La Cristianía; nadie ha mapeado ese tramo."),
}

# Where riders may be asked for more than the price we know. The ordinance sets
# one price for the whole Metrobús-Q and lists no other for these feeders, so the
# app keeps it; but a table nobody signed asks for more since 1 January 2027, and
# two older guides already gave 0,45. Enough to warn, not to change a price.
NORTH = "Lleva cambio: circula un cuadro, que el Municipio no ha publicado, con {} en lugar de $0.40."
PRICE = {
    "ali_la_ofelia_calacali": NORTH.format("$0.65 de Calacalí a El Condado y $0.85 a La Marín"),
    "ali_la_ofelia_la_pampa": NORTH.format("$0.60 de La Pampa a La Marín y $0.50 desde Pomasqui"),
    "ali_la_ofelia_mitad_del_mundo": NORTH.format("$0.55 de Rumicucho a El Condado y $0.60 a La Marín"),
}

# Who publishes the hours. The rest are an estimate, and say so.
COMPANY_HOURS = {
    "inter_libvalle_marin_cuarteles", "inter_libvalle_san_pedro", "inter_libvalle_giron_conocoto", "inter_transfloresta",
    "inter_marco_polo_loreto", "inter_marco_polo_jatumpungo", "inter_marco_polo_cusubamba",
}
CITY_HOURS = {
    *contracts.HOURS.keys() - announced.HOURS.keys(),
    "inter_lloa_quitumbe", "inter_argelia_hospitalaria", "inter_termas_san_francisco", "inter_libvalle_san_francisco",
    "inter_expresantisana_san_francisco",
}
PUBLIC = ("trolebus", "ecovia", "metro")


def backs():
    """Which relation maps the way back of each."""
    pairs = list(catalog.RELATIONS.values()) + [n["rel"] for n in catalog.NEW]
    return {str(a): str(b) for a, b in pairs if b}


def witnesses(line, edited, back):
    i, out = line["id"], []
    public = "EPMTPQ" in line["operator"]
    table = section_fares.LINES.get(i)
    if table and section_fares.TABLES[table[0]].get("source") is not section_fares.TRANSFLORESTA:
        out.append(("tarifa", "2026-08" if table[0].startswith("ANT") else "2026-09"))
    if i in LISTED_2025:
        out.append(("municipio", CITY_2025))
    if i in LISTED_2021:
        out.append(("municipio", CITY_2021))
    if line["mode"] in PUBLIC:
        out.append(("municipio", LINE_1 if line["mode"] == "metro" else CIRCUITS))
    elif line["mode"] == "alimentador" and public:
        out.append(("municipio", FEEDERS))
    if i in contracts.HOURS:
        out.append(("contrato", "2025-10-21"))
    if line["source"] in ANNOUNCED:
        out.append(ANNOUNCED[line["source"]])
    out += ALSO.get(i, [])
    rel = re.search(r"relation/(\d+)", line["source"])
    if rel:
        out.append(("mapa", max(edited.get(r, "2000") for r in (rel[1], back.get(rel[1])) if r)))
    return sorted(set(out), key=lambda w: (-WEIGHT[w[0]], w[0], -int(w[1].replace("-", "").ljust(8, "0"))))


def judge(line, today, edited, back):
    """What the line carries: its level, who backs it and who publishes its hours."""
    found = witnesses(line, edited, back)
    less, said = AGAINST.get(line["id"], (0, None))
    public = "EPMTPQ" in line["operator"]
    hours = "municipio" if line["mode"] in PUBLIC or public or line["id"] in CITY_HOURS else (
        "operadora" if line["id"] in COMPANY_HOURS else "estimado")
    # One witness of each kind is enough to tell it: the newest.
    best = {}
    for kind, date in found:
        if age(kind, date, today) and date > best.get(kind, ""):
            best[kind] = date
    out = {"level": level(points(found, today, less)), "hours": hours, "by": [{"kind": k, "date": d[:7]} for k, d in best.items()]}
    warning = PRICE.get(line["id"])
    return out | ({"doubt": said} if said else {}) | ({"price": warning} if warning else {})


def main(write):
    d = json.loads(DATA.read_text(encoding="utf-8"))
    today, edited, back = d["meta"]["generatedAt"], json.loads((HERE / "osm_dates.json").read_text(encoding="utf-8")), backs()
    ids = {l["id"] for l in d["lines"]}
    lost = (LISTED_2021 | LISTED_2025 | ALSO.keys() | AGAINST.keys() | PRICE.keys() | COMPANY_HOURS | CITY_HOURS) - ids
    if lost:
        raise SystemExit(f"ya no están en la red: {sorted(lost)}")
    for l in d["lines"]:
        l["trust"] = judge(l, today, edited, back)
        l["verified"] = l["trust"]["level"] == "confirmada"
    known = {s["url"] for s in d["meta"]["sources"]}
    d["meta"]["sources"] += [s | {"accessed": today} for s in SOURCES + announced.SOURCES if s["url"] not in known]
    print(collections.Counter(l["trust"]["level"] for l in d["lines"]))
    print("débiles:", ", ".join(l["id"] for l in d["lines"] if l["trust"]["level"] == "debil"))
    if write:
        DATA.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main("--write" in sys.argv)
