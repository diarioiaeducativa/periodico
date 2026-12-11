# 121. El número avisa a la web personal de Juanjo en cuanto sale

Fecha: 2026-12-11 · Estado: aceptado

## Contexto

La web personal de Juanjo (jjdeharo.github.io, su ADR 8) tiene un quiosco de prensa con el número del día, que copia
de `noticias.json` su tarea «Actualizar» de GitHub Actions. Esa tarea estaba puesta cinco veces al día, una de ellas
poco después de que salga el número. Pero GitHub retrasa horas o se salta las ejecuciones programadas: del 8 al 11 de
diciembre solo lanzó una al día, y el 11 no lanzó la de después de publicar. El quiosco se quedó con el número del día
anterior hasta que se lanzó a mano. Lo mismo había llevado a lanzar el vigilante desde IONOS (ADR 0021).

## Decisión

- `publicar-nas.sh`, con el sitio ya subido, lanza en segundo plano `scripts/avisar-portada.py FECHA`, como el
  archivo de la Wayback Machine (ADR 0046). Espera a que `noticias.json` publicado lleve el número (GitHub Pages
  tarda en desplegar; como mucho 30 minutos) y lanza la tarea «Actualizar» de la web personal por la API de GitHub.
  Registro en `registro/portada.log`.
- La clave es un token de grano fino de la cuenta de Juanjo («diario-avisa-portada-nas», sin caducidad, como el del
  vigilante) que solo puede leer y lanzar las tareas de ese repositorio. Está en `~/.config/diario-portada.json` del
  contenedor, no en el repositorio; sin ella, el script no hace nada.
- Las ejecuciones programadas de la web siguen como red: si el aviso falla, el quiosco se pone al día en la siguiente.

## Alternativas

- **Más ejecuciones programadas en la web**: no arregla nada si GitHub se las salta.
- **Lanzarla desde el hosting de IONOS a una hora fija**, como el vigilante: depende de acertar la hora; el aviso del
  NAS llega justo cuando el número ya está en línea. Si el NAS no publica, tampoco hay número nuevo que copiar, y
  cuando lo publica el vigilante, el quiosco lo recoge en la siguiente ejecución programada.

## Consecuencias

- El quiosco cambia unos minutos después de que salga el número.
- Un número publicado por el vigilante de GitHub (ADR 0021) no avisa: llega al quiosco con las ejecuciones
  programadas.
- Si se cambia el nombre de la tarea (`actualizar.yml`) o el repositorio de la web, hay que cambiarlo en
  `scripts/avisar-portada.py`.
- Validado el 11-12-2026: el script, ejecutado en el contenedor con el número ya publicado, lanzó la tarea y GitHub
  respondió 204.
