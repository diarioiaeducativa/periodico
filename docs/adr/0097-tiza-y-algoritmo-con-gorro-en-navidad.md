# 97. Tiza y Algoritmo con gorro en las vacaciones de Navidad

Fecha: 2026-11-21 · Estado: aceptado

## Contexto

Juanjo pidió el 21-11-2026 un gorro de Papá Noel para Tiza y Algoritmo, los bots y las fotos de los grupos
desde que empiezan las vacaciones de Navidad hasta Reyes, como hacía otros años con las fotos de los grupos
(las de los bots y los grupos, en el ADR 0051 del repositorio del bot). Al ver las imágenes preguntó si también
lo llevarían los de la cabecera: «tiza y algoritmo que están en la parte superior del diario… tambien tendran
gorro, no?».

## Decisión

- **Cuándo**: los números que salen del 21 de diciembre, último día de clase, al 7 de enero, último de vacaciones,
  ambos incluidos (las vacaciones escolares de Cataluña son del 22-12 al 7-1, Orden EDF/66/2026), cada año: el
  gorro aparece y desaparece con el número de las 6:50, y a esa misma hora lo ponen y lo quitan los bots y las fotos
  de los grupos (ADR 0051 del bot). Juanjo, 01-12-2026: «haz que todos los gorros se pongan a la misma hora del
  diario» y quitarlo el 8 (antes, del 22-12 al 6-1). `vineta.navidad(AAAA-MM-DD)` lo decide por la fecha de
  publicación (`publicacion()`), así que la hemeroteca enseña cada número como salió.
- **Dónde**: en la viñeta (`vineta.tira()` y `vineta.panel()`, también en el carrusel de Instagram), en los dos
  personajes de la cabecera (`orejas()`) y en el icono de la web (`estaticos/favicon-navidad.svg` y su PNG de 32,
  que `generar.py` pone en lugar de los de siempre si el día en que se genera cae en esas fechas). El icono de la
  app de Android no cambia: pediría una versión nueva y dos revisiones de Google. La foto de Instagram tampoco
  (Juanjo: «en instagram no hace falta cambiarlo»).
- **El dibujo**: `vineta.gorro()`, rojo y blanco fijos en los dos temas y el contorno con la tinta del tema. En
  la cabecera, el trazo engorda con `--k` como el resto; el SVG deja ver lo que sale por arriba, así que la caja
  de los personajes no cambia.

## Evidencia y validación

- `navidad()`: el 21-12 no, el 22-12 y el 6-1 sí, el 7-1 no (con las fechas del 21-11; con las del 01-12-2026: el 20-12 no, el 21-12 y el 7-1 sí, el 8-1 no).
- La viñeta del 20-11 y una tira de prueba con las posturas que se acercan a la cabeza (`cabeza`, `arriba`,
  `pensar`, `cruzar`) y la expresión `cargando`, en tema claro y oscuro: el gorro no tapa la cara.
- El sitio entero generado como si fuera Navidad, con `probar-web` en Chromium, Firefox y WebKit, en
  escritorio, móvil y tableta y en los dos temas: sin errores ni desbordamiento. Generado con la fecha de hoy,
  sale igual que antes.
- Con un bocadillo de cinco líneas, la cola llega al gorro de quien habla; Juanjo lo vio y no pidió cambiarlo.

## En 2026, desde el primer balance (13-12-2026)

Juanjo pidió el 13-12-2026, el día del primer balance del año (ADR 0108): «como hoy empiezan los especiales pon el
espumillon y los gorros de papa noel en el diario hoy, también en los grupos». `ADELANTOS` de `vineta.py` da a un año
su propio día de inicio: en 2026, el número del 13 de diciembre; el final sigue siendo el 7 de enero. Como es la misma
función, el espumillón (ADR 0117) y el icono de la web cambian con el gorro. Otros años, del 21 de diciembre, salvo que
se añada su año a `ADELANTOS`. El número del 13-12, ya publicado a las 6:50, se volvió a generar esa mañana. Los bots
y las fotos de los grupos, a la misma hora (ADR 0051 del bot). El carrusel de Instagram de ese día ya había salido sin
gorro. La captura de la portada (ADR 0053) se rehízo con el gorro y el espumillón, y los avisos de los tres grupos, ya
enviados, se editaron para que su vista previa fuera la nueva (con `?v=2` en la dirección, porque Telegram guarda la
imagen de cada dirección). Comprobado: el 12-12-2026 no, el 13-12-2026 y el 7-1-2027 sí, el 8-1-2027 no; en 2027, del 21-12.
