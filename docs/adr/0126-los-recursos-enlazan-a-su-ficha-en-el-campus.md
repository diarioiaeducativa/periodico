# 126. Los recursos enlazan a su ficha en el campus

Fecha: 2026-12-16 · Estado: aceptado

## Contexto

Los artículos del repositorio de Vibe Coding Educativo terminan con «Abrir el recurso · Su ficha en el repositorio»
(ADR 0008). Desde diciembre de 2026 los mismos recursos cuelgan también en las paredes de un campus en 3D
(<https://vibe-coding-educativo.github.io/app_edu/campus/>), y cada uno tiene allí su dirección corta,
`campus/#<clave>`, la que pone el bot al anunciarlo. Juanjo pidió que esa línea lleve también la ficha del campus.

## Decisión

- **Un tercer enlace en la línea, «Su ficha en el campus»**, en los cinco idiomas. Lo hace `url_campus()` en
  `generar.py`, que busca el recurso por la dirección que lleva su ficha (`?ids=…`): el artículo puede enlazar a otra,
  la web en lugar del código.
- **En todos los artículos de recursos**, también los ya publicados: se calcula al generar, no se guarda en el artículo.
- **Solo si el recurso tiene pared.** `generar.py` no se conecta a internet: la lista la guarda `scripts/campus-vce.py`
  en `cache/campus-vce.json`, y la lanza `noche.sh` al empezar, como la de la Sala de lectura (ADR 0124). Si la web no
  responde, se queda la lista anterior; sin lista, la línea sale como antes.

## Evidencia y validación

- La clave son las cifras de la fecha de alta de `datos/recursos.json`, y el campus lleva de `#<clave>` a la pared del
  recurso (`segunDireccion()` en `campus/campus.js` de `app_edu`, desde la 1.32.0).
- El 16-12-2026 los 391 recursos del repositorio tenían pared, y los 47 de los artículos publicados encuentran la suya.

## Riesgos

- El campus no admite el idioma en la dirección: se abre en el que la persona eligió allí o en el de su navegador.
- Si el campus cambiara la forma de sus direcciones, el enlace abriría la plaza: `revisar-enlaces.py` comprueba la
  página, no el ancla.
