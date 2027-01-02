# En quién confiamos, y cuánto

Un bus que la app promete y no pasa deja a alguien plantado en la calle. Por eso ningún
dato entra por una sola voz, y mientras menos tiene que perder quien lo dice, más se le
exige. `tools/trust.py` hace la cuenta para cada línea y `tools/check.py` no deja publicar
una que no la pase.

## Cuánto vale cada fuente

| Fuente | Puntos | Qué hace falta |
| --- | --- | --- |
| El Municipio, o la operadora pública con sus propias líneas | 3 | Nada más |
| El contrato que el Municipio firmó con la compañía | 2 | Alcanza justo |
| La compañía, con la línea que maneja | 2 | Alcanza justo |
| La ley que le fija el precio | 1,5 | Otra fuente: un precio no es un bus |
| La prensa, un estudio, OpenStreetMap | 1 | Otras dos |
| Otra app (Google Maps, Moovit), Wikipedia, un directorio | 0 | No cuenta: solo dice dónde buscar |
| El comentario de un pasajero | 1/3 | Todos juntos suman 1 como máximo |

- **3 o más**: línea confirmada. **2 o más**: respaldada. **Menos**: débil, y la app lo avisa
  antes de mandar a alguien a esperarla.
- **Cada quien cuenta una vez.** Diez diarios que copian el mismo boletín son un boletín, y
  cuarenta comentarios iguales pueden ser la misma cadena.
- **El contrato dice lo que la compañía tiene que hacer**, no lo que hace: por eso vale menos
  que un aviso del Municipio. Lo publica el Municipio, así que los dos cuentan como una voz.
- **Lo nuestro no cuenta.** Los buscadores ya devuelven nuestras páginas.
- **Lo viejo se gasta**: vale entero dos años, la mitad hasta los seis, y después nada. El
  precio y el contrato vigentes no envejecen: los reemplaza otro.
- **Una fuente en contra resta.** Si es el Municipio, la ficha de la línea cuenta la duda.

Para las **tarifas** es al revés: manda la ley, y la prensa o un comentario solo sirven para
avisar de que algo no cuadra. El **horario** dice aparte si lo publica el Municipio, la
compañía o si es una estimación nuestra. Un comentario nunca fija un horario ni una
frecuencia; como mucho, pone una advertencia.

## Tres miradas antes de escribir un dato

1. **Quién lo dice** y si es la fuente o alguien que la repite.
2. **De cuándo es el hecho**, no la página.
3. **Qué lo contradice.** Se busca a propósito, y se anota si aparece.

## Trampas en las que casi caemos

- Una nota de «cinco nuevas rutas alimentadoras» figura con fecha del 2 de enero de 2027. Cita
  a un alcalde que dejó el cargo en 2014: el diario renovó la fecha al cambiar de página.
- La tabla de horarios del Corredor Sur Occidental que un buscador ofrece como vigente dice al
  pie que se actualizó el 30 de junio de 2013.
- Un buscador respondió con nuestro propio repositorio a la pregunta de si unas líneas circulan.
- El Municipio llamó «implementadas» a las rutas R9, R13, R14 y R15 en octubre de 2025, pero
  también dice que las recortó, y no hasta dónde. El mapa las dibuja enteras. Están fuera.
- Un cuadro de tarifas con el escudo del Municipio y el logo de la compañía venía de una cuenta de
  TikTok que se declara «no oficial». Un escudo no es una firma: se busca quién lo publicó primero.
- Otro cuadro, el del aeropuerto, lo hizo una inteligencia artificial: tenía viajes a 0,00.
- OpenStreetMap tenía cinco alimentadores bien dibujados que salen de otra estación desde hace
  años. Lo supimos por la lista de la operadora.

- La hoja de contrato de Ciudad Bicentenario – San Juan Loma repite los kilómetros de la hoja
  anterior. La de Semgyllfor 069 pone un intervalo de «18:00» horas los domingos: son 18 minutos.

## Lo que queda por ver en la calle

`python -I tools/trust.py` imprime las líneas débiles. Una visita anotada, con fecha, es la
mejor manera de sacarlas de ahí.
