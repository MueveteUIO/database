"""What the operating contract of each company says of its routes.

The city signs a contract with every bus company, and its annexes 2-1 and 2-2
give each route street by street, with its hours, its interval, its fleet and
the length of the round trip. The Secretaría de Movilidad published them all
again on 21 October 2025 ([FOLDERS]), and on 1 January 2027 the city gave the
contracts one more year.

[ROUTES] has the ones nobody had mapped: by_street.py drives their lists of
streets, and [check] compares the length with the contract's. [HOURS] has the
hours, for these and for the lines that OpenStreetMap draws.

Peak is from 6:00 to 9:00 and from 16:30 to 19:30 on weekdays; for a weekend the
app keeps one interval, the longer of the two the sheet gives.

The sheets are scans. What a machine read was set against annex 2-1, which
repeats the same hours, and where the two did not agree, against the page itself.
"""

import functools

FOLDERS = "https://movilidad.quito.gob.ec/contratos-operacionales/"


def way(text):
    """Streets in order. "@-0.1,-78.4" is a point."""
    return [tuple(map(float, x[1:].split(","))) if x[0] == "@" else x for x in map(str.strip, text.split(">"))]


def rural(id, code, company, operator, badge, sign, km, go, back, kmh=20):
    return dict(id=id, code=code, company=company, operator=operator, badge=badge, sign=sign, km=km,
                streets=(way(go), way(back)), kmh=kmh, kind="announced")


def urban(company, code, sign, km, go, back):
    return dict(company=company, code=code, badge=f"{company} {code}", sign=sign, km=km, streets=(way(go), way(back)), kind="urban")


CALDERON = "Compañías Calderón, Semgyllfor y San Juan de Calderón"
NORTH = "Operadoras del norte: Semgyllfor, Transporsel, Guadalajara, Flota Pichincha, San Juan, Llano Grande, Calderón y Kinara"
LIBERTADORES = "Compañía Libertadores del Valle"

ROUTES = [
    # ---------------------------------------------------- Calderón, Carapungo
    rural("inter_calderon_la_cruz", "233", "Calderón", "Compañía Calderón", "Calderón La Cruz", "La Cruz – Zabala – Río Coca", 42.0,
          "Francisco Albornoz y León > Francisco Albornoz > Agustín Guerrero > Amelia Uriguen > De los Ruiseñores > De los Arrieros"
          " > Atahualpa > Cacha > Carapungo > Lizardo Becerra > José Becerra > Panamericana Norte > Av. Galo Plaza Lasso"
          " > Av. 6 de Diciembre > Av. El Inca > De las Gardenias > De las Palmeras > @-0.16200,-78.47080",
          "@-0.16200,-78.47080 > De las Palmeras > De las Gardenias > Av. El Inca > Av. 6 de Diciembre > Av. Galo Plaza Lasso"
          " > Panamericana Norte > Carapungo > 9 de Agosto > Atahualpa > De los Arrieros > De los Ruiseñores > Amelia Uriguen"
          " > Agustín Guerrero > Francisco Albornoz > Francisco Albornoz y León", 22),
    rural("inter_bolivar_el_comun_nnuu", "PC-02", "Calderón", CALDERON, "Calderón El Común", "El Común – Simón Bolívar – Naciones Unidas", 37.52,
          "Ecuador y Simón Bolívar > Av. Simón Bolívar > De las Palmeras > Las Hiedras > Av. Río Coca > Av. 6 de Diciembre"
          " > Av. Naciones Unidas > Núñez de Vela y Naciones Unidas",
          "Núñez de Vela y Naciones Unidas > Av. Naciones Unidas > Av. 6 de Diciembre > Av. Río Coca > Las Hiedras > De las Palmeras"
          " > Av. Simón Bolívar > Ecuador y Simón Bolívar", 27),
    rural("inter_calderon_bicentenario", "PC-03", "Calderón", CALDERON, "Calderón San Juan Loma", "Ciudad Bicentenario – Carapungo – San Juan Loma", 37.52,
          "@-0.06620,-78.45300 > Tajamar > Av. Simón Bolívar > De los Eucaliptos > De las Viñas > Eloy Alfaro > De los Olmos"
          " > De los Geranios > De los Fundadores > Cacha > Vicente Rocafuerte > Derby > Giovanni Calles > Quitus > Carapungo"
          " > María Duchicela > 9 de Agosto > Carapungo > Calixto Muzo > Clemente Pulupa > Vicente Simbaña > Julio Jaramillo Laurido"
          " > Segundo Cueva Celi > Salvador Bustamante Celi > @-0.13148,-78.41023",
          "@-0.13148,-78.41023 > Salvador Bustamante Celi > Segundo Cueva Celi > Julio Jaramillo Laurido"
          " > Vicente Simbaña > Clemente Pulupa > Calixto Muzo > Carapungo > 9 de Agosto > Quitus > Giovanni Calles > Derby"
          " > Vicente Rocafuerte > Cacha > De los Fundadores > De los Geranios > Cataluña > Carlos Mantilla > De los Olmos"
          " > Eloy Alfaro > De las Viñas > De los Eucaliptos > Av. Simón Bolívar > Tajamar > @-0.06620,-78.45300"),
    rural("inter_calderon_el_cisne", "PC-04", "Calderón", CALDERON, "Calderón El Cisne", "El Cisne – Calderón", 16.24,
          "@-0.06410,-78.41660 > Pío XII > Santander > Agustín Guerrero > Francisco Albornoz > Efraín Puebla > Giovanni Calles"
          " > Ricardo Calderón > María Godoy > Cacha > Carapungo > María Duchicela > 9 de Agosto > 9 de Agosto y Cacha",
          "9 de Agosto y Cacha > Cacha > María Godoy > Ricardo Calderón > Giovanni Calles > Efraín Puebla > Francisco Albornoz"
          " > Agustín Guerrero > Santander > Pío XII > @-0.06410,-78.41660", 18),
    rural("inter_calderon_san_juan_loma", "PC-06", "Calderón", CALDERON, "Calderón Llano Grande", "San Juan Loma – Llano Grande – Carapungo", 20.8,
          "Julio Jaramillo y Segundo Cueva > Julio Jaramillo > Vicente Simbaña > Clemente Pulupa > Calixto Muzo > Mama Ocllo"
          " > Túpac Yupanqui > Carapungo > García Moreno > Panamericana Norte > Luis Vaccari > Río Cayambe > Jaime Roldós"
          " > Francisco Robles > Leonidas Plaza > Leonidas Plaza y Francisco Robles",
          "Leonidas Plaza y Francisco Robles > Francisco Robles > Jaime Roldós > Río Cayambe > Luis Vaccari > Panamericana Norte"
          " > García Moreno > Carapungo > Túpac Yupanqui > Mama Ocllo > Calixto Muzo > Clemente Pulupa > Vicente Simbaña"
          " > Julio Jaramillo > Segundo Cueva > Julio Jaramillo y Segundo Cueva", 18),
    rural("inter_guadalajara_pomasqui", "CA-2", "Guadalajara", "Compañía Guadalajara", "Guadalajara Pomasqui", "Pomasqui – Carapungo", 19.55,
          "Marieta de Veintimilla y 9 de Octubre > Marieta de Veintimilla > Tadeo Benítez > Santa Teresa > Marieta de Veintimilla"
          " > Av. Simón Bolívar > Tajamar > Eloy Alfaro > Gustavo Molina > De los Olmos > Carlos Mantilla > Giovanni Calles"
          " > El Arenal > Panamericana Norte > Panamericana Norte y Luis Vaccari",
          "Panamericana Norte y Luis Vaccari > Luis Vaccari > Giovanni Calles > Carlos Mantilla > De los Olmos > Gustavo Molina"
          " > Eloy Alfaro > Tajamar > Av. Simón Bolívar > Marieta de Veintimilla > Santa Teresa > 9 de Octubre"
          " > Marieta de Veintimilla y 9 de Octubre"),
    rural("inter_guadalajara_la_bota", "CA-5", "Guadalajara", "Compañía Guadalajara", "Guadalajara La Bota", "Luz y Vida – Carapungo – La Bota", 21.0,
          "Juan Pablo Berrazueta y Juan de Salinas > Juan de Salinas > María Monge > Domingo Segura > María Josefa Riofrío"
          " > Eloy Alfaro > De las Viñas > De las Nueces > De los Ceibos > Valencia > Alejandría > N17 > Asturias > Galo Plaza Lasso"
          " > Jaime Roldós > Río Cayambe > Neptalí Godoy > Giovanni Calles > El Arenal > Panamericana Norte > Av. Simón Bolívar"
          " > N69H > Julio Ramos > Wladimir Lenin > Luis Gómez > La Bota > La Bota y Nicolás Pico",
          "La Bota y Nicolás Pico > La Bota > Luis Gómez > Wladimir Lenin > Julio Ramos > N69J > Panamericana Norte > Luis Vaccari"
          " > Río Amazonas > Neptalí Godoy > Río Cayambe > Jaime Roldós > Galo Plaza Lasso > Asturias > N17 > Alejandría > Valencia"
          " > De los Ceibos > De las Nueces > De las Viñas > Eloy Alfaro > María Josefa Riofrío > Domingo Segura > María Monge"
          " > Juan de Salinas > Juan Francisco Villalobos > Manuel Rodríguez de Quiroga > Juan Pablo Berrazueta"
          " > Juan Pablo Berrazueta y Juan de Salinas", 18),
    rural("inter_transsirena_babilonia", "CA-6", "Transsirena", "Compañía Transsirena Express", "Transsirena Babilonia", "Babilonia – San Juan – Carapungo", None,
          "Jesús del Gran Poder y Seúl > Jesús del Gran Poder > Alfonso Luis Herrera > Miguel Medina > Buenos Aires > Roma"
          " > Antonio José de Sucre > El Arenal > San Marino > Pío XII > Fidel Martínez > Amelia Uriguen > Francisco Albornoz"
          " > Leonidas Puebla > Giovanni Calles > Luis Vaccari > Panamericana Norte > Panamericana Norte y Simón Bolívar",
          "Panamericana Norte y Simón Bolívar > Panamericana Norte > Luis Vaccari > Giovanni Calles > Leonidas Puebla"
          " > Francisco Albornoz > Amelia Uriguen > Fidel Martínez > Pío XII > San Marino > El Arenal > N9 > Antonio José de Sucre"
          " > Roma > Buenos Aires > Miguel Medina > Alfonso Luis Herrera > Jesús del Gran Poder > Jesús del Gran Poder y Seúl", 18),
    rural("inter_transsirena_marianitas", "CA-7", "Transsirena", "Compañía Transsirena Express", "Transsirena Marianitas", "Bonanza – Marianitas – Carapungo", None,
          "Oklahoma y California > California > Nebrasca > Landázuri > Libertadores > Santa Mariana de Jesús > Bonanza"
          " > José Guarderas > Carapungo > María Duchicela > 9 de Agosto > Cacha > Giovanni Calles > Efraín Armas"
          " > Virgen de Monserrat > Vicente Rocafuerte > De los Fundadores > Cataluña > De los Geranios > De los Ceibos > Valencia"
          " > Alejandría > N17 > Asturias > Galo Plaza Lasso > Jaime Roldós > Los Eucaliptos > El Arenal > Panamericana Norte"
          " > Panamericana Norte y Luis Vaccari",
          "Panamericana Norte y Luis Vaccari > Luis Vaccari > Río Amazonas > Neptalí Godoy > Río Cayambe > Jaime Roldós"
          " > Galo Plaza Lasso > Asturias > N17 > Alejandría > Valencia > De los Ceibos > De los Geranios > Cataluña"
          " > De los Fundadores > Vicente Rocafuerte > Virgen de Monserrat > Efraín Armas > Giovanni Calles > Cacha > Carapungo"
          " > José Guarderas > Bonanza > Santa Mariana de Jesús > Nebrasca > Indiana > Oklahoma > Oklahoma y California", 18),
    rural("inter_transsirena_bonanza", "CA-8", "Transsirena", "Compañía Transsirena Express", "Transsirena Bonanza", "Bonanza – Calderón – Carapungo", 23.88,
          "Nebrasca y Landázuri > Nebrasca > Ezequiel Landázuri > Carapungo > Panamericana Norte > José Miguel Guarderas > Carapungo"
          " > María Duchicela > 9 de Agosto > Carapungo > García Moreno > Panamericana Norte > Luis Vaccari > Río Cayambe"
          " > Jaime Roldós Aguilera > Francisco Robles > Leonidas Plaza > Leonidas Plaza y Francisco Robles",
          "Leonidas Plaza y Francisco Robles > Francisco Robles > Jaime Roldós Aguilera > Río Cayambe > Luis Vaccari"
          " > Panamericana Norte > García Moreno > Carapungo > Túpac Yupanqui > Mama Ocllo > Calixto Muzo > Carapungo"
          " > 9 de Agosto > Lizardo Becerra > José Becerra > Panamericana Norte > Carapungo > María Duchicela > 9 de Agosto"
          " > Carapungo > Ezequiel Landázuri > Nebrasca > Michigan > Oklahoma > California > Nebrasca > Nebrasca y Landázuri", 18),
    rural("inter_carcelen_aeropuerto", "200", "Carcelén Aeropuerto", NORTH, "Aeropuerto por Collas", "Terminal Carcelén – Ruta Collas – Aeropuerto", 56.77,
          "@-0.09980,-78.46990 > Av. Eloy Alfaro > N74C > Av. Galo Plaza Lasso > Panamericana Norte > Vía Collas > Av. Alpachaca > @-0.1240,-78.3600",
          "@-0.1240,-78.3600 > Av. Alpachaca > Vía Collas > Panamericana Norte > Av. Eloy Alfaro > @-0.09980,-78.46990", 38),
    # ------------------------------------------------------- Mitad del Mundo
    rural("inter_transhemisfericos_carapungo", "208C", "Transhemisféricos", "Compañía Transhemisféricos", "Transhemisféricos Carapungo",
          "4 de Abril – Mitad del Mundo – Carapungo", 34.02,
          "@0.00840,-78.45370 > Rumi > Moraspungo > Pululahua > Pucará > Museo Solar > Daniel Cevallos > Equinoccial > Av. Córdova Galarza"
          " > Av. Manco Inga > Av. Simón Bolívar > Av. Simón Bolívar y Panamericana Norte",
          "Av. Simón Bolívar y Panamericana Norte > Av. Simón Bolívar > Av. Manco Inga > 13 de Junio > Equinoccial"
          " > De los Hemisferios > Misión Geodésica Francesa > Pucará > Pululahua > Moraspungo > Rumi > @0.00840,-78.45370", 27),
    rural("inter_transhemisfericos_rumicucho", "208R", "Transhemisféricos", "Compañía Transhemisféricos", "Transhemisféricos Rumicucho",
          "Rumicucho – San Antonio – San José de Pomasqui", 25.3,
          "@0.00310,-78.43750 > Catequilla > Lulumbamba > Av. Equinoccial > Chaguar > Beatriz Coquilango > Av. Simón Bolívar"
          " > Nia > Marieta de Veintimilla > Santa Teresa > 24 de Mayo > Marieta de Veintimilla > Av. Manuel Córdova Galarza"
          " > San José > Guillermo Valdivieso > 27 de Julio > 27 de Julio y 27 de Febrero",
          "27 de Julio y 27 de Febrero > 27 de Julio > Guillermo Valdivieso > San José > Av. Manuel Córdova Galarza"
          " > Marieta de Veintimilla > Tadeo Benítez > Santa Teresa > Marieta de Veintimilla > Nia > Av. Simón Bolívar"
          " > Beatriz Coquilango > Chaguar > Av. Equinoccial > Lulumbamba > Catequilla > @0.00310,-78.43750"),
    # ---------------------------------------------------------- Simón Bolívar
    rural("inter_bolivar_eternit_granados", "EQ-1", "Simón Bolívar", "Urbanquito y Asometrovip", "Simón Bolívar Eternit",
          "Eternit – Simón Bolívar – Granados", 74.96,
          "Av. Pedro Vicente Maldonado y S60 > S60 > S62D > Av. Simón Bolívar > Av. de los Granados > Av. de los Granados y Hiedras",
          "Av. de los Granados y Hiedras > Av. de los Granados > Av. Simón Bolívar > S62D > S60 > Av. Pedro Vicente Maldonado y S60", 32),
    # ------------------------------------------------------------- Tumbaco
    rural("inter_quinche_cusubamba", "221", "Reina del Quinche", "Compañía Reina del Quinche", "Reina del Quinche Cusubamba",
          "El Quinche – Cusubamba", None,
          "Tulcán y Pichincha > Tulcán > Cayambe > E35 > @-0.05105,-78.28562", "@-0.05105,-78.28562 > E35 > Quito > Tulcán > Tulcán y Pichincha", 27),
    rural("inter_yaruqui_oyambarillo", "231-B", "Yaruquí", "Compañía Yaruquí", "Yaruquí Oyambarillo", "Yaruquí – Tababela – Oyambarillo", 16.6,
          "Eloy Alfaro y Amazonas > Eloy Alfaro > E35 > Quito > Carlos Garzón > Nicolás Baquero > 24 de Septiembre > Alpachaca > E35"
          " > San Pablo > San Pablo y Vía Férrea",
          "San Pablo y Vía Férrea > Vía Férrea > E35 > Vicente Rocafuerte > Antonio Sucre > Eloy Alfaro > Eloy Alfaro y Amazonas"),
    rural("inter_tumbaco_comuna_central", "CT-05", "Tumbaco", "Compañía Tumbaco", "Tumbaco Comuna Central", "Comuna Central – Tumbaco", 4.0,
          "@-0.22910,-78.40910 > De los Guacamayos > De los Risueñores > Gaspar de Carvajal > S4B > Juan Montalvo > Juan Montalvo y Oswaldo Guayasamín",
          "Juan Montalvo y Oswaldo Guayasamín > Oswaldo Guayasamín > Gaspar de Carvajal > De los Risueñores > De los Guacamayos > @-0.22910,-78.40910"),
    rural("inter_tumbaco_plazapamba", "CT-06", "Tumbaco", "Compañía Tumbaco", "Tumbaco Plazapamba", "Plazapamba – Tumbaco", 11.0,
          "@-0.23133,-78.38209 > Víctor Naranjo Fiallo > Leopoldo Benítez Vinueza > Miguel Ángel Asturias > De las Moras"
          " > De los Cafetos > Antonia León > E8D > Escalón Tumbaco > Av. Oswaldo Guayasamín > Guayaquil > Guayaquil y Gonzalo Pizarro",
          "Guayaquil y Gonzalo Pizarro > Gonzalo Pizarro > Av. Oswaldo Guayasamín > Escalón Tumbaco > E8D > Antonia León > De los Cafetos"
          " > De las Moras > Miguel Ángel Asturias > Leopoldo Benítez Vinueza > Víctor Naranjo Fiallo > @-0.23133,-78.38209"),
    rural("inter_tumbaco_tola_chica", "CT-07", "Tumbaco", "Compañía Tumbaco", "Tumbaco Tola Chica", "Chuspiyacu – Tola Chica 3", 14.85,
          "@-0.26384,-78.37505 > E16C > Universitaria > @-0.21977,-78.37380",
          "@-0.21977,-78.37380 > Universitaria > E16C > @-0.26384,-78.37505"),
    # --------------------------------------------------------- Los Chillos
    rural("inter_libvalle_magdalena", "243", "Libertadores del Valle", LIBERTADORES, "Libertadores La Magdalena",
          "Los Cuarteles – Conocoto – Puengasí – La Magdalena", 37.27,
          "@-0.34812,-78.48077 > Jacinto Jijón y Caamaño > Av. Huancavilca > Panzaleo > Chillo Jijón > San Pedro de Taboada"
          " > Gribaldo Miño > Av. Ilaló > García Moreno > Av. Ponce Enríquez > Juan Bautista Aguirre > Bartolomé Alves > Alpahuasi"
          " > Av. Napo > El Corazón > Av. Rodrigo de Chávez > Jacinto Collahuazo > Jacinto Collahuazo y Gatazo",
          "Jacinto Collahuazo y Gatazo > Gatazo > Epiclachima > Av. Rodrigo de Chávez > El Corazón > Av. Napo > Alpahuasi > Bartolomé Alves"
          " > Juan Bautista Aguirre > Av. Ponce Enríquez > García Moreno > Av. Ilaló > Gribaldo Miño > San Pedro de Taboada > Chillo Jijón"
          " > Panzaleo > Av. Huancavilca > Jacinto Jijón y Caamaño > @-0.34812,-78.48077"),
    rural("inter_libvalle_san_miguel", "244", "Libertadores del Valle", LIBERTADORES, "Libertadores San Miguel",
          "San Miguel – Conocoto – La Armenia – La Marín", 38.31,
          "Isidro Ayora y Manuel Ascázubi > Isidro Ayora > Lino María Flor > José María Urbina > Isidro Ayora > Abdón Calderón Garaycoa"
          " > Manuel Castro Reyes > Gabriel García Moreno > Manuel Polit Lasso > Av. Lola Quintana > Alfredo Gangotena > Charles Darwin"
          " > Ismael Solís > Alfredo Luna Tobar > Benjamín Carrión > Pedro Ávila > Sebastián de Benalcázar > Nela Martínez"
          " > Autopista General Rumiñahui > Av. Pichincha > @-0.22934,-78.50662",
          "@-0.22934,-78.50662 > Av. Pichincha > Autopista General Rumiñahui > Nela Martínez > Sebastián de Benalcázar > Pedro Ávila"
          " > Benjamín Carrión > Alfredo Luna Tobar > Ismael Solís > Charles Darwin > Alfredo Gangotena > Av. Lola Quintana > N2B"
          " > Gabriel García Moreno > Temístocles Terán > Abdón Calderón Garaycoa > Isidro Ayora > José María Urbina > Lino María Flor"
          " > Isidro Ayora > Isidro Ayora y Manuel Ascázubi"),
    rural("inter_libvalle_cataguango", "246", "Libertadores del Valle", LIBERTADORES, "Libertadores Cataguango",
          "Amaguaña – San Carlos – Cataguango", 15.39,
          "Fermín Castillo y Sincholagua > Sincholagua > Antonio José de Sucre > Olmedo > Manuel Durini > Antonio Bucheli > Antonio Iglesias"
          " > Huancavilca > 5 de Junio > César Aguirre > De los Libertadores > Cataguango > @-0.36190,-78.51200",
          "@-0.36190,-78.51200 > Cataguango > De los Libertadores"
          " > César Aguirre > 5 de Junio > Huancavilca > Iberia > García Moreno > Cristóbal Colón > Fermín Castillo y Sincholagua"),
    # --------------------------------------------------------------- urbanas
    urban("Vencedores de Pichincha", "003", "La Colmena – Universidad Central", 14.6,
          "Letamendi y Río Mindo > Letamendi > Jaramijó > Cayetano Cestaris > Francisco Farfán > La Ermita > Abdón Calderón > Imbabura"
          " > Ambato > Venezuela > Bolívar > Flores > Olmedo > Venezuela > Manabí > Vargas > Av. América > Marchena > Ulloa > Mercadillo"
          " > Av. América > Av. América y Mercadillo",
          "Av. América y Mercadillo > Av. América > Av. Universitaria > Alaska > Portoviejo > Cumandá > Asunción > Venezuela"
          " > Julio Matovelle > Benalcázar > Rocafuerte > Cumandá > Av. 24 de Mayo > Av. Mariscal Sucre > Cayetano Cestaris > Jaramijó"
          " > Letamendi > Letamendi y Río Mindo"),
    urban("Monserrat", "031A", "Colinas de Morán – Mastodontes – Naciones Unidas", 35.43,
          "Virgen de Monserrat y Vicente Rocafuerte > Vicente Rocafuerte > Carlos Mantilla > De las Viñas > De los Eucaliptos > E14 > N88"
          " > E11 > N86 > Roldós Aguilera > Isidro Ayora > Clemente Yerovi > Av. Diego de Vásquez > Av. Galo Plaza Lasso > Av. 10 de Agosto"
          " > Av. Naciones Unidas > Av. Naciones Unidas y República de El Salvador",
          "Av. Naciones Unidas y República de El Salvador > Iñaquito > Londres > Av. 10 de Agosto > Av. Galo Plaza Lasso"
          " > Av. Diego de Vásquez > Clemente Yerovi > Isidro Ayora > Roldós Aguilera > N86 > E11 > N88 > E14 > De los Eucaliptos"
          " > De las Viñas > Carlos Mantilla > Vicente Rocafuerte > Virgen de Monserrat y Vicente Rocafuerte"),
    urban("Águila Dorada", "071", "Velasco – Asamblea", 33.7,
          "@-0.10190,-78.51283 > N74 > Yanacona > Procel > Cárdenas > Av. Mariscal Sucre > Rumiurco > Nogales > Loyola > 25 de Mayo > N63C > Freile"
          " > Heredia > Av. de la Prensa > Av. del Maestro > Av. Real Audiencia > Yépez > Av. Galo Plaza Lasso > Av. Amazonas > Av. Patria"
          " > Av. 6 de Diciembre > Juan Montalvo > Juan Montalvo y Av. 6 de Diciembre",
          "Juan Montalvo y Av. 6 de Diciembre > Av. 12 de Octubre > Av. Patria > Juan León Mera > Av. Orellana > Av. Amazonas"
          " > Av. Galo Plaza Lasso > Yépez > Av. Real Audiencia > Av. del Maestro > Av. de la Prensa > Chiriboga > 25 de Mayo > Nogales"
          " > Rumiurco > Av. Mariscal Sucre > Cárdenas > Procel > Yanacona > N74 > @-0.10190,-78.51283"),
    urban("Reino de Quito", "095", "Cocotog – Simón Bolívar – Río Coca", 19.54,
          "N7A y E6 > N7A > García Moreno > 17 de Septiembre > De los Ruiseñores > Av. Simón Bolívar > De las Palmeras > @-0.16200,-78.47080",
          "@-0.16200,-78.47080 > De las Palmeras > Av. Simón Bolívar > De los Ruiseñores > 17 de Septiembre > García Moreno > N7A > N7A y E6"),
    urban("6 de Diciembre", "157", "Caupicho – El Troje – La Marín", 40.88,
          "S51B y E3F > E3F > S51D > E4D > Leonidas Dubles > S54 > E6A > S57C > E8A > E8B > E8F > E8G > Bernardo Insuasti > E12 > La Cocha"
          " > E11 > S49 > E10 > S41C > E10M > S39D > Av. Simón Bolívar > Autopista General Rumiñahui > Av. Pichincha > @-0.22300,-78.50900",
          "@-0.22300,-78.50900 > Av. Pichincha > Autopista General Rumiñahui > Av. Simón Bolívar > S39D > E10M > S41C > E10 > S49 > E11"
          " > La Cocha > E12 > Bernardo Insuasti > E8G > E8F > E8B > E8A > S57C > S54 > Leonidas Dubles > E4D > S51B > S51B y E3F"),
]

# Line -> weekday | Saturday | Sunday and holidays: first and last departure and
# the minutes between buses, peak/rest. "-" is a day without service.
HOURS = {
    "bus_061_ejido_carcelen": "5:30-21:30 5/7 | 5:50-21:00 10/12 | 6:00-20:00 12/12",
    "bus_144_guamani_marin": "4:50-21:00 10/12 | 4:50-21:00 10/12 | 6:00-20:00 15/15",
    "bus_21_de_julio_109": "6:06-21:06 11/12 | 6:07-19:20 14/15 | 6:39-18:33 18/20",
    "bus_21_de_julio_109a": "5:57-22:25 6/8 | 5:57-21:00 6/8 | 5:57-20:30 7/7",
    "bus_21_de_julio_109b": "5:17-22:30 7/8 | 5:55-21:00 7/8 | 6:00-21:00 8/8",
    "bus_6_de_diciembre_014": "4:55-20:22 7/8 | 5:10-20:12 9/10 | 5:30-19:52 11/12",
    "bus_6_de_diciembre_157": "4:55-20:33 5/9 | 5:10-20:13 8/10 | 5:30-19:58 9/10",
    "bus_7_de_mayo_033": "4:50-21:00 10/12 | 4:50-21:00 10/12 | 6:00-20:00 15/15",
    "bus_aguila_dorada_071": "5:30-21:10 6/8 | 6:00-20:30 8/11 | 6:20-19:30 12/14",
    "bus_aguila_dorada_153": "5:00-20:50 12/9 | 5:30-20:40 10/7 | 6:00-20:10 8/8",
    "bus_alborada_comite_marin": "5:00-22:00 7/7 | 5:00-21:00 8/8 | 5:40-21:00 10/10",
    "bus_bellavista_002": "5:15-21:30 4/4 | 5:30-21:00 7/7 | 5:45-20:45 7/7",
    "bus_catar_062": "5:40-21:30 8/10 | 6:30-20:00 13/15 | 7:00-19:00 20/20",
    "bus_catar_064": "5:30-21:15 8/10 | 6:00-20:20 10/12 | 6:30-19:30 12/12",
    "bus_catar_130": "5:55-20:30 10/12 | 6:45-19:00 16/18 | 7:00-18:00 25/25",
    "bus_catar_carcelen_marin": "5:30-21:30 7/10 | 5:45-20:30 10/10 | 6:00-20:00 12/12",
    "bus_colectrans_134": "5:10-21:15 6/8 | 6:00-19:00 10/10 | 6:00-18:00 10/10",
    "bus_compania_quito_056": "4:50-21:30 5/5 | 4:50-21:20 5/5 | 5:00-20:30 5/5",
    "bus_condor_mirador_155": "5:50-20:15 9/10 | 6:30-19:15 12/12 | 7:30-18:00 15/15",
    "bus_disutran_032": "5:10-21:00 11/12 | 5:30-21:00 12/12 | 5:55-20:10 12/12",
    "bus_disutran_034": "5:00-21:00 8/9 | 5:00-21:00 9/9 | 5:45-20:10 10/10",
    "bus_guadalajara_pueblo_blanco": "5:00-22:45 6/8 | 5:00-22:45 8/8 | 5:30-21:45 8/8",
    "bus_juan_pablo_ii_038": "5:15-19:00 12/12 | 5:15-19:00 12/12 | 6:00-18:00 15/15",
    "bus_juan_pablo_ii_121": "5:55-19:00 10/12 | 5:55-19:00 12/12 | 6:00-18:00 15/15",
    "bus_juan_pablo_ii_126": "5:00-19:30 12/14 | 5:00-19:30 12/14 | 6:00-18:30 15/15",
    "bus_latina_068": "5:00-22:00 5/8 | 5:00-22:00 5/8 | 6:00-18:00 8/8",
    "bus_llano_grande_248": "5:30-20:00 12/15 | 5:30-18:50 15/15 | 6:00-18:50 18/18",
    "bus_lujoturissa_075": "4:59-22:00 10/16 | 4:59-22:00 10/16 | 6:10-21:00 20/20",
    "bus_lujoturissa_076": "4:54-22:00 10/16 | 4:54-20:45 10/16 | 6:10-20:00 20/20",
    "bus_mariscal_sucre_084": "5:00-21:20 7/8 | 5:10-21:00 10/12 | 5:50-19:45 12/14",
    "bus_mariscal_sucre_085": "5:40-20:30 8/10 | 6:00-19:00 10/12 | 6:00-19:00 10/12",
    "bus_metrotrans_140": "4:45-22:30 7/10 | 4:45-22:30 7/10 | 5:30-21:00 7/7",
    "bus_metrotrans_141": "4:30-22:30 7/10 | 4:30-22:30 7/10 | 5:15-21:15 7/7",
    "bus_monserrat_031": "5:00-18:30 10/12 | 5:00-18:00 12/14 | 5:30-18:00 15/15",
    "bus_monserrat_031a": "5:20-18:30 11/12 | 5:30-18:00 18/20 | 5:45-18:00 25/25",
    "bus_nacional_025": "5:50-20:00 6/8 | 6:40-19:00 11/11 | 7:00-18:00 11/11",
    "bus_paquisha_074": "5:55-18:15 8/10 | 6:30-18:15 15/15 | -",
    "bus_paquisha_106": "5:30-18:15 10/10 | 6:00-17:00 15/15 | -",
    "bus_quiteno_libre_118": "5:00-20:30 12/12 | 5:45-19:00 13/13 | 5:45-18:00 13/13",
    "bus_quiteno_libre_119": "5:25-20:00 17/17 | 6:00-19:00 15/15 | 6:00-18:00 15/15",
    "bus_quitumbe_008": "5:20-21:20 10/12 | 5:55-20:30 12/15 | 6:30-19:30 13/15",
    "bus_quitumbe_050": "4:52-21:20 8/10 | 5:20-20:30 8/10 | 6:00-19:20 10/12",
    "bus_quitumbe_115": "4:52-21:20 8/10 | 5:20-21:00 10/12 | 6:00-19:45 12/14",
    "bus_rapitrans_154": "4:50-21:00 8/10 | 4:50-21:00 8/10 | 4:50-20:00 8/8",
    "bus_reino_de_quito_093": "5:43-20:10 13/14 | 6:00-19:10 16/16 | 6:00-18:10 20/20",
    "bus_reino_de_quito_095": "5:40-20:05 11/12 | 5:50-19:05 14/14 | 6:00-18:05 17/17",
    "bus_reino_de_quito_096": "5:43-21:00 10/11 | 6:00-19:00 15/15 | 6:00-18:00 23/23",
    "bus_san_carlos_051": "5:15-19:00 10/10 | 5:15-19:00 10/10 | 5:30-18:00 14/14",
    "bus_san_carlos_053": "5:20-20:30 10/10 | 6:00-19:45 10/10 | 6:00-19:00 12/12",
    "bus_san_carlos_088": "5:02-20:30 8/8 | 5:00-20:30 8/8 | 5:00-19:30 10/10",
    "bus_san_carlos_089": "5:01-19:00 8/10 | 5:00-19:00 8/10 | 5:00-18:00 10/10",
    "bus_san_cristobal_018": "4:50-19:00 6/7 | 4:50-19:00 8/8 | 5:00-18:20 10/10",
    "bus_san_cristobal_029": "4:50-19:00 6/7 | 4:50-19:00 8/8 | 5:10-18:20 10/10",
    "bus_san_francisco_de_chillogallo_027": "5:30-20:00 9/12 | 5:30-20:00 9/12 | 7:00-18:30 15/15",
    "bus_san_juan_de_calderon_245": "5:15-20:00 7/10 | 5:15-19:30 9/10 | 6:00-19:00 9/10",
    "bus_semgyllfor_069": "5:00-21:30 12/15 | 5:40-20:30 15/15 | 6:00-20:00 18/18",
    "bus_setramas_059": "5:20-21:40 10/10 | 5:20-20:40 15/15 | 6:00-19:00 20/20",
    "bus_transalfa_132": "5:28-22:20 6/8 | 5:40-21:30 8/8 | 5:40-20:40 10/10",
    "bus_transhemisfericos_066": "6:15-20:15 10/15 | 7:00-19:30 20/20 | -",
    "bus_transhemisfericos_207": "5:05-21:30 6/8 | 5:30-21:00 6/8 | 5:30-20:30 8/8",
    "bus_transhemisfericos_208": "5:20-20:30 18/20 | 5:20-20:15 18/20 | 5:40-20:15 18/20",
    "bus_transheroica_044": "4:25-21:00 12/18 | 4:25-21:00 10/16 | 4:53-20:30 14/14",
    "bus_transheroica_044a": "4:32-21:00 12/12 | 4:32-21:00 12/12 | 4:46-20:30 12/12",
    "bus_transheroica_049": "4:21-22:00 8/10 | 4:21-22:00 8/10 | 4:50-19:00 10/10",
    "bus_transheroica_146": "4:23-21:00 10/12 | 4:23-21:00 10/12 | 4:48-21:00 12/12",
    "bus_translatinos_135": "4:40-22:30 4/7 | 5:20-21:30 5/8 | 5:20-20:30 7/7",
    "bus_transmetropoli_082": "5:40-20:40 8/12 | 5:50-19:50 9/12 | 6:00-19:30 15/15",
    "bus_transmetropoli_083": "5:50-20:30 8/16 | 6:00-19:40 9/12 | 6:10-19:40 15/15",
    "bus_transplaneta_012": "5:40-18:30 8/10 | 5:50-18:00 16/17 | 5:50-18:00 16/17",
    "bus_transplaneta_040": "6:00-18:30 6/8 | 6:15-18:00 15/15 | 6:15-18:00 15/15",
    "bus_transplaneta_046a": "4:20-19:00 8/10 | 4:40-18:30 8/10 | 4:40-18:10 8/10",
    "bus_transplaneta_078": "4:40-18:54 10/12 | 4:40-18:24 10/12 | 4:40-17:54 10/12",
    "bus_transplaneta_078a": "4:35-19:00 10/12 | 4:35-18:30 10/12 | 4:35-18:00 10/12",
    "bus_transporsel_097": "5:40-20:00 12/12 | 6:00-19:30 15/15 | 7:00-19:00 20/20",
    "bus_transzeta_090": "5:20-21:00 8/10 | 6:00-20:00 9/12 | 6:00-18:00 15/15",
    "bus_vencedores_de_pichincha_003": "5:50-19:40 12/15 | 6:00-16:55 15/15 | 7:00-16:55 15/15",
    "bus_vencedores_de_pichincha_005": "5:40-20:00 12/15 | 6:00-19:00 15/15 | 6:30-18:00 15/15",
    "bus_vencedores_de_pichincha_024": "5:35-20:00 7/8 | 5:35-20:00 7/8 | 6:30-19:00 8/8",
    "bus_vencedores_de_pichincha_028": "4:50-21:00 5/7 | 4:50-21:00 5/7 | 4:50-20:00 5/10",
    "bus_vencedores_de_pichincha_047": "6:00-19:30 12/12 | 6:00-19:30 12/12 | -",
    "bus_vencedores_de_pichincha_054": "5:40-20:00 12/15 | 5:50-19:00 15/15 | 6:30-18:00 15/15",
    "bus_victoria_002": "5:15-21:30 4/4 | 5:30-21:00 7/7 | 5:45-20:45 7/7",
    "bus_victoria_019": "5:10-21:30 6/8 | 5:15-20:00 7/7 | 5:40-20:00 7/7",
    "inter_bolivar_carapungo_cumbaya": "5:15-22:00 4/5 | 5:15-22:00 4/5 | 5:35-20:35 5/5",
    "inter_bolivar_carapungo_quitumbe": "5:10-22:00 4/5 | 6:00-22:00 4/5 | 6:00-21:30 5/6",
    "inter_bolivar_chillogallo_cumbaya": "5:00-22:10 4/5 | 5:00-22:10 4/5 | 5:15-20:40 5/5",
    "inter_bolivar_el_comun_nnuu": "5:30-21:00 16/16 | 5:50-20:00 20/20 | 6:00-19:30 20/20",
    "inter_bolivar_eternit_granados": "5:00-21:00 9/11 | 5:45-20:30 10/12 | 6:00-20:00 12/12",
    "inter_bolivar_san_juan_nnuu": "5:00-21:00 10/13 | 5:45-20:00 12/15 | 6:00-19:30 15/15",
    "inter_bolivar_terminales": "5:00-22:00 10/12 | 5:20-22:00 10/10 | 5:20-22:00 10/10",
    "inter_calderon_bicentenario": "5:45-21:00 20/20 | 5:50-20:00 20/20 | 6:00-19:30 20/20",
    "inter_calderon_el_cisne": "5:20-20:30 13/15 | 5:50-19:30 13/15 | 6:00-19:00 15/15",
    "inter_calderon_la_cruz": "5:00-21:00 12/13 | 5:30-21:00 12/13 | 5:30-21:00 13/13",
    "inter_calderon_san_juan_loma": "5:45-21:00 16/16 | 5:55-20:00 16/16 | 6:00-19:30 16/16",
    "inter_caraburo": "4:25-20:30 15/20 | 4:25-20:30 15/20 | 5:00-20:00 18/25",
    "inter_carcelen_aeropuerto": "5:30-21:20 12/15 | 5:30-21:20 12/15 | 6:00-20:20 12/15",
    "inter_expresantisana": "4:45-19:45 12/16 | 4:50-19:20 16/16 | 5:00-18:00 26/26",
    "inter_guadalajara_la_bota": "5:45-20:30 8/8 | 5:45-20:00 8/8 | 6:00-19:30 9/9",
    "inter_guadalajara_pomasqui": "5:20-20:30 7/10 | 5:20-20:00 7/10 | 6:00-19:30 10/10",
    "inter_kinara_capilla": "6:00-20:30 12/15 | 6:00-20:00 12/15 | 6:00-19:00 15/15",
    "inter_kinara_gualo": "6:00-20:30 12/15 | 6:00-20:30 12/15 | 6:00-19:30 15/15",
    "inter_libvalle_cataguango": "5:00-20:00 30/40 | 6:00-18:00 60/60 | 6:00-13:00 60/60",
    "inter_libvalle_magdalena": "5:00-21:00 15/15 | 6:00-20:00 20/20 | 6:00-20:00 20/20",
    "inter_libvalle_san_miguel": "5:10-21:07 18/18 | 6:10-19:35 20/20 | -",
    "inter_oyacoto": "5:20-20:00 10/10 | 5:20-19:30 10/10 | 5:30-19:00 10/10",
    "inter_pichincha_quinche": "4:20-22:15 5/7 | 4:20-20:30 7/8 | 4:20-20:30 7/8",
    "inter_puembo": "4:00-23:07 8/11 | 5:00-22:51 8/12 | 5:22-21:39 8/12",
    "inter_puembo_aeropuerto": "4:45-23:30 20/20 | 5:00-23:30 25/25 | 5:00-23:30 25/25",
    "inter_quinche_cusubamba": "5:30-20:00 10/10 | 5:30-20:00 10/10 | 5:30-20:00 10/10",
    "inter_reina_quinche": "3:54-23:32 7/9 | 3:54-23:32 7/9 | 4:00-22:32 7/10",
    "inter_reina_quinche_aeropuerto": "5:00-22:00 10/15 | 5:00-22:00 15/15 | 5:00-22:00 15/15",
    "inter_riococa_pifo": "4:50-22:40 8/12 | 5:00-21:40 8/12 | 5:35-21:00 15/18",
    "inter_sotranor_arenal": "5:00-22:30 10/30 | 5:00-22:30 10/30 | 5:00-22:30 10/30",
    "inter_sotranor_chiviqui": "5:00-22:30 15/30 | 5:00-22:30 15/30 | 5:00-22:30 15/30",
    "inter_sotranor_rumihuayco": "5:00-22:30 15/30 | 5:00-22:30 15/30 | 5:00-22:30 15/30",
    "inter_sotranor_santa_ines": "5:00-22:30 10/30 | 5:00-22:30 10/30 | 5:00-22:30 10/30",
    "inter_termas_giron": "5:25-21:10 18/24 | - | -",
    "inter_termas_merced": "4:50-23:00 6/8 | 4:50-21:45 6/8 | 5:15-21:00 10/10",
    "inter_termas_nacional": "5:33-20:10 9/12 | 5:47-20:00 12/12 | 6:00-19:35 12/12",
    "inter_termas_palmeras": "5:05-20:00 30/40 | - | -",
    "inter_transhemisfericos_carapungo": "5:20-20:30 18/20 | 5:20-20:15 18/20 | 5:40-20:15 18/20",
    "inter_transhemisfericos_rumicucho": "5:30-20:30 15/20 | 5:50-20:15 15/20 | 6:00-20:15 20/20",
    "inter_transsirena_babilonia": "5:30-21:00 10/11 | 6:00-20:30 12/12 | 6:00-20:30 15/15",
    "inter_transsirena_bonanza": "6:00-20:10 12/15 | 6:30-19:30 15/15 | 6:30-19:30 15/15",
    "inter_transsirena_marianitas": "5:30-21:00 10/10 | 6:00-20:00 12/12 | 6:00-20:00 12/12",
    "inter_tumbaco_arenal": "5:25-21:30 12/17 | 5:25-21:00 12/17 | 6:00-18:00 20/20",
    "inter_tumbaco_collaqui": "5:10-22:20 12/17 | 5:10-21:00 12/17 | 6:00-18:00 17/17",
    "inter_tumbaco_comuna_central": "5:30-20:00 20/20 | 6:00-19:00 20/20 | 6:00-19:00 15/15",
    "inter_tumbaco_lumbisi": "5:30-21:20 12/15 | 5:30-21:20 12/15 | 5:30-16:00 12/15",
    "inter_tumbaco_morita": "5:30-21:30 12/15 | 5:30-21:30 12/15 | 6:25-18:00 15/15",
    "inter_tumbaco_plazapamba": "5:30-20:10 20/20 | 6:00-19:00 20/20 | 6:00-19:00 20/20",
    "inter_tumbaco_tola_chica": "5:50-20:00 30/30 | 5:50-20:00 30/30 | 5:50-20:00 30/30",
    "inter_yaruqui": "4:21-23:00 6/8 | 4:21-23:00 6/9 | 5:30-21:30 12/12",
    "inter_yaruqui_oyambarillo": "5:00-20:30 35/40 | 6:30-19:40 35/40 | 6:35-16:00 35/40",
}

# Km/h, stops included: the length of a round trip over the time the contract
# gives it at rush hour. 36 at most, whatever the sheet says: nobody should miss
# a bus because we believed the highway was empty.
SPEED = {i: kmh for kmh, lines in {
    9: """bus_vencedores_de_pichincha_003""",
    11: """bus_21_de_julio_109a bus_alborada_comite_marin bus_bellavista_002 bus_victoria_002""",
    12: """bus_21_de_julio_109b bus_aguila_dorada_071 bus_paquisha_074 bus_quiteno_libre_118 bus_san_carlos_053
        inter_tumbaco_comuna_central""",
    13: """bus_21_de_julio_109 bus_catar_062 bus_catar_064 bus_catar_carcelen_marin bus_condor_mirador_155 bus_latina_068
        bus_mariscal_sucre_085 bus_paquisha_106 bus_reino_de_quito_093 bus_reino_de_quito_096 bus_san_cristobal_018
        bus_transalfa_132 bus_vencedores_de_pichincha_047 inter_sotranor_arenal""",
    14: """bus_juan_pablo_ii_121 bus_quitumbe_050 bus_san_carlos_051 bus_san_francisco_de_chillogallo_027 bus_transmetropoli_083
        bus_transplaneta_012 bus_vencedores_de_pichincha_005 bus_vencedores_de_pichincha_024 inter_libvalle_cataguango""",
    15: """bus_catar_130 bus_disutran_034 bus_mariscal_sucre_084 bus_quitumbe_008 bus_quitumbe_115 bus_transheroica_044
        bus_translatinos_135 bus_transplaneta_040 bus_transporsel_097 bus_victoria_019 inter_calderon_el_cisne
        inter_kinara_capilla inter_sotranor_santa_ines""",
    16: """bus_144_guamani_marin bus_aguila_dorada_153 bus_colectrans_134 bus_disutran_032 bus_lujoturissa_075 bus_monserrat_031a
        bus_rapitrans_154 bus_transmetropoli_082 bus_transplaneta_046a bus_transplaneta_078 bus_transzeta_090
        bus_vencedores_de_pichincha_054 inter_calderon_san_juan_loma inter_transsirena_marianitas inter_tumbaco_plazapamba""",
    17: """bus_juan_pablo_ii_126 bus_lujoturissa_076 bus_monserrat_031 bus_san_cristobal_029 bus_setramas_059
        bus_transhemisfericos_066 bus_transheroica_049 inter_calderon_la_cruz inter_kinara_gualo inter_yaruqui_oyambarillo""",
    18: """bus_6_de_diciembre_014 bus_7_de_mayo_033 bus_guadalajara_pueblo_blanco bus_juan_pablo_ii_038 bus_metrotrans_141
        bus_reino_de_quito_095 bus_san_carlos_088 bus_transheroica_146 inter_caraburo inter_guadalajara_la_bota
        inter_guadalajara_pomasqui inter_oyacoto inter_transsirena_bonanza""",
    19: """bus_metrotrans_140 bus_san_carlos_089 bus_san_juan_de_calderon_245 bus_semgyllfor_069 bus_transheroica_044a
        inter_bolivar_san_juan_nnuu inter_libvalle_magdalena inter_transsirena_babilonia""",
    20: """inter_bolivar_el_comun_nnuu inter_transhemisfericos_rumicucho""",
    21: """bus_vencedores_de_pichincha_028 inter_libvalle_san_francisco inter_libvalle_san_miguel inter_termas_giron""",
    22: """bus_compania_quito_056 bus_llano_grande_248 inter_termas_nacional inter_tumbaco_arenal inter_tumbaco_morita""",
    23: """inter_termas_palmeras inter_transhemisfericos_carapungo inter_tumbaco_collaqui""",
    24: """inter_calderon_bicentenario inter_tumbaco_lumbisi""",
    25: """bus_transhemisfericos_207 inter_expresantisana inter_riococa_pifo inter_termas_merced""",
    26: """bus_transhemisfericos_208 inter_puembo""",
    27: """inter_yaruqui""",
    30: """inter_bolivar_chillogallo_cumbaya inter_reina_quinche inter_tumbaco_tola_chica""",
    31: """inter_bolivar_carapungo_cumbaya""",
    32: """inter_bolivar_carapungo_quitumbe inter_bolivar_eternit_granados""",
    34: """inter_pichincha_quinche""",
    36: """inter_bolivar_terminales inter_carcelen_aeropuerto inter_puembo_aeropuerto inter_quitumbe_cumbaya_naiq
        inter_reina_quinche_aeropuerto""",
}.items() for i in lines.split()}
# The feeders north of La Ofelia have no contract online. Same company and same
# avenue as the 207, the 208 and the one to Carapungo: the slowest of the three.
SPEED |= dict.fromkeys(("ali_la_ofelia_calacali", "ali_la_ofelia_la_pampa", "ali_la_ofelia_mitad_del_mundo"), 23)

SAID = "Horario y frecuencia del contrato de la compañía con el Municipio."
DRAWN = ("Recorrido del contrato de la compañía con el Municipio, calle por calle. Nadie ha mapeado sus paradas:"
         " las que ves son las de otras líneas y las esquinas por donde pasa. ")
FAR = {"PC-03", "246"}  # the sheet repeats the length of PC-02; San Carlos is not drawn


@functools.lru_cache(None)
def hours(id):
    """What a line carries of its contract.

    >>> hours("bus_paquisha_074")["schedule"]["sunday"], hours("bus_paquisha_074")["weekendHeadwayMin"]
    (None, {'saturday': 15})
    """
    days = [None if d == "-" else d.replace(" ", "-").split("-") for d in HOURS[id].split(" | ")]
    every = [d and tuple(map(int, d[2].split("/"))) for d in days]
    return {
        "headwayMin": dict(zip(("peak", "offPeak"), every[0])),
        "weekendHeadwayMin": {k: max(e) for k, e in zip(("saturday", "sunday"), every[1:]) if e},
        "schedule": {k: d and {"start": d[0].zfill(5), "end": d[1].zfill(5)} for k, d in zip(("weekday", "saturday", "sunday"), days)},
    }


def check(route, metres):
    """Stops the build when a drawn route is not as long as the contract says."""
    if not route["km"]:  # the sheet cannot be read there
        return print(f"{route['code']}: {metres / 1000:.1f} km ida y vuelta, sin dato en el contrato")
    off = metres / 1000 / route["km"] - 1
    print(f"{route['code']}: {metres / 1000:.1f} km ida y vuelta, el contrato dice {route['km']} ({off:+.0%})")
    if abs(off) > 0.2 and route["code"] not in FAR:
        raise SystemExit(f"{route['code']}: no es la ruta del contrato")
