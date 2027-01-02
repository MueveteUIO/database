"""Which OpenStreetMap relation draws each direction of each line.

OpenStreetMap keeps the two directions of a bus as two relations. [RELATIONS]
pairs them for the lines the dataset had; [NEW] adds lines riders were
missing, with the names they read on the bus. `None` means nobody has mapped
the way back: the app then runs the line over the same streets.

A line enters [NEW] if its relation was edited in the last two years or the
press confirms it runs, or if a neighbourhood has no other line mapped. They
are all `verified: false`: a map is not a visit.
"""

# id: (way there, way back)
RELATIONS = {
    "trole_c1": (12113848, 12113850), "trole_c4": (85965, 2006760), "trole_c6": (2006760, 85972),
    "eco_e1": (12110365, 12110323), "eco_e1r": (12110381, 12110382),
    "eco_e3": (2025942, 12110437), "eco_e4": (12113855, 12113856),
    "corr_ccn": (2021069, 85969), "corr_suroccidental": (2907995, 1271364),
    "ali_q08_calderon": (6427507, 6427516), "ali_q025_carapungo": (6427446, 6427473),
    "ali_q024_carcelen": (6427385, 6427423),
    "ali_q12_chillogallo": (6427437, 6427504), "ali_q22_cumbaya": (6425344, 6425597),
    "ali_q17_giron": (86026, 3590637),
    "ali_carapungo_eloyalfaro": (3589574, None),
    "inter_vingala_giron": (6290054, 6289638), "inter_libvalle_giron_conocoto": (6306045, 6306014),
    "inter_libvalle_marin_cuarteles": (6280581, 6291852), "inter_tumbaco_morita": (6292413, 6292467),
    "inter_quitumbe_cumbaya_naiq": (6289406, None), "inter_riococa_pifo": (6287597, 6287829),
    "bus_144_guamani_marin": (6433081, None),
    "bus_aguila_dorada_153": (6423457, 6423501), "bus_aguila_dorada_156": (6423298, None),
    "bus_alborada_comite_marin": (6426000, 6425971),
    "bus_bellavista_002": (6433155, 6433241), "bus_bellavista_006": (6433278, 6433334),
    "bus_061_ejido_carcelen": (6422901, 6423092),
    "bus_catar_062": (6423263, None), "bus_catar_064": (6423407, 6423463),
    "bus_catar_carcelen_marin": (6423664, None), "bus_catar_130": (6423675, 6423686),
    "bus_colectrans_134": (6429615, 6429934), "bus_condor_mirador_155": (6432771, 6432856),
    "bus_disutran_032": (6427896, 6427938), "bus_disutran_034": (6427973, 6429563),
    "bus_guadalajara_pueblo_blanco": (6425381, 6425290),
    "bus_juan_pablo_ii_038": (6427784, 6427827), "bus_juan_pablo_ii_121": (6427644, 6427747),
    "bus_juan_pablo_ii_126": (6427588, None),
    "bus_latina_068": (6426010, 6426037), "bus_llano_grande_248": (6426052, 6426058),
    "bus_lujoturissa_075": (6425678, 6427545), "bus_lujoturissa_076": (6427757, 6427807),
    "bus_mariscal_sucre_084": (6425649, 6425686), "bus_mariscal_sucre_085": (6425777, 6425744),
    "bus_metrotrans_140": (6427312, 6427455), "bus_metrotrans_141": (6427514, 6427560),
    "bus_monserrat_031": (6422603, 6422819), "bus_monserrat_063": (6425835, 6425846),
    "bus_nacional_025": (6422948, 6423281),
    "bus_paquisha_074": (6423695, 6423748), "bus_paquisha_106": (6425174, 6425254),
    "bus_quiteno_libre_118": (6427285, 6427329), "bus_quiteno_libre_119": (6422605, 6422825),
    "bus_compania_quito_021": (6425780, 6425817), "bus_compania_quito_056": (6425969, None),
    "bus_quitumbe_008": (6427590, 6427593), "bus_quitumbe_050": (6430133, 6430197),
    "bus_quitumbe_115": (6429126, 6429452), "bus_quitumbe_137": (6428995, 6429083),
    "bus_rapitrans_154": (6423347, 6425068),
    "bus_reino_de_quito_093": (6425385, 6425448), "bus_reino_de_quito_096": (6425501, 6425536),
    "bus_san_carlos_051": (6427390, 6427434), "bus_san_carlos_053": (6427846, 6427890),
    "bus_san_carlos_088": (6427555, 6427581), "bus_san_carlos_089": (6427499, 6427517),
    "bus_san_cristobal_018": (6433610, 6433669), "bus_san_cristobal_029": (6433640, 6433682),
    "bus_san_francisco_de_chillogallo_027": (6422898, 6422823),
    "bus_san_juan_de_calderon_245": (6425510, 6425596), "bus_san_juan_de_calderon_246": (6425643, 6425653),
    "bus_san_juan_de_calderon_247": (6425663, 6425714),
    "bus_6_de_diciembre_014": (6425996, 6426007), "bus_6_de_diciembre_036": (6426018, 6426036),
    "bus_semgyllfor_069": (6425209, 6425303), "bus_setramas_059": (6425726, 6427262),
    "bus_transalfa_131": (6432815, 6432894), "bus_transalfa_132": (6433495, 6433609),
    "bus_transhemisfericos_066": (6433691, None), "bus_transhemisfericos_207": (6433688, 6433717),
    "bus_transhemisfericos_208": (6422591, 6422871),
    "bus_transheroica_044": (6430238, 6430256), "bus_transheroica_049": (6429964, 6430226),
    "bus_transheroica_146": (6431978, 6433027), "bus_translatinos_135": (6425340, 6425498),
    "bus_transmetropoli_082": (6427939, 6432741), "bus_transmetropoli_083": (6427849, 6427904),
    "bus_transplaneta_012": (6422912, 6423404), "bus_transplaneta_040": (6423418, 6424084),
    "bus_transplaneta_046": (6424171, 6424269), "bus_transplaneta_078": (6424677, 6424634),
    "bus_transporsel_097": (6422811, 6423273), "bus_transporsel_098": (6425504, 6433493),
    "bus_transporsel_099": (6433415, 6433451),
    "bus_transzeta_090": (6425263, 6425323), "bus_transzeta_151": (6425383, 6425494),
    "bus_transzeta_152": (6425168, 6425177),
    "bus_vencedores_de_pichincha_005": (6425203, 6425214), "bus_vencedores_de_pichincha_024": (6425232, 6425262),
    "bus_vencedores_de_pichincha_028": (6425301, 6425322), "bus_vencedores_de_pichincha_047": (6425346, 6425497),
    "bus_vencedores_de_pichincha_054": (6427651, 6427676),
    "bus_victoria_002": (6426059, None), "bus_victoria_019": (6427154, 6427204),
}

# Feeders carry no company: riders name them after where they go.
FEEDER_BADGES = {
    "ali_q08_calderon": "Calderón", "ali_q025_carapungo": "Carapungo", "ali_q024_carcelen": "Carcelén Bajo",
    "ali_q12_chillogallo": "Chillogallo", "ali_q22_cumbaya": "Cumbayá",
    "ali_q17_giron": "Girón del Sur",
    "ali_carapungo_eloyalfaro": "Carapungo por Eloy Alfaro",
}

EPMTPQ = "Empresa Pública Metropolitana de Transporte de Pasajeros de Quito (EPMTPQ)"
NORTE = "Corredor Central Norte (alimentador)"

# The network each feeder hangs from: (operator, colour, station where it
# starts).
HUBS = {
    "La Ofelia": (NORTE, "#5C6BC0", "ali_terminal_la_ofelia"),
    "Seminario Mayor": (NORTE, "#5C6BC0", "bus_seminario_mayor"),
    # Since La Y closed, its feeders leave from El Labrador; OpenStreetMap
    # still draws them from La Y, so the first streets are ours.
    "El Labrador": (EPMTPQ, "#7CB342", "trole_el_labrador"),
    "El Recreo": (EPMTPQ, "#7CB342", "trole_el_recreo"),
    "Morán Valverde": (EPMTPQ, "#7CB342", "trole_moran_valverde"),
    "Río Coca": (EPMTPQ, "#E57373", "ali_terminal_rio_coca"),
    "Quitumbe": (EPMTPQ, "#E57373", "trole_terminal_terrestre_quitumbe"),
    "Capulí": (EPMTPQ, "#E57373", "eco_capuli"),
    "Guamaní": (EPMTPQ, "#E57373", "eco_sur_guamani"),
    "La Magdalena": (EPMTPQ, "#7CB342", "metro_la_magdalena"),
    "Terminal Carcelén": (EPMTPQ, "#7CB342", "inter_terminal_carcelen"),
}


def feeder(hub, place, code, there, back, badge=None):
    return dict(kind="feeder", hub=hub, place=place, code=code, rel=(there, back), badge=badge)


def valley(company, badge, sign, code, there, back, headway=(15, 25), kmh=22, id=None):
    return dict(kind="valley", company=company, badge=badge, sign=sign, code=code, rel=(there, back),
                headway=headway, kmh=kmh, id=id)


def urban(company, badge, sign, code, there, back):
    return dict(kind="urban", company=company, badge=badge, sign=sign, code=code, rel=(there, back))


NEW = [
    # ------------------------------------------------ feeders, north
    feeder("La Ofelia", "Colinas del Norte", "Q017", 6427363, 6422495),
    feeder("La Ofelia", "La Roldós", "Q018", 6423448, 6423459),
    feeder("La Ofelia", "Pisulí", "Q021", 6423288, 6423344),
    feeder("La Ofelia", "Zabala", "Q07", 6425069, 6425165),
    feeder("La Ofelia", "La Planada", "SNR2", 6423389, 6423415),
    feeder("La Ofelia", "Atucucho", "SNR5", 6427561, 6427567),
    # Only the way back reaches La Pampa.
    feeder("La Ofelia", "La Pampa", "SNR4", 6422800, None),
    feeder("La Ofelia", "Mitad del Mundo", "SNR11", 6422872, 6422916),
    feeder("La Ofelia", "Calacalí", "SNR3", 6427565, 6427553),
    feeder("Seminario Mayor", "El Placer", "Q053", 6422607, 6422624),
    feeder("El Labrador", "Rumiñahui", "NO3", 6435307, 6433757),
    feeder("El Labrador", "Kennedy", "NO4", 6435311, 6435317),
    feeder("El Labrador", "Comité del Pueblo", "NO5", 6435320, 6435323,
           "Alimentador Comité desde El Labrador"),
    feeder("El Labrador", "Laureles", "NO6", 6435329, 6423482),
    feeder("El Labrador", "Cotocollao", "NO10", 6433746, 6433756),
    feeder("Río Coca", "Monteserrín", "RC17", 6427241, 6427271),
    feeder("Río Coca", "La Luz", "RC18", 6425647, 6425666),
    feeder("Río Coca", "Agua Clara", "RC19", 6425215, 6425238),
    feeder("Río Coca", "Comité del Pueblo", "RC20", 6425265, 6425321,
           "Alimentador Comité desde Río Coca"),
    feeder("Río Coca", "Zámbiza", "RC23", 6427309, 6427362),
    feeder("Río Coca", "Nayón", "RC24", 6427277, 6427307),
    feeder("Río Coca", "6 de Julio", "RC25", 6425178, 6425211),
    feeder("Río Coca", "Carapungo por Simón Bolívar", "RC28", 3589651, 3589652),
    # ------------------------------------------------ feeders, south
    feeder("El Recreo", "Solanda", "RE11", 3586047, 3586048),
    feeder("El Recreo", "Oriente Quiteño", "RE13", 6433745, 6433738),
    feeder("El Recreo", "Lucha de los Pobres", "RE14", 6423343, 6423296),
    feeder("El Recreo", "Ferroviaria", "RE15", 6423468, 6423460),
    feeder("Morán Valverde", "Martha Bucaram", "MV08", 3586767, 3586766),
    feeder("Quitumbe", "Ciudadela del Ejército", "QT55", 3583307, 3583308),
    feeder("Quitumbe", "La Merced", "QT59", 3585115, 3585116),
    feeder("Quitumbe", "Cornejo", "QT61", 3585113, 3585114),
    feeder("Quitumbe", "Los Cóndores", "QT60", 3584927, 3584926),
    feeder("Capulí", "Caupicho", "CP56", 3586308, 3586352),
    # ------------------------------------------------ valleys and parishes
    valley("Puembo", "Puembo Aeropuerto", "Río Coca – Aeropuerto", "PUE-A", 6277651, 6286981, (15, 30), 28,
           "inter_puembo_aeropuerto"),
    valley("Puembo", "Puembo", "Río Coca – Puembo", "PUE", 6287824, 6287830, id="inter_puembo"),
    valley("Reina del Quinche", "Reina del Quinche Aeropuerto", "Quitumbe – Aeropuerto", "RQ-A", 6311482, 6311492,
           (20, 40), 30, "inter_reina_quinche_aeropuerto"),
    valley("Reina del Quinche", "Reina del Quinche", "Río Coca – Checa – El Quinche", "RQ", 6270676, 6289212,
           (15, 25), 26, "inter_reina_quinche"),
    valley("Pichincha", "Pichincha El Quinche", "La Ofelia – Guayllabamba – El Quinche", "PIC", 6287787, 6286842,
           (15, 30), 28, "inter_pichincha_quinche"),
    valley("Yaruquí", "Yaruquí", "Río Coca – Yaruquí", "YAR", 6252257, 6287564, (15, 25), 25, "inter_yaruqui"),
    valley("Trans Tumbaco", "Tumbaco Lumbisí", "Río Coca – Lumbisí", "TUM-L", 6273752, 6274420,
           id="inter_tumbaco_lumbisi"),
    valley("Trans Tumbaco", "Tumbaco Collaquí", "Río Coca – Collaquí", "TUM-C", 6289703, 6289984,
           id="inter_tumbaco_collaqui"),
    valley("Trans Tumbaco", "Tumbaco El Arenal", "Río Coca – El Arenal", "TUM-A", 6289723, None,
           id="inter_tumbaco_arenal"),
    valley("Transfloresta", "Transfloresta", "La Floresta – Cumbayá", "FLO", 6311607, 6311585, (10, 20), 20,
           "inter_transfloresta"),
    valley("Sotranor", "Sotranor Chiviquí", "Tumbaco – Chiviquí", "SOT-C", 6287694, 6287761, (20, 30), 20,
           "inter_sotranor_chiviqui"),
    valley("Sotranor", "Sotranor Rumihuayco", "Tumbaco – Rumihuayco", "SOT-R", 6287699, 6287697, (20, 30), 20,
           "inter_sotranor_rumihuayco"),
    valley("Sotranor", "Sotranor El Arenal", "El Arenal – Tumbaco – Cumbayá", "SOT-A", 6287107, 6287527, (15, 30), 20,
           "inter_sotranor_arenal"),
    valley("Sotranor", "Sotranor Santa Inés", "Cumbayá – Santa Inés", "SOT-S", 6287755, 6287745, (20, 30), 20,
           "inter_sotranor_santa_ines"),
    valley("Caraburo", "Caraburo", "Yaruquí – Otón de Vélez", "CAR", 6287743, 6287790, (20, 40), 22,
           "inter_caraburo"),
    valley("Expresantisana", "Expresantisana", "La Marín – Píntag", "EXP", 6302544, 6304544, (10, 20), 25,
           "inter_expresantisana"),
    valley("Termas Turis", "Termas Turis Girón", "El Girón – El Tingo – La Merced", "TT-G", 6309641, 6309254,
           (15, 25), 24, "inter_termas_giron"),
    valley("Termas Turis", "Termas Turis La Merced", "La Marín – La Merced", "TT-M", 6309690, 6309253, (15, 25), 24,
           "inter_termas_merced"),
    valley("Termas Turis", "Termas Turis Las Palmeras", "La Marín – Las Palmeras", "TT-P", 6283858, 6258190,
           (15, 25), 24, "inter_termas_palmeras"),
    valley("Termas Turis", "Termas Turis El Nacional", "La Marín – El Nacional", "TT-N", 6310612, 6311444,
           (15, 25), 24, "inter_termas_nacional"),
    valley("Libertadores del Valle", "Libertadores San Pedro", "La Marín – San Pedro de Taboada – Los Cuarteles",
           "LV-SP", 6291985, 6292427, (10, 20), 20, "inter_libvalle_san_pedro"),
    valley("Libertadores del Valle", "Libertadores Ontaneda", "La Marín – Ontaneda Alta", "LV-O", 6307747, 6307882,
           (10, 20), 20, "inter_libvalle_ontaneda"),
    valley("Cocotog", "Cocotog", "Río Coca – Cocotog", "COC", 6292425, 6292517, (15, 30), 20, "inter_cocotog"),
    valley("Oyacoto", "Oyacoto", "Oyacoto – Carapungo – Eloy Alfaro", "OYA", 6287576, 6287668, (15, 30), 22,
           "inter_oyacoto"),
    valley("Kinara", "Kinara La Capilla", "Carapungo – La Capilla", "KIN-C", 6304537, 6304534, (15, 30), 18,
           "inter_kinara_capilla"),
    valley("Kinara", "Kinara Gualo", "Zabala – Gualo", "KIN-G", 6304222, 6292612, (15, 30), 18,
           "inter_kinara_gualo"),
    # ------------------------------------------------ city
    urban("21 de Julio", "21 de Julio San Juan", "Bolivia – San Juan – La Chorrera", "109", 6425538, 6425518),
    urban("21 de Julio", "21 de Julio San Salvador", "Colegio Mejía – San Salvador", "109A", 6425642, 6425556),
    urban("21 de Julio", "21 de Julio Tejar", "Bolivia – El Tejar – La Chorrera", "109B", 6425651, 6425660),
    urban("7 de Mayo", "7 de Mayo Paquisha", "La Marín – Héroes de Paquisha", "033", 6433059, 6433023),
    urban("Central Norte", "Central Norte Santa María", "La Prensa – Santa María de Cotocollao", "039",
          6423470, 6423476),
    urban("Central Norte", "Central Norte Atucucho", "Comité del Pueblo – Atucucho", "051", 6427594, 6427573),
    urban("Disutran", "Disutran San Gabriel", "Quitumbe – San Gabriel", "R4", 6429416, 6428397),
    urban("Disutran", "Disutran Las Casas", "Quitumbe – San Vicente de Las Casas", "R5", 6429477, 6429446),
    urban("Disutran", "Disutran Santa Bárbara", "Santa Bárbara – Itchimbía", "R17", 6429513, 6429532),
    urban("Disutran", "Disutran El Dorado", "Quitumbe – El Dorado – Itchimbía", "R21", 6429626, 6429552),
    urban("Latina", "Latina San Francisco de Asís", "San Francisco de Asís – La Floresta", "R12", 6425292, 6425319),
    urban("Pichincha", "Pichincha La Dolorosa", "La Dolorosa – Estadio Olímpico", "R2", 6425186, 6425213),
    urban("San Francisco de Chillogallo", "San Francisco Vicentina", "Santa Rosa – La Vicentina", "R10",
          6422746, 6422817),
    urban("Setramas", "Setramas Cristo Rey", "Cristo Rey – Chillogallo – Estadio Olímpico", "R01", 6427669, 6425657),
    urban("Setramas", "Setramas La Esperanza", "Mariana de Jesús – Chillogallo – La Esperanza", "R03", 6427287, None),
    urban("Transalfa", "Transalfa Rosapamba", "Rosapamba – Obrero Independiente – Eloy Alfaro", "131A",
          6433442, 6432901),
    urban("Transheroica", "Transheroica 18 de Octubre", "18 de Octubre – Camal Metropolitano – San Roque", "044A",
          6433065, 6422600),
    urban("Transplaneta", "Transplaneta Santo Domingo", "San Roque – Cutuglagua – Santo Domingo", "046A",
          6425223, 6425205),
    urban("Transplaneta", "Transplaneta Caupicho", "La Marín – Caupicho – Ciudad Jardín", "078A", 6425255, 6425300),
    urban("Transplaneta", "Transplaneta Santo Tomás", "La Marín – Santo Tomás 2 – Garrochal – Ciudad Jardín", "078B",
          6425312, 6425326),
    urban("Transplaneta", "Transplaneta Terranova", "La Marín – Venecia – Terranova – Ciudad Jardín", "078C",
          6425353, 6425499),
    # On the city's list of 2021 and not among the routes it changed in October
    # 2025. R9, R13, R14, R15 and R20 stay out: it shortened them, and nobody
    # says where they turn round now.
    urban("Central Norte", "Central Norte Mena del Hierro", "La Y – Mena del Hierro", "041", 6422820, 6422844),
    urban("Pichincha", "Pichincha El Pintado", "La Dolorosa – El Pintado", "057", 6433362, 6433392),
    urban("San Francisco de Chillogallo", "San Francisco La Merced", "La Merced – IESS", "R11", 6423292, 6422867),
    urban("Serviagosto", "Serviagosto", "Buenaventura de Chillogallo – Plaza Artigas", "R18", 6427673, 6427694),
    # The other direction (6428353) is drawn on streets of another line.
    urban("Vencedores de Pichincha", "Vencedores Jesús del Gran Poder",
          "La Magdalena – Jesús del Gran Poder – Bellavista", "054A", 6428376, None),
]

# Lines that left the dataset, and why. The operator lists every feeder it runs
# (announced.FEEDER_TOOL): one it leaves out, or runs from another station, is
# not there however well mapped it is.
GONE = {
    "ali_q07_guamani": "la operadora ya no la lista; la Ecovía E1 hace ese tramo",
    "ali_riococa_carcelen": "la operadora la tiene desde El Labrador (NO2)",
    "ali_moran_valverde_camal_metropolitano": "la operadora ya no la lista",
    "ali_moran_valverde_san_martin": "la operadora la retiró de su lista",
    "ali_el_recreo_forestal": "sale de La Magdalena (MG16)",
    "ali_quitumbe_paquisha": "sale de Guamaní (GI66)",
    "ali_quitumbe_la_joya": "sale de Guamaní (GI58)",
    "ali_quitumbe_la_cocha": "sale de Capulí (CP57)",
    "ali_quitumbe_martha_bucaram": "sale de Morán Valverde (MV08)",
}

# Lines whose first relation goes from the second name of their sign to the
# first: the two swap places.
SWAPPED = {
    "ali_q17_giron", "ali_carapungo_eloyalfaro", "inter_quitumbe_cumbaya_naiq", "bus_catar_carcelen_marin",
}

# Where a relation covers more than its line: (latitude, longitude) of the
# station where the way there starts.
STARTS_AT = {"trole_c6": (-0.25248, -78.521407)}

# The ends of a route as people say them: the map shortens some, and a name that
# two neighbourhoods share has to say which.
SPOKEN = {
    "Ejido": "El Ejido", "Camal": "El Camal", "Edén": "El Edén", "Trébol": "El Trébol", "Pintado": "El Pintado",
    "Beaterio": "El Beaterio", "Panecillo": "El Panecillo", "Planada": "La Planada", "Magdalena": "La Magdalena",
    "Ofelia": "La Ofelia", "Esperanza": "La Esperanza", "Colón": "La Colón", "Roldós": "La Roldós",
    "2 Puentes": "Dos Puentes", "E. Olímpico": "Estadio Olímpico", "UCE": "Universidad Central",
    "Terminal la Magdalena": "Terminal La Magdalena", "Ciudadela el Ejército": "Ciudadela del Ejército",
}


def spoken(line):
    """The sign of [line] with its places as people call them.

    >>> spoken({"id": "x", "sign": "Magdalena – 2 Puentes – Ofelia"})
    'La Magdalena – Dos Puentes – La Ofelia'
    >>> spoken({"id": "bus_san_juan_de_calderon_247", "sign": "San Juan – San Roque"})
    'San Juan de Calderón – San Roque'
    >>> spoken({"id": "ali_la_ofelia_mitad_del_mundo", "sign": "La Ofelia – Mitad del Mundo"})
    'La Ofelia – Mitad del Mundo – Rumicucho'
    """
    places = [SPOKEN.get(p, p) for p in line["sign"].split(" – ")]
    if line["id"] == "ali_la_ofelia_mitad_del_mundo":
        places[1:] = ["Mitad del Mundo", "Rumicucho"]  # it goes past the monument
    if line["id"] == "bus_san_juan_de_calderon_247" and places[0] == "San Juan":
        places[0] = "San Juan de Calderón"  # not the one above the old town
    return " – ".join(places)
