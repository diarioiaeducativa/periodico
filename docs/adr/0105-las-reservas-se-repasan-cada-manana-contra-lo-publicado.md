# 105. Las reservas se repasan cada mañana contra lo publicado

Fecha: 2026-11-29 · Estado: aceptado

## Contexto

Las piezas de reserva (ADR 0021, 0068 y 0077) se escriben por adelantado y esperan hasta 60 días, o 30 las de
EduMedia. Antes de usar una solo se comprobaba que su recurso siguiera respondiendo (`vigente()`), no que el
diario no lo hubiera publicado mientras tanto: un recurso del fondo del Repositorio que alguien comparte después en
el grupo y cuenta el redactor saldría dos veces. No había pasado aún: de las cuatro piezas de reserva usadas hasta
el 29-11-2026, ninguna repetía lo publicado. Al proponerse comprobarlo al usar la pieza, Juanjo señaló que retirarla
en ese momento podía dejar el número sin pieza, y propuso repasar las reservas cada vez que se publica para poder
reponer lo retirado (29-11-2026: «No sería mejor que cada vez que se publica se comprueben las reservas? Así si
alguna debe salir se puede reponer con otra»).

## Decisión

- **`reserva.py caducar` retira también lo ya publicado**: además de lo que pasa de su plazo, cada pieza de reserva
  cuyo recurso, documento o herramienta (las direcciones de `lo_que_presenta()`, normalizadas como en
  `scripts/antecedentes.py`) esté en una pieza publicada o preparada, o que salga del mismo mensaje de los grupos
  que una de ellas (`mensajes_publicados()`, que incluye «Hace un año» preparado por adelantado). Va a
  `reserva/retiradas/` con el motivo y la pieza que la repite.
- **Cada mañana, con el número publicado**: `reserva.sh` lanza `caducar` antes de escribir lo que falte, así que lo
  retirado se repone ese mismo día. Como `poner_una()` también llama a `caducar`, la comprobación se repite al usar
  una reserva, por si se publicó algo después del repaso de la mañana; si una se retira entonces, pasa a la siguiente.
- **Solo señales seguras y sin IA**: la dirección de lo que presenta y el mensaje de origen. Las demás fuentes de la
  pieza no cuentan, porque una licencia o una página de ayuda salen en muchas. Si la comprobación falla, la reserva
  sigue como antes y el registro lo dice.

## Alternativas descartadas

- **Comprobarlo solo al usar la pieza**: si la retirada coincidía con la última reserva, el número se quedaba sin
  ella; repasando cada mañana se repone antes de que haga falta.
- **Comparar por parecido** (palabras o significados): daría por repetida una pieza que solo trata un asunto
  cercano. Lo de parecido lo juzga el revisor en las piezas nuevas (ADR 0103).

## Cómo se validó

- Las ocho reservas del repositorio, el 29-11-2026: ninguna repetida.
- En una carpeta temporal, tres reservas inventadas: una con la web de soldadura publicada el 29-11 (con la barra
  final distinta), otra con el mensaje del que salió el artículo de las skills y otra nueva. Se retiran las dos
  primeras, con el motivo y la pieza que las repite, y la tercera se queda.

## Ampliación del 01-12-2026: la portada de un sitio sola no basta

La pieza de reserva «Gemini Notebook crea resúmenes en vídeo…» (`herramienta.url`: `https://notebook.google.com/`)
se retiró como ya publicada por «Elemental Cómics presenta la tabla periódica…» (26-11), que solo enlazaba esa
portada de pasada. `ya_publicada()` (`scripts/reserva.py`) distingue ahora:

- las direcciones con ruta (un recurso, un documento, una página concreta): como antes, basta que salgan en una pieza
  publicada;
- la portada de un sitio, sin ruta: cuenta solo si además el titular o la entradilla de la pieza publicada nombran lo
  que presenta la reserva (`nombres_de()`: `herramienta.nombre`, el título del documento, el nombre de cada recurso).

Validación (01-12-2026, en el NAS, con lo publicado hasta el 29-11): la pieza de Gemini Notebook ya no coincide con
el cómic; con el número del 30-11, donde sí salió, se reconoce como publicada.
