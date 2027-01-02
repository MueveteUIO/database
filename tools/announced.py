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
ANNEX = "https://lupa.com.ec/wp-content/uploads/2026/11/Ordenanza-No-127-2026.pdf"
# The city's own map of each bus to Los Chillos, with its fleet and interval.
CHILLOS_MAPS = ("https://www7.quito.gob.ec/mdmq_ordenanzas/comisiones%20del%20concejo/Movilidad/2017/2017-09-05/"
                "1.%20Rutas%20y%20frecuencias/rutas%20y%20frecuencias/Anexo%20II.%20Valle%20de%20los%20Chillos%20(1).pdf")
# The map of stops of Rumiñahui, the ANT and Quito.
RUMINAHUI = "https://www.scribd.com/document/377136111/1-Parada-Final"
# The notice has no days: the weekend is an estimate.
CONDORVALL_HOURS = "https://www.tiktok.com/@condorvall.s.a/photo/7636237129781366037"
CONDORVALL = "https://repositorio.puce.edu.ec/bitstreams/e1729ab5-e390-4366-9ed7-a49cfc8761f6/download"
SAN_FRANCISCO = ("https://www.metroecuador.com.ec/noticias/2025/07/07/"
                 "cuales-son-las-rutas-de-buses-de-conexion-directa-del-valle-de-los-chillos-con-el-metro-de-quito/")
AMAGUANA = "http://programaverdadypunto.blogspot.com/p/amaguana-tv-libertadores-del-valle.html"
TRANSFLORESTA = {
    "hours": "https://www.facebook.com/story.php?story_fbid=1829212635874168&id=100063563471486",
    "start": "https://www.eluniverso.com/noticias/ecuador/quito-ruta-cumbaya-universidad-central-nota/",
}
SOURCES = [
    {"name": "Pasajeros de Quito – Circuitos, alimentadores y rutas de integración (18-nov-2026)", "url": "https://pasajeros.quito.gob.ec/?p=18212"},
    {"name": "Pasajeros de Quito – Sistema de alimentadores: líneas, calles, horario e intervalo (23-ene-2025)",
     "url": "https://pasajeros.quito.gob.ec/?page_id=4510"},
    {"name": "El Universo – La ruta de Cumbayá se extiende hasta la Universidad Central (7-ene-2024)", "url": TRANSFLORESTA["start"]},
    {"name": "Tumbaco Informado – Horario, paradas y tarifas de la ruta Cumbayá – U. Central (ene-2024 a ene-2027)",
     "url": TRANSFLORESTA["hours"]},
    {"name": "Libertadores del Valle – Rutas, horarios y frecuencias", "url": LIBERTADORES},
    {"name": "Verdad y Punto – Recorrido de Libertadores del Valle hasta Amaguaña", "url": AMAGUANA},
    {"name": "Cooperativa Marco Polo – Rutas y horarios (dic-2026)", "url": MARCO_POLO},
    {"name": "Quito Informa – Nueva ruta Lloa – Quitumbe (20-oct-2025)", "url": LLOA},
    {"name": "Quito Informa – Rutas implementadas en el sur y el valle (22-oct-2025)", "url": SOUTH},
    {"name": "PUCE, E. Llumiquinga – Ruta Sangolquí – Conocoto – Quitumbe de la Cooperativa Los Chillos (2018)", "url": QUITUMBE},
    {"name": "Municipio de Quito – Rutas actuales del Valle de los Chillos, anexo II (sep-2017)", "url": CHILLOS_MAPS},
    {"name": "Municipio de Rumiñahui, ANT y Municipio de Quito – Rutas Rumiñahui – Quito – Rumiñahui (sin fecha)",
     "url": RUMINAHUI},
    {"name": "Cóndorvall – Rutas, paradas y horarios (sin fecha; PUCE)", "url": CONDORVALL},
    {"name": "Cóndorvall – Horarios de servicio (may-2026)", "url": CONDORVALL_HOURS},
    {"name": "Metro Ecuador – Buses del Valle de los Chillos al Metro San Francisco (7-jul-2025)", "url": SAN_FRANCISCO},
]

SCHEDULED = "Frecuencia programada en 2017 por el Municipio; el horario es una estimación."

WEEK = "weekday", "saturday", "sunday"
COMPANY = "Horario y frecuencia publicados por la compañía."

POSTED = "Horario publicado en enero de 2024; la frecuencia es aproximada."

# Hours of lines that OpenStreetMap does draw: weekday, Saturday, Sunday and
# holidays; minutes between buses at rush hour and the rest of the day.
HOURS = {
    "inter_libvalle_marin_cuarteles": (("04:45", "22:30"), ("05:30", "22:00"), ("05:30", "22:00"), (8, 10), COMPANY),
    "inter_libvalle_san_pedro": (("05:00", "21:30"), ("05:16", "21:30"), ("05:16", "21:30"), (10, 12), COMPANY),
    "inter_libvalle_giron_conocoto": (("05:00", "22:30"), ("06:00", "21:00"), ("06:00", "21:00"), (10, 10), COMPANY),
    # Every 2.7 minutes in 2017, with 44 buses.
    "inter_vingala_giron": (("05:00", "22:00"), ("05:30", "21:00"), ("06:00", "20:00"), (3, 6), SCHEDULED),
    # Riders complain of waits of 30 to 45 minutes. Comments do not set a figure
    # here (trust.py), but they do deserve a warning.
    "bus_semgyllfor_069": (("05:30", "22:00"), ("06:00", "21:00"), ("06:30", "20:30"), (10, 20),
                           "Horario y frecuencia aproximados. Algunos pasajeros cuentan esperas más largas."),
    # The ordinance lists it as a special service before dawn and gives no hours.
    "bus_san_juan_de_calderon_247": (("03:00", "06:00"), ("03:00", "06:00"), ("03:00", "06:00"), (30, 30),
                                     "Servicio especial de madrugada, según la ordenanza de 2026. No publica las horas:"
                                     " estas son una estimación."),
    "inter_transfloresta": (("05:40", "22:00"), ("05:44", "20:30"), ("06:00", "20:00"), (10, 20), POSTED),
}

# Names people look for and the map does not say: El Girón is the Salesiana, next
# to the Católica and the Politécnica.
RENAMED = {
    "ali_q12_chillogallo": dict(code="RE12"), "ali_q22_cumbaya": dict(code="RC22"), "ali_q17_giron": dict(code="MV45"),
    "ali_carapungo_eloyalfaro": dict(code="RC27"),
    "inter_vingala_giron": dict(name="Interparroquial Vingala U. Católica – ESPE – Selva Alegre (Los Chillos)",
                                badge="Vingala", sign="U. Católica – ESPE – Selva Alegre", avgSpeedKmh=27),
}

# Lines that go on after the last street somebody mapped: the places that
# follow, what to say about them, and the names that no longer fit.
BEYOND = {
    "ali_rio_coca_comite_del_pueblo": (
        [(-0.11200, -78.46200, "La Bota")],
        "Del Comité del Pueblo a La Bota va por las calles más probables.",
        dict(name="Alimentador Estación Río Coca – Comité del Pueblo – La Bota",
             sign="Río Coca – Comité del Pueblo – La Bota", badge="Alimentador La Bota"),
    ),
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
CARCELEN = (-0.09980, -78.46990, "Terminal Carcelén")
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


# Los Chillos: the city drew these in 2017, and its drawing falls within 65 m of
# the streets of Vingala, the one that is also mapped.
CHOCLO = (-0.33400, -78.44040, "Monumento al Choclo")
SANTA_MARIA = (-0.32998, -78.45120, "Santa María de Sangolquí")
SAN_RAFAEL = (-0.31084, -78.45167, "San Rafael")
ENRIQUEZ = [(-0.30092, -78.45998), SAN_RAFAEL, (-0.32048, -78.45021), (-0.32431, -78.44962, "River Mall"), SANTA_MARIA, (-0.33206, -78.44652), CHOCLO]
TO_FAJARDO = [(-0.33829, -78.44506, "Av. de los Shyris"), (-0.33629, -78.44939), (-0.33529, -78.45193),
              (-0.33905, -78.45333, "Av. General Enríquez"), (-0.33501, -78.46049), (-0.33302, -78.47026), (-0.33551, -78.47125, "Iglesia de Fajardo")]
GANGOTENA = [(-0.33763, -78.44434, "Inés Gangotena"), (-0.34255, -78.44342, "Inés Gangotena"),
             (-0.34719, -78.44463, "Inés Gangotena"), (-0.35147, -78.44321, "Inés Gangotena"),
             (-0.35692, -78.44152, "Estación Cóndorvall, Inchalillo")]
# The old road by La Loma de Puengasí, avenida Camilo Ponce Enríquez.
LOMA = [(-0.22934, -78.50662, "La Marín"), (-0.23262, -78.50445), (-0.23512, -78.51058), (-0.24656, -78.50725),
        (-0.24129, -78.49846), (-0.24612, -78.49531), (-0.25431, -78.49618), (-0.26263, -78.49548, "Loma de Puengasí"),
        (-0.27365, -78.49541), (-0.27838, -78.49642)]
ILALO = [(-0.29290, -78.47898, "Centro de Conocoto"), (-0.29955, -78.48142), (-0.30317, -78.47983), (-0.30524, -78.47522),
         (-0.30293, -78.46524), (-0.30102, -78.46235)]
MARIN_TRIANGULO = on(6302544, 6304544, (-0.22934, -78.50662), (-0.29980, -78.45920))
# By Pérez Guerrero and Patria to the Hospital Militar, and on by El Trébol and
# the highway as Vingala goes; from ESPE, by avenida Luis Cordero.
CENTRAL_ESPE = [(-0.20350, -78.50200, "Universidad Central"), (-0.20500, -78.50020), (-0.20760, -78.49730, "El Ejido"),
                (-0.20980, -78.49430, "Casa de la Cultura"),
                on(6290054, 6289638, (-0.21500, -78.49100), (-0.31540, -78.44210)),
                (-0.33009, -78.44334, "Av. Luis Cordero"), CHOCLO]


def chillos(id, code, company, badge, sign, places, hours, headway, said, source=CHILLOS_MAPS, operator=None, kmh=22):
    return dict(
        id=id, code=code, company=company, operator=operator or f"Compañía {company}", badge=badge, sign=sign,
        places=places, hours=hours, headway=headway, kmh=kmh, source=source,
        notes="Nadie ha mapeado esta línea: el recorrido sale de los planos del Municipio de Quito de 2017 y del mapa de"
              f" paradas de Rumiñahui, y sus paradas son aproximadas. {said}")


# Up the viaduct from Cumandá, where three companies go on since July 2025.
VIADUCT = [(-0.21838, -78.52147, "San Roque"), (-0.22335, -78.51625, "Metro San Francisco, viaducto 24 de Mayo"),
           (-0.22665, -78.51282, "Redondel de Cumandá"), (-0.22934, -78.51150)]


def san_francisco(id, code, company, badge, sign, operator, places, every, kmh):
    return dict(
        id=id, code=code, company=company, operator=operator, badge=badge, sign=sign, places=[*VIADUCT, *places],
        hours=(("06:00", "18:00"), None, None), headway=(every, every), kmh=kmh, source=SAN_FRANCISCO,
        notes="Solo de lunes a viernes: sube por el viaducto 24 de Mayo hasta el Metro San Francisco y San Roque. Empezó"
              " como plan piloto en julio de 2025 y en octubre el Municipio la daba por implementada; confirma con el"
              " conductor que llega hasta allá. Nadie ha mapeado esa parte y sus paradas son aproximadas.")


CENTRAL_HOURS = ("05:00", "21:00"), ("05:30", "21:00"), ("06:00", "20:00")
CENTRAL_SAID = ("El horario es el del aviso de la compañía de mayo de 2026: sale del valle desde las 5:00 y vuelve hasta"
                " las 21:00. El del fin de semana y la frecuencia son una estimación.")
ESTIMATED = ("05:00", "21:00"), ("05:30", "20:30"), ("06:00", "20:00")

ROUTES = [
    chillos("inter_condorvall_albornoz", "CV-ALB", "Cóndorvall", "Cóndorvall Albornoz", "U. Central – ESPE – Albornoz",
            [*CENTRAL_ESPE, (-0.33751, -78.43794, "Juan de Salinas"), (-0.34022, -78.43416),
             (-0.34972, -78.43711, "Iglesia Albornoz")],
            CENTRAL_HOURS, (10, 15), CENTRAL_SAID, source=RUMINAHUI, kmh=25),
    chillos("inter_condorvall_fajardo", "CV-FAJ", "Cóndorvall", "Cóndorvall Fajardo", "U. Central – ESPE – Fajardo",
            [*CENTRAL_ESPE, *TO_FAJARDO],
            CENTRAL_HOURS, (10, 15), CENTRAL_SAID, source=RUMINAHUI, kmh=25),
    chillos("inter_condorvall_tubos", "CV-TUB", "Cóndorvall", "Cóndorvall Los Tubos",
            "La Marín – San Rafael – Inchalillo – Los Tubos",
            [MARIN_TRIANGULO, *ENRIQUEZ, *GANGOTENA, (-0.36690, -78.43786), (-0.40399, -78.43173, "Los Tubos")],
            (("05:00", "20:00"), ("05:30", "20:00"), ("06:00", "19:00")), (12, 15),
            "El horario es el del aviso de la compañía de mayo de 2026; el del fin de semana es una estimación, y la"
            " frecuencia, la programada en 2017."),
    chillos("inter_los_chillos_cotogchoa", "LCH-COT", "Los Chillos", "Los Chillos Cotogchoa",
            "La Marín – La Loma – Conocoto – Sangolquí – Cotogchoa",
            [*LOMA, (-0.28724, -78.48596), (-0.29158, -78.48465), *ILALO, *ENRIQUEZ, (-0.33751, -78.43794, "Juan de Salinas"),
             (-0.34022, -78.43416), (-0.34461, -78.43429, "Av. General Rumiñahui"), (-0.34650, -78.43801), (-0.34578, -78.44601, "1 de Mayo"),
             (-0.34480, -78.45495, "Av. General Rumiñahui"), (-0.34908, -78.45493, "Av. General Enríquez"),
             (-0.35714, -78.45736, "Av. General Enríquez"), (-0.36175, -78.45632, "Fernando Daquilema"), (-0.36806, -78.45303, "Cotogchoa")],
            ESTIMATED, (4, 8), SCHEDULED, operator="Cooperativa Los Chillos", kmh=18),
    chillos("inter_los_chillos_fajardo", "LCH-FAJ", "Los Chillos", "Los Chillos Fajardo",
            "La Marín – La Loma – Conocoto – Sangolquí – Fajardo",
            [*LOMA, (-0.28678, -78.48919), *ILALO, *ENRIQUEZ[:4], (-0.33009, -78.44334, "Av. Luis Cordero"),
             CHOCLO, *TO_FAJARDO, (-0.33538, -78.47436), (-0.33022, -78.47529), (-0.33384, -78.47965, "Entrada a Fajardo"),
             (-0.34106, -78.48431, "Fajardo"), (-0.34606, -78.48579), (-0.34818, -78.48058, "Fajardo alto")],
            ESTIMATED, (8, 15), SCHEDULED, operator="Cooperativa Los Chillos", kmh=18),
    san_francisco("inter_termas_san_francisco", "TT-SF", "Termas Turis", "Termas Turis San Francisco",
                  "Metro San Francisco – El Tingo – La Merced", "Compañía Termas Turis",
                  [on(6309690, 6309253, (-0.22934, -78.50662), (-0.29233, -78.39615))], 10, 24),
    san_francisco("inter_libvalle_san_francisco", "LV-SF", "Libertadores del Valle", "Libertadores San Francisco",
                  "Metro San Francisco – San Juan de Conocoto", "Compañía Libertadores del Valle",
                  [on(6307747, 6307882, (-0.22934, -78.50662), (-0.29880, -78.48040)),
                   (-0.30203, -78.48229, "Entrada a San Juan"), (-0.30496, -78.49632, "San Juan de Conocoto")], 15, 20),
    san_francisco("inter_expresantisana_san_francisco", "EXP-SF", "Expresantisana", "Expresantisana San Francisco",
                  "Metro San Francisco – Píntag – San Alfonso", "Compañía Expresantisana",
                  [on(6302544, 6304544, (-0.22934, -78.50662), (-0.40161, -78.37017))], 30, 25),
    chillos("inter_amaguana_tambillo", "AMG-T", "Amaguaña", "Amaguaña Tambillo",
            "La Marín – ESPE – Amaguaña – Uyumbicho – Tambillo",
            [MARIN_COLIBRI, (-0.33349, -78.44261), (-0.34265, -78.45189), (-0.34754, -78.46068, "Vía Amaguaña Sangolquí"), (-0.35302, -78.46525),
             (-0.35817, -78.46933, "Jacinto Jijón y Caamaño"), (-0.37560, -78.50600, "Parque de Amaguaña"), (-0.38515, -78.52162, "Uyumbicho"),
             (-0.40511, -78.54506, "Tambillo")],
            ESTIMATED, (4, 8), SCHEDULED, operator="Operadora por confirmar", kmh=27),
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

# The feeders the operator lists on its own page (FEEDER_TOOL, edited in January
# 2025) and nobody has mapped, or is mapped from a station they left. It names
# the streets and places each goes by, in order.
FEEDER_TOOL = "https://pasajeros.quito.gob.ec/?page_id=4510"
LABRADOR = (-0.15462, -78.48687, "El Labrador")
RECREO = (-0.25248, -78.52141, "El Recreo")
GUAMANI = (-0.33878, -78.54911, "Guamaní")
MAGDALENA = (-0.23793, -78.52536, "La Magdalena")
CAPULI = (-0.29912, -78.54192, "Capulí")
INTERCHANGE = (-0.09612, -78.46851)
LA_COCHA = (-0.31865, -78.52921)
ON_LIST = "La operadora la tiene en su lista de alimentadores. "
DRAWN_FEEDER = ON_LIST + "El recorrido une las calles que nombra, y sus paradas son aproximadas."


def listed_feeder(hub, place, code, places, headway=(10, 15), badge=None, notes=DRAWN_FEEDER):
    return dict(feeder=True, hub=hub, place=place, code=code, badge=badge, places=places, headway=headway,
                hours=(("05:00", "22:00"), ("06:00", "21:00"), ("06:00", "20:00")), source=FEEDER_TOOL, notes=notes)


# The operator names it in its notices, without its streets.
NOTICE = "https://pasajeros.quito.gob.ec/?p=18212"
FEEDERS = [
    dict(listed_feeder("Río Coca", "El Labrador", "INT", [RIO_COCA, LABRADOR], (14, 14), badge="Integración Río Coca Labrador",
                       notes="La operadora la nombra en sus avisos, sin decir por qué calles va: el recorrido es el más probable."),
         source=NOTICE),
    listed_feeder("Quitumbe", "Manuelita Sáenz", "QT54",
                  [QUITUMBE_TERMINAL, (-0.30403, -78.55916, "Emilio Uzcátegui"), (-0.30522, -78.56065), (-0.30810, -78.56058, "La Ecuatoriana"),
                   (-0.31047, -78.56421, "La Ecuatoriana"), (-0.31032, -78.56560), (-0.31411, -78.56965, "Calle 3"),
                   (-0.32195, -78.57162, "S52A"), (-0.32418, -78.57760, "Manuelita Sáenz")], (10, 20)),
    listed_feeder("El Labrador", "Terminal Carcelén", "NO2",
                  [LABRADOR, (-0.12890, -78.48190), INTERCHANGE, CARCELEN], badge="Alimentador Terminal Carcelén"),
    listed_feeder("El Labrador", "El Cisne – Zabala", "NO44",
                  [LABRADOR, INTERCHANGE, (-0.08938, -78.42836), (-0.08251, -78.41827, "Leonidas Puebla"), (-0.07437, -78.42195, "Francisco Albornoz"),
                   (-0.07433, -78.41654, "Amalia Uriguen"), (-0.08076, -78.41198, "De los Arrieros"), (-0.07622, -78.40961, "De los Quindes")],
                  badge="Alimentador Cisne Zabala"),
    listed_feeder("El Labrador", "Llano Grande", "NO46",
                  [LABRADOR, INTERCHANGE, (-0.10330, -78.44760), (-0.11713, -78.43407), (-0.11368, -78.43070, "Calixto Muzo")]),
    listed_feeder("El Recreo", "Argelia", "RE26",
                  [RECREO, (-0.25972, -78.52460, "Teodoro Gómez de la Torre"), (-0.26676, -78.52826, "Luis Urdaneta"), (-0.27064, -78.52848, "Saraguro"), (-0.27695, -78.52852, "Sigsipamba"),
                   (-0.27552, -78.52546, "Calceta"), (-0.27600, -78.52306, "Copal"), (-0.27959, -78.52371, "Caluma"), (-0.28546, -78.52523, "El Ángel")]),
    listed_feeder("La Magdalena", "Chilibulo – Paraíso", "R8",
                  [MAGDALENA, (-0.23770, -78.52712), (-0.23958, -78.52656), (-0.24075, -78.53062, "Puruhá"),
                   (-0.24219, -78.53685, "José Egusquiza"), (-0.24150, -78.54103, "Cipriano Fuentes"), (-0.23890, -78.54070, "Luciano Coral"), (-0.23412, -78.54167, "El Paraíso"),
                   (-0.23187, -78.53876, "Yacupugro")], badge="Alimentador Chilibulo"),
    listed_feeder("La Magdalena", "Forestal", "MG16",
                  [MAGDALENA, (-0.24008, -78.52256), (-0.24630, -78.51770), (-0.24808, -78.51787, "Gualberto Pérez"), (-0.25195, -78.51661, "Francisco Hall"),
                   (-0.25496, -78.51336, "John Harman"), (-0.25242, -78.51147, "Gualaceo"), (-0.25359, -78.50777, "Muisne"), (-0.25124, -78.50898),
                   (-0.25052, -78.50765, "Chicán"), (-0.25488, -78.50439, "Pompeya"), (-0.25381, -78.50272, "San Patricio")]),
    listed_feeder("Río Coca", "Llano Chico", "RC29",
                  [RIO_COCA, (-0.15440, -78.47700, "Av. 6 de Diciembre y Av. El Inca"), (-0.15410, -78.47120, "Av. El Inca"), (-0.14850, -78.46670, "De los Nogales"),
                   (-0.13680, -78.46000), (-0.13000, -78.44910, "Tobías Reinoso"), (-0.13040, -78.44450, "17 de Septiembre"),
                   (-0.12790, -78.44200, "Llano Chico")]),
    listed_feeder("Guamaní", "Paquisha", "GI66",
                  [GUAMANI, (-0.33992, -78.54965, "Matilde Álvarez"), (-0.34335, -78.56425, "Juan XXIII"),
                   (-0.34270, -78.56938, "Camposanto Metropolitano")]),
    listed_feeder("Guamaní", "El Porvenir", "GI07",
                  [GUAMANI, (-0.34918, -78.54934, "Petroecuador"), (-0.35085, -78.55054, "El Porvenir"), (-0.34595, -78.56021, "El Porvenir")],
                  (10, 20)),
    listed_feeder("Guamaní", "Venecia", "GI65",
                  [GUAMANI, (-0.33837, -78.54583, "Unidad Educativa Navarra"), (-0.33953, -78.53755, "Terranova"),
                   (-0.33798, -78.53271, "Venecia")], (10, 20)),
    listed_feeder("Guamaní", "Cutuglagua", "GI67",
                  [GUAMANI, (-0.34918, -78.54934, "Petroecuador"), (-0.36518, -78.54937, "Cutuglagua"),
                   (-0.36834, -78.54963, "Colegio Nacional Cutuglagua")], (10, 20)),
    listed_feeder("Guamaní", "La Joya", "GI58",
                  [GUAMANI, (-0.34918, -78.54934, "Petroecuador"), (-0.36518, -78.54937, "Cutuglagua"),
                   (-0.36834, -78.54963, "Colegio Nacional Cutuglagua"), (-0.37725, -78.55238, "La Joya")], (10, 20)),
    listed_feeder("Guamaní", "Ciudadela Lozada", "GI68",
                  [GUAMANI, (-0.33407, -78.55310, "Escuela Julio Moreno"), (-0.33300, -78.55682, "Portal de Alcalá"),
                   (-0.33100, -78.56126, "Pablo Lozada"), (-0.32634, -78.56033), (-0.32393, -78.56003, "San Francisco Esmeralda")],
                  (10, 20)),
    listed_feeder("Capulí", "La Cocha", "CP57",
                  [on(6423258, 6422876, (-0.29912, -78.54192), LA_COCHA)], (10, 12),
                  notes=ON_LIST + "Las calles son las del mapa."),
    listed_feeder("Terminal Carcelén", "Colinas del Valle", "CA48",
                  [CARCELEN, INTERCHANGE, (-0.10293, -78.45362, "Padre Luis Vaccari"), (-0.08615, -78.44074),
                   (-0.07538, -78.43627, "San José de Morán")], (9, 12)),
    listed_feeder("Terminal Carcelén", "San Juan de Calderón", "CA50",
                  [CARCELEN, INTERCHANGE, (-0.08938, -78.42836, "Plaza Coral"), (-0.06688, -78.41889, "Bellavista"),
                   (-0.06404, -78.42983, "San Juan de Calderón")], (9, 12), badge="Alimentador Alborada Bellavista"),
    listed_feeder("Terminal Carcelén", "Oyacoto", "CA52",
                  [CARCELEN, INTERCHANGE, (-0.10064, -78.40826, "Peaje"), (-0.10764, -78.39602, "Oyacoto")], (9, 12)),
    listed_feeder("Terminal Carcelén", "Cabuyal", "CA53",
                  [CARCELEN, INTERCHANGE, (-0.09070, -78.42615, "Av. Cacha"), (-0.08900, -78.42781, "Plaza Coral"),
                   (-0.09203, -78.41071, "Cabuyal")], (9, 12)),
]
