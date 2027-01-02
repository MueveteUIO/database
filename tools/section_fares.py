"""Prices the lines that charge by section.

    python -I tools/section_fares.py [--write]

A bus to the valleys or the rural parishes costs more the further it goes. The
prices are the ones in annex 1.2 of the ordinance (SOURCE), or the national
agency's (ANT) for the buses that leave the district. Both give them between
places ("Marín - Conocoto 0,45"), not between stops. So every stop takes the
place it is at, or the one the bus reached last, and a ride costs what the annex
says between the place where it starts and the place where it ends.

Each priced line gets `sections`:

    validFrom, source, sourceName
    points             the places, in the order of `stopIds`
    stops, returnStops the place of each entry of `stopIds` / `returnStopIds`
    full, reduced      dollars between two places, both ways: full[from][to]

Two rules fill what the annex leaves open:

- A ride it does not list costs the minimum of its route, and never less than a
  shorter ride inside it that is listed.
  Some tables (`splits`) do not give the other rides the minimum: there it also
  costs no less than what splitting a listed ride would save. Chillogallo to
  Cumbayá is 1,20 and to La Forestal 0,40, so from there to Cumbayá it is 0,80.
- Where it lists a ride twice with two prices, the one that fits its neighbours
  wins, and if both fit, the higher: better to carry too much than too little.

Ids and routes never change here. Idempotent. Run it again after update_lines.py.
"""
import json
import math
import pathlib
import sys

DATA = pathlib.Path(__file__).resolve().parent.parent / "data" / "transit_uio.json"
FROM = "2027-01-01"
SOURCE = {
    "name": "Subanexo 1.2 – Resumen de tarifas 2027, subsistema combinado rural (publicado por Primicias)",
    "url": "https://www.primicias.ec/uploads/files/2026/09/09/Anexo-1.2-_Resumen-Tarifas-Subsistemas-Combinado-Rural-Propuesta.SD.pdf",
    "accessed": "2026-12-23",
}

# The annex has Transfloresta at 0,40 up to La Floresta, where it ended. What it
# charges up to Universidad Central is the company's own notice.
ANNEX = "anexo 1.2 de la Ordenanza 127-2026, que publicó Primicias"
TRANSFLORESTA = {
    "name": "aviso de Transfloresta del 1 de enero de 2027",
    "url": "https://www.facebook.com/story.php?story_fbid=1829212635874168&id=100063563471486",
}

# The buses between Quito and Rumiñahui or Mejía leave the district, so the
# national agency sets their price, not the ordinance: 25 % more since August.
# It only lists rides from the ends. Who boards along the highway pays here as
# from the end: the annex gives no other price.
ANT = {
    "name": "anexo 1 de la Resolución 020-DIR-2026-ANT, en el Registro Oficial 359",
    "url": "https://esacc.corteconstitucional.gob.ec/storage/api/v1/10_DWL_FL/eyJjYXJwZXRhIjoicm8iLCJ1dWlkIjoiMzk2M2NlYTctYjY5OC00MjBiLTg1ZmYtZTc5MmNmNDc5ZGI5LnBkZiJ9",
    "accessed": "2027-01-02",
    "from": "2026-08-01",
}
VALLEY = {"source": ANT, "min": "43/22"}  # the lowest it lists in the valley

# The airport ladder is the same from Río Coca and from Quitumbe.
AIRPORT = {
    "Cumbayá": "Tumbaco 60, Y de Puembo 90, Pifo 120, Tababela 150, Aeropuerto 185",
    "Tumbaco": "Y de Puembo 60, Pifo 90, Tababela 120, Aeropuerto 185",  # also listed: 115 and 150
    "Y de Puembo": "Pifo 60, Tababela 90, Aeropuerto 120",
    "Pifo": "Aeropuerto 90",
    "Tababela": "Aeropuerto 60",
}
# To La Merced, from La Marín or from El Girón.
MERCED = {
    "Puentes 1 a 3": "El Tingo 40, Alangasí 50, La Merced 60",
    "Puentes 4 a 6": "El Tingo 40, Alangasí 50, La Merced 60",
    "Puentes 7 a 9": "El Tingo 40, Alangasí 40, La Merced 45",
}

# Cents. "min" is the price of a ride the annex does not list. `50/22`: the
# reduced price, where it is not half.
TABLES = {
    "242": {"points": "La Marín, Puentes, Conocoto, La Salle, Fajardo, Los Cuarteles, Yanahuaico, Amaguaña",
            "La Marín": "Puentes 40, Conocoto 45, La Salle 50, Fajardo 60, Los Cuarteles 60, Yanahuaico 70, Amaguaña 80",
            "Puentes": "Conocoto 40, La Salle 50, Fajardo 50, Los Cuarteles 60, Amaguaña 60"},
    "240": {"points": "La Marín, Puentes, Conocoto, La Paz, El Triángulo, Capelo, San Pedro de Taboada, Fajardo, Santa Isabel",
            "La Marín": "Conocoto 40, La Paz 40, El Triángulo 50, Capelo 60, San Pedro de Taboada 60, Fajardo 60, Santa Isabel 70",
            "Puentes": "Conocoto 40, La Paz 40, El Triángulo 40, Capelo 50, San Pedro de Taboada 50, Fajardo 60, Santa Isabel 60"},
    # It also lists "Innfa" (0,50 from La Marín): nobody has mapped where it is.
    "241": {"points": "La Marín, Puentes, Conocoto, Ontaneda",
            "La Marín": "Puentes 40, Conocoto 45, Ontaneda 60", "Puentes": "Conocoto 40, Ontaneda 50"},
    "239": {"points": "El Girón, El Trébol, Puentes, Conocoto, 6 de Junio, Deán Bajo",
            "El Girón": "El Trébol 40, Puentes 50, Conocoto 60, 6 de Junio 60, Deán Bajo 70",
            "Puentes": "Conocoto 40, 6 de Junio 50, Deán Bajo 50"},
    "237": {"points": "La Marín, Puentes 1 a 3, Puentes 4 a 6, Puentes 7 a 9, El Triángulo, El Tingo, Angamarca, Alangasí, La Merced",
            "La Marín": "Puentes 7 a 9 40, El Triángulo 45, El Tingo 50, Angamarca 60, Alangasí 70, La Merced 80", **MERCED},
    "262": {"points": "El Girón, El Trébol, Puentes 1 a 3, Puentes 4 a 6, Puentes 7 a 9, El Triángulo, El Tingo, Angamarca, Alangasí, La Merced",
            "El Girón": "El Trébol 40, Puentes 1 a 3 50, Puentes 7 a 9 50, El Triángulo 60, El Tingo 70, Angamarca 70, Alangasí 80, La Merced 90", **MERCED},
    "260": {"points": "La Marín, Puentes 1 a 3, Puentes 4 a 6, Puentes 7 a 9, El Triángulo y Playa Chica, San Carlos, Ushimana, Alangasí, La Cocha, Las Palmeras",
            "La Marín": "Puentes 7 a 9 40, El Triángulo y Playa Chica 50, San Carlos 60, Ushimana 60, Alangasí 70, La Cocha 80, Las Palmeras 90",
            "Las Palmeras": "Alangasí 45, San Carlos 45, El Triángulo y Playa Chica 45, Puentes 7 a 9 60, Puentes 4 a 6 60, Puentes 1 a 3 70",
            "La Cocha": "Alangasí 40, Puentes 7 a 9 50, Puentes 4 a 6 60, Puentes 1 a 3 60"},
    "261": {"points": "La Marín, Puentes 1 y 2, Puentes 3 y 4, Puentes 5 y 6, Puentes 7 a 9, El Triángulo, El Tingo, Guangopolo, La Toglla, El Nacional",
            "La Marín": "Puentes 7 a 9 40, El Triángulo 45, El Tingo 50, Guangopolo 70, La Toglla 80, El Nacional 100",
            "El Nacional": "Guangopolo 40, El Tingo 45, Puentes 7 a 9 45, Puentes 5 y 6 60, Puentes 3 y 4 60, Puentes 1 y 2 80",
            "Guangopolo": "Puentes 7 a 9 40, Puentes 5 y 6 45, Puentes 1 y 2 45"},
    "219": {"points": "La Marín, Puentes 1 a 3, Puentes 4 a 6, Puentes 7 a 9, El Triángulo, ESPE, El Colibrí, Cashapamba, San Carlos, La Tola, Píntag, San Alfonso",
            "La Marín": "Puentes 7 a 9 40, El Triángulo 45, ESPE 60, El Colibrí 60, Cashapamba 70, San Carlos 70, La Tola 90, Píntag 110, San Alfonso 120",
            "Píntag": "El Colibrí 50, ESPE 60, El Triángulo 70, Puentes 7 a 9 70, Puentes 4 a 6 80, Puentes 1 a 3 90"},
    "235": {"points": "Río Coca, Miravalle, Cumbayá, Tumbaco, El Arenal, Y de Puembo, Pifo, Tababela, Yaruquí, Checa, Iguiñaro, El Quinche",
            # Pifo is also listed at 85.
            "Río Coca": "Miravalle 40, Cumbayá 40, Tumbaco 50, El Arenal 65, Y de Puembo 70, Pifo 90/42, Yaruquí 110, Checa 130, Iguiñaro 130, El Quinche 145",
            "El Quinche": "Iguiñaro 40, Checa 40, Yaruquí 40, Tababela 50, Pifo 60, Y de Puembo 70, El Arenal 80, Tumbaco 90, Cumbayá 110, Miravalle 120",
            "Iguiñaro": "Checa 40, Yaruquí 40, Tababela 40, Pifo 50, Y de Puembo 60, El Arenal 70, Tumbaco 80, Cumbayá 90, Miravalle 110",
            "Checa": "Yaruquí 40, Tababela 40, Pifo 40, Y de Puembo 50, El Arenal 60, Tumbaco 70, Cumbayá 90, Miravalle 100",
            "Yaruquí": "Tababela 40, Pifo 40, Y de Puembo 40, El Arenal 50, Tumbaco 60, Cumbayá 70, Miravalle 90",
            "Pifo": "Y de Puembo 40, El Arenal 40, Tumbaco 40, Cumbayá 50, Miravalle 60",
            "Y de Puembo": "El Arenal 40, Tumbaco 40, Cumbayá 40, Miravalle 50",
            "Tumbaco": "Cumbayá 40, Miravalle 40"},
    "pifo": {"points": "Río Coca, Miravalle, Cumbayá, Tumbaco, El Arenal, Y de Puembo, Pifo, Calluma", "like": "235", "Río Coca": "Calluma 105"},
    "puembo": {"points": "Río Coca, Miravalle, Cumbayá, Tumbaco, El Arenal, Y de Puembo, Puembo y Mangahuantag", "like": "235",
               "Río Coca": "Puembo y Mangahuantag 90", "Y de Puembo": "Puembo y Mangahuantag 45"},
    "227": {"points": "Río Coca, Miravalle, Cumbayá, Tumbaco, Collaquí", "Río Coca": "Miravalle 40, Cumbayá 40, Tumbaco 50, Collaquí 85/40"},
    "228": {"points": "Río Coca, Miravalle, Cumbayá, Tumbaco y El Arenal", "Río Coca": "Miravalle 40, Cumbayá 40, Tumbaco y El Arenal 65"},
    "229": {"points": "Río Coca, Miravalle, Cumbayá, Lumbisí", "Río Coca": "Miravalle 40, Cumbayá 40, Lumbisí 50"},
    "230": {"points": "Río Coca, Miravalle, Cumbayá, Tumbaco, La Morita",
            "Río Coca": "Miravalle 40, Cumbayá 40, Tumbaco 60, La Morita 75/35", "Cumbayá": "La Morita 45"},
    "199 Río Coca": {"min": 60, "points": "Río Coca, Cumbayá, Tumbaco, Y de Puembo, Pifo, Tababela, Aeropuerto",
                     "Río Coca": "Cumbayá 60, Tumbaco 90, Y de Puembo 120, Pifo 150, Tababela 185, Aeropuerto 245", **AIRPORT},
    "199 Quitumbe": {"min": 60, "points": "Quitumbe, Autopista Rumiñahui, Cumbayá, Tumbaco, Y de Puembo, Pifo, Tababela, Aeropuerto",
                     "Quitumbe": "Autopista Rumiñahui 60, Tumbaco 90, Y de Puembo 120, Pifo 150, Tababela 185, Aeropuerto 245",
                     "Autopista Rumiñahui": "Tumbaco 90, Y de Puembo 120, Pifo 150, Tababela 185, Aeropuerto 200", **AIRPORT},
    "234": {"points": "La Ofelia, Carcelén, Carapungo, Calderón, Peaje, Guayllabamba, Cusubamba, Ascázubi, El Quinche",
            "El Quinche": "Ascázubi 40, Cusubamba 40, Guayllabamba 50, Peaje 90, Calderón 110, Carapungo 120, Carcelén 130, La Ofelia 145/73",
            "Ascázubi": "Guayllabamba 40, Peaje 80, Calderón 80, Carapungo 100, Carcelén 100, La Ofelia 110",
            "Cusubamba": "Guayllabamba 40, Peaje 70, Calderón 80, Carapungo 90, Carcelén 100, La Ofelia 110",
            "Guayllabamba": "Peaje 40, Calderón 60, Carapungo 70, Carcelén 80, La Ofelia 90", "Peaje": "La Ofelia 50"},
    "CA1": {"points": "Oyacoto, San Miguel del Común, Calderón, Carapungo, Eloy Alfaro",
            "Oyacoto": "San Miguel del Común 40, Calderón 40, Carapungo 40, Eloy Alfaro 55", "San Miguel del Común": "Eloy Alfaro 45"},
    "248": {"points": "Llano Grande, Paradas intermedias, Río Coca", "Llano Grande": "Río Coca 70"},
    "245": {"points": "La Ofelia, Paradas intermedias, Ana María", "La Ofelia": "Ana María 50"},
    "247": {"points": "San Juan, Paradas intermedias, San Roque", "San Juan": "San Roque 100"},
    "098": {"points": "Luz y Vida, Paradas intermedias, El Jardín", "Luz y Vida": "El Jardín 70"},
    "Lloa": {"points": "Quitumbe, La Mena 2, El Cinto, Lloa",
             "Lloa": "Quitumbe 65/32, La Mena 2 50, El Cinto 40", "Quitumbe": "La Mena 2 40"},
    "24": {"points": "Babilonia, Morán, Paradas intermedias, El Ejido", "Babilonia": "El Ejido 75", "Morán": "El Ejido 50"},
    "61": {"splits": True, "points": "Caspigasi, San Antonio, Pomasqui, Pusuquí, El Condado, Miraflores",
           "Miraflores": "El Condado 40, Pusuquí 40, Pomasqui 50, San Antonio 60, Caspigasi 70"},
    "Panecillo": {"splits": True, "points": "Panecillo, El Condado, Pusuquí, Pomasqui, San Antonio, Caspigasi",
                  "Panecillo": "El Condado 40, Pusuquí 40, Pomasqui 50, San Antonio 50, Caspigasi 60"},
    # On Simón Bolívar the annex only prices the rides from one end of each
    # line. The ones from Quitumbe come from the lines that share the avenue:
    # Terminal Quitumbe – Terminal Carcelén and, for the nearer ones, Chillogallo.
    "SB01": {"splits": True, "points": "Carapungo, Nayón, Av. Interoceánica, Ruta Viva, Autopista Rumiñahui, Loma de Puengasí, La Forestal, Guajaló, Quicentro Sur, Quitumbe",
             "Carapungo": "Nayón 40, Av. Interoceánica 40, Ruta Viva 60, Autopista Rumiñahui 80, Loma de Puengasí 90, La Forestal 95, Guajaló 125, Quicentro Sur 130, Quitumbe 140",
             "Quitumbe": "Guajaló 40, La Forestal 40, Loma de Puengasí 45, Autopista Rumiñahui 60, Ruta Viva 80, Av. Interoceánica 80"},
    "SB02 Carapungo": {"points": "Carapungo, Gualo, Zámbiza, Nayón, Av. Interoceánica, Cumbayá",
                       "Cumbayá": "Carapungo 60, Zámbiza 45, Nayón 40, Av. Interoceánica 40"},
    "SB02 Chillogallo": {"splits": True, "points": "Chillogallo, Guajaló, La Forestal, Loma de Puengasí, Autopista Rumiñahui, Ruta Viva, Cumbayá",
                         "Chillogallo": "La Forestal 40, Loma de Puengasí 45, Autopista Rumiñahui 60, Ruta Viva 80, Cumbayá 120",
                         "Guajaló": "Cumbayá 110", "Loma de Puengasí": "Autopista Rumiñahui 40",
                         "Autopista Rumiñahui": "Ruta Viva 40", "Ruta Viva": "Cumbayá 40"},
    "Terminales": {"splits": True, "points": "Terminal Quitumbe, Guajaló, La Forestal, Loma de Puengasí, Autopista Rumiñahui, Ruta Viva, Av. Interoceánica, Gualo, Terminal Carcelén",
                   "Terminal Quitumbe": "Guajaló 40, La Forestal 40, Loma de Puengasí 45, Autopista Rumiñahui 60, Ruta Viva 80, Av. Interoceánica 80, Gualo 110, Terminal Carcelén 150",
                   # As to Carapungo.
                   "Terminal Carcelén": "Av. Interoceánica 40, Ruta Viva 60, Autopista Rumiñahui 80, Loma de Puengasí 90, La Forestal 95, Guajaló 125"},
    "NNUU": {"points": "San Juan, Carapungo, Puente de Gualo, Av. El Inca, Río Coca, Naciones Unidas",
             "San Juan": "Carapungo 40, Puente de Gualo 45, Av. El Inca 55, Río Coca 60, Naciones Unidas 70",
             "Carapungo": "Av. El Inca 50, Río Coca 55, Naciones Unidas 60", "Puente de Gualo": "Naciones Unidas 50"},
    "Transfloresta": {"source": TRANSFLORESTA, "points": "Universidad Central, La Floresta y Guápulo, Cumbayá",
                      "Universidad Central": "Cumbayá 45"},
    "ANT Vingala": {**VALLEY, "points": "Universidad Católica, San Rafael, Sangolquí, San Fernando",
                    "Universidad Católica": "San Rafael 65, Sangolquí 72, San Fernando 86"},
    # It calls the end of this line Chaupitena, beside the entrance to Fajardo.
    "ANT Universidad Central": {**VALLEY, "points": "Universidad Central, San Rafael, Sangolquí, Fajardo",
                                "Universidad Central": "San Rafael 65, Sangolquí 72, Fajardo 86"},
    "ANT Los Tubos": {**VALLEY, "points": "La Marín, San Rafael, Sangolquí, Inchalillo, Los Tubos",
                      "La Marín": "San Rafael 58, Sangolquí 65, Inchalillo 72, Los Tubos 86"},
    "ANT Loreto": {**VALLEY, "points": "La Marín, San Rafael, Sangolquí, Selva Alegre, Loreto",
                   "La Marín": "San Rafael 58, Sangolquí 65, Selva Alegre 72, Loreto 86"},
    "ANT San Fernando": {**VALLEY, "points": "La Marín, San Rafael, Sangolquí, Selva Alegre, San Fernando",
                         "La Marín": "San Rafael 58, Sangolquí 65, Selva Alegre 72, San Fernando 79/40"},
    "ANT La Loma": {**VALLEY, "points": "La Marín, Conocoto, San Rafael, Sangolquí, Fajardo o Cotogchoa",
                    "La Marín": "San Rafael 65, Sangolquí 72, Fajardo o Cotogchoa 79/40",
                    "Conocoto": "San Rafael 43/22, Sangolquí 50"},
    "ANT Quitumbe": {**VALLEY, "splits": True, "points": "Quitumbe, Conocoto, San Rafael, Sangolquí",
                     "Quitumbe": "San Rafael 86, Sangolquí 101", "Conocoto": "San Rafael 43/22, Sangolquí 50"},
    # La Marín to Amaguaña stays in the district: it is the one of table 242.
    "ANT Tambillo": {**VALLEY, "points": "La Marín, San Rafael, Sangolquí, Amaguaña, Uyumbicho, Tambillo",
                     "La Marín": "San Rafael 58, Sangolquí 65, Amaguaña 80, Uyumbicho 86, Tambillo 93/47",
                     "San Rafael": "Amaguaña 50, Uyumbicho 65, Tambillo 72",
                     "Sangolquí": "Amaguaña 43/22, Uyumbicho 50, Tambillo 58",
                     "Amaguaña": "Uyumbicho 43/22, Tambillo 43/22"},
    "ANT Cusubamba": {**VALLEY, "splits": True, "points": "Sangolquí, La Concepción, Píntag, Itulcachi, Pifo, Yaruquí, Checa, El Quinche, Cusubamba",
                      "Sangolquí": "La Concepción 50, Píntag 58, Itulcachi 93/47, Pifo 101, Yaruquí 129/65, Checa 129/65, El Quinche 180, Cusubamba 216",
                      "Yaruquí": "Cusubamba 50"},
    "40": {"points": "Todo el recorrido"},
    "45": {"min": 45, "points": "Todo el recorrido"},
}

# Line -> table, and the entry of `stopIds` where each of its points begins.
# {"Cumbayá": "Lumbisí"}: the point has another name on this line.
LINES = {
    "inter_libvalle_marin_cuarteles": ("242", [0, 7, 14, 24, 32, 36, 40, 41]),
    "inter_libvalle_san_pedro": ("240", [0, 8, 15, 22, 27, 29, 34, 44, 48]),
    "inter_libvalle_ontaneda": ("241", [0, 7, 16, 24]),
    "inter_libvalle_giron_conocoto": ("239", [0, 7, 13, 21, 31, 33]),
    "inter_termas_merced": ("237", [0, 7, 10, 13, 16, 28, 33, 38, 46]),
    "inter_termas_giron": ("262", [0, 7, 13, 16, 19, 22, 34, 39, 44, 52]),
    "inter_termas_palmeras": ("260", [0, 8, 11, 14, 17, 26, 33, 38, 41, 47]),
    "inter_termas_nacional": ("261", [0, 7, 10, 12, 14, 17, 29, 33, 41, 46]),
    "inter_expresantisana": ("219", [0, 7, 11, 14, 17, 20, 24, 25, 33, 38, 40, 47]),
    # To Metro San Francisco they charge what they did to La Marín.
    "inter_termas_san_francisco": ("237", [0, 12, 15, 18, 21, 33, 38, 43, 51]),
    "inter_expresantisana_san_francisco": ("219", [0, 12, 16, 19, 22, 25, 29, 30, 38, 43, 45, 52]),
    "inter_reina_quinche": ("235", [0, 8, 13, 20, 28, 31, 37, 42, 47, 51, 56, 59]),
    "inter_yaruqui": ("235", [0, 8, 13, 21, 29, 32, 38, 43, 48]),
    "inter_riococa_pifo": ("pifo", [0, 8, 13, 21, 28, 31, 38, 45]),
    "inter_puembo": ("puembo", [0, 8, 13, 21, 30, 32, 36]),
    "inter_tumbaco_collaqui": ("227", [0, 8, 13, 21, 27]),
    "inter_tumbaco_arenal": ("228", [0, 8, 13, 18]),
    "inter_tumbaco_lumbisi": ("229", [0, 8, 13, 17]),
    "inter_tumbaco_morita": ("230", [0, 8, 13, 20, 26]),
    "inter_puembo_aeropuerto": ("199 Río Coca", [0, 13, 18, 28, 34, 39, 43]),
    "inter_reina_quinche_aeropuerto": ("199 Quitumbe", [0, 24, 27, 31, 34, 39, 44, 48], {"Cumbayá": "Lumbisí"}),
    "inter_quitumbe_cumbaya_naiq": ("199 Quitumbe", [0, 24, 27, 43, 53, 58, 62, 65]),
    "inter_pichincha_quinche": ("234", [0, 5, 9, 13, 25, 29, 48, 55, 64]),
    "inter_lloa_quitumbe": ("Lloa", [0, 5, 7, 8]),
    "inter_oyacoto": ("CA1", [0, 8, 11, 19, 24]),
    "bus_llano_grande_248": ("248", [0, 2, 18]),
    "bus_san_juan_de_calderon_245": ("245", [0, 1, 16]),
    "bus_san_juan_de_calderon_247": ("247", [0, 2, 33]),
    "bus_transporsel_098": ("098", [0, 1, 22]),
    "bus_transporsel_099": ("24", [0, 1, 4, 24], {"Babilonia": "San Juan y Babilonia"}),
    "bus_transhemisfericos_207": ("61", [0, 1, 12, 17, 21, 24], {"Caspigasi": "Pululahua y Caspigasi"}),
    "bus_transhemisfericos_208": ("Panecillo", [0, 14, 18, 22, 27, 38], {"Caspigasi": "Pululahua y Caspigasi"}),
    "inter_bolivar_carapungo_quitumbe": ("SB01", [0, 5, 8, 10, 11, 15, 17, 23, 25, 28]),
    "inter_bolivar_carapungo_cumbaya": ("SB02 Carapungo", [0, 2, 4, 5, 8, 13]),
    "inter_bolivar_chillogallo_cumbaya": ("SB02 Chillogallo", [0, 6, 14, 16, 21, 22, 31]),
    "inter_bolivar_terminales": ("Terminales", [0, 3, 11, 13, 18, 19, 22, 28, 30]),
    "inter_bolivar_san_juan_nnuu": ("NNUU", [0, 5, 7, 10, 13, 17]),
    "inter_transfloresta": ("Transfloresta", [0, 7, 17]),
    "inter_sotranor_chiviqui": ("40", [0]),
    "inter_vingala_giron": ("ANT Vingala", [0, 22, 29, 47]),
    "inter_condorvall_albornoz": ("ANT Universidad Central", [0, 23, 30]),
    "inter_condorvall_fajardo": ("ANT Universidad Central", [0, 23, 30, 37]),
    "inter_condorvall_tubos": ("ANT Los Tubos", [0, 17, 21, 28, 30]),
    "inter_marco_polo_loreto": ("ANT Loreto", [0, 17, 21, 28, 34]),
    "inter_marco_polo_jatumpungo": ("ANT San Fernando", [0, 17, 21, 28, 38]),
    "inter_marco_polo_san_fernando": ("ANT San Fernando", [0, 17, 21, 28, 38]),
    "inter_marco_polo_cusubamba": ("ANT Cusubamba", [0, 6, 13, 14, 15, 24, 29, 38, 59]),
    "inter_los_chillos_quitumbe": ("ANT Quitumbe", [0, 17, 21, 22]),
    "inter_los_chillos_cotogchoa": ("ANT La Loma", [0, 7, 11, 13, 22], {"Fajardo o Cotogchoa": "Cotogchoa"}),
    "inter_los_chillos_fajardo": ("ANT La Loma", [0, 7, 11, 13, 19], {"Fajardo o Cotogchoa": "Fajardo"}),
    "inter_amaguana_tambillo": ("ANT Tambillo", [0, 17, 23, 29, 31, 32]),
    "inter_sotranor_rumihuayco": ("40", [0]),
    "inter_sotranor_arenal": ("40", [0]),
    "inter_sotranor_santa_ines": ("40", [0]),
    "inter_caraburo": ("45", [0]),
}
# Rural lines the annex says nothing about: their price stays "por confirmar".
UNLISTED = {
    "inter_cocotog", "inter_kinara_capilla", "inter_kinara_gualo",
    "inter_argelia_hospitalaria", "inter_libvalle_san_francisco",
}


def listed(name):
    """{(from, to): (cents, reduced)} as the annex gives them, both ways."""
    table, out = TABLES[name], {}
    if "like" in table:
        out.update(listed(table["like"]))
    for a, row in table.items():
        if a in ("points", "min", "like", "source", "splits"):
            continue
        for cell in row.split(", "):
            b, price = cell.rsplit(" ", 1)
            out[a, b] = out[b, a] = cents(price)
    return out


def cents(price):
    """'90/42' -> (90, 42); without the second, half: '45' -> (45, 22)"""
    full, _, half = str(price).partition("/")
    return int(full), int(half or int(full) // 2)


def matrix(name):
    """The points of a table and its two price matrices, in cents."""
    points, known = TABLES[name]["points"].split(", "), listed(name)
    least = cents(TABLES[name].get("min", 40))
    strange = {p for pair in known for p in pair} - set(points)
    if strange and "like" not in TABLES[name]:
        raise SystemExit(f"{name}: {sorted(strange)} no está entre sus puntos")
    n = len(points)
    price = lambda a, b: known.get((points[a], points[b]))
    def saved(i, j):
        if not TABLES[name].get("splits"):
            return []
        far = [price(k, j)[0] - price(k, i)[0] for k in range(i) if price(k, j) and price(k, i)]
        far += [price(i, k)[0] - price(j, k)[0] for k in range(j + 1, n) if price(i, k) and price(j, k)]
        longer = [price(a, b)[0] for a in range(i + 1) for b in range(j, n) if price(a, b)]
        return [cents(min([c, *longer])) for c in far]
    cells = [[least] * n for _ in range(n)]
    for wide in range(1, n):
        for i in range(n - wide):
            j = i + wide
            inside = [least] + [cells[a][b] for a in range(i, j + 1) for b in range(a, j + 1) if b - a < wide]
            cells[i][j] = cells[j][i] = known.get((points[i], points[j])) or max(inside + saved(i, j))
    return points, [[c[0] for c in row] for row in cells], [[c[1] for c in row] for row in cells]


def zones(starts, size):
    """[0, 2, 5], 7 -> [0, 0, 1, 1, 1, 2, 2]"""
    return [sum(s <= i for s in starts) - 1 for i in range(size)]


def way_back(out, back, zone):
    """The point of each stop of the way back: the ones of the nearest stops of
    the way out, never going back up the line."""
    n = max(zone) + 1
    near = [[min(math.hypot(b[0] - o[0], b[1] - o[1]) for o, z in zip(out, zone) if z == k) for k in range(n)] for b in back]
    best, came = [near[0][k] for k in range(n)], []
    for row in near[1:]:
        step = [min(range(k, n), key=lambda j: best[j]) for k in range(n)]
        best = [best[step[k]] + row[k] for k in range(n)]
        came.append(step)
    at = min(range(n), key=lambda k: best[k])
    path = [at]
    for step in reversed(came):
        at = step[at]
        path.append(at)
    return path[::-1]


def sections(line, stops):
    table, starts, *names = LINES[line["id"]]
    own = TABLES[table].get("source")
    points, full, half = matrix(table)
    n = len(starts)  # a shorter line of the same table
    if starts != sorted(set(starts)) or starts[0] != 0 or n > len(points) or starts[-1] >= len(line["stopIds"]):
        raise SystemExit(f"{line['id']}: sus puntos no caben en sus paradas")
    zone = zones(starts, len(line["stopIds"]))
    out = {
        "validFrom": own.get("from", FROM) if own else FROM, "source": own["url"] if own else SOURCE["url"], "sourceName": own["name"] if own else ANNEX,
        "points": [(names[0] if names else {}).get(p, p) for p in points[:n]],
        "stops": zone,
    }
    if "returnStopIds" in line:
        place = {k: [(stops[s]["lat"], stops[s]["lng"]) for s in line[k]] for k in ("stopIds", "returnStopIds")}
        out["returnStops"] = way_back(place["stopIds"], place["returnStopIds"], zone)
    out["full"] = [[c / 100 for c in row[:n]] for row in full[:n]]
    out["reduced"] = [[c / 100 for c in row[:n]] for row in half[:n]]
    return out


def main(write):
    d = json.loads(DATA.read_text(encoding="utf-8"))
    stops, lines = {s["id"]: s for s in d["stops"]}, {l["id"]: l for l in d["lines"]}
    lost = (LINES.keys() | UNLISTED) - lines.keys()
    if lost:
        raise SystemExit(f"ya no están en la red: {sorted(lost)}")
    new = [l["id"] for l in d["lines"] if l["mode"] == "interparroquial" and l["id"] not in LINES.keys() | UNLISTED]
    if new:
        raise SystemExit(f"busca su precio en el anexo: {new}")
    for l in d["lines"]:
        l.pop("sections", None)
        if l["id"] not in LINES:
            continue
        l["sections"] = s = sections(l, stops)
        top = max(map(max, s["full"]))
        print(f"{l['id']}: {min(map(min, s['full'])):.2f} a {top:.2f}")
        for way, ids in (("stops", l["stopIds"]), ("returnStops", l.get("returnStopIds", []))):
            if len(s["points"]) > 1 and ids:
                first = [f"{s['points'][z]}: {stops[ids[s[way].index(z)]]['name']}" for z in dict.fromkeys(s[way])]
                print("   ", "→" if way == "stops" else "←", " | ".join(first))
    sources = d["meta"]["sources"]
    for s in (SOURCE, {k: ANT[k] for k in ("name", "url", "accessed")}):
        if s["url"] not in {x["url"] for x in sources}:
            sources.append(s)
    if write:
        DATA.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main("--write" in sys.argv)
