import json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # -I drops the script dir; names_uio is ours
from names_uio import CURATED, rider_names, sign_of  # noqa: E402
CURATED[("CATAR", 61)] = dict(id="bus_061_ejido_carcelen", badge="CATAR Ejido",
                              sign="El Ejido – Brasilia – Carcelén")
A = "2026-11-17"
WK_METRO = {"weekday": {"start": "05:30", "end": "23:00"}, "saturday": {"start": "07:00", "end": "23:00"}, "sunday": {"start": "07:00", "end": "22:00"}}
WK_BRT = {"weekday": {"start": "05:00", "end": "23:00"}, "saturday": {"start": "06:00", "end": "22:00"}, "sunday": {"start": "06:00", "end": "21:00"}}
WK_FEED = {"weekday": {"start": "05:00", "end": "22:30"}, "saturday": {"start": "06:00", "end": "22:00"}, "sunday": {"start": "06:00", "end": "21:30"}}
WK_BUS = {"weekday": {"start": "05:30", "end": "21:30"}, "saturday": {"start": "06:00", "end": "21:00"}, "sunday": {"start": "06:30", "end": "20:00"}}
WK_INTER = {"weekday": {"start": "05:00", "end": "21:00"}, "saturday": {"start": "05:30", "end": "20:30"}, "sunday": {"start": "06:00", "end": "20:00"}}
EPMTPQ = "Empresa Pública Metropolitana de Transporte de Pasajeros de Quito (EPMTPQ)"
NOTE_SCHED = "Horario y frecuencia aproximados (no publicados oficialmente por línea); verificar en campo."


def L(id, code, name, mode, op, color, rel, spd, hw, sch, verified=True, notes=None):
    d = dict(id=id, code=code, name=name, mode=mode, operator=op, color=color, osmRelation=rel,
             avgSpeedKmh=spd, headwayMin={"peak": hw[0], "offPeak": hw[1]}, schedule=sch, verified=verified, lastVerified=A)
    n = []
    if verified:
        n.append("Paradas y trazado tomados de OpenStreetMap (relación %d; se descargó un sentido y se asume bidireccional)." % rel)
    if notes:
        n.append(notes)
    n.append(NOTE_SCHED if mode != "metro" else "Horario según Expreso (jun-2026); frecuencia 5/8 min no oficial.")
    d["notes"] = " ".join(n)
    return d


lines = [
    L("metro_l1", "L1", "Metro de Quito Línea 1 (Quitumbe – El Labrador)", "metro", "Empresa Pública Metropolitana Metro de Quito (EPMMQ)", "#E31D1B", 10121322, 38, (5, 8), WK_METRO, notes="Color #E31D1B tomado de la etiqueta colour de OSM."),
    L("trole_c1", "C1", "Trolebús C1 El Recreo – El Labrador", "trolebus", EPMTPQ, "#8FD952", 12113848, 16, (3, 6), WK_BRT, notes="Color #8FD952 tomado de la etiqueta colour de OSM."),
    L("trole_c4", "C4", "Trolebús C4 Quitumbe – La Colón", "trolebus", EPMTPQ, "#8FD952", 85965, 16, (5, 10), WK_BRT),
    L("trole_c6", "C6", "Trolebús C6 El Recreo – Quitumbe", "trolebus", EPMTPQ, "#8FD952", 12113852, 17, (5, 10), WK_BRT),
    L("eco_e1", "E1", "Ecovía E1 Terminal Sur – Las Universidades", "ecovia", EPMTPQ, "#FF0000", 12110365, 17, (5, 10), WK_BRT, notes="Color #FF0000 tomado de OSM (relación E3)."),
    L("eco_e1r", "E1R", "Ecovía E1R Terminal El Recreo – Terminal Sur", "ecovia", EPMTPQ, "#FF0000", 12110381, 17, (6, 12), WK_BRT),
    L("eco_e3", "E3", "Ecovía E3 Río Coca – Playón de La Marín", "ecovia", EPMTPQ, "#FF0000", 2025942, 17, (4, 8), WK_BRT),
    L("eco_e4", "E4", "Ecovía E4 Playón de La Marín – Quitumbe (Corredor Sur Oriental)", "ecovia", EPMTPQ, "#FF0000", 12113855, 18, (5, 10), WK_BRT, notes="Recorre el Corredor Sur Oriental."),
    L("corr_ccn", "CCN", "Corredor Central Norte (MetroBus-Q) La Marín – La Ofelia", "corredor", "Operadora privada concesionada (Corredor Central Norte)", "#142CD4", 2021069, 16, (4, 8), WK_BRT, notes="Color #142CD4 tomado de OSM."),
    L("corr_suroccidental", "T1", "Corredor Sur Occidental T1 Quitumbe – Seminario Mayor", "corredor", "Operadora privada concesionada (Corredor Sur Occidental)", "#F28C28", 2907995, 18, (5, 10), WK_BRT, notes="Color no oficial (asignado)."),
    L("ali_q08_calderon", "Q08", "Alimentador Estación La Ofelia – Calderón", "alimentador", "Corredor Central Norte (alimentador)", "#5C6BC0", 6427507, 15, (10, 15), WK_FEED, notes="Color no oficial."),
    L("ali_q025_carapungo", "Q025", "Alimentador Estación La Ofelia – Carapungo", "alimentador", "Corredor Central Norte (alimentador)", "#5C6BC0", 6427446, 15, (10, 15), WK_FEED, notes="Color no oficial."),
    L("ali_q024_carcelen", "Q024", "Alimentador Carcelén Bajo – Estación La Ofelia", "alimentador", "Corredor Central Norte (alimentador)", "#5C6BC0", 6427385, 15, (10, 15), WK_FEED, notes="Color no oficial."),
    L("ali_q07_guamani", "Q07", "Alimentador Guamaní – Estación Morán Valverde", "alimentador", EPMTPQ, "#7CB342", 6423398, 15, (8, 15), WK_FEED, notes="Color no oficial."),
    L("ali_q12_chillogallo", "Q12", "Alimentador Chillogallo", "alimentador", EPMTPQ, "#7CB342", 3590823, 15, (10, 15), WK_FEED, notes="Color no oficial."),
    L("ali_q22_cumbaya", "Q22", "Alimentador Estación Río Coca – Cumbayá", "alimentador", EPMTPQ, "#E57373", 6425344, 20, (15, 25), WK_FEED, notes="Color no oficial."),
    L("ali_riococa_carcelen", "RC-CA", "Ruta Terminal Río Coca – Terminal Carcelén", "alimentador", EPMTPQ, "#E57373", 3595144, 17, (10, 20), WK_FEED, notes="Color no oficial."),
    L("ali_q17_giron", "Q17", "Alimentador Q17 Girón (sur) – Estación Morán Valverde", "alimentador", EPMTPQ, "#E57373", 86026, 15, (10, 20), WK_FEED, notes="Color no oficial."),
    L("bus_061_ejido_carcelen", "061", "Bus CATAR 061 El Ejido – Brasilia – Carcelén Bajo", "bus_urbano", "Cooperativa CATAR", "#8D6E63", 6422901, 14, (8, 15), WK_BUS),
    L("ali_carapungo_eloyalfaro", "CA-EA", "Alimentador Carapungo – Av. Eloy Alfaro (Ecovía Río Coca)", "alimentador", EPMTPQ, "#E57373", 3589574, 16, (10, 20), WK_FEED, notes="Color no oficial."),
    L("bus_144_guamani_marin", "144", "Bus 7 de Mayo 144 Rocío de Guamaní – La Marín", "bus_urbano", "Cooperativa 7 de Mayo", "#8D6E63", 6433081, 14, (8, 15), WK_BUS),
    L("bus_141_guamani_uce", "141", "Bus Metrotrans 141 Rocío de Guamaní – UCE – Estadio Olímpico", "bus_urbano", "Compañía Metrotrans", "#8D6E63", 6427514, 14, (8, 15), WK_BUS),
    L("bus_056_quitumbe_marin", "056", "Bus Quito 056 La Marín – Quitumbe", "bus_urbano", "Compañía Quito", "#8D6E63", 6425969, 14, (8, 15), WK_BUS),
    L("bus_031_marin_carcelen", "031", "Bus Monserrat 031 La Marín – Carcelén Bajo", "bus_urbano", "Cooperativa Monserrat", "#8D6E63", 6422603, 14, (8, 15), WK_BUS),
    L("bus_106_condado_marin", "106", "Bus Paquisha 106 El Condado – La Marín", "bus_urbano", "Cooperativa Paquisha", "#8D6E63", 6425174, 14, (8, 15), WK_BUS),
    L("bus_151_forestal_uce", "151", "Bus Transzeta 151 Forestal Alta – Villaflora – Universidad Central", "bus_urbano", "Compañía Transzeta", "#8D6E63", 6425383, 14, (8, 15), WK_BUS),
    L("inter_vingala_giron", "VIN", "Interparroquial Vingala El Girón – Selva Alegre (Los Chillos)", "interparroquial", "Compañía Vingala", "#00897B", 6290054, 20, (10, 20), WK_INTER),
    L("inter_libvalle_giron_conocoto", "LV-GC", "Interparroquial Libertadores del Valle El Girón – Camal de Conocoto", "interparroquial", "Cooperativa Libertadores del Valle", "#00897B", 6306045, 20, (10, 20), WK_INTER),
    L("inter_libvalle_marin_cuarteles", "LV-MC", "Interparroquial Libertadores del Valle La Marín – La Salle – Los Cuarteles", "interparroquial", "Cooperativa Libertadores del Valle", "#00897B", 6280581, 20, (10, 20), WK_INTER),
    L("inter_tumbaco_morita", "TUM", "Interparroquial Tumbaco Terminal Río Coca – La Morita", "interparroquial", "Compañía Trans Tumbaco", "#00897B", 6292413, 22, (15, 25), WK_INTER),
    L("inter_quitumbe_cumbaya_naiq", "SOT", "Interparroquial Sotranor Aeropuerto – Cumbayá – Miravalle – Terminal Quitumbe", "interparroquial", "Cooperativa Sotranor / COSIB", "#00897B", 6289406, 25, (20, 30), WK_INTER),
    L("inter_riococa_pifo", "PIF", "Interparroquial Terminal Río Coca – Tumbaco – Pifo", "interparroquial", "Compañía Pifo", "#00897B", 6287597, 25, (15, 25), WK_INTER),
]

# Private bus routes from OSM (tools/osm_routes.json, one relation per
# company + route number, chosen by select_osm_routes.py). A curated line
# above wins when it uses one of the same relations.
ROUTES = rider_names(json.loads((HERE / "osm_routes.json").read_text(encoding="utf-8")))
_osm_rel = {r: x for x in ROUTES for r in x["allRelations"]}
_replaced = {l["id"] for l in lines if l["mode"] == "bus_urbano" and l["osmRelation"] in _osm_rel}
lines = [l for l in lines if l["id"] not in _replaced]
for r in ROUTES:
    code = "%03d" % r["num"]
    d = L(r["id"], code, "Bus %s %s %s" % (r["popularName"], code, r["sign"]), "bus_urbano",
          "Operadora privada %s (concesión municipal)" % r["popularName"], r["color"], r["rid"],
          14, (8, 15), WK_BUS,
          notes="Ruta %s-%s según la etiqueta ref de OSM; nombre del letrero normalizado." % (r["operator"], code))
    d.update(popularName=r["popularName"], badge=r["badge"], sign=r["sign"])
    lines.append(d)
print("replaced curated:", sorted(_replaced))

# Every fare with its dates. A price change is a new entry, not an edit.
fares = json.loads((HERE / "fares.json").read_text(encoding="utf-8"))

sources = [
    {"name": "OpenStreetMap – relaciones de transporte vía Overpass API (© colaboradores de OpenStreetMap, ODbL 1.0)", "url": "https://www.openstreetmap.org/copyright", "accessed": A},
    {"name": "Overpass API (consulta route=bus/trolleybus/subway, bbox Quito)", "url": "https://overpass-api.de/api/interpreter", "accessed": A},
    {"name": "OSM relación Metro Línea 1 Quitumbe → El Labrador", "url": "https://www.openstreetmap.org/relation/10121322", "accessed": A},
    {"name": "Expreso – Guía Metro de Quito 2026: tarifas, estaciones, horarios (03-jun-2026)", "url": "https://www.expreso.ec/quito/guia-metro-quito-tarifas-estaciones-horarios-recargar-tarjeta-ciudad-2026-284362.html", "accessed": A},
    {"name": "Primicias – Tarjeta Ciudad en Trole, Ecovía y Metro (31-mar-2026)", "url": "https://www.primicias.ec/quito/pasaje-tarjeta-ciudad-paradas-estaciones-trole-ecovia-metro-119361/", "accessed": A},
    {"name": "El Diario – Sistema Integrado de Recaudo unifica pagos (01-abr-2026)", "url": "https://www.eldiario.ec/quito/sistema-integrado-de-recaudo-unifica-pagos-en-metro-trolebus-y-ecovia-en-quito-01042026/", "accessed": A},
    {"name": "El Comercio – Qué implica el Sistema Integrado de Recaudo", "url": "https://www.elcomercio.com/actualidad/quito/que-implica-usuario-implementacion-sistema-integrado-recaudo-quito/", "accessed": A},
    {"name": "Expreso – Quito ya tiene sistema de recaudo, ¿y la tarifa integrada?", "url": "https://www.expreso.ec/quito/quito-ya-tiene-un-sistema-de-recaudo-y-la-tarifa-integrada-278682.html", "accessed": A},
    {"name": "El Mercurio – Aprueban alza del pasaje en Quito (08-sep-2026)", "url": "https://elmercurio.com.ec/nacional/2026/09/08/aprueban-alza-del-precio-del-pasaje-en-quito/", "accessed": A},
    {"name": "Extra – Pasaje de bus en Quito subirá a 0,40 desde enero de 2027", "url": "https://www.extra.ec/noticia/quito/pasaje-bus-quito-subira-0-40-enero-2027-asi-funcionara-aumento-162240.html", "accessed": A},
    {"name": "El Diario – Quito mantiene el pasaje en 0,35 y fija 0,45 para buses eléctricos (04-jun-2026)", "url": "https://www.eldiario.ec/lamarea/quito-mantiene-el-pasaje-urbano-en-0-35-y-fija-una-tarifa-de-0-45-para-futuros-buses-electricos-04062026/", "accessed": A},
    {"name": "Metro de Quito – Boletín estadístico abril 2026", "url": "https://metrodequito.gob.ec/wp-content/uploads/2026/05/BOLETIN-ABRIL-2026_-1.pdf", "accessed": A},
    {"name": "El Diario – Mantenimiento en el Metro genera demoras en la frecuencia (09-abr-2026)", "url": "https://www.eldiario.ec/quito/mantenimiento-en-el-metro-de-quito-genera-demoras-en-la-frecuencia-de-trenes-09042026/", "accessed": A},
]

meta = {
    "version": "2026.11.0", "generatedAt": A,
    "coverage": "Calderón – Guamaní (+ enlaces a Los Chillos y Cumbayá/Tumbaco)", "currency": "USD", "sources": sources,
    "disclaimer": "Prototipo académico. Paradas y trazados derivados de OpenStreetMap (© colaboradores de OpenStreetMap, licencia ODbL 1.0; atribución obligatoria). Las relaciones OSM pueden no reflejar la operación real 2026. Se descargó un solo sentido por línea y se asume bidireccional. Horarios y frecuencias son aproximados salvo indicación. Tarifas según prensa local 2026 (no hay tarifa integrada vigente). La parroquia de cada parada es aproximada (centroide más cercano). No usar para decisiones críticas.",
}
json.dump({"meta": meta, "fares": fares, "lines": lines}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(lines))
