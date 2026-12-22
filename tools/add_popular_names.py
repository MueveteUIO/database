"""Adds rider-facing names to the curated lines (Metro, Trole, Ecovía,
feeders, interparroquiales). Private bus routes get theirs from
names_uio.py through mkmeta.py/build.py.

Riders in Quito don't ask for "Pueblo Blanco – Asamblea" or "bus 061". They
look for the company painted on the bus (Guadalajara, CATAR, Paquisha...)
and the windshield sign (letrero). Fields added per line:

* popularName: company or system name riders use ("CATAR", "Trole").
* badge: short chip label. For buses it is the company, plus a
  differentiator when one company runs several lines ("CATAR Marín" vs
  "CATAR Ejido"). Official systems keep their code (L1, C4, E1).
* sign: windshield sign text ("Carcelén – La Marín").

Idempotent. Usage:
    python -I tools/add_popular_names.py data/transit_uio.json
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # -I drops it
from names_uio import WORDS  # noqa: E402

# Only spelling fixes that add accents/ñ ("Marin" -> "Marín").
ACCENTS = {k: v for k, v in WORDS.items() if not v.isascii()}


def fix_accents(name):
    return re.sub(r"[A-Za-z]+", lambda m: ACCENTS.get(m.group(0).lower(), m.group(0))
                  if m.group(0)[0].isupper() or m.group(0).islower() else m.group(0), name)

NAMES = {
    # id: (popularName, badge or None, sign)
    "metro_l1": ("Metro de Quito", None, "Quitumbe – El Labrador"),
    "trole_c1": ("Trole", None, "El Recreo – El Labrador"),
    "trole_c4": ("Trole", None, "Quitumbe – La Colón"),
    "trole_c6": ("Trole", None, "El Recreo – Quitumbe"),
    "eco_e1": ("Ecovía", None, "Terminal Sur – Las Universidades"),
    "eco_e1r": ("Ecovía", None, "El Recreo – Terminal Sur"),
    "eco_e3": ("Ecovía", None, "Río Coca – La Marín"),
    "eco_e4": ("Ecovía", None, "La Marín – Quitumbe"),
    "corr_ccn": ("Metrobús", None, "La Marín – La Ofelia"),
    "corr_suroccidental": ("Sur Occidental", None, "Quitumbe – Seminario Mayor"),
    "ali_q08_calderon": ("Alimentador", None, "La Ofelia – Calderón"),
    "ali_q025_carapungo": ("Alimentador", None, "La Ofelia – Carapungo"),
    "ali_q024_carcelen": ("Alimentador", None, "Carcelén Bajo – La Ofelia"),
    "ali_q07_guamani": ("Alimentador", None, "Guamaní – Morán Valverde"),
    "ali_q12_chillogallo": ("Alimentador", None, "Chillogallo"),
    "ali_q22_cumbaya": ("Alimentador", None, "Río Coca – Cumbayá"),
    "ali_riococa_carcelen": ("Alimentador", None, "Río Coca – Carcelén"),
    "ali_q17_giron": ("Alimentador", None, "El Girón – Morán Valverde"),
    "ali_carapungo_eloyalfaro": ("Alimentador", None, "Carapungo – Río Coca"),
    "bus_144_guamani_marin": ("7 de Mayo", "7 de Mayo", "Guamaní – La Marín"),
    "inter_vingala_giron": ("Vingala", "Vingala", "El Girón – Selva Alegre"),
    "inter_libvalle_giron_conocoto": ("Libertadores del Valle", "Libertadores Conocoto", "El Girón – Conocoto"),
    "inter_libvalle_marin_cuarteles": ("Libertadores del Valle", "Libertadores Cuarteles", "La Marín – Los Cuarteles"),
    "inter_tumbaco_morita": ("Tumbaco", "Tumbaco", "Río Coca – La Morita"),
    "inter_quitumbe_cumbaya_naiq": ("Sotranor", "Sotranor", "Quitumbe – Cumbayá – Aeropuerto"),
    "inter_riococa_pifo": ("Pifo", "Pifo", "Río Coca – Tumbaco – Pifo"),
}

def main(path):
    data = json.load(open(path, encoding="utf-8"))
    for line in data["lines"]:
        if line["id"] not in NAMES:
            # Private bus routes already carry names from names_uio.py.
            assert line.get("popularName") and line.get("sign"), line["id"]
            continue
        popular, badge, sign = NAMES[line["id"]]
        line["popularName"] = popular
        if badge:
            line["badge"] = badge
        else:
            line.pop("badge", None)
        line["sign"] = sign
    for st in data["stops"]:
        st["name"] = fix_accents(st["name"])
    # Reused stops must list the modes of every line that serves them.
    stops = {s["id"]: s for s in data["stops"]}
    for line in data["lines"]:
        for sid in line["stopIds"]:
            modes = stops[sid].setdefault("modes", [])
            if line["mode"] not in modes:
                modes.append(line["mode"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(len(data["stops"]), "stops,", len(data["lines"]), "lines")


if __name__ == "__main__":
    main(sys.argv[1])
