# Base de datos de MuéveteUIO

PostgreSQL 18 + PostGIS: la red de transporte de Quito y lo que los pasajeros
cuentan de ella.

| Esquema | Qué guarda |
| --- | --- |
| `network` | Líneas, paradas y tarifas con fecha de vigencia. Datos abiertos (ODbL). |
| `live` | Reportes, avisos y tiempos aprendidos. Anónimo por diseño. |

## Empezar

Solo hace falta Docker.

```bash
scripts/db up      # arranca, migra y carga data/transit_uio.json
scripts/db test    # pgTAP
scripts/db psql
```

## Cambiar algo

- **Esquema**: una migración nueva `migrations/V00N__que_hace.sql`. Las que ya
  están en `main` no se editan. Después, `scripts/db schema`.
- **Red o tarifas**: `data/transit_uio.json` es la única fuente; la app lleva una
  copia para funcionar sin conexión. Un cambio de precio es una entrada nueva con
  `validFrom`, y se cierra la anterior con `validUntil`.
- **Qué tan seguro es un dato**: [docs/FUENTES.md](docs/FUENTES.md) dice cuánto vale cada tipo de
  fuente, y `tools/trust.py` hace la cuenta para cada línea y la deja en `trust`. Una línea que
  solo respaldan comentarios u otras apps no pasa `tools/check.py`.
- **Tarifas por tramo**: los buses a los valles y las parroquias cobran según dónde se
  sube y dónde se baja. Los precios y el inicio de cada tramo están en
  `tools/section_fares.py`; el programa los escribe en `sections`, dentro de cada línea.
- **Horarios del Trolebús y la Ecovía**: `tools/trunk_lines.py` tiene los que publica la
  operadora para cada circuito, y arma el C2 y la E2, que nadie ha mapeado. Un día sin
  servicio es `null`. Los feriados van como un domingo, salvo en las líneas con
  `cityHolidays`: las del Municipio tienen su propia regla (`migrations/V005`).
- **Recorridos y paradas**: se rehacen con el mapa de OpenStreetMap, no a mano.
  `tools/catalog.py` dice qué relación dibuja cada sentido de cada línea, y
  `tools/announced.py` tiene las líneas que se anunciaron y nadie ha mapeado. Las de
  `tools/contracts.py` salen de los contratos de las compañías con el Municipio: calle por
  calle (`tools/by_street.py`), con su horario oficial.
- **Paradas aproximadas**: donde nadie ha mapeado paradas, `update_lines.py` pone esquinas
  por las que pasa el bus, con `approx: true`.


  ```bash
  python -I tools/osm_pbf.py ecuador-latest.osm.pbf calles.json  # de download.geofabrik.de
  python -I tools/towns.py ecuador-latest.osm.pbf parroquias.json   # junto a calles.json
  python -I tools/update_lines.py calles.json --write
  python -I tools/trunk_lines.py --write
  python -I tools/name_stops.py calles.json --write
  python -I tools/section_fares.py --write
  python -I tools/osm_dates.py   # cuándo se editó cada recorrido
  python -I tools/trust.py --write
  python -I tools/build_walk.py calles.json relieve ecuador.osm.pbf 2026-12-21   # fecha del mapa
  python -I tools/build_known.py ecuador-latest.osm.pbf 2026-12-21
  python -P tools/build_places.py build quito_places.parquet calles.json alone
  python -I tools/build_sites.py ecuador-latest.osm.pbf calles.json 2026-12-21
  python -P tools/build_places.py build quito_places.parquet calles.json
  python -I tools/build_map.py ecuador-latest.osm.pbf 2026-12-21
  python -I tools/build_relief.py relieve10 relieve
  python -I tools/check.py
  ```

  Solo hace falta Python 3 (y `duckdb` para `build_places.py`). El orden importa:
  cada archivo de lugares deja fuera lo que ya tiene el anterior. Repetirlo con el
  mismo mapa da el mismo archivo.
- **Caminatas**: `data/walk_uio.bin` son las calles a menos de 2 km de una parada,
  con su nombre y su altura, para que la app calcule caminatas reales y las explique
  calle por calle sin conexión. Una vereda dibujada aparte toma el nombre de la calle
  que acompaña, y van marcados los puentes peatonales, las avenidas y lo que queda
  a espaldas de todos (senderos, callejones, pasos bajos). En las esquinas va también
  con qué guiarse («la iglesia San Blas», «el mercado»): qué cuenta y cómo se dice
  está en `tools/landmarks.py`. `relieve` es una carpeta con los
  [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) de Quito
  (`terrarium`, zoom 13, `13_<x>_<y>.png`). Si cambian las paradas, se rehace.
- **Lugares**: `data/known_uio.json` son los barrios, hospitales, universidades,
  centros comerciales y demás sitios que se conocen por su nombre, con sus otros
  nombres («Quicentro Norte», «HCAM»). Los apodos están en `SPOKEN`, dentro de
  `tools/build_known.py`; si el mapa cambia un nombre de esa lista, el programa avisa.
  Los sectores que el mapa no dibuja («El Inca», «La Colmena») están en `SECTORS`: cada
  uno va donde se juntan dos o más cosas que llevan su nombre.
- **Direcciones concretas**: `data/sites_uio.json` son los edificios, conjuntos,
  oficinas, colegios, notarías, canchas y locales con nombre propio que nadie más tiene.
  Lo que dura entra siempre; un local, solo si alguien lo revisó desde 2022.
- **Negocios**: `tools/build_places.py` arma los de Overture Maps y los deja en
  `../mobile/assets/data/places_uio.json`. Al que está lejos de la esquina que dice su
  propia dirección lo lleva a esa esquina (`tools/corners.py`).
- **El pueblo en la dirección**: fuera de la ciudad, la dirección termina en su
  parroquia («Av. de los Shyris, Sangolquí»). Los límites los lee `tools/towns.py`.
- **Mapa**: `data/map_uio.pmtiles` es la ciudad que se ve debajo de los recorridos:
  calles, edificios, parques, quebradas, barrios y lugares conocidos, en 7,5 MB. Viaja
  dentro de la app, así que se ve completo sin señal y sin gastar datos. Sigue el
  esquema de [OpenMapTiles](https://openmaptiles.org/schema/) (CC-BY). `check.py`
  exige que haya calles debajo de cada parada.
- **Relieve**: `data/relief_uio.pmtiles` son las alturas con las que la app sombrea los
  cerros y las quebradas, en 2,1 MB. `relieve10` es otra carpeta de Terrain Tiles
  (`terrarium`, zoom 10, `10_<x>_<y>.png`, de 287 a 290 y de 510 a 514). El suelo no
  cambia: solo se rehace si la red crece fuera de la zona.
- El orden entre repositorios es siempre base de datos → API → clientes.

## ¿El bus está pasando?

`live.line_status(linea)` compara dos hipótesis con Bayes. Si la línea funciona,
esperar *w* minutos sin ver un bus tiene probabilidad `exp(-w/m)`, donde
`m = H/2 × (1 + CV²)` es la espera media para una frecuencia *H* irregular. Si no
funciona, la espera se explica sola. Hacen falta dos personas para decir
`posible_corte`, y ver pasar un bus borra las esperas anteriores.

Las probabilidades de partida (2 % y 5 %) y los CV por modo son supuestos, no
mediciones.

De dónde sale cada dato y qué falta verificar: [docs/INVESTIGACION.md](docs/INVESTIGACION.md).

## Lo que corrigen los pasajeros

`live.correction` guarda si el bus para de verdad en un sitio y qué ruta falta, con un voto por
teléfono y día. No cambia la red sola: `live.stop_votes` junta las paradas con 3 votos o más y
quien cuida los datos las revisa con las reglas de [docs/FUENTES.md](docs/FUENTES.md). Se borran
al año.

## Privacidad

No hay cuentas, teléfonos ni recorridos. `contributor` es un hash con un secreto
y el día: el mismo teléfono no se puede seguir de un día a otro. Los viajes
aprendidos no llevan coordenadas ni hora exacta, y nada se publica con menos de
5 aportes.

## Licencia

Código: © 2026 MuéveteUIO (github.com/Squierdan), todos los derechos reservados
([LICENSE](LICENSE)). Datos: ODbL 1.0 ([DATA-LICENSE](DATA-LICENSE)).
