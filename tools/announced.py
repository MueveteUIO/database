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
# The fare annex of the ordinance: it lists, in order, the places each bus goes by.
ANNEX = ("https://www.primicias.ec/uploads/files/2026/09/09/"
         "Anexo-1.2-_Resumen-Tarifas-Subsistemas-Combinado-Rural-Propuesta.SD.pdf")
AMAGUANA = "http://programaverdadypunto.blogspot.com/p/amaguana-tv-libertadores-del-valle.html"
TRANSFLORESTA = {
    "hours": "https://www.facebook.com/story.php?story_fbid=1829212635874168&id=100063563471486",
    "start": "https://www.eluniverso.com/noticias/ecuador/quito-ruta-cumbaya-universidad-central-nota/",
}
SOURCES = [
    {"name": "El Universo – La ruta de Cumbayá se extiende hasta la Universidad Central (7-ene-2024)", "url": TRANSFLORESTA["start"]},
    {"name": "Tumbaco Informado – Horario, paradas y tarifas de la ruta Cumbayá – U. Central (ene-2024 a ene-2027)",
     "url": TRANSFLORESTA["hours"]},
    {"name": "Libertadores del Valle – Rutas, horarios y frecuencias", "url": LIBERTADORES},
    {"name": "Verdad y Punto – Recorrido de Libertadores del Valle hasta Amaguaña", "url": AMAGUANA},
    {"name": "Cooperativa Marco Polo – Rutas y horarios (dic-2026)", "url": MARCO_POLO},
    {"name": "Quito Informa – Nueva ruta Lloa – Quitumbe (20-oct-2025)", "url": LLOA},
    {"name": "Quito Informa – Rutas implementadas en el sur y el valle (22-oct-2025)", "url": SOUTH},
    {"name": "PUCE, E. Llumiquinga – Ruta Sangolquí – Conocoto – Quitumbe de la Cooperativa Los Chillos (2018)", "url": QUITUMBE},
]

WEEK = "weekday", "saturday", "sunday"
COMPANY = "Horario y frecuencia publicados por la compañía."

POSTED = "Horario publicado en enero de 2024; la frecuencia es aproximada."

# Hours of lines that OpenStreetMap does draw: weekday, Saturday, Sunday and
# holidays; minutes between buses at rush hour and the rest of the day.
HOURS = {
    "inter_libvalle_marin_cuarteles": (("04:45", "22:30"), ("05:30", "22:00"), ("05:30", "22:00"), (8, 10), COMPANY),
    "inter_libvalle_san_pedro": (("05:00", "21:30"), ("05:16", "21:30"), ("05:16", "21:30"), (10, 12), COMPANY),
    "inter_libvalle_giron_conocoto": (("05:00", "22:30"), ("06:00", "21:00"), ("06:00", "21:00"), (10, 10), COMPANY),
    "inter_transfloresta": (("05:40", "22:00"), ("05:44", "20:30"), ("06:00", "20:00"), (10, 20), POSTED),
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

# Lines that start before the first street somebody mapped: the places on the
# way in, the places on the way out (both from the mapped end outwards), and
# the same as above.
BEFORE = {
    # Since January 2024 it does not turn round at La Floresta. In by 12 de
    # Octubre, Veintimilla, Amazonas, Patria and 10 de Agosto; out by Marchena
    # and Veintimilla, which only run that way.
    "inter_transfloresta": (
        [(-0.20659, -78.48810), (-0.20801, -78.49028), (-0.20548, -78.49199), (-0.20253, -78.49400),
         (-0.20776, -78.49707), (-0.20650, -78.49951), (-0.20223, -78.50130), (-0.19770, -78.50220),
         (-0.19810, -78.50840, "Colegio Juan Montalvo")],
        [(-0.20851, -78.48573), (-0.20796, -78.49021), (-0.20557, -78.49192), (-0.20253, -78.49400),
         (-0.20072, -78.49702), (-0.19963, -78.49897, "Mercado Santa Clara"), (-0.19868, -78.50047),
         (-0.19770, -78.50220), (-0.19810, -78.50840, "Colegio Juan Montalvo")],
        "Entre La Floresta y la Universidad Central nadie ha mapeado el recorrido: va por las calles que se anunciaron."
        " Desde el 7 de septiembre de 2026 no para en la entrada al parque de Cumbayá, sino en el semáforo cercano a la"
        " antigua estación del tren, de forma provisional.",
        dict(name="Interparroquial Transfloresta Universidad Central – La Floresta – Cumbayá",
             sign="Universidad Central – Cumbayá"),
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


# Stops a line no longer makes. Transfloresta's move was called provisional, and
# nobody has said it is over: better the next stop than one where it goes by.
SKIPPED = {"inter_transfloresta": {"inter_ingreso_al_parque_de_cumbaya"}}

# Avenida Simón Bolívar, from north to south.
GUALO = (-0.12610, -78.44800, "Puente de Gualo")
ZAMBIZA = (-0.14755, -78.44880, "Zámbiza")
NAYON = (-0.16400, -78.44800, "Nayón")
HORMIGONERA = (-0.18930, -78.45440, "Hormigonera, Av. Interoceánica")
RUTA_VIVA = (-0.20270, -78.45800, "Ruta Viva")
CHILLOS = (-0.23540, -78.47110, "Intercambiador Autopista Rumiñahui")
PUENGASI = (-0.24255, -78.49720, "Loma de Puengasí")
FORESTAL = (-0.25470, -78.50385, "La Forestal")
LA_ARGELIA = (-0.28100, -78.51645, "La Argelia")
BUSTAMANTE = (-0.28910, -78.52370)
GUAJALO = (-0.28782, -78.53780, "Guajaló")
CHILLOGALLO = (-0.27922, -78.55856, "Chillogallo")
CARCELEN = (-0.09488, -78.47284, "Terminal Carcelén")
RIO_COCA = (-0.16200, -78.47080, "Terminal Río Coca")
EL_INCA = (-0.15410, -78.47120, "Av. El Inca")
NACIONES_UNIDAS = (-0.17510, -78.48900, "Av. Naciones Unidas y 10 de Agosto")
# From there to Cumbayá as the buses from Río Coca go.
DOWN_TO_CUMBAYA = on(6270676, 6289212, (-0.19080, -78.45560), (-0.20030, -78.43360))
CARAPUNGO = (-0.10871, -78.45519, "Carapungo")
QUITUMBE_TERMINAL = (-0.29541, -78.55560, "Terminal Quitumbe")


def bolivar(id, code, badge, sign, places):
    return dict(
        id=id, code=code, company="Simón Bolívar", operator="Operadora por confirmar", badge=badge, sign=sign,
        places=places, hours=(("05:00", "21:00"), ("05:30", "20:30"), ("06:00", "20:00")), headway=(15, 25), kmh=32,
        source=ANNEX, notes=f"{DRAWN.format('el Municipio en su tabla de tarifas')}"
                            " El horario y la frecuencia son una estimación.")


ROUTES = [
    bolivar("inter_bolivar_carapungo_quitumbe", "SB01", "Simón Bolívar Quitumbe", "Carapungo – Simón Bolívar – Quitumbe",
            [CARAPUNGO, GUALO, ZAMBIZA, NAYON, HORMIGONERA, RUTA_VIVA, CHILLOS, PUENGASI, FORESTAL, LA_ARGELIA, BUSTAMANTE, GUAJALO,
             (-0.28540, -78.54300, "Quicentro Sur"), QUITUMBE_TERMINAL]),
    bolivar("inter_bolivar_carapungo_cumbaya", "SB02-N", "Simón Bolívar Cumbayá", "Carapungo – Simón Bolívar – Cumbayá",
            [CARAPUNGO, GUALO, ZAMBIZA, NAYON, HORMIGONERA, DOWN_TO_CUMBAYA]),
    bolivar("inter_bolivar_chillogallo_cumbaya", "SB02-S", "Simón Bolívar Chillogallo", "Chillogallo – Simón Bolívar – Cumbayá",
            [CHILLOGALLO, GUAJALO, BUSTAMANTE, LA_ARGELIA, FORESTAL, PUENGASI, CHILLOS, RUTA_VIVA, DOWN_TO_CUMBAYA]),
    bolivar("inter_bolivar_terminales", "QUI-CAR", "Simón Bolívar Terminales",
            "Terminal Quitumbe – Simón Bolívar – Terminal Carcelén",
            [QUITUMBE_TERMINAL, GUAJALO, BUSTAMANTE, LA_ARGELIA, FORESTAL, PUENGASI, CHILLOS, RUTA_VIVA, HORMIGONERA, NAYON, ZAMBIZA, GUALO,
             CARCELEN]),
    bolivar("inter_bolivar_san_juan_nnuu", "SJ-NNUU", "Simón Bolívar Naciones Unidas",
            "San Juan de Calderón – Simón Bolívar – Naciones Unidas",
            [on(6433415, 6433451, (-0.06385, -78.43172), (-0.10871, -78.45519)), GUALO, ZAMBIZA,
             EL_INCA, RIO_COCA, NACIONES_UNIDAS]),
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
