# 63. Mapa del sitio de noticias

Fecha: 2026-11-14 · Estado: aceptado

## Contexto

Juanjo preguntó el 14-11-2026 cómo conseguir que Google trate el diario como un medio de prensa y lo saque en
Google Noticias. Desde 2024 no se puede dar de alta una publicación a mano en Publisher Center, y desde 2025
Google crea solo la ficha de cada medio: entra lo que reconoce como noticia y cumple sus políticas de
contenido. No hay trámite; solo se le puede poner fácil. El diario ya tenía lo que piden esas políticas
(fechas y firma claras, «La redacción», página de contacto) y los datos estructurados de cada pieza (ADR 0039),
con la imagen en PNG de 1200 × 630 desde el ADR 0059. Faltaba el mapa del sitio para noticias, la señal más
directa de que un sitio publica noticias y de cuáles son las nuevas. Juanjo aprobó hacerlo.

## Decisión

- **`sitemap-news.xml`** en la raíz, con el formato de Google para noticias: las piezas, reportajes,
  presentaciones y breves que salieron en las últimas 48 horas, en los cinco idiomas. Cada entrada lleva el
  nombre del diario en su idioma (`L["titulo"]`, el mismo que firma la pieza en sus datos estructurados), el
  código de idioma, la hora de salida (las 7:00 de Madrid en UTC, `hora_de_salida()`) y el titular (el del
  breve, su primera frase, como en su página).
- La ventana se cuenta desde que se genera la web e incluye el número que sale ese día aunque se genere unos
  minutos antes de las 7:00 (`publicar-nas.sh`, a las 6:50). Como mucho, 1000 entradas, el tope de Google.
- Lo reúne `noticias_recientes()` en cada idioma y lo escribe `sitemap_noticias()` al final de `main()`.
  `robots.txt` lo anuncia junto a `sitemap.xml`.

## Alternativas descartadas

- **Meter las etiquetas de noticias en `sitemap.xml`**: Google pide que solo lleven etiquetas de noticias las
  piezas de los dos últimos días; mezclarlas en el mapa general obliga a rehacer cada entrada al caducar.
- **Solo el castellano**: las cinco ediciones son páginas propias e indexables (ADR 0026), y cada una puede
  salir en Google Noticias en su idioma.

## Consecuencias

- El mapa se renueva cada vez que se genera la web; si un día no se publica, se queda con lo de los últimos
  días, que ya habrá caducado para Google.
- Una página nueva que sea una noticia (un tipo de pieza nuevo) tiene que entrar en `noticias_recientes()`
  además de en `sitemap()`.
- Que el diario salga en Google Noticias sigue dependiendo de Google: el mapa solo le facilita encontrar lo
  nuevo. Cuando lo haga, Search Console enseñará el informe de rendimiento de Google News.

## Evidencia

- Google, [Crear un sitemap de Google News](https://developers.google.com/search/docs/crawling-indexing/sitemaps/news-sitemap):
  solo artículos de los dos últimos días; `news:name` igual al nombre con que firman las piezas;
  `news:language` en ISO 639; `news:publication_date` en formato W3C, la fecha original de publicación;
  `news:title` sin autor ni fecha; hasta 1000 entradas por mapa.
- Google, [Cómo aparecer en Google Noticias](https://support.google.com/news/publisher-center/answer/9607025?hl=es):
  la inclusión es automática para el contenido que cumple las políticas; no hay solicitud.
- Search Engine Land, [Google Publisher Center to stop allowing you to add publications](https://searchengineland.com/google-publisher-center-to-stop-allowing-you-to-add-publications-439978)
  (2024), y Search Engine Roundtable, [Google News fully transitioned to automatically generated publication pages](https://www.seroundtable.com/google-news-automatically-generated-publications-39149.html) (2025).

## Riesgos y limitaciones

- Hipótesis pendiente de validación: que Google lea el mapa. Se comprueba en Search Console (Indexación >
  Sitemaps) unos días después de enviarlo.
- Comprobación del 28-11-2026: Search Console ya tiene el informe de rendimiento de Google News (5
  impresiones y 1 clic desde el 15-11, solo la portada), pero los dos mapas seguían «No se ha podido
  obtener» desde su envío del 15-11 y solo había una página indexada. La prueba en tiempo real dice que
  Googlebot descarga `sitemap-news.xml` y que las piezas se pueden indexar, así que el fallo no está en el
  sitio. Se volvieron a enviar los dos mapas y se pidió la indexación de dos piezas del 27-11 y de
  `archivo.html`. Queda por ver si Google los lee.
- Comprobación de la tarde del 28-11-2026: las tres páginas pedidas ya estaban indexadas (la de EdWeek,
  rastreada a las 7:11, con su canónica aceptada). Una pieza no pedida del 20-11 seguía sin rastrear
  («Google no reconoce esta URL») y los mapas, aún sin leer («No se ha podido obtener»). Google indexa lo
  que se le pide y no ve problema en el sitio: es prioridad de rastreo de un sitio nuevo en github.io, no
  un juicio sobre el diario. No hace falta un dominio propio por esto; se espera a que lea los mapas.
- Comprobación del 04-12-2026: los dos mapas siguen «No se ha podido obtener», sin fecha de lectura y
  con 0 páginas descubiertas (los dos responden 200 con `application/xml`, y `robots.txt` los anuncia).
  El informe de Páginas da 4 indexadas y 3 «Rastreada: actualmente sin indexar». Google Noticias
  muestra cuatro páginas del diario, aún con «GitHub» como fuente. El mapa de Temps a Montflorit, igual
  (sin leer; 2 páginas indexadas). Se vuelve a mirar el 11-12.
- Estadísticas de rastreo del 04-12-2026: en un mes Google no ha pedido los mapas ni una vez (solo páginas,
  recursos y archivos que busca por la app, como `app-ads.txt`). No es un retraso que se arregle esperando: es un
  problema conocido de los sitios en `*.github.io`, sin explicación de Google, que a la mayoría se les resolvió al
  servir la web con un dominio propio. La conclusión del 28-11 («no hace falta un dominio propio») era inexacta.
  Se propuso `diario.bilateria.org` y Juanjo lo descartó: el diario sigue entero en GitHub con su dirección. Mientras
  Google no lea los mapas, la vía es pedir a mano la indexación de lo importante.

## Validación

- Web generada en una copia (14-11-2026): `sitemap-news.xml` válido como XML, con 100 entradas,
  20 por idioma (14 del número del 13-11 y 6 del 14-11, los dos que entran en las 48 horas), el nombre del
  diario en cada idioma, y las 100 direcciones existen en el sitio generado. `robots.txt` anuncia los dos
  mapas.
