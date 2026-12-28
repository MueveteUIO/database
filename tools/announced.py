"""Lines nobody has mapped, and the hours the companies publish.

OpenStreetMap has no bus to Amaguaña or to Lloa, and none from La Marín to the
middle of Sangolquí, although they run every day. Their operator, the city or
the press says where they go, but as a list of places. [ROUTES] keeps those
lists, and update_lines.py joins the places over the likeliest streets: a route
that may be one street off, which is why these lines are `verified: false`,
`shapeInferred: true`, and say so on their page.

A place in a list is one of two things:

- `(latitude, longitude)`: the bus goes by here. With a name when the source
  gives one: people board there, whether or not somebody mapped the stop.
- `on(there, back, a, b)`: from `a` to `b` it shares the streets of a line that
  is mapped, given by its two OpenStreetMap relations. The better source, where
  there is one: the streets and the stops were seen by somebody.

What only a proposal, a comment or a guess supports stays out: Nono and
Cotogchoa have buses, and no source for where they go.
"""

READ = "2026-12-27"


def on(there, back, a, b):
    return {"there": there, "back": back, "a": a, "b": b}


LIBERTADORES = "https://www.cialibertadoresdelvalle.com/rutas.php"
MARCO_POLO = "https://cooperativamarcopolo.github.io/"
LLOA = "https://www.quitoinforma.gob.ec/2025/10/20/nueva-ruta-de-trasporte-conecta-a-lloa-con-el-metro-trolebus-y-ecovia/"
SOUTH = ("https://www.quitoinforma.gob.ec/2025/10/22/estas-son-las-rutas-implementadas-para-facilitar-"
         "la-movilidad-diaria-de-miles-de-vecinos-en-toda-la-ciudad/")
QUITUMBE = "https://repositorio.puce.edu.ec/server/api/core/bitstreams/ca24a31a-ae91-4e6d-b527-104300bdcdb3/content"
AMAGUANA = "http://programaverdadypunto.blogspot.com/p/amaguana-tv-libertadores-del-valle.html"
SOURCES = [
    {"name": "Libertadores del Valle – Rutas, horarios y frecuencias", "url": LIBERTADORES},
    {"name": "Verdad y Punto – Recorrido de Libertadores del Valle hasta Amaguaña", "url": AMAGUANA},
    {"name": "Cooperativa Marco Polo – Rutas y horarios (dic-2026)", "url": MARCO_POLO},
    {"name": "Quito Informa – Nueva ruta Lloa – Quitumbe (20-oct-2025)", "url": LLOA},
    {"name": "Quito Informa – Rutas implementadas en el sur y el valle (22-oct-2025)", "url": SOUTH},
    {"name": "PUCE, E. Llumiquinga – Ruta Sangolquí – Conocoto – Quitumbe de la Cooperativa Los Chillos (2018)", "url": QUITUMBE},
]

WEEK = "weekday", "saturday", "sunday"
COMPANY = "Horario y frecuencia publicados por la compañía."

# Hours of lines that OpenStreetMap does draw: weekday, Saturday, Sunday and
# holidays; minutes between buses at rush hour and the rest of the day.
HOURS = {
    "inter_libvalle_marin_cuarteles": (("04:45", "22:30"), ("05:30", "22:00"), ("05:30", "22:00"), (8, 10), COMPANY),
    "inter_libvalle_san_pedro": (("05:00", "21:30"), ("05:16", "21:30"), ("05:16", "21:30"), (10, 12), COMPANY),
    "inter_libvalle_giron_conocoto": (("05:00", "22:30"), ("06:00", "21:00"), ("06:00", "21:00"), (10, 10), COMPANY),
}

# Lines that go on after the last street somebody mapped: the places that
# follow, what to say about them, and the names that no longer fit.
BEYOND = {
    # Yanahuaico, the centre of Amaguaña.
    "inter_libvalle_marin_cuarteles": (
        [(-0.36606, -78.49251, "Yanahuaico"), (-0.37176, -78.50250), (-0.37560, -78.50600, "Parque de Amaguaña")],
        "Desde Los Cuarteles hasta Amaguaña nadie ha mapeado el recorrido: va por las calles más probables.",
        dict(name="Interparroquial Libertadores del Valle La Marín – La Salle – Los Cuarteles – Amaguaña",
             badge="Libertadores Amaguaña", sign="La Marín – Los Cuarteles – Amaguaña"),
    ),
}

DRAWN = ("Nadie ha mapeado esta línea: el recorrido une los puntos que anunció {} por las calles más probables,"
         " y sus paradas son aproximadas.")

# La Marín to El Colibrí as Expresantisana goes, and from there to the south of
# Sangolquí as Vingala does.
MARIN_COLIBRI = on(6302544, 6304544, (-0.22934, -78.50662), (-0.33232, -78.43486))
COLIBRI_SALINAS = on(6290054, 6289638, (-0.33237, -78.43486), (-0.33601, -78.43921))
COLIBRI_SELVA_ALEGRE = on(6290054, 6289638, (-0.33237, -78.43486), (-0.36567, -78.42178))

PIFO_QUINCHE = on(6270676, 6289212, (-0.22327, -78.34108), (-0.11210, -78.29640))
ARGELIA = (-0.28123, -78.51595, "Argelia Alta")
PRINCESA = (-0.28191, -78.49121, "Princesa Toa")
QUINCHE_CUSUBAMBA = on(6286842, 6287787, (-0.11000, -78.29600), (-0.05105, -78.28562))


def marco_polo(id, badge, sign, code, places, hours, headway, said):
    return dict(
        id=id, code=code, company="Marco Polo", operator="Cooperativa Marco Polo", badge=badge, sign=sign,
        places=[MARIN_COLIBRI, *places], hours=hours, headway=headway, kmh=22, source=MARCO_POLO,
        notes=f"{DRAWN.format('la cooperativa')} {said}")


ROUTES = [
    marco_polo("inter_marco_polo_loreto", "Marco Polo Loreto", "La Marín – Sangolquí – Loreto", "MP-A",
               [COLIBRI_SALINAS, (-0.35500, -78.41700), (-0.38790, -78.40810, "Loreto")],
               (("04:50", "19:10"), ("05:00", "19:10"), ("06:00", "19:00")), (8, 10),
               "La última unidad sale de Loreto a las 18:00 y de La Marín a las 19:10."
               " El horario de domingo es una estimación."),
    marco_polo("inter_marco_polo_jatumpungo", "Marco Polo Jatumpungo", "La Marín – Sangolquí – Jatumpungo", "MP-B",
               [COLIBRI_SELVA_ALEGRE, (-0.37167, -78.42793, "Iglesia de Jatumpungo")],
               (("04:57", "19:00"), ("05:07", "19:00"), ("06:00", "19:00")), (10, 12),
               "La última unidad sale de Jatumpungo a las 18:00 y de La Marín a las 19:00."
               " El horario de domingo es una estimación."),
    marco_polo("inter_marco_polo_san_fernando", "Marco Polo San Fernando", "La Marín – Sangolquí – San Fernando", "MP-C",
               [COLIBRI_SELVA_ALEGRE, (-0.37331, -78.42259, "Estadio de San Fernando")],
               (("05:00", "19:00"),) * 3, (15, 15),
               "La cooperativa no publica la última salida: la hora es una estimación."),
    dict(id="inter_marco_polo_cusubamba", code="MP-D", company="Marco Polo", operator="Cooperativa Marco Polo",
         badge="Marco Polo El Quinche", sign="Sangolquí – Pifo – El Quinche – Cusubamba",
         places=[(-0.32265, -78.44960), (-0.33000, -78.44300), (-0.32705, -78.40844), PIFO_QUINCHE, QUINCHE_CUSUBAMBA,
                 (-0.04964, -78.28100, "Santa Rosa de Cusubamba")],
         hours=(("04:00", "19:45"), ("04:00", "19:45"), ("04:25", "19:45")), headway=(20, 30), kmh=30, source=MARCO_POLO,
         notes=f"{DRAWN.format('la cooperativa')} La última unidad sale de Sangolquí a las 19:00 y de Cusubamba a las 19:45."),
    dict(id="inter_los_chillos_quitumbe", code="LCH-Q", company="Los Chillos", operator="Cooperativa Los Chillos",
         badge="Los Chillos Quitumbe", sign="Quitumbe – Conocoto – Sangolquí",
         places=[(-0.29541, -78.55560), (-0.28600, -78.54985), (-0.28170, -78.54660), (-0.28850, -78.54020),
                 (-0.29030, -78.53710), (-0.29690, -78.53460), ARGELIA, (-0.28279, -78.49579), PRINCESA,
                 (-0.29226, -78.48164), (-0.30562, -78.46884), (-0.33190, -78.44700),
                 (-0.33400, -78.44040, "Monumento al Choclo"),
                 (-0.34315, -78.45228, "Energy Gas")],
         hours=(("05:30", "20:00"),) * 3, headway=(15, 30), kmh=24, source=QUITUMBE,
         notes=f"{DRAWN.format('la cooperativa')} El horario es de 2017 y la frecuencia, una estimación."),
    dict(id="inter_lloa_quitumbe", code="LLOA", company="Lloa", operator="Operadora por confirmar",
         badge="Lloa", sign="Quitumbe – Solanda – Mena 2 – Lloa",
         places=[(-0.29541, -78.55560), (-0.28260, -78.54945, "Universidad Politécnica Salesiana"),
                 (-0.26792, -78.53874, "Plaza de Solanda"), (-0.25947, -78.54964, "Angamarca, La Mena 2"), (-0.25763, -78.55399),
                 (-0.25791, -78.55599), (-0.25120, -78.57630, "El Cinto"), (-0.24828, -78.58269, "Lloa")],
         hours=(("05:45", "21:00"), ("06:00", "20:00"), ("06:00", "20:00")), headway=(15, 20), kmh=22, source=LLOA,
         notes=f"{DRAWN.format('el Municipio')} Horario y frecuencia publicados por el Municipio."),
    dict(id="inter_argelia_hospitalaria", code="ARG-H", company="Argelia", operator="Operadora por confirmar",
         badge="Argelia La Hospitalaria", sign="La Argelia – Conocoto – La Hospitalaria",
         places=[(-0.27800, -78.52330, "La Argelia"), ARGELIA, (-0.28279, -78.49579), PRINCESA,
                 (-0.29226, -78.48164), (-0.29050, -78.47900, "Centro de Conocoto"), (-0.27930, -78.47370, "Mercado La Hospitalaria")],
         hours=(("06:00", "18:00"), None, None), headway=(10, 30), kmh=20, source=SOUTH,
         notes=f"{DRAWN.format('el Municipio')} Horario de lunes a viernes publicado por el Municipio;"
               " no dice si sale los fines de semana."),
]
