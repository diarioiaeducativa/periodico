# 122. Lo que los agentes no pueden comprobar sin terminal lo comprueba un programa

Fecha: 2026-12-11 · Estado: aceptado

## Contexto

La revisión semanal de la experiencia del 11-12-2026 (ADR 0119) encontró dos fallos que los agentes apuntaban casi
cada noche y que no eran suyos:

- Los encargos les pedían comprobar que el JSON y el SVG «son válidos», y no tienen terminal, a propósito. Unos 70
  apuntes en una semana. Las traducciones ya las valida un programa (`idiomas.py comprobar`) y los JSON del día,
  `noche.sh` (ADR 0120); los dibujos originales, nadie: el del 25-11-2026 «vibe-responsable-4» se publicó sin la
  etiqueta de cierre, y no se notó porque el navegador dibuja igual un SVG incrustado sin cerrar.
- WebFetch no sigue solo la redirección de un enlace corto (ja.cat, youtu.be, buff.ly): el redactor, el revisor y el
  cronista tenían que volver a pedir la dirección final.

Juanjo aprobó el 11-12-2026 la primera y la tercera de las tres propuestas de esa revisión («Hazlo»). La segunda, que
un programa marque las caras y posturas repetidas de la viñeta, no: el juez ya las corrige.

## Decisión

- Los encargos dicen que no hay terminal: el JSON y el SVG se repasan al leerlos (comillas, llaves, etiquetas
  cerradas), sin buscar un programa.
- `scripts/revisar-dibujos.py` mira también el archivo de cada dibujo: que sea un SVG bien formado y de menos de 12 KB
  (`encargos/ilustraciones.md`). Lo que falla vuelve al ilustrador con el motivo, como lo demás que mide el programa
  (ADR 0005). El dibujo del 25-11 se cerró a mano.
- `scripts/preparar.py` pone al lado de cada enlace corto de los mensajes adónde lleva («(lleva a …)»). Los destinos
  se guardan en `cache/enlaces-cortos.json` y solo se piden los nuevos; un enlace que no responde se queda como estaba
  y se vuelve a probar otra noche.

## Validación

- `archivo()` con un SVG cortado (lo da por mal formado), uno de 16,7 KB (lo da por grande) y el del 25-11 cerrado
  (bien). Ninguno de los 213 dibujos de octubre a diciembre pasaba de 4,8 KB; solo ese estaba mal formado.
- `revisar-dibujos.py 2026-12-10 es` entero, con el navegador: los seis dibujos, bien.
- `preparar.py` del 07-12-2026: ja.cat/app-traces, buff.ly y youtu.be llevan su destino; la segunda vez sale de la
  caché.

## Cambio del 18-12-2026

Siete encargos de dibujo seguían pidiendo «comprueba que el SVG es XML correcto», y el ilustrador apuntaba casi cada
noche que no podía hacerlo. Aprobado por Juanjo en la revisión semanal, se quita esa orden, y `encargos/ilustraciones.md`
dice que el archivo lo comprueba después un programa. Antes de quitarla se miró que `revisar_dibujos` pasa por los
dibujos del número, la Biblioteca, «Hace un año», el fondo de EduMedia y el reportaje; los de reserva, al usarse.
