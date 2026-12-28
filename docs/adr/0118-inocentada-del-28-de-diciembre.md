# 118. La inocentada del 28 de diciembre

Fecha: 2026-12-03 · Estado: aceptado

## Contexto

El 03-12-2026 Juanjo propuso que el diario hiciera una inocentada el día de los Santos Inocentes: «alguna broma o
gazapo que no fuese nocivo y se pudiese detectar facilmente pero que tuviese gracia». El agente le propuso una noticia
falsa sobre el propio diario y la llufa en la cabecera. Juanjo quitó el aviso de «¡Inocente!» que cerraba la noticia
(«es evidente que es una inocentada y lo estropearia»), pidió que fuera una noticia y no un breve, y la aprobó
(«si, hazlo»).

El 28-12-2026, antes de que saliera el número, Juanjo vio la noticia demasiado evidente y pidió «un aire más realista»:
«que no se delate a no ser que miren el enlace o en el aviso que habra que poner mañana». Se rehízo con él esa madrugada.

## Decisión

- **Una noticia falsa sobre el diario y sus personajes**, nunca sobre personas, instituciones ni herramientas
  reales: así, aunque alguien se la crea un momento o la comparta, no hace daño a nadie. La de 2026: «El Diario de IA
  Educativa dejará de escribirse con IA a partir de enero». Está escrita como una noticia cierta, sin chistes ni pistas
  en el texto ni en el dibujo, y no lleva aviso de que es una broma.
- **En la portada del número que sale el 28 de diciembre**, como una noticia más a todo el ancho, debajo de la franja
  editorial (`franja_inocentada()` en `generar.py`), con su dibujo (Tiza escribe el diario en una pizarra y Algoritmo
  lo mira; `fiestas.escena("pizarra")`, con el nombre del diario en la lengua de cada edición), y con su página, como
  la de una noticia (`pagina_inocentada()`).
- **No es una pieza del número**: está en `inocentadas/AÑO.json`, en las cinco lenguas, y no en `ediciones/`. Por eso
  no la ven el bot, las redes, el aviso de Telegram, la imagen de vista previa del número, el papel ni los mapas del
  sitio; su página lleva `noindex` y no entra en el buscador del diario.
- **Desde el día siguiente**, en la hemeroteca, lleva un rótulo discreto («Inocentada del 28 de diciembre»), para que
  quien la encuentre meses después sepa qué es. El 28 no lo lleva.
- **La nota del día siguiente**: en la portada del número del 29, «Era una inocentada», con enlace a la noticia
  (`franja_aclaracion()`; el texto, en `aclaracion` de `inocentadas/AÑO.json`). Hace falta porque la noticia es creíble.
- **Una fuente que descubre la broma**: al pie de la noticia, en «Comprobado en», el enlace «Acta de la reunión de la
  redacción» lleva a lo que cuenta la Wikipedia de las inocentadas, en la lengua de cada edición y, si lo tiene, en su
  apartado de las bromas. No se dice adónde lleva: quien va a comprobar la noticia lo descubre. Lo propuso Juanjo el
  26-12-2026 («sin decir lo que hay»); el rótulo es del agente, aprobado por él.
- **La llufa**: ese día, Algoritmo (Tiza hasta el 28-12-2026: siendo blanca, casi no se veía) lleva colgado en la cabecera el muñequito de papel de la broma tradicional
  (`fiestas.LLUFA`). Le asoma por detrás, porque se cuelga en la espalda. Sale aunque no haya noticia.
- **La escribe el agente y la aprueba Juanjo antes**; no la escribe un agente de noche, porque una broma que nadie
  revisa es la que puede salir mal. Cada año hace falta un `inocentadas/AÑO.json` nuevo; si no lo hay, solo sale la
  llufa.

## Cómo se validó

- El 03-12-2026, en una copia con la fecha de la inocentada adelantada al número de ese día y al del día anterior:
  la noticia en la portada y su página en las cinco ediciones, en el ordenador (1.280 px, tema claro y oscuro) y en el
  móvil (390 px, en euskera), sin errores; el rótulo de la hemeroteca en el número del día anterior; la página sin
  `data-pagefind-body` y con `noindex`, y fuera de `sitemap.xml`, `sitemap-news.xml` e `indice/diario.json`.
- El 26-12-2026, repasada con Juanjo en una copia montada sobre el número de ese día: «Tras un año de agentes» pasó a
  «Tras dos meses de agentes» en las cinco lenguas, porque el diario empezó a finales de octubre.
- El 28-12-2026, con el texto nuevo, en una copia con el número de ese día y otro ficticio del 29: portada y noticia en
  el ordenador y en el móvil, con Chromium y Firefox, en claro y en oscuro, y la nota del día siguiente.
- Pendiente: los números reales del 28 y del 29-12-2026.
