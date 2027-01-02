# Investigación de la red

Cómo se levantó la red de Quito, de noviembre a diciembre de 2026. Los números de
las secciones 1 a 4 son de la primera versión; los vigentes están en
`data/transit_uio.json` y se explican en [La red vigente](#la-red-vigente).

Regla: lo que no está en una fuente oficial o en OpenStreetMap se marca como
aproximado o por verificar.

## 0. Qué cambia el 1 de enero de 2027

Leído en prensa entre el 21 de diciembre de 2026 y el 1 de enero de 2027, y cotejado el 2 de
enero con el texto de la Ordenanza Metropolitana 127-2026 en el
[Registro Oficial](https://lupa.com.ec/wp-content/uploads/2026/11/Ordenanza-No-127-2026.pdf).

| Tema | Estado |
| --- | --- |
| Pasaje urbano y Metrobús-Q | De USD 0,35 a **0,40**; reducido, 0,20. Aprobado el 8 de septiembre y en vigor desde el 1 de enero. |
| Rurales y combinados | **Por tramo**, de USD 0,40 a 2,45: suben entre 9 % y 33 %. Lo publicado el 28 de diciembre para el aeropuerto y El Quinche coincide con el anexo que usamos. Ver [§3.1](#31-tarifas-por-tramo-2027). |
| Buses eléctricos | **0,45 es legal**, pero solo en unidades de baja emisión que la Secretaría de Movilidad haya calificado antes con un informe técnico (art. 3245). Nadie ha publicado cuáles son: la app cobra 0,40 y no lo promete. |
| Discapacidad | Desaparece la tarifa de 0,10 y se paga la mitad: **0,20**. En la Corte Constitucional desde septiembre. |
| Cómo lo cuentan los pasajeros | El mismo 1 de enero preguntaban quién aprobó cobrar más de 0,40. Son los tramos del anexo; la app enlaza la tabla y dice a quién llamar. |
| Universitarios | Pagan completo. El alcalde anunció el 29 de diciembre una ordenanza de descuento para fines de enero: primero Metro, Trolebús y Ecovía, y después los buses. No dijo cuánto ni desde cuándo, y falta que la apruebe el Concejo ([El Comercio](https://www.elcomercio.com/actualidad/quito/pabel-munoz-anuncia-propuesta-reducir-pasaje-universitarios-quito/)). |
| Metro | Sigue en **0,45**, según la prensa del 1 de enero. El pasaje integrado de 0,60 con el Trole o la Ecovía no se cobra todavía; lo prevén para el segundo semestre. |
| Contratos | Los de más de 3.000 buses vencen ese día; el Municipio anunció una prórroga de un año. |
| GPS de flota (SAE) e información al usuario (SIU) | 2.896 buses ya se conectan al centro de monitoreo, que los ve solo el Municipio. Anuncian para marzo o abril una aplicación con horarios y rutas. No hay GTFS ni GPS público. |

Fuentes: [La Hora](https://www.lahora.com.ec/quito/pese-a-incumplimientos-y-retrasos-de-transportistas-municipio-confirma-subida-de-pasaje-el-1-de-enero-20261211-0034.html),
[Primicias, contratos](https://www.primicias.ec/quito/contratos-buses-alza-pasajes-permisos-operacion-controles-139221/),
[Primicias, ordenanza](https://www.primicias.ec/quito/pasaje-tarifa-buses-transportistas-municipio-ordenanza-128581/),
[Expreso](https://www.expreso.ec/quito/alza-pasaje-quito-trae-nuevos-controles-tecnologia-operadoras-buses-295623.html),
[Extra](https://www.extra.ec/noticia/quito/pasaje-bus-quito-subira-0-40-enero-2027-asi-funcionara-aumento-162240.html),
[Primicias, 22 de diciembre](https://www.primicias.ec/quito/alza-pasaje-buses-transportistas-municipio-centavos-140035/),
[Primicias, 1 de enero](https://www.primicias.ec/quito/pasaje-nueva-tarifa-costo-precio-buses-1enero-2027-140628/),
[Teleamazonas, 1 de enero](https://www.teleamazonas.com/actualidad/noticias/quito/pasaje-quito-monitoreo-gps-etapas-2027-137467/),
[Primicias, rurales](https://www.primicias.ec/quito/pasaje-alza-tarifa-buses-parroquias-rurales-municipio-132212/),
[Ecuador Chequea, discapacidad](https://ecuadorchequea.com/pasaje-personas-con-discapacidad-pagaran-doble-2027-verificacion-cierto-movilidad-quito/).

### Otras aplicaciones y dónde reclamar

- **[BuSmarT](https://busmart.ec/pasajeros)** muestra buses en vivo en Quito, en Google
  Play. Da diez consultas y luego las cobra (15 por USD 0,99, o 4,99 al mes). No dice qué
  líneas cubre, de dónde sale la posición ni ofrece datos abiertos.
- **Reclamos**: la AMT recibe los de los buses en el 1800 268 268
  ([El Comercio](https://www.elcomercio.com/actualidad/quito/quito-opciones-denunciar-malostratos-transportepublica/)),
  y pide la placa y el número de habilitación. La Secretaría de Movilidad recibe los de
  cobros en tramites.smovilidad@quito.gob.ec y por el código QR de cada bus
  ([Expreso](https://www.expreso.ec/quito/te-cobraron-pasaje-valle-chillos-asi-puedes-denunciar-quito-293167.html), ago-2026).
  Los de las compañías que cruzan a otro cantón van a la ANT, en dircontroltecnico@ant.gob.ec,
  con el boleto, la placa y el número de disco
  ([Expreso](https://www.expreso.ec/tramites-y-servicios/cobros-excesivos-buses-asi-puedes-denunciar-reclamar-tarifa-oficial-291595.html), ago-2026).
- **Lo que viene**: el Municipio reorganizará cinco rutas de Cumbayá y Tumbaco a Río Coca,
  sin fecha ([La Hora](https://www.lahora.com.ec/quito/buses-cumbaya-tumbaco-esperas-hasta-dos-horas-al-transportarse-por-la-guayasamin-o-la-simon-bolivar-20260713-0048.html), jul-2026).

## La red vigente

Rehecha el 2 de enero de 2027: **219 líneas y 2.105 paradas**, 3.800 km de
recorridos. Son 107 buses urbanos, 47 alimentadores, 53 interparroquiales,
4 circuitos de la Ecovía, 3 del Trolebús, 2 corredores y el Metro.

### De dónde sale

- **Mapa**: el extracto de Ecuador de OpenStreetMap del 21-dic-2026
  ([Geofabrik](https://download.geofabrik.de/south-america/ecuador.html)). Se lee
  sin conexión, así que cualquiera puede repetirlo.
- **Recorrido**: las calles de la relación de cada línea, unidas en el sentido en
  que circula el bus. Donde falta una calle, se busca el camino más corto que
  respeta los sentidos; en la mayoría de líneas eso es menos del 8 % del trazado.
- **Ida y vuelta**: 203 líneas tienen los dos sentidos por separado
  (`returnStopIds`, `returnShape`). Las otras 16, incluido el Metro, vuelven por
  las mismas calles, o nadie ha mapeado la vuelta y la ficha lo dice.
- **Paradas**: primero las que lista la relación. En los tramos sin ninguna se
  usan las que hay en la acera por donde pasa ese sentido: el bus pasa por ahí, pero
  puede no detenerse.
- **Esquinas**: hay barrios enteros donde nadie ha mapeado una parada, y Llano Grande
  tenía 5 km de ruta sin ninguna. Ahí el bus recoge en cualquier esquina. Donde una
  línea pasa más de 700 m sin parada se pone una esquina cada 400 m, marcada con
  `approx: true`, y la app dice que hay que hacerle señas. Nunca en una autopista, un
  túnel, un puente o un intercambiador, donde nadie puede esperar. Las líneas que van por
  la misma calle comparten las esquinas.
- **Nombres**: una parada sin nombre toma el de su esquina.

### Las calles para caminar

`data/walk_uio.bin` tiene 183.492 esquinas y 227.250 tramos del mismo extracto de
OpenStreetMap, en 2,3 MB. La altura viene de los
[Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (SRTM, unos 30 m por
punto). El satélite ve techos y árboles además del suelo, así que primero se quita
todo bulto de menos de una cuadra de ancho y después se suaviza. Las laderas y las
quebradas quedan como estaban. Una cresta angosta, en cambio, pierde la punta: el 1 %
de las esquinas baja más de 10 m, y las que más bajan están en las afueras. En un
puente se interpola entre sus extremos.

Cada tramo dice además si es una avenida o su vereda (27.362) o si queda a espaldas
de todos: senderos, callejones y pasos bajos (6.962). La app prefiere lo primero. Son
rasgos que se ven en el mapa. **No marcamos barrios como peligrosos**: los robos se
publican por administración zonal, no por calle
([mapa de seguridad](https://github.com/juanmasvc-source/mapa-seguridad-quito)), y eso
no alcanza para decirle a nadie por dónde no ir.

Los túneles de carros de más de 100 m quedan fuera si nadie anotó una vereda. Hasta
enero de 2027 la app podía mandar a pie por el viaducto 24 de Mayo.

Sirve para no prometer caminatas imposibles. Entre un lugar cualquiera y una parada
a menos de 1 km, la caminata mediana mide 1,31 veces la línea recta, y una de cada
diez, 1,64 veces o más. En las quebradas de los valles, el 3 % de esas paradas no se
alcanza en 1,6 km a pie.

El 51 % de los tramos lleva el nombre de su calle (9.246 nombres distintos). Se
prefiere el nombre al código: «Ramírez Dávalos» y no «N22». El mapa dibuja aparte
muchas veredas y ciclovías, y sin nombre: si van a menos de 20 m de una calle y en
su misma dirección, toman el de ella. Son 10.787 tramos. Lo que alguien escribió
donde no hay nombre («acera», «S/N») se descarta.

En 15.725 esquinas hay algo con qué guiarse, entre 843 señas distintas: iglesias,
parques, mercados, hospitales, colegios, gasolineras y algunas cadenas. Solo cuenta lo
que reconoce quien no es del barrio; un consultorio o una tienda, no. Va una por
esquina, a menos de 35 m del borde de un lugar o de 28 m de su punto.

En 589 caminatas corrientes de un lugar a una parada, el 29 % de los 1.923 giros queda
junto a una seña. La app la dice en el 20 %, porque calla la que se ve antes de llegar
al giro, y con eso el 46 % de las caminatas lleva al menos una. El 11 % de los giros da
a una calle sin nombre en el mapa, y ahí es lo único que se puede decir: la hay en el
18 %. Los estudios que compararon indicaciones con señas y sin ellas vieron menos
errores y más confianza con señas, aunque son pequeños
([Ross, May y Thompson, 2004](https://link.springer.com/doi/10.1007/978-3-540-28637-0_26)).

Límites:

- Faltan cruces peatonales de avenidas con parterre. La app cruza una avenida si el
  otro lado está a la vista; nunca una autopista.
- Las autopistas sin vereda y las calles privadas están marcadas, no borradas: a
  veces son la única salida mapeada.
- La pendiente sale de los dos extremos de cada tramo (150 m como mucho). Una rampa
  corta se pierde.
- Quedan errores de unos metros de una esquina a otra. Quien sume subidas tiene que
  descartar las pequeñas, como hace la app con las de menos de 10 m.

### El mapa de fondo

`data/map_uio.pmtiles` son 822 teselas vectoriales, del zoom 8 al 14, sacadas del mismo
extracto de OpenStreetMap que los recorridos y las paradas. Así una parada nunca cae
al lado de su calle porque el mapa sea de otra fecha.

Pesa 7,5 MB por tres decisiones: solo cubre Quito y sus valles, el zoom 14 se estira
hasta el 19, y cada dato aparece en el zoom en que se lee. Los nombres son los del
buscador (`known_uio.json`), con el mismo orden de importancia: si un lugar se puede
buscar, está en el mapa.

De lejos, lo primero que se busca es hasta dónde llega la ciudad. OpenStreetMap solo
tiene dibujado como residencial parte de Quito y salía a parches, así que el borde se
calcula: `tools/built_up.py` suma los metros de calle alrededor de cada punto, en
cuadros de 153 m, y sigue la línea donde escasean. Es una guía visual, no un límite
oficial.

El formato es [PMTiles](https://docs.protomaps.com/pmtiles/), un solo archivo que
MapLibre abre desde el teléfono. Lo escribe `tools/tiles.py` sin dependencias.

El relieve va aparte, en `data/relief_uio.pmtiles` (2,1 MB), hecho por
`tools/build_relief.py` con los [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/).
Pesaba 9 MB con dos niveles completos de zoom y decímetros. Bajó a la cuarta parte sin
que cambie la sombra:

- Las alturas van en metros enteros: de 2 en 2 de lejos (150 m por píxel) y de 1 en 1
  donde hay líneas (76 m). El error de pendiente queda por debajo del 1 %.
- El nivel fino solo cubre la red. Donde falta, MapLibre 13.7.1 vuelve a dibujar el
  amplio. Las alturas finas se funden con las amplias en 1,8 km, para que no haya borde.

Límites:

- El relieve sombrea, no mide: para las cuestas de una caminata están las alturas de
  `walk_uio.bin`.
- El mapa es tan completo como OpenStreetMap: un edificio que nadie ha dibujado no sale.
- Cuando cambien las calles hay que rehacerlo y publicar una versión de la app.

### Qué líneas entran

Entra una línea si la respaldan fuentes que juntas suman lo suficiente: cuánto vale cada una
está en [FUENTES.md](FUENTES.md). El 2 de enero de 2027 hay 91 líneas confirmadas, 125
respaldadas y 20 débiles, que la app señala.

La [lista de la operadora](https://pasajeros.quito.gob.ec/?page_id=4510) (enero de 2025) tiene 48
alimentadores con sus calles, su horario y su intervalo. Con ella entraron 18 líneas nuevas o
que salían de otra estación, y salieron cuatro que ya no opera: Guamaní – Morán Valverde,
Morán Valverde – Camal Metropolitano, Morán Valverde – San Martín y Río Coca – Carcelén.
Falta una, San Juan de Turubamba, porque la lista no dice por qué calles va.

La [lista de la Secretaría de Movilidad](https://web.archive.org/web/20211022033233/https://secretariademovilidad.quito.gob.ec/index.php/intracantonal-urbano)
(octubre de 2021) tiene las rutas de 47 operadoras urbanas. Casi todas las de la app están ahí.

Lo que dice la prensa:

- Los alimentadores son 48 rutas, unas 1.148 paradas y 303 buses, a USD 0,35
  ([Teleamazonas](https://www.teleamazonas.com/actualidad/noticias/quito/buses-alimentadores-suman-28-millones-viajes-quito-125894/)).
- El Labrador reemplazó a La Y como terminal norte del Trolebús. De ahí salen
  Carcelén, Cisne Zabala, Llano Grande, Kennedy-Edén, Comité del Pueblo y Laureles
  ([Quito Informa](https://quitoinforma.quito.gob.ec/2025/09/26/trolebus-y-alimentadores-modifican-temporalmente-su-operacion-en-el-el-labrador-por-obras-en-la-av-galo-plaza/)).
- De El Recreo salen Lucha de los Pobres, Solanda, Chillogallo, Argelia, Oriente
  Quiteño y Ferroviaria
  ([Teleamazonas](https://www.teleamazonas.com/actualidad/noticias/quito/rutas-trolebus-ecovia-alimentadores-cambiaran-repavimentacion-recreo-103543/)).
- En octubre de 2025 cambiaron unas 29 rutas. Las que se cortaron o cambiaron tanto
  que el mapa ya no sirve (R9, R13, R14, R15, R20) no están
  ([Primicias](https://www.primicias.ec/quito/nuevas-rutas-buses-metro-municipio-transporte-publico-107789/)).
- En el sur hay 26 rutas de alimentadores, que llegan a La Joya, Solanda, Cutuglagua,
  Santo Tomás y Caupicho
  ([Primicias](https://www.primicias.ec/quito/municipio-contrato-buses-alimentadores-empresa-pasajeros-sur-126279/)).

### Los contratos de operación

El Municipio firma un contrato con cada compañía, y sus anexos 2-1 y 2-2 tienen una hoja por
ruta: las calles en orden, los kilómetros de la vuelta completa, la flota, y el horario y el
intervalo de lunes a viernes, del sábado y del domingo. La Secretaría de Movilidad volvió a
[publicarlos](https://movilidad.quito.gob.ec/contratos-operacionales/) el 21 de octubre de 2025,
y el 1 de enero de 2027 el Municipio los prorrogó un año. Las hojas son de enero de 2021 a
septiembre de 2025.

Son 181 hojas escaneadas de 65 compañías. Una máquina las leyó, y cada horario se comparó con el
anexo 2-1, que lo repite. Donde los dos no decían lo mismo, 72 rutas, se leyó la hoja a ojo.
De ahí salen, en `tools/contracts.py`:

- **El horario de 161 líneas**, por tipo de día. Antes de 163 no sabíamos ninguno. Las que siguen
  sin fuente llevan el de en medio de las 83 urbanas con contrato, y la ficha dice que es estimado.
- **27 rutas que nadie ha mapeado.** `tools/by_street.py` recorre la lista de calles de cada
  hoja, como la leería un chofer, y el resultado se compara con los kilómetros del contrato. En
  15 la diferencia es de 5 % o menos. Si pasa del 20 %, el programa no sigue, salvo en dos:
  Ciudad Bicentenario – San Juan Loma, porque su hoja repite el dato de otra, y Amaguaña –
  Cataguango, de la que falta el tramo de San Carlos.

- **La velocidad de 128 líneas.** Cada hoja dice cuánto dura la vuelta en hora pico y cuántos
  kilómetros tiene. Antes todos los buses urbanos iban a 14 km/h; ahora van de 9 a 26, y los de
  la Simón Bolívar de 19 a 36. En 86 hojas lo confirma otra cuenta: la flota por el
  intervalo da la duración de la vuelta. Nadie pasa de 36 km/h aunque su hoja diga 40.
  Los tres alimentadores de La Ofelia al norte no tienen hoja: llevan 23, lo menos que da el
  contrato de la misma compañía por la misma avenida. Con los 15 de antes, La Ofelia – Calacalí
  salía en dos horas.

Un contrato dice lo que la compañía se comprometió a hacer. Si en la calle es distinto, gana la calle.

### Las líneas que nadie ha mapeado

Al probar viajes al azar, siete de cada cien no tenían ruta a plena luz del día, y casi
siempre por lo mismo: no había ninguna parada a 2,5 km. Lloa, Amaguaña, el camino de Pifo
a Sangolquí y medio Sangolquí tienen bus, pero OpenStreetMap no lo dibuja.

`tools/announced.py` tiene 21 líneas que anunció el Municipio o la propia cooperativa,
y la prolongación de otras dos: hasta Amaguaña y hasta la Universidad Central. Los puntos por los que pasan salen del anuncio.
Entre un punto y el siguiente, el recorrido es el camino más corto que respeta los
sentidos: **es una suposición**. Llevan `shapeInferred: true`, y la app y la web lo avisan
en la ficha.

| Línea | Recorrido | Horario |
| --- | --- | --- |
| La Marín – Loreto, – Jatumpungo y – San Fernando | [Cooperativa Marco Polo](https://cooperativamarcopolo.github.io/) (dic-2026) | la misma página |
| Sangolquí – Pifo – El Quinche – Cusubamba | la misma página | la misma página |
| Quitumbe – Conocoto – Sangolquí (Los Chillos) | [Tesis de la PUCE](https://repositorio.puce.edu.ec/server/api/core/bitstreams/ca24a31a-ae91-4e6d-b527-104300bdcdb3/content) (2018) | [Quito Informa](https://www.quitoinforma.gob.ec/2017/10/24/mas-de-3-mil-usuarios-viajan-desde-quitumbe-a-los-chillos-y-machachi/) (2017): el dato más viejo |
| Quitumbe – Solanda – Mena 2 – Lloa | [Quito Informa](https://www.quitoinforma.gob.ec/2025/10/20/nueva-ruta-de-trasporte-conecta-a-lloa-con-el-metro-trolebus-y-ecovia/) (oct-2025) | la misma nota |
| La Argelia – Conocoto – La Hospitalaria | [Quito Informa](https://www.quitoinforma.gob.ec/2025/10/22/estas-son-las-rutas-implementadas-para-facilitar-la-movilidad-diaria-de-miles-de-vecinos-en-toda-la-ciudad/) (oct-2025) | la misma nota: solo de lunes a viernes |
| Av. Simón Bolívar: Carapungo – Quitumbe, Carapungo – Cumbayá, Chillogallo – Cumbayá, Terminal Quitumbe – Terminal Carcelén y San Juan de Calderón – Naciones Unidas | Los puntos de la [tabla de tarifas](https://www.primicias.ec/uploads/files/2026/09/09/Anexo-1.2-_Resumen-Tarifas-Subsistemas-Combinado-Rural-Propuesta.SD.pdf) de la ordenanza | Los [contratos](#los-contratos-de-operación) |
| La Floresta – Universidad Central (Transfloresta) | [El Universo](https://www.eluniverso.com/noticias/ecuador/quito-ruta-cumbaya-universidad-central-nota/) (ene-2024) y Cumbayá al Día (dic-2023), calle por calle | Tumbaco Informado (ene-2024) |
| Universidad Central – ESPE – Albornoz y – Fajardo (Cóndorvall) | [Mapa de paradas de Rumiñahui](https://www.scribd.com/document/377136111/1-Parada-Final), con la ANT y Quito (sin fecha) | [Folleto de la compañía](https://repositorio.puce.edu.ec/bitstreams/e1729ab5-e390-4366-9ed7-a49cfc8761f6/download): 5:30 a 22:00 de lunes a viernes. La frecuencia es una estimación |
| La Marín – Los Tubos (Cóndorvall), – Cotogchoa y – Fajardo (Los Chillos), – Amaguaña – Tambillo | [Planos del Municipio](<https://www7.quito.gob.ec/mdmq_ordenanzas/comisiones%20del%20concejo/Movilidad/2017/2017-09-05/1.%20Rutas%20y%20frecuencias/rutas%20y%20frecuencias/Anexo%20II.%20Valle%20de%20los%20Chillos%20(1).pdf>) (sep-2017) | Frecuencia de los mismos planos; el horario, salvo el de Cóndorvall, es una estimación |
| Metro San Francisco – La Merced, – San Juan de Conocoto y – San Alfonso | [Metro Ecuador](https://www.metroecuador.com.ec/noticias/2025/07/07/cuales-son-las-rutas-de-buses-de-conexion-directa-del-valle-de-los-chillos-con-el-metro-de-quito/) (jul-2025) y [Quito Informa](https://www.quitoinforma.gob.ec/2025/10/22/estas-son-las-rutas-implementadas-para-facilitar-la-movilidad-diaria-de-miles-de-vecinos-en-toda-la-ciudad/) (oct-2025) | las mismas notas: de lunes a viernes, de 6:00 a 18:00 |
| Los Cuarteles – Amaguaña | [Verdad y Punto](http://programaverdadypunto.blogspot.com/p/amaguana-tv-libertadores-del-valle.html) | [Libertadores del Valle](https://www.cialibertadoresdelvalle.com/rutas.php) |

La página de Marco Polo no dice quién la hizo, así que no podemos asegurar que sea la
oficial. Cashapamba – Quitumbe se quedó fuera: solo encontramos la propuesta.

Los buses de la Simón Bolívar llevan más de diez años en la calle y la ordenanza les
fija precio. Quién lleva cada ruta y a qué hora lo dicen los contratos. Sus paradas son las
que alguien mapeó junto a la avenida.

**Cóndorvall y Vingala** son los buses de las universidades al valle. Vingala ya estaba,
con el nombre que le da el mapa («El Girón»), y nadie la encontraba: ahora dice
«U. Católica – ESPE – Selva Alegre». El Municipio le programó en 2017 un bus cada 2,7
minutos con 44 unidades; la app decía cada 10 a 20. Las dos cruzan a otro cantón, y su
tarifa la fija la ANT: 0,72 de la universidad a Sangolquí ([§3.1](#los-que-cruzan-a-otro-cantón)).
El horario de Cóndorvall sale de
[su aviso de mayo de 2026](https://www.tiktok.com/@condorvall.s.a/photo/7636237129781366037):
desde las 5:00 en el valle, último regreso a las 21:00 y en La Marín de 5:00 a 20:00.

Los planos de 2017 son imágenes. Los pusimos sobre el mapa con 37 puntos de Vingala, que
sí está mapeada: el error mediano es de 22 m y el mayor, de 64.

**Metro San Francisco** empezó como plan piloto de 40 días. La nota de octubre de 2025 lo
da por implementado; no hemos visto nada de 2026 que lo confirme.

Desde el 7 de septiembre de 2026 Transfloresta no para en la entrada al parque de Cumbayá,
sino en el semáforo cercano a la antigua estación del tren
([Tumbaco Informado](https://www.facebook.com/tumbacoinformado)). Era provisional; no
sabemos si ya volvió.

Tres líneas de Libertadores del Valle dejaron el horario general, que terminaba a las
20:00, por el que publica la compañía: hay buses al valle hasta las 21:30 o 22:30.

### Qué falta

- Nono, Atahualpa, Perucho y Puéllaro siguen sin bus: no
  encontramos una fuente que diga por dónde pasa.
- La Rabija (231-A) y Pasochoa (249): tienen contrato, pero no encontramos en el mapa las calles
  que nombra.
- El tramo de San Carlos de la línea Amaguaña – Cataguango.
- El precio de las líneas que tienen contrato y no están en el anexo de la ordenanza: las de
  Transsirena, dos de Guadalajara, la Eternit – Granados y otras. La app dice «por confirmar».
- **La Ofelia – Ciudad Bicentenario** y **La Ofelia – Kartódromo – Rumicucho**: el Municipio las
  listaba en 2021, a cargo de Transhemisféricos, pero nadie las ha mapeado ni dice por qué calles van.
- Tanlahua – San Antonio: el anexo de la ordenanza le pone precio (0,40) y nada más.
- Visitar las líneas: ninguna está confirmada por una visita.
- Rutas de la lista municipal de 2021 que nadie ha mapeado: La Bota – El Ejido, Collas – La Y, La Tola – La Y, Bonanza – La Y, Llano Grande – Buenos Aires,
  Alborada de la Paz – La Y, Divino Niño – La Y, Paulo VI – Cima de la
  Libertad, Cima – Santa Lucía – Granados, Carapungo – Río Coca – Naciones Unidas,
  La Ofelia – Carapungo, La Ofelia – Carcelén Alto.
- La R1: el alcalde dijo en octubre de 2025 que una ruta Chillogallo – Estadio Olímpico ahora
  termina en La Magdalena. Parece ella, y el mapa no lo sabe. La ficha lo advierte.
- Doce rutas que el Municipio nombró en octubre de 2025 sin decir por qué calles van ni
  quién las opera: Roldós – Metro La Carolina, Roldós – El Labrador, Bella Aurora – Edén –
  San Pablo, Tiwintza – Carcelén, San José Obrero – Mena del Hierro – La Y, Rancho San
  Antonio – Cristianía, y en el sur la R3, R13, R14, R15, R20 y R30
  ([Quito Informa](https://www.quitoinforma.gob.ec/2025/10/22/estas-son-las-rutas-implementadas-para-facilitar-la-movilidad-diaria-de-miles-de-vecinos-en-toda-la-ciudad/)).
- Los nocturnos. Google Maps enseña una «E10» de la Ecovía a las 2:00, cada 30 minutos,
  y ninguna fuente oficial la confirma: los horarios publicados terminan a las 22:00. No
  la ponemos, para no dejar a nadie esperando de madrugada un bus que quizá no exista.
- Desde diciembre de 2025 una línea que va a San Pablo llega a Guápulo, cada 15 minutos
  ([Quito Informa](https://www.quitoinforma.gob.ec/2025/12/02/guapulo-ya-tiene-conexion-con-el-metro-y-ecovia-extension-de-ruta-de-transporte-acerca-a-mas-de-4-700-vecinos/)).
  La nota no dice de qué operadora es. Guápulo tiene mientras tanto la 021.
- Cada cuánto pasa de verdad un bus de barrio. El contrato dice lo que debería. En abril de 2026 varios pasajeros de la 069 contaban esperas de 30
  a 45 ([Semgyllfor](https://www.tiktok.com/@semgyllfor/video/7633348880414870802)). Son
  comentarios, y su contrato dice 12 a 15 minutos.
- Quién lleva a Guamaní los domingos, cuando la E1 no sale. Ninguna fuente lo dice;
  dejamos la E1R con el horario general.
- Si la E1 ya volvió a su ruta: en agosto se suspendió «cerca de un mes» por las obras
  de la 12 de Octubre
  ([Expreso](https://www.expreso.ec/quito/ecovia-cambia-horarios-quito-conozca-nuevas-horas-servicio-292899.html)).
  El aviso de Navidad solo la quita el domingo 27, así que parece que sí.

### Horarios del Trolebús y la Ecovía

Los publica la operadora por circuito, y `tools/trunk_lines.py` los escribe en la red.
Los feriados tienen su propia regla, más abajo.

| Circuito | Lunes a viernes | Sábado | Domingo | Cada (pico / resto) |
|---|---|---|---|---|
| Trole C1 | 05:00–22:00 | 06:00–21:00 | 06:00–20:00 | 2 / 4 min |
| Trole C2 | 05:30–20:53 | no sale | no sale | 11 / 15 min |
| Trole C4 | 05:00–20:10 | 06:00–18:00 | 06:00–17:06 | 5 / 6 min |
| Trole C6 | 17:33–22:05 | 18:03–21:05 | 17:15–20:05 | 7 min |
| Ecovía E1 | 05:00–21:45 | 06:00–21:00 | no sale | 3 / 5 min |
| Ecovía E2 | 05:00–21:45 | 06:00–21:00 | no sale | 3 / 5 min |
| Ecovía E3 | 05:00–21:00 | 06:00–21:00 | 06:00–20:00 | 3 / 5 min |
| Alimentadores | 05:00–22:30 | 06:00–21:30 | 06:00–20:30 | 9 a 20 min, según la línea |

- Las horas del Trolebús son de diciembre de 2026
  ([El Comercio](https://www.elcomercio.com/actualidad/quito/trolebus-suma-35-millones-viajes-2026/));
  las de la Ecovía y todas las frecuencias, de agosto de 2025
  ([El Universo](https://www.eluniverso.com/noticias/ecuador/quito-trolebus-y-ecovia-con-mas-frecuencia-desde-el-1-de-septiembre-nota/)).
  Con esas frecuencias salen unas 600 unidades al día en el Trolebús y 730 en la
  Ecovía; la operadora hablaba de 604 y 728
  ([Teleamazonas](https://www.teleamazonas.com/actualidad/noticias/quito/trole-ecovia-intervalo-espera-reduce-regreso-clases-quito-101425/)).
- La E1 y la E2 no salen los domingos, y la E4 no sale los sábados: lo dicen los avisos
  de noviembre y diciembre de 2026, también para el sábado 26 y el domingo 27 de
  diciembre, que no son feriado
  ([Quito Informa](https://quitoinforma.quito.gob.ec/2026/12/23/trolebus-ecovia-y-alimentadores-garantizan-tu-movilidad-en-navidad/)).
- La C6 abre y cierra el día de la C4. Un horario tiene una sola franja por día, y
  guardamos la de la noche; la de la mañana está en `notes`.
- La C2 y la E2 no están en OpenStreetMap. Van por las mismas calles y paradas que la
  C4 y la C1, y que la E4 y la E3, así que su recorrido se arma con ellas. Da 31 paradas
  y 17,5 km en la C2, y 34 y 20,7 km en la E2; Moovit cuenta 31 y 35.
- Los corredores Central Norte y Sur Occidental no tienen tabla publicada: su horario
  sigue siendo aproximado.
- El Gobierno puede añadir un feriado con días de aviso, y la operadora cambiar el
  horario en uno concreto. La regla de `network.is_holiday` no los conoce.

### Feriados del Trolebús, la Ecovía y sus alimentadores

No van siempre como un domingo. Esto anunció la operadora desde 2026; no encontramos los
avisos de mayo, agosto y octubre:

| Feriado | Día | Trolebús y Ecovía | Servicio |
|---|---|---|---|
| Año Nuevo, 1 de enero | jueves | 08:00–20:00 | domingo, desde las 08:00 |
| Carnaval, 16 de febrero | lunes | 06:00–20:00 | domingo |
| Carnaval, 17 de febrero | martes | 06:00–21:00 | sábado |
| Viernes Santo, 3 de abril | viernes | 06:00–21:00 | sábado |
| Difuntos, 2 de noviembre | lunes | 06:00–20:00 | domingo |
| Independencia de Cuenca, 3 de noviembre | martes | 06:00–21:00 | sábado |
| Fiestas de Quito, 7 de diciembre | lunes | 06:00–20:00 | domingo |
| Navidad, 25 de diciembre | viernes | 06:00–21:00 | sábado |
| Año Nuevo, 1 de enero de 2027 | viernes | 08:00–20:00 | domingo, desde las 08:00 |

Fuentes: [Año Nuevo](https://pasajeros.quito.gob.ec/?p=12854),
[Carnaval](https://pasajeros.quito.gob.ec/?p=13370),
[Semana Santa](https://www.quitoinforma.gob.ec/2026/04/02/asi-funcionara-el-transporte-municipal-durante-el-feriado-de-semana-santa/),
[noviembre](https://quitoinforma.quito.gob.ec/2026/10/28/feriado-en-quito-conozca-los-horarios-del-trolebus-ecovia-y-alimentadores/),
[Fiestas de Quito](https://quitoinforma.quito.gob.ec/2026/12/02/durante-las-fiestas-de-quito-trolebus-ecovia-y-alimentadores-garantizan-tu-movilidad/)
y [Navidad](https://quitoinforma.quito.gob.ec/2026/12/23/trolebus-ecovia-y-alimentadores-garantizan-tu-movilidad-en-navidad/).

De ahí sale la regla de `network.operates` para las líneas con `cityHolidays`:

- Un feriado en martes, viernes o sábado lleva el servicio de un sábado. En los demás
  días, el de un domingo.
- El 1 de enero lleva siempre el de un domingo y empieza a las 08:00. Así lo anunció el
  Municipio también para 2027, sin la C2, la E1 ni la E2
  ([Quito Informa](https://quitoinforma.quito.gob.ec/2026/12/29/asi-funcionaran-los-servicios-del-municipio-de-quito-el-31-de-diciembre/)).
  El Comercio y Metro Ecuador pusieron las 06:00; vale el aviso oficial.
- El caso del sábado también es una deducción. No se ha dado ninguno en el año.

El Metro sí va como un domingo: de 07:00 a 22:00 el 1 de enero y el 25 de diciembre
([Quito Informa](https://quitoinforma.quito.gob.ec/2026/12/23/conozca-los-horarios-de-operacion-del-metro-de-quito-durante-las-festividades-de-navidad/)).
De los corredores, los buses urbanos y los rurales no hay avisos; siguen como un domingo.

## 1. Resumen de la primera versión (noviembre)

- El dataset contiene **463 paradas** y **32 líneas** (1 Metro, 3 Trolebús, 4 Ecovía, 2 corredores, 9 alimentadores, 7 buses urbanos, 6 interparroquiales). Cubre de Calderón/Carapungo (norte) a Guamaní (sur), con enlaces a Los Chillos (Conocoto, Selva Alegre, La Salle–Los Cuarteles) y a Cumbayá/Tumbaco/Pifo.
- **Geometría y paradas**: se tomaron de las relaciones de transporte de **OpenStreetMap** (API oficial `api.openstreetmap.org/api/0.6/relation/{id}/full` y Overpass API). Las 15 estaciones del Metro, los circuitos del Trolebús, la Ecovía y los corredores salen de relaciones OSM PTv2 con paradas ordenadas.
- **18 líneas `verified: true`** (paradas y trazado tomados de OSM). **14 líneas `verified: false`**: su relación OSM tiene trazado pero no lista paradas (importación masiva de 2019), así que las paradas se **infirieron** (nodos OSM `highway=bus_stop` a ≤ 25 m del trazado y separados ≥ 300 m).
- **Tarifas 2026**: bus urbano, Trolebús, Ecovía y corredores **USD 0,35** (reducida 0,17; discapacidad 0,10). Metro **USD 0,45** (reducida 0,22; discapacidad 0,10). Algunos medios dan 0,35 para el Metro, así que este valor está por verificar. **No existe tarifa integrada vigente** Metro↔Trole/Ecovía; desde el 1-abr-2026 sólo hay **medio de pago unificado** (Tarjeta Ciudad, SIR). El pasaje urbano sube a **0,40 desde el 1-ene-2027** (aprobado el 8-sep-2026, con condiciones).
- **Caso de referencia** (CC El Recreo → EPN): hay paradas a menos de 210 m del origen (Trolebús, Ecovía, Metro) y a menos de 300 m del destino (Ecovía E1 "De Las Universidades"; interparroquiales Vingala y Libertadores del Valle). El Metro El Ejido queda a 909 m de la EPN. Ver §4.
- **Recomendación de mapas**: para el prototipo, `flutter_map` con teselas raster OSM/CARTO (sin API key). Para producción, MapLibre (`maplibre_gl`) con teselas vectoriales propias (Protomaps/OpenMapTiles) o MapTiler, un backend GTFS y OpenTripPlanner 2 (RAPTOR).

---

## 2. Red de transporte de Quito 2026 (por modo)

### 2.1 Metro de Quito – Línea 1 (EPMMQ)
- **15 estaciones**, de sur a norte: Quitumbe, Morán Valverde, Solanda, Cardenal de la Torre (El Calzado), El Recreo, La Magdalena, San Francisco, La Alameda, El Ejido, Universidad Central, La Pradera, La Carolina, Iñaquito, Jipijapa y El Labrador. Coordenadas tomadas de la relación OSM [10121322](https://www.openstreetmap.org/relation/10121322) (nodos `stop`). Longitud del trazado: 21,4 km.
- **Horario** (Expreso, jun-2026): de lunes a viernes 05:30–23:00, sábados 07:00–23:00, domingos y feriados 07:00–22:00.
- **Frecuencia**: unos 5 min en hora pico y 8 min en valle. No es un dato oficial: en abril de 2026 hubo esperas de hasta 8–20 min por mantenimiento.
- **Recorrido completo**: 30–34 min. Demanda: unos 210 000–213 000 viajes por día laborable (boletín EPMMQ abr-2026 y prensa).
- **Color**: `#E31D1B` (etiqueta `colour` de OSM).
- **Integración física**: El Recreo, Quitumbe, Morán Valverde y El Labrador son multimodales con el Trolebús y la Ecovía. La Alameda y El Ejido quedan cerca de las paradas homónimas del Trolebús.

### 2.2 Trolebús (EPMTPQ, red "Metrobus-Q")
- **C1 El Recreo – El Labrador**: 21 paradas, entre ellas El Recreo, Villaflora, Chimbacalle, Recoleta, Cumandá, Santo Domingo, Plaza Marín, Hermano Miguel, La Alameda, El Ejido, Mariscal, La Colón, Estadio, La Y y El Labrador.
- **C4 Quitumbe – La Colón**: 26 paradas.
- **C6 El Recreo – Quitumbe**: 14 paradas.
- **C2 Morán Valverde – El Labrador**: 31 paradas, solo de lunes a viernes.
- **Alimentadores** desde Morán Valverde (Q07 Guamaní, Q17 Girón-sur) y desde Quitumbe/El Recreo (Q12 Chillogallo).
- Color OSM `#8FD952`. El horario de cada circuito, [arriba](#horarios-del-trolebús-y-la-ecovía).

### 2.3 Ecovía (EPMTPQ)
- **E1 Terminal Sur (Guamaní) – Las Universidades** (23 paradas): Guamaní → Corredor Sur Oriental → El Recreo → Marín → Simón Bolívar → Eugenio Espejo → **De Las Universidades** (-0,2082, -78,4904), a unos 290 m de la EPN.
- **E1R** Terminal El Recreo – Terminal Sur.
- **E3 Río Coca – Playón de la Marín** (Av. 6 de Diciembre; paradas Galo Plaza y Manuela Cañizares a unos 650 m de la EPN).
- **E4 Playón de la Marín – Quitumbe** (Corredor Sur Oriental).
- **E2 Quitumbe – Río Coca**: la E4 y la E3 seguidas, 34 paradas.
- Color OSM `#FF0000`.

### 2.4 Corredores concesionados
- **Corredor Central Norte (MetroBus-Q)**, La Marín – La Ofelia (Av. América / 10 de Agosto): 18 paradas. La relación OSM está fragmentada, así que **se omitió el `shape`** y el mapa debe unir las paradas en orden. Sus alimentadores desde La Ofelia (Q08 Calderón, Q025 Carapungo, Q024 Carcelén Bajo) están en el dataset.
- **Corredor Sur Occidental T1**, Quitumbe – Seminario Mayor (Av. Mariscal Sucre): 19 paradas. Color no oficial `#F28C28`.
- El **Corredor Sur Oriental** se modela con las líneas Ecovía E1 y E4, que lo recorren.

### 2.5 Alimentadores (9)
Q08 La Ofelia–Calderón, Q025 La Ofelia–Carapungo, Q024 Carcelén Bajo–La Ofelia, Carapungo–Eloy Alfaro (Río Coca), Río Coca–Terminal Carcelén, Q07 Guamaní–Morán Valverde, Q12 Chillogallo, Q17 Girón (sur)–Morán Valverde y Q22 Río Coca–Cumbayá.

### 2.6 Buses urbanos (7)
- 061 CATAR El Ejido–Carcelén Bajo
- 031 Monserrat Marín–Carcelén Bajo
- 106 Paquisha El Condado–Marín
- 144 7 de Mayo Rocío de Guamaní–Marín
- 141 Metrotrans Guamaní–UCE–Estadio Olímpico
- 056 Quito Marín–Quitumbe (sin shape)
- 151 Transzeta Forestal Alta–Villaflora–Universidad Central (pasa a unos 250 m de la EPN)

Códigos según OSM (importación GEA 2019): **verificar vigencia en 2026**.

### 2.7 Interparroquiales (6)
- Vingala El Girón – Selva Alegre (Los Chillos)
- Libertadores del Valle El Girón – Camal de Conocoto
- Libertadores del Valle La Marín – La Salle – Los Cuarteles
- Trans Tumbaco Río Coca – La Morita
- Pifo Río Coca – Tumbaco – Pifo
- Sotranor Aeropuerto – Cumbayá – Miravalle – Quitumbe (sin shape)

Las dos líneas de **El Girón** (Av. 12 de Octubre / Patria) tienen paradas a menos de 250 m de la EPN.

---

## 3. Tarifas 2026

| Modo | General | Reducida (escuela, colegio, 65 años o más) | Discapacidad | Integración (`integratesWith`) |
|---|---|---|---|---|
| Metro | **0,45** (por verificar: hay notas que dicen 0,35) | 0,22 (5–17 años y ≥ 65) | 0,10 | ninguna (se paga aparte) |
| Trolebús | 0,35 | 0,17 | 0,10 | ecovia, alimentador |
| Ecovía | 0,35 | 0,17 | 0,10 | trolebus, alimentador |
| Corredores (CCN, Sur Occ.) | 0,35 | 0,17 | 0,10 (aprox.) | alimentador |
| Alimentador | 0,35 si se usa solo | 0,17 | 0,10 | trolebus, ecovia, corredor (incluido en el pasaje del troncal) |
| Bus urbano | 0,35 (congelado hasta el 31-dic-2026) | 0,17 | 0,10 | ninguna |
| Interparroquial | ≈ 0,50 (varía por tramo, 0,40–0,75) **no verificado** | ≈ 0,25 | — | ninguna |

- **Sistema Integrado de Recaudo (SIR)**: desde el 1-abr-2026, la **Tarjeta Ciudad** (con "Cuenta Ciudad") sirve para pagar el Metro, el Trolebús y la Ecovía. El efectivo sigue aceptándose, y se anunció el pago con cédula y QR. **Cada sistema se cobra por separado**: la "tarifa integrada" de USD 0,60, aprobada en 2020, sigue sin aplicarse en 2026.
- **Transbordo sin costo** dentro del sistema cerrado Trolebús/Ecovía/alimentadores en estaciones de integración (El Recreo, Quitumbe, Morán Valverde, La Y, El Labrador, Río Coca, Marín). Pasar del Metro al Trole o a la Ecovía implica salir y pagar otra vez.
- **Alza 2027**: el Concejo Metropolitano aprobó el 8-sep-2026 subir el pasaje a **0,40 desde el 1-ene-2027**, siempre que las operadoras cumplan 8 condiciones. Para buses eléctricos se fija 0,45. Se propone 0,20 para personas con discapacidad, punto con demanda de inconstitucionalidad pendiente.
- **La universidad paga completo.** La reducida es de escuela y colegio. La ordenanza de 2026 le da al Municipio cinco meses para estudiar si crea una tarifa para universitarios; los gremios estudiantiles proponen 0,20 ([Teleamazonas](https://www.teleamazonas.com/actualidad/reportajes-24horas/municipio-quito-analiza-tarifa-pasaje-universitarios-127835/), [Expreso](https://www.expreso.ec/quito/incremento-pasaje-quito-estudiantes-universitarios-plantean-tarifa-diferenciada-286963.html)).
- Marco legal del descuento: la LOTTTSV y las leyes orgánicas de Discapacidades y de las Personas Adultas Mayores establecen tarifas preferenciales en el transporte público (50 %).
- **Regla para el motor de costos**: sumar las tarifas por tramo; si dos tramos consecutivos son de modos incluidos en `integratesWith` y el transbordo ocurre en una estación, cobrar uno solo. El Metro siempre se cobra.

### 3.1 Tarifas por tramo (2027)

En los buses a los valles y a las parroquias se paga según dónde se sube y dónde se
baja. Los precios son los del
[anexo de la Ordenanza 127-2026](https://lupa.com.ec/wp-content/uploads/2026/11/Ordenanza-No-127-2026.pdf),
en el Registro Oficial, Edición Especial 1632. El 2 de enero de 2027 cotejamos con él, uno por
uno, los precios que habíamos tomado de la propuesta que publicó Primicias: coinciden.

- **La 247, San Juan – San Roque**, es un «servicio especial» de madrugada. La app la ofrecía
  todo el día.

- **66 líneas** tienen `sections`: 59 de las 75 interparroquiales y siete urbanas
  (098, 099, 207, 208, 245, 247 y 248). Las escribe `tools/section_fares.py`.
- **Cotejado el 1 de enero de 2027** con los cuadros que circulan entre los pasajeros:
  coinciden los de Los Chillos (237, 260, 261 y 262) y los del valle de Tumbaco.
- **La 099, la 207 y la 208** costaban 0,40 en la app hasta ese día. El anexo las llama
  «Ruta 24», «Ruta 61» y «Caspigasi – Panecillo»: 0,75, 0,70 y 0,60 de punta a punta. Lo
  hizo notar un comentario en redes, no nuestra revisión.
- **Transfloresta** cobra 0,45 hasta la Universidad Central según su propio aviso; el
  anexo solo la tiene hasta La Floresta, a 0,40.
- **En la Simón Bolívar** el anexo solo da precio desde las puntas de cada línea. Los de
  Quitumbe a los puntos cercanos salen de las otras líneas que comparten la avenida.
  Los que nadie publicó se estiman con lo que costaría partir un viaje más largo: nunca menos
  que esa diferencia (`splits` en `tools/section_fares.py`).
- **Dónde empieza cada tramo** es interpretación nuestra. El anexo nombra lugares
  («Conocoto»), no paradas, y cada parada toma el último lugar por el que pasó el bus.
  Cerca de un límite puede haber una diferencia de cinco o diez centavos.
- **Lo que el anexo no lista** cuesta el mínimo de su ruta, y nunca menos que un tramo
  suyo que sí esté.
- **Tres tramos salen dos veces con precios distintos.** Río Coca–Pifo (0,90 y 0,85) y
  Tumbaco–Aeropuerto (1,85 y 1,50): tomamos el más alto. Tumbaco–Puembo (1,15 y 0,60):
  0,60, el que encaja con los tramos vecinos.
- **Sin dato**, 16 siguen «por confirmar»: Cocotog, las dos de Kinara, La Hospitalaria, tres de
  Transsirena, dos de Guadalajara, tres de Libertadores del Valle y otras cuatro. Están en
  `UNLISTED`, en `tools/section_fares.py`.
- **247**: el anexo la describe como un servicio de madrugada. Falta confirmar si todo el
  día cuesta lo mismo.

#### Tres cuadros que circulan desde el 1 de enero de 2027

Los cotejamos fila por fila con el anexo el 2 de enero de 2027.

| Cuadro | Quién lo firma | Resultado |
| --- | --- | --- |
| [«Ruta 24»](https://www.facebook.com/photo/?fbid=1824738722997435&set=pcb.1824738772997430), pegado en un bus | Cita la ordenanza y el Registro Oficial | Coincide. La app ya cobra 0,75, 0,50 y 0,40 en la 099, y 0,70 en la 098 |
| [Transhemisféricos](https://www.facebook.com/photo/?fbid=1662827172525405&set=a.362595925881876) | Nadie: sale de una cuenta de TikTok que se declara «no oficial», con el escudo del Municipio | Coincide en la 207, la de Carapungo y las de tramo corto. Pone a El Panecillo el precio de Miraflores: el anexo dice 0,60 y 0,50, no 0,70 y 0,60 |
| [Quitumbe – Aeropuerto](https://www.facebook.com/photo/?fbid=1835565605244362&set=a.482770813857188) | Una página local; Facebook la marca como hecha con IA | No sirve: tiene viajes a 0,00 y cobra distinto de ida y de vuelta. Hasta Lumbisí el anexo dice 0,60, no 0,80; hasta Tumbaco, 0,90, no 1,20 |

- **Los alimentadores de La Ofelia al norte** son lo único nuevo. El cuadro de Transhemisféricos
  pide 0,85 de Calacalí a La Marín, 0,65 de Calacalí a El Condado y 0,60 desde La Pampa,
  Bicentenario y Rumicucho. Ni el anexo de 2026 ni
  [el de 2020](https://es.scribd.com/document/559359222/Ordenanza-Metropolitana-No-017-2020-Integracion-Subsistemas-Transporte-Anexos)
  (pág. 134) los nombran, y la ordenanza fija una sola tarifa para el Metrobús-Q. Pero
  [una guía de San Antonio](https://sanantoniovirtual.com/como-llegar-a-la-mitad-del-mundo.php) y
  [un hospedaje del Pululahua](https://pululahua-ecolodge.com/geting_here/) ya daban 0,45
  cuando el pasaje era 0,35. La app mantiene 0,40 y avisa (`PRICE` en `tools/trust.py`).
  Falta preguntarle a la Secretaría de Movilidad.
- **Catequilla – San José de Pomasqui** cuesta 0,40 según el anexo. La app lo daba por confirmar.
- **La Ofelia – Mitad del Mundo** es, en la lista del Municipio, «Ofelia – 13 de Junio –
  Rumicucho». Su última parada se llamaba Mitad del Mundo y queda a 1,7 km del monumento:
  quien esperara ese nombre para bajar se pasaba. Ahora se llama Rumicucho.

#### Los que cruzan a otro cantón

Cóndorvall, Vingala, Marco Polo, Los Chillos y Amaguaña van de Quito a Rumiñahui o a
Mejía. No siguen la ordenanza de Quito sino a la ANT, que subió un 25 % sus tarifas desde
el 1 de agosto de 2026. Los precios de sus doce líneas salen del anexo 1 de la Resolución
020-DIR-2026-ANT, en el [Registro Oficial 359](https://esacc.corteconstitucional.gob.ec/storage/api/v1/10_DWL_FL/eyJjYXJwZXRhIjoicm8iLCJ1dWlkIjoiMzk2M2NlYTctYjY5OC00MjBiLTg1ZmYtZTc5MmNmNDc5ZGI5LnBkZiJ9) (desde la pág. 33). Hasta
la versión 2027.1.3 la app les ponía 0,50 a todas.

| Desde | San Rafael | Sangolquí | Más allá |
| --- | --- | --- | --- |
| La Marín, por la autopista | 0,58 | 0,65 | Inchalillo y Selva Alegre 0,72, San Fernando 0,79, Loreto y Los Tubos 0,86 |
| La Marín, por La Loma | 0,65 | 0,72 | Cotogchoa y Fajardo 0,79 |
| Universidad Central | 0,65 | 0,72 | Chaupitena 0,86 |
| Universidad Católica | 0,65 | 0,72 | San Fernando 0,86 |
| Quitumbe | 0,86 | 1,01 | |

- **Un viaje corto sobre la autopista** no está en el anexo. La app pone 0,43, el menor del
  valle: en agosto cobraban 0,44 del puente 2 o de Conocoto a La Marín
  ([Primicias](https://www.primicias.ec/quito/alza-pasaje-buses-quito-loschillos-ant-municipio-usuarios-129449/)).
  Los pasajeros lo discuten, porque ese viaje no sale de Quito; la ANT no respondió.
- **Quien sube en un puente** hacia el valle paga en la app como desde La Marín o la
  universidad. Puede que le cobren menos.
- **Libertadores del Valle, Termas Turis y Expresantisana** sí dependen del Municipio y
  siguen en el anexo 1.2. Por eso cuestan menos en los mismos tramos.
- **Chaupitena** está junto a la entrada a Fajardo: tomamos su precio para Fajardo.

---

## 4. Caso El Recreo → EPN

- **Origen**: CC El Recreo (-0,2526, -78,5222).
- **Destino**: Escuela Politécnica Nacional, Ladrón de Guevara E11-253 (-0,2105, -78,4891).

**Paradas cercanas en el dataset:**

| Lado | Parada | Distancia | Líneas |
|---|---|---|---|
| Origen | Trole El Recreo | 89 m | C1, C4 |
| Origen | Ecovía El Recreo | 126 m | E1, E4, C6 |
| Origen | Sur El Recreo | 151 m | E1R, Q12, 141, 144 |
| Origen | Metro El Recreo | 202 m | L1 |
| Destino | Andina | 178 m | Vingala, LV-GC |
| Destino | Las Universidades | 234 m | Vingala, LV-GC |
| Destino | Parada s/n | 248 m | 151 |
| Destino | Ecovía De Las Universidades | 289 m | E1 |
| Destino | Ecovía Galo Plaza / Manuela Cañizares | 642 / 671 m | E3 |
| Destino | Metro El Ejido | 909 m | L1 |

**Itinerarios (tiempos estimados en hora pico, caminata a 5 km/h con factor 1,3):**

1. **Metro (el más rápido, unos 30 min, USD 0,45 / 0,22 reducida)**
   - Caminar 200 m al Metro El Recreo: unos 3 min.
   - Esperar unos 2–3 min.
   - Viajar 4 estaciones (La Magdalena, San Francisco, La Alameda, El Ejido), unos 6,5 km: unos 10–11 min.
   - Salir por El Ejido y caminar unos 1,2 km hacia el este por Av. Patria y la zona de la Casa de la Cultura hasta Ladrón de Guevara: unos 14 min.
2. **Ecovía E1 directa (la de menos caminata, unos 33–36 min, USD 0,35 / 0,17)**
   - Caminar 130 m a la estación Ecovía El Recreo: unos 2 min.
   - Esperar unos 3–5 min.
   - Viajar 7 paradas (Chimbacalle, Teatro México, Playón de la Marín, Marín Central, Simón Bolívar, Eugenio Espejo, De Las Universidades), unos 6,4 km: unos 22–23 min.
   - Caminar 290 m hasta la EPN: unos 4–5 min.
   - Es la mejor opción por `fewestTransfers` y `cheapest` con caminata mínima.
3. **Trolebús C1 + caminata (unos 45 min, USD 0,35 / 0,17)**
   - Caminar 90 m al Trole El Recreo.
   - Viajar en C1 10 paradas hasta El Ejido, unos 6,3 km: unos 24 min, más 2 min de espera.
   - Caminar unos 1,6 km a la EPN: unos 19 min.
   - Variante: bajar en Plaza Marín y caminar 350 m a la Ecovía Marín Central para tomar la E1 o la E3. Ese transbordo se modela como integrado sin costo, pero está por verificar en campo.

La alternativa con bus urbano es la 151 (Villaflora → Universidad Central, que pasa a 250 m de la EPN). Su trazado no toca directamente El Recreo, así que requiere caminar unos 600–900 m o hacer un transbordo.

---

## 5. Tecnologías de mapas dinámicos (estilo Strava)

> Esta comparación es de noviembre. La app usa MapLibre con un PMTiles propio que viaja
> dentro de ella: [El mapa de fondo](#el-mapa-de-fondo).

**Cómo lo hace Strava**, según sus blogs de ingeniería y anuncios públicos:
- Usa mapas vectoriales de **Mapbox** (Mapbox GL / SDK móviles) con estilos propios.
- El **Global Heatmap** se genera agregando miles de millones de puntos GPS de actividades públicas. Se rasteriza en teselas precalculadas ("heat tiles") con normalización por percentiles y se sirve como capa raster sobre el mapa base.
- La animación de rutas (dibujo progresivo y "Flyover" 3D) se hace interpolando la polilínea en el cliente, con un *line-trim*/*line-progress* o reconstruyendo la polilínea por fotograma y moviendo la cámara.

**Técnicas trasladables a Flutter:**
- Dibujo progresivo: un `AnimationController` recorta la polilínea a una distancia acumulada `t × L`.
- *Glow*: dos polilíneas superpuestas (ancha y translúcida, y otra fina).
- Marcador que sigue la ruta por interpolación.
- Heatmap de reportes mediante una capa de círculos con opacidad o el plugin `flutter_map_heatmap`.

| Opción Flutter | Licencia / costo | API key | Tiles | Animación y rendimiento | Pros | Contras |
|---|---|---|---|---|---|---|
| **flutter_map** + `latlong2` | BSD-3, gratis | No | Raster OSM/CARTO/MapTiler; vectorial con plugin `vector_map_tiles` | Widgets Dart puros; `PolylineLayer` fácil de animar | Sin key, 100 % Dart, funciona en web, comunidad grande | Raster pixelado al rotar; la política de uso de tile.openstreetmap.org prohíbe el uso intensivo (no apto para producción con muchos usuarios); 3D limitado |
| **maplibre_gl** (MapLibre Native) | BSD, gratis | No (depende del proveedor de tiles) | Vectorial (MVT, PMTiles), estilos MapLibre/Mapbox v8 | GPU, 60 fps, rotación e inclinación, *line-gradient* | Calidad tipo Strava sin vendor lock-in; teselas propias (Protomaps) baratas | Plugin con menos madurez; API asíncrona por *platform channels*; web con limitaciones |
| **mapbox_maps_flutter** | Propietario; gratis hasta unos 25 000 MAU/mes en móvil, luego unos USD 4 por 1 000 MAU (verificar en mapbox.com/pricing) | Sí (token y tarjeta) | Vectorial Mapbox Streets, 3D, terreno | El mejor: *line-trim-offset*, cámara, 3D | Igual que Strava; Studio para estilos | Costo y facturación sin tope; lock-in; requiere tarjeta |
| **google_maps_flutter** | Maps SDK móvil: mapas dinámicos sin cargo en el plan vigente (verificar); otras APIs (Directions, Places) se pagan | Sí (proyecto de Cloud con facturación) | Google (raster/vector interno) | Polilíneas sí; animación manual; estilos *cloud-based* | Datos de POI y Street View familiares para el usuario | Requiere cuenta de facturación; poca personalización; no se puede cachear offline; términos restrictivos |

**Recomendación:**
- **Prototipo estudiantil sin presupuesto**: `flutter_map` con teselas **CARTO Voyager/Positron** o OSM estándar (con `userAgentPackageName`, caché moderada y atribución visible "© OpenStreetMap contributors, © CARTO"). La animación tipo Strava se hace sobre `PolylineLayer`. No requiere key ni tarjeta.
- **Ruta a producción**: migrar a **MapLibre** con teselas vectoriales autoalojadas. Un PMTiles de Ecuador generado con Planetiler/Protomaps se sirve desde un CDN u object storage por unos pocos dólares al mes, o se usa MapTiler (plan gratuito limitado, después de pago). Se mantienen la atribución ODbL y los estilos propios. Mapbox solo se justifica si hace falta 3D/terreno de alta gama y hay presupuesto.

---

## 6. Datos y algoritmos

- **GTFS (General Transit Feed Specification)** estático es el estándar de facto (MobilityData, gtfs.org).
  - Archivos: `agency.txt`, `stops.txt`, `routes.txt`, `trips.txt`, `stop_times.txt`, `calendar.txt`/`calendar_dates.txt`, `shapes.txt`, `frequencies.txt` (útil en Quito, donde se opera por frecuencia) y `transfers.txt`.
  - Las tarifas van en `fare_attributes`/`fare_rules` o en **GTFS-Fares v2** (`fare_products`, `fare_leg_rules`, `fare_transfer_rules`, adecuado para modelar "Trole↔Ecovía gratis, Metro aparte").
  - El esquema JSON de este prototipo se diseñó para mapearse 1:1 a GTFS: `stops` → `stops.txt`, `lines` → `routes` + `trips` + `shapes`, `headwayMin` → `frequencies.txt`.
- **GTFS-Realtime** (Protocol Buffers) tiene tres entidades: `TripUpdates` (ETAs), `VehiclePositions` (GPS de flota) y `ServiceAlerts` (incidencias). Es la vía para integrar el GPS de flota de la EPMTPQ o los reportes ciudadanos agregados.
- **Disponibilidad en Quito**: no encontramos un GTFS oficial público y vigente para Quito. Queda pendiente revisar el portal de datos abiertos del MDMQ y la Mobility Database. Moovit y Google tienen datos propios no abiertos. La fuente abierta más completa es OSM (relaciones `route=*`), aunque desigual: la importación de 2019 tiene trazados sin paradas.
- **RAPTOR** (*Round-bAsed Public Transit Optimized Router*, Delling, Pajor y Werneck, Microsoft Research, 2012):
  - Trabaja por **rondas**: la ronda *k* da las mejores llegadas con *k* viajes, sin colas de prioridad, recorriendo rutas y no un grafo.
  - Produce de forma natural el frente Pareto **(tiempo de llegada, nº de transbordos)**.
  - **McRAPTOR** añade criterios como el costo o la caminata, y **rRAPTOR** (*range*) calcula perfiles por ventana horaria.
  - Para redes por frecuencia (sin `stop_times` exactos) se aproxima con espera = headway/2, que es lo que hace el motor del prototipo.
  - Alternativa: CSA (*Connection Scan Algorithm*).
- **OpenTripPlanner 2 (OTP2)** es un planificador *open source* (LGPL) que consume **GTFS + OSM**. Su núcleo de transporte usa **Range-RAPTOR multicriterio**. Expone GraphQL (GTFS API) y soporta GTFS-RT. Es el camino natural a producción: backend OTP2 con el GTFS de Quito y la app consultando su API. Otras opciones: MOTIS, R5 (Conveyal) y Navitia.

### 6.1 Buscador «¿A dónde vas?» (19-nov-2026)

- **Datos de lugares**: [Overture Maps Places](https://docs.overturemaps.org/guides/places/), versión 2026-12-16.
  - Licencia CDLA Permissive 2.0 / Apache 2.0. Desde el 27-dic-2026 las esquinas salen de OpenStreetMap, así que el archivo resultante se comparte con ODbL. La atribución va en «Fuentes de datos».
  - Se leyeron solo los datos dentro del recuadro de Quito, directamente del Parquet público en AWS con DuckDB: unos 12 min.
  - `database/tools/build_places.py` filtra y genera el archivo de la app:
    - quita confianza < 0,6, cerrados, duplicados a < 55 m y los aeropuertos mal geolocalizados;
    - quita los hospitales, plazas, museos, estadios, centros comerciales y parques conocidos
      que aparecen lejos de donde están según OpenStreetMap (había unos cuarenta);
    - quita 234 negocios amontonados en 4 puntos: ahí pone la fuente las direcciones que no encontró (22-dic-2026);
    - traduce 188 categorías al español, con subcategorías como Pizzería o Chifa;
    - escribe los nombres como los escribiría una persona (`tools/place_names.py`, 23-dic-2026): sin adornos, emojis, mayúsculas gritadas ni las descripciones en sueco que traían ríos y cerros. Cambia unos 1.550;
    - lleva a su esquina a los negocios cuya posición queda lejos de la que dice su propia dirección (`tools/corners.py`, 27-dic-2026): 896;
    - genera `assets/data/places_uio.json`: 32.941 lugares, 2,7 MB, en columnas.
  - Se regenera cada mes, con cada versión de Overture.
- **Lugares conocidos** (22-dic-2026): `data/known_uio.json`, 3.073 lugares de OpenStreetMap (ODbL), en un archivo aparte de los de Overture para que cada uno conserve su fuente.
  - Overture tiene negocios, no barrios: «Tumbaco» daba primero una tienda, y «Quicentro Norte», nada útil. OpenStreetMap sí tiene parroquias, barrios, hospitales, universidades y edificios públicos.
  - `tools/build_known.py` elige por etiqueta y nombre, junta los repetidos, añade la zona («sur de Quito») y los nombres que usa la gente.
  - La fama (0–100) es un criterio nuestro según el tipo de lugar, su tamaño y si está en Wikidata. No es una medición.
  - Entre barrios que se llaman igual va primero el que tiene más paradas a 900 m. «La Magdalena» llevaba a un caserío de Calacalí y «San Blas» al sur (27-dic-2026).
  - Unos 75 sectores que la gente nombra y el mapa no dibuja (`SECTORS`) van donde al menos dos cosas con ese nombre están juntas: una parada, un parque, una escuela. Quedaron fuera los que no tienen esa evidencia: El Censo, Aida León, Cuatro Ases, Altamira.
- **Direcciones concretas** (27-dic-2026): `data/sites_uio.json`, 7.622 lugares de OpenStreetMap que no están en los otros dos: 1.024 edificios, 321 conjuntos residenciales, oficinas, notarías, UPC, colegios, canchas, monumentos y locales.
  - Lo que dura (un edificio, una escuela) entra aunque su dato sea viejo. Un local, solo si se editó desde 2022: casi todos vienen de una importación de 2016 y muchos ya cerraron.
  - Fuera de la ciudad, la dirección dice el pueblo («Av. de los Shyris, Sangolquí»). `tools/towns.py` lo saca de los límites de 32 parroquias dibujados en OpenStreetMap: hay avenidas que se llaman igual en Quito y en el valle.
  - No se copió nada de Google Maps, sus condiciones no lo permiten. Sirvió para saber qué tipo de lugar nos faltaba; el nombre y la posición salen de fuentes abiertas.
- **Qué tan bien encuentra** (27-dic-2026): se midió con nombres escritos de memoria, sin mirar antes los datos. La primera tanda, de 93, dio bien en el primer resultado 78 (84 %), y la segunda, de 186, unos 150 (81 %), contando como fallo también los nombres que ninguna fuente confirma. Los fallos con fuente se corrigieron después de medir. No son una muestra al azar: son lugares que un quiteño conoce.
- **Aperturas 2026**: `assets/data/places_curated_uio.json`, verificadas a mano en prensa y fuentes municipales.
  - Solo hechos (nombre, dirección, fecha) más el enlace a la fuente.
  - No se hace *scraping* de comentarios de personas (LOPDP).
  - `approx` marca las posiciones tomadas de un punto de referencia cercano.
  - Se descartó la descarga masiva desde Overpass, cuyos límites públicos son 10.000 consultas/día, y Foursquare OS Places, que ahora exige registro.
- **Motor** (`lib/features/routing/application/place_index.dart`):
  - **Índice invertido**:
    - vocabulario ordenado, donde una búsqueda binaria da el rango de palabras con un prefijo;
    - listas de *postings* y los tokens propios de cada lugar, en `Int32List`;
    - la consulta toma candidatos de la palabra más selectiva y verifica las demás. Tarda < 15 ms sobre los 30.000 lugares.
  - **Normalización**: sin tildes; quita palabras vacías como «de», «la» o «avenida»; pliega sinónimos de Quito («cc» = «centro comercial», «diez» = «10», «sto» = «santo»).
  - **Errores de tipeo**: distancia de edición OSA (Damerau-Levenshtein restringida) contra el *prefijo* de cada palabra. Tolera 1 edición en palabras de 4 a 7 letras y 2 desde 8. Solo se aplica cuando el prefijo exacto casi no da resultados.
  - **Ranking**: coincidencia de texto (nombre 1, dirección/categoría 0,6), más bonos por empezar igual y por cubrir el nombre, más prioridad de la fuente (guardado > lugar conocido > parada > negocio), más popularidad o confianza (0,35 × prior), más cercanía 0,4 × e^(−d/4 km).
  - **Esquinas «A y B»**: primero busca el cruce exacto de las dos calles en `roads_uio.json`, resolviendo la intersección de segmentos en proyección local en metros. Si no lo encuentra, toma el consenso (mediana y luego media) de las direcciones de negocios que nombran ambas calles. Por ejemplo, «10 de Agosto y Colón» se ubica con 9 direcciones.
- **Rutas (para el futuro)**: el McRAPTOR actual basta para una red por frecuencias. Con GTFS con horarios, la combinación más rápida conocida es ULTRA + Trip-Based (KIT, «Integrating ULTRA and Trip-Based Routing»), unas 4× más rápida que ULTRA-RAPTOR en transbordos ilimitados. En el mapa, MapLibre ya simplifica geometrías por zoom; si se muestran miles de negocios, conviene agruparlos (*clustering*) en una fuente GeoJSON.

---

## 7. Retroalimentación en tiempo real (crowdsourcing)

**Modelos de referencia:**
- **Waze** combina datos pasivos (velocidad GPS de usuarios con la app abierta, anonimizados) con **reportes activos** (tráfico, accidente, policía). Cada reporte tiene tiempo de vida, y otros usuarios cercanos lo **confirman o descartan** ("¿Sigue ahí?"). La reputación o nivel del usuario pondera su peso.
- **Moovit** se apoya en una comunidad de editores (*Mooviters*) que mapea líneas y paradas donde no hay GTFS. Además usa señales pasivas de pasajeros (velocidad y posición mientras se viaja) para estimar ETAs e infiere qué línea toma el usuario.

**Propuesta para MuéveteUIO** (tipos de reporte: bus lleno, demora o no pasa, desvío o cierre, inseguridad, unidad accesible, parada en mal estado):
- **Anti-spam y calidad:**
  - Límite de tasa por dispositivo, por ejemplo 1 reporte cada 2 min y 20 por día.
  - Verificación de proximidad: el reportante debe estar a ≤ 150 m de la parada o línea reportada en el momento del reporte (usando la ubicación sin almacenarla).
  - **Quórum**: un reporte se muestra como "confirmado" con ≥ 2 confirmaciones independientes, o con 1 de un usuario de alta reputación.
  - **Decaimiento temporal** (TTL de 15–30 min según el tipo; el peso cae exponencialmente).
  - **Reputación** basada en el historial de reportes confirmados frente a descartados.
  - Detección de anomalías: ráfagas desde la misma red o el mismo dispositivo, y velocidad imposible.
  - En producción, **Play Integrity API** para atestiguar el dispositivo.
  - Moderación de texto libre (lista de palabras o, mejor, sólo categorías predefinidas).
- **Privacidad (LOPDP):**
  - Reportes **anónimos**: un ID de instalación aleatorio y rotativo, sin cuenta obligatoria.
  - Ubicación **redondeada** o ajustada a la parada (geohash de unos 150 m).
  - No se guardan trazas continuas.
  - Retención mínima: el detalle del reporte se borra a las 24 h y sólo se conservan agregados estadísticos.
  - Consentimiento explícito y granular para la ubicación, pedido en contexto y nunca al arrancar.
  - Política de privacidad en español y opción de borrar los datos.
- **Arquitectura futura**:
  - Ingesta en Firebase/Firestore o en un backend propio.
  - Agregación por (línea, parada, ventana de 5 min).
  - Publicación como **GTFS-RT ServiceAlerts / TripUpdates** para que otras apps o la propia OTP2 los consuman.

---

## 8. Normas y estándares

| Norma | Aplicación en MuéveteUIO |
|---|---|
| **WCAG 2.2** (W3C, Recomendación del 5-oct-2023), nivel AA | Contraste de texto 4.5:1 (1.4.3) y 3:1 en componentes y polilíneas (1.4.11); objetivos táctiles ≥ 24×24 px (2.5.8, nuevo en 2.2), y en Android se usan **48 dp** según Material; foco no oculto (2.4.11); arrastre con alternativa (2.5.7: el mapa debe ofrecer botones de zoom); autenticación accesible (3.3.8); texto escalable hasta 200 %. Los colores de marca claros (Trole `#8FD952`) necesitan borde o contorno oscuro para cumplir 3:1 sobre el mapa. |
| **Material Design 3** | Esquema dinámico y tokens; modo oscuro; componentes `NavigationBar`, `SearchBar` y `BottomSheet`; Flutter usa M3 por defecto (`useMaterial3`). |
| **Google Play – Target API 2026** | Desde el **31-ago-2026**, las apps nuevas y las actualizaciones deben apuntar a **Android 16 (API 36)**; las apps existentes, a API ≥ 35 para seguir disponibles. Además: formulario de *Data safety*, declaración de permisos de ubicación (sólo `ACCESS_FINE`/`COARSE` en primer plano) y política de cuentas de usuario. |
| **LOPDP Ecuador** (Ley Orgánica de Protección de Datos Personales, R.O. 5.º Supl. 459, 26-may-2021) y su Reglamento General (2023) | La ubicación es un dato personal. Requiere base legal (consentimiento libre, específico, informado e inequívoco), minimización, finalidad, conservación limitada, seguridad, derechos de acceso, rectificación, eliminación, oposición y portabilidad, y evaluación de impacto si hay tratamiento a gran escala. Autoridad: Superintendencia de Protección de Datos Personales. Si hay proveedores fuera del país (Firebase), aplican las reglas de transferencia internacional. |
| **OpenStreetMap ODbL 1.0** | Atribución visible "© OpenStreetMap contributors" en el mapa y en "Acerca de". Si se redistribuye una base derivada (como este JSON), debe ofrecerse bajo ODbL (*share-alike*). Hay que respetar la [Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/) (User-Agent identificable, sin descarga masiva). |
| **GTFS / GTFS-RT** (gtfs.org, MobilityData) | Formato objetivo de intercambio de datos (ver §6). |
| **NTE INEN** (Servicio Ecuatoriano de Normalización) | **NTE INEN 2292** (accesibilidad al medio físico – transporte), **NTE INEN 2205** (bus urbano – requisitos, incluidos los espacios para personas con discapacidad) y **NTE INEN 2239** (accesibilidad – señalización). Sirven de referencia para los íconos de "unidad accesible" y la señalética de paradas. Versión vigente **por verificar**. |
| **LOTTTSV**, **Ley Orgánica de Discapacidades** y **Ley Orgánica de las Personas Adultas Mayores** | Fundamento de las tarifas preferenciales del 50 % para adultos mayores y personas con discapacidad. |

---

## 9. Limitaciones y datos por verificar

1. **Tarifa del Metro**: 0,45 según Expreso y El Comercio (2026), 0,35 según Teleamazonas tras el SIR. Hay que confirmarla con la EPMMQ.
2. **Horarios y frecuencias** de los corredores y de 60 líneas son **aproximados**. Las demás llevan el de su [contrato](#los-contratos-de-operación) o el que [publica la compañía](#las-líneas-que-nadie-ha-mapeado). Los del Metro, el Trolebús, la Ecovía y sus alimentadores [sí tienen fuente](#horarios-del-trolebús-y-la-ecovía).
3. **Paradas deducidas** en 155 líneas, de las que hay en la acera por donde pasa el bus. Pueden ser de otras líneas o faltar alguna.
4. **Esquinas en vez de paradas** donde nadie ha mapeado ninguna. Llevan `approx: true`.
5. **Recorrido supuesto** en 8 líneas que nadie ha mapeado: pasa por las calles más probables entre los puntos anunciados.
6. **Vuelta sin mapear** en 15 líneas: se muestra por las mismas calles que la ida, y la ficha lo dice.
7. **Parroquia** de cada parada asignada por centroide aproximado (sólo etiqueta).
8. **Tarifas interparroquiales**: hasta el 31-dic-2026, ≈ 0,50 sin fuente oficial. Desde 2027 salen de un anexo publicado por la prensa ([§3.1](#31-tarifas-por-tramo-2027)); el límite de cada tramo es nuestro.
9. **Faltan** los circuitos nocturnos y las rutas de [Qué falta](#qué-falta).
10. **Ecovía E1 "Las Universidades"**: la confirmamos sólo con OSM (relación 12110365). Hay que verificar en campo que opera en 2026 y su frecuencia.
11. **Campos extra** en `lines[]`: `notes` y `lengthKm`, que no estaban en el contrato original; el *loader* debe ignorarlos si no los usa. `fares[]` incluye `integratesWith`, según lo pedido por el agente core.

---

## 10. Fuentes (consultadas el 16/17-nov-2026)

**Datos geográficos**
- OpenStreetMap, relaciones `route=subway|trolleybus|bus` en Quito (© colaboradores de OpenStreetMap, ODbL 1.0) – https://www.openstreetmap.org/copyright ; API `https://api.openstreetmap.org/api/0.6/relation/{id}/full.json`
  - Metro L1 [10121322](https://www.openstreetmap.org/relation/10121322)
  - Trole C1 [12113848](https://www.openstreetmap.org/relation/12113848), C4 [85965](https://www.openstreetmap.org/relation/85965), C6 [12113852](https://www.openstreetmap.org/relation/12113852)
  - Ecovía E1 [12110365](https://www.openstreetmap.org/relation/12110365), E1R 12110381, E3 2025942, E4 12113855
  - CCN 2021069 y Sur Occidental 2907995
  - Alimentadores y buses: 6427507, 6427446, 6427385, 6423398, 3590823, 6425344, 3595144, 86026, 3589574, 6422901, 6433081, 6427514, 6425969, 6422603, 6425174, 6425383
  - Interparroquiales: 6290054, 6306045, 6280581, 6292413, 6289406, 6287597
- Overpass API – https://overpass-api.de/api/interpreter (listado de relaciones y nodos `highway=bus_stop`)

**Prensa y fuentes oficiales**
- Expreso, "Guía Metro de Quito 2026: tarifas, estaciones, horarios" (03-jun-2026) – https://www.expreso.ec/quito/guia-metro-quito-tarifas-estaciones-horarios-recargar-tarjeta-ciudad-2026-284362.html
- Primicias, Tarjeta Ciudad en Trole, Ecovía y Metro (31-mar-2026) – https://www.primicias.ec/quito/pasaje-tarjeta-ciudad-paradas-estaciones-trole-ecovia-metro-119361/
- El Diario, SIR unifica pagos (01-abr-2026) – https://www.eldiario.ec/quito/sistema-integrado-de-recaudo-unifica-pagos-en-metro-trolebus-y-ecovia-en-quito-01042026/
- El Comercio, Qué implica el SIR – https://www.elcomercio.com/actualidad/quito/que-implica-usuario-implementacion-sistema-integrado-recaudo-quito/
- Expreso, ¿y la tarifa integrada? – https://www.expreso.ec/quito/quito-ya-tiene-un-sistema-de-recaudo-y-la-tarifa-integrada-278682.html
- Primicias, tarifa integrada USD 0,60 (aplazada) – https://primicias.ec/noticias/quito/pasaje-tarifa-integrada-metro-trole-ecovia-buses
- El Mercurio, aprueban alza del pasaje (08-sep-2026) – https://elmercurio.com.ec/nacional/2026/09/08/aprueban-alza-del-precio-del-pasaje-en-quito/
- Extra, pasaje a 0,40 desde enero de 2027 – https://www.extra.ec/noticia/quito/pasaje-bus-quito-subira-0-40-enero-2027-asi-funcionara-aumento-162240.html
- El Diario, pasaje 0,35 y 0,45 para buses eléctricos (04-jun-2026) – https://www.eldiario.ec/lamarea/quito-mantiene-el-pasaje-urbano-en-0-35-y-fija-una-tarifa-de-0-45-para-futuros-buses-electricos-04062026/
- Primicias, demanda por tarifa para personas con discapacidad – https://www.primicias.ec/quito/alza-pasaje-demanda-corte-constitucional-personas-discapacidad-tarifa-preferencial-133133/
- Metro de Quito, Boletín estadístico abril 2026 – https://metrodequito.gob.ec/wp-content/uploads/2026/05/BOLETIN-ABRIL-2026_-1.pdf
- El Diario, demoras en la frecuencia del Metro (09-abr-2026) – https://www.eldiario.ec/quito/mantenimiento-en-el-metro-de-quito-genera-demoras-en-la-frecuencia-de-trenes-09042026/
- Pasajeros de Quito, horarios del Trolebús, la Ecovía y los alimentadores (22-ago-2025) – https://pasajeros.quito.gob.ec/?p=11936
- El Comercio, horarios del Trolebús y la Ecovía en feriados de 2026 – https://www.elcomercio.com/actualidad/quito/horarios-del-trolebus-y-ecovia-feriado-quito-2026/

**Tecnología y normas**
- Google Play, requisitos de target API – https://developer.android.com/google/play/requirements/target-sdk y https://support.google.com/googleplay/android-developer/answer/11926878
- Mapbox, precios del SDK móvil – https://docs.mapbox.com/android/maps/guides/pricing/ (cifras de MAU según terceros; verificar en mapbox.com/pricing)
- WCAG 2.2 – https://www.w3.org/TR/WCAG22/
- Material 3 – https://m3.material.io/
- GTFS / GTFS-Realtime – https://gtfs.org/
- OpenTripPlanner 2 – https://docs.opentripplanner.org/
- Delling, Pajor, Werneck, "Round-Based Public Transit Routing" (ALENEX 2012 / Transportation Science 2015)
- OSM Tile Usage Policy – https://operations.osmfoundation.org/policies/tiles/
- LOPDP Ecuador (Registro Oficial, 26-may-2021) – https://www.finanzas.gob.ec/wp-content/uploads/downloads/2021/06/Ley-Organica-de-Proteccion-de-Datos-Personales.pdf (por verificar URL)
- Strava Engineering, "Building the Global Heatmap" (2017) – https://medium.com/strava-engineering
