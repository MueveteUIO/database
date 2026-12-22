# MuéveteUIO · database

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
- **Recorridos que faltan**: `tools/fill_shapes.py` los reconstruye sobre las
  avenidas y los recorridos conocidos de otras líneas, y los marca con
  `shapeInferred`, que la app muestra como «Recorrido estimado».
  `tools/check_fill.py` mide su acierto escondiendo recorridos reales: 86 % del
  trazado cae a menos de 40 m del verdadero (16 líneas, diciembre de 2026).
- El orden entre repositorios es siempre base de datos → API → clientes.

## ¿El bus está pasando?

`live.line_status(linea)` compara dos hipótesis con Bayes. Si la línea funciona,
esperar *w* minutos sin ver un bus tiene probabilidad `exp(-w/m)`, donde
`m = H/2·(1 + CV²)` es la espera media para una frecuencia *H* irregular. Si no
funciona, la espera se explica sola. Hacen falta dos personas para decir
`posible_corte`, y ver pasar un bus borra las esperas anteriores.

Las probabilidades de partida (2 % y 5 %) y los CV por modo son supuestos, no
mediciones.

De dónde sale cada dato y qué falta verificar: [docs/INVESTIGACION.md](docs/INVESTIGACION.md).

## Privacidad

No hay cuentas, teléfonos ni recorridos. `contributor` es un hash con un secreto
y el día: el mismo teléfono no se puede seguir de un día a otro. Los viajes
aprendidos no llevan coordenadas ni hora exacta, y nada se publica con menos de
5 aportes.

## Licencia

Código: © 2026 MuéveteUIO (github.com/Squierdan), todos los derechos reservados
([LICENSE](LICENSE)). Datos: ODbL 1.0 ([DATA-LICENSE](DATA-LICENSE)).
