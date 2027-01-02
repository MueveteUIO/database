"""Hours of the Trolebús, the Ecovía and their feeders, and the two circuits nobody has mapped.

    python -I tools/trunk_lines.py [--write]

OpenStreetMap draws the streets, but not when the buses run. The operator
publishes that by circuit, and it changes the answer: at 22:30 there is no
Trolebús, and on a Sunday neither the C2 nor the E1 leaves. The hours and the
minutes between buses are the ones in SOURCES. `null` is a day without service,
and Sunday is also every holiday (network.is_holiday, isHoliday in the app),
except where the operator has holidays of its own ("cityHolidays", V005).

The Trolebús C2 and the Ecovía E2 are not in OpenStreetMap, but they run on the
same busways and stop at the same stations as lines that are. So their route is
put together from those (ASSEMBLED), and stays `verified: false`.

Idempotent. Run it again after update_lines.py.
"""
import json
import math
import pathlib
import sys

DATA = pathlib.Path(__file__).parent.parent / "data" / "transit_uio.json"
READ = "2026-12-24"
CIRCUITS = "https://www.eluniverso.com/noticias/ecuador/quito-trolebus-y-ecovia-con-mas-frecuencia-desde-el-1-de-septiembre-nota/"
SOURCES = [
    {"name": "El Universo – Horario y frecuencia de cada circuito del Trolebús y la Ecovía (30-ago-2025)", "url": CIRCUITS},
    {"name": "El Comercio – Horarios de los circuitos del Trolebús (dic-2026)",
     "url": "https://www.elcomercio.com/actualidad/quito/trolebus-suma-35-millones-viajes-2026/"},
    {"name": "Pasajeros de Quito – Horarios del Trolebús, la Ecovía y los alimentadores (22-ago-2025)",
     "url": "https://pasajeros.quito.gob.ec/?p=11936"},
    {"name": "Quito Informa – Trolebús, Ecovía y alimentadores en las fiestas de Quito (02-dic-2026)",
     "url": "https://quitoinforma.quito.gob.ec/2026/12/02/"
            "durante-las-fiestas-de-quito-trolebus-ecovia-y-alimentadores-garantizan-tu-movilidad/"},
    {"name": "Quito Informa – Trolebús, Ecovía y alimentadores en Navidad (23-dic-2026)",
     "url": "https://quitoinforma.quito.gob.ec/2026/12/23/"
            "trolebus-ecovia-y-alimentadores-garantizan-tu-movilidad-en-navidad/"},
    {"name": "Pasajeros de Quito – Horarios del Trolebús, la Ecovía y los alimentadores en Año Nuevo (29-dic-2025)",
     "url": "https://pasajeros.quito.gob.ec/?p=12854"},
]

OPERATOR = "Empresa Pública Metropolitana de Transporte de Pasajeros de Quito (EPMTPQ)"
PUBLISHED = "Horario y frecuencia publicados por la operadora."
GENERAL = "Horario general de la Ecovía; frecuencia aproximada."

# Weekday, Saturday, Sunday and holidays; minutes between buses at rush hour and
# the rest of the day; and what the line's page says about it.
HOURS = {
    "trole_c1": (("05:00", "22:00"), ("06:00", "21:00"), ("06:00", "20:00"), (2, 4), PUBLISHED),
    "trole_c2": (("05:30", "20:53"), None, None, (11, 15), PUBLISHED),
    "trole_c4": (("05:00", "20:10"), ("06:00", "18:00"), ("06:00", "17:06"), (5, 6), PUBLISHED),
    # It opens and closes the day of the C4. A schedule has one window a day, and
    # the evening is the one that takes people home.
    "trole_c6": (("17:33", "22:05"), ("18:03", "21:05"), ("17:15", "20:05"), (7, 7),
                 PUBLISHED + " También sale al empezar el día, hasta las 06:29 (07:49 sábados, domingos y feriados)."
                 " A otras horas, por aquí pasa el C4."),
    "eco_e1": (("05:00", "21:45"), ("06:00", "21:00"), None, (3, 5), PUBLISHED),
    # No source says what takes Guamaní to El Recreo when the E1 rests, and this
    # is the only other line there, so it keeps the hours of the whole system.
    "eco_e1r": (("05:00", "22:00"), ("06:00", "21:00"), ("06:00", "20:00"), (6, 12), GENERAL),
    "eco_e2": (("05:00", "21:45"), ("06:00", "21:00"), None, (3, 5), PUBLISHED),
    "eco_e3": (("05:00", "21:00"), ("06:00", "21:00"), ("06:00", "20:00"), (3, 5), PUBLISHED),
    # The notices give it on Sundays and holidays, when the E2 rests, and leave it
    # out on Saturdays. On weekdays both pass by the same stops.
    "eco_e4": (("05:00", "22:00"), None, ("06:00", "20:00"), (5, 10), GENERAL),
}
# The feeders that come less often than the rest, in the operator's list.
SLOWER = dict.fromkeys(("ali_quitumbe_ciudadela_del_ejercito", "ali_quitumbe_cornejo", "ali_quitumbe_los_condores", "ali_quitumbe_manuelita_saenz"), (10, 20))
FEEDERS = (("05:00", "22:30"), ("06:00", "21:30"), ("06:00", "20:30"))
# No table for these two. What the press tells about La Ofelia.
CORRIDORS = (("05:00", "22:30"), ("06:00", "21:30"), ("06:00", "21:00"))

# Pieces of other lines: line, direction, first stop, last stop.
ASSEMBLED = {
    "trole_c2": {
        "after": "trole_c1", "code": "C2", "name": "Trolebús C2 Morán Valverde – El Labrador",
        "sign": "Morán Valverde – El Labrador", "like": "del C4 y el C1",
        "there": (("trole_c4", "", "trole_moran_valverde", "trole_la_colon"),
                  ("trole_c1", "", "trole_la_colon", "trole_el_labrador")),
        "back": (("trole_c1", "return", "trole_el_labrador", "trole_la_colon_2"),
                 ("trole_c4", "return", "trole_la_colon_2", "trole_moran_valverde_2")),
    },
    "eco_e2": {
        "after": "eco_e1r", "code": "E2", "name": "Ecovía E2 Quitumbe – Río Coca",
        "sign": "Quitumbe – Río Coca", "like": "de la E4 y la E3",
        "there": (("eco_e4", "return", "trole_terminal_terrestre_quitumbe", "eco_playon_de_la_marin"),
                  ("eco_e3", "return", "eco_playon_de_la_marin", "eco_rio_coca")),
        "back": (("eco_e3", "", "eco_rio_coca", "eco_la_marin_central_2"),
                 ("eco_e1", "return", "eco_la_marin_central_2", "bus_playon_de_la_marin"),
                 ("eco_e4", "", "bus_playon_de_la_marin", "trole_terminal_terrestre_quitumbe")),
    },
}


def xy(p):
    return p[1] * 111320 * math.cos(math.radians(-0.2)), p[0] * 110574


def nearest(shape, p, start=0):
    """Where the shape passes closest to p, from the segment `start` on: (segment, fraction, metres)."""
    x, y = xy(p)
    best = None
    for i in range(start, len(shape) - 1):
        (ax, ay), (bx, by) = xy(shape[i]), xy(shape[i + 1])
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
        m = math.hypot(ax + t * dx - x, ay + t * dy - y)
        if best is None or m < best[2] - 0.01:
            best = i, t, m
    return best


def between(shape, a, b):
    """The stretch of the shape from the stop a to the stop b."""
    i, t, m = nearest(shape, a)
    j, u, n = nearest(shape, b, i)
    if max(m, n) > 60 or (i, t) >= (j, u):
        raise SystemExit(f"no pasa por esas paradas en ese orden: {a} {b} ({m:.0f} y {n:.0f} m)")

    def at(k, f):
        return [round(p + f * (q - p), 6) for p, q in zip(shape[k], shape[k + 1])]
    return [at(i, t), *shape[i + 1:j + 1], at(j, u)]


def join(pieces, lines, stops):
    ids, shape = [], []
    for line, way, first, last in pieces:
        l = lines[line]
        seq, whole = l["returnStopIds" if way else "stopIds"], l["returnShape" if way else "shape"]
        part = seq[seq.index(first):seq.index(last) + 1]
        ids += part[1:] if ids and ids[-1] == part[0] else part
        for p in between(whole, *((stops[s]["lat"], stops[s]["lng"]) for s in (first, last))):
            if not shape or p != shape[-1]:
                shape.append(p)
    return ids, shape


def assemble(new, a, lines, stops):
    there, shape = join(a["there"], lines, stops)
    back, return_shape = join(a["back"], lines, stops)
    twin = lines[a["there"][0][0]]
    flat = [xy(p) for p in shape]
    return {
        "id": new, "code": a["code"], "name": a["name"],
        **{k: twin[k] for k in ("mode", "operator", "color", "popularName")},
        "sign": a["sign"], "oneWay": False, "avgSpeedKmh": twin["avgSpeedKmh"],
        "headwayMin": {}, "schedule": {}, "verified": False, "stopIds": there, "shape": shape,
        "returnStopIds": back, "returnShape": return_shape,
        "lengthKm": round(sum(math.dist(p, q) for p, q in zip(flat, flat[1:])) / 1000, 1),
        "source": CIRCUITS, "lastVerified": "2026-12-23",
        "notes": f"Nadie ha mapeado este circuito: se muestran las calles y las paradas {a['like']}, por donde va.",
    }


def week(days, city=False):
    hours = {k: d and dict(zip(("start", "end"), d)) for k, d in zip(("weekday", "saturday", "sunday"), days)}
    return hours | ({"cityHolidays": True} if city else {})


def retold(notes, hours):
    """The notes with the sentence about the hours changed, which is always the last one."""
    for old in (PUBLISHED, GENERAL, "Horario y frecuencia aproximados.", "Horario publicado por la operadora;"):
        notes = notes.split(old)[0].rstrip()
    return f"{notes} {hours}"


def main(write):
    d = json.loads(DATA.read_text(encoding="utf-8"))
    stops = {s["id"]: s for s in d["stops"]}
    d["lines"] = [l for l in d["lines"] if l["id"] not in ASSEMBLED]
    lines = {l["id"]: l for l in d["lines"]}
    for new, a in ASSEMBLED.items():
        lines[new] = line = assemble(new, a, lines, stops)
        d["lines"].insert(d["lines"].index(lines[a["after"]]) + 1, line)
        print(f"{new}: {len(line['stopIds'])} paradas de ida, {len(line['returnStopIds'])} de vuelta, {line['lengthKm']} km")
    trunk = {l["id"] for l in d["lines"] if l["mode"] in ("trolebus", "ecovia")}
    if trunk != HOURS.keys():
        raise SystemExit(f"revisa el horario de {sorted(trunk ^ HOURS.keys())}")
    for l in d["lines"]:
        if l["id"] in HOURS:
            *days, (peak, off), told = HOURS[l["id"]]
            l["schedule"], l["headwayMin"] = week(days, city=True), {"peak": peak, "offPeak": off}
            l["notes"] = retold(l["notes"], told)
        elif l["mode"] == "alimentador":
            l["schedule"] = week(FEEDERS, city=l["operator"] == OPERATOR)
            if l["operator"] == OPERATOR:
                l["notes"] = retold(l["notes"], PUBLISHED)
                if l["id"] in SLOWER:
                    l["headwayMin"] = dict(zip(("peak", "offPeak"), SLOWER[l["id"]]))
        elif l["mode"] == "corredor":
            l["schedule"] = week(CORRIDORS)
    known = {s["url"] for s in d["meta"]["sources"]}
    d["meta"]["sources"] += [s | {"accessed": READ} for s in SOURCES if s["url"] not in known]
    if write:
        DATA.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main("--write" in sys.argv)
