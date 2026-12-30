# 130. Los enlaces caídos los anota el reparador

Fecha: 2026-12-30 · Estado: aceptado

## Contexto

Desde el ADR 0056, un programa busca cada miércoles los enlaces caídos de lo publicado y se lo avisaba a Juanjo, para que
alguien pusiera la nota de actualización (ADR 0055). El 30-12-2026 le llegó uno, lo reenvió a un agente y este lo arregló
en unos minutos. Juanjo: «un agente debe encargarse de arreglarlo como acabas de hacer. enviarmelo no sirve, yo te lo
mandaré a ti asi que mejor asignar el trabajo nada mas conocerse».

Además, un enlace dejaba de avisarse en cuanto se avisaba una vez, se arreglara o no: el de una guía de la AEPD (pieza del
30-11-2026) constaba como avisado y seguía sin nota.

## Decisión

- `scripts/revisar-enlaces.py --encargar` (antes, `--avisar`) le pasa al reparador (ADR 0087) los enlaces que llevan dos
  pasadas caídos, hasta cinco por semana, con `reparador.py incidencia --notas`.
- El reparador escribe la nota en los cinco idiomas según «Enlaces caídos» de `encargos/reparador.md`: comprueba que
  el enlace sigue caído, busca si la página se ha mudado y mira si la copia archivada contiene lo que cuenta la pieza.
- Un programa comprueba el resultado (`comprobar_notas`): en los números anteriores solo pueden cambiar `correccion`,
  `corregido` y `enlaces_anotados`, en la misma pieza de todos los idiomas y sin perder una nota previa. En un breve, que
  no tiene sitio para la nota, solo se puede cambiar su enlace por la copia archivada del mismo enlace.
- Un enlace está resuelto cuando la pieza lo dice (su dirección, en `enlaces_anotados` o en la nota), no cuando se encarga.
  Si el arreglo falla, se vuelve a encargar el miércoles siguiente.
- A Juanjo le llega el «resuelto» del reparador. Sin arreglar solo le llega si el agente dice que no puede o si se ha
  encargado dos semanas y sigue igual.

## Alternativas descartadas

- **Una nota fija puesta por un programa**: la copia archivada puede ser anterior a lo que cuenta la pieza. La del
  30-12-2026 era de 2023, y la aplicación de la que hablaba el artículo, de noviembre de 2026.
- **Un agente nuevo solo para esto**: el reparador ya tiene la copia aparte, la comprobación y la publicación.

## Consecuencias

- Si el arreglo está listo antes de las 6:40, sale con el número del día; si no, la web se vuelve a publicar sola.
- La nota no la ve nadie antes de salir. El límite es lo que la comprobación deja cambiar.

## Validación

- `comprobar_notas`, con casos hechos a propósito: acepta la nota en los cinco idiomas y el breve que pasa a la copia, y
  rechaza un idioma sin nota, un titular cambiado, un breve que lleva a otra web y un archivo de código.
- El 30-12-2026, en el NAS y con el número ya publicado, el reparador anotó el enlace caído del reportaje del 30-11-2026 en
  los cinco idiomas y volvió a publicar la web: 150 segundos de agente y unos siete minutos en total. La copia archivada no la
  pudo abrir (el archivo limitaba las peticiones) y la juzgó por la fecha, como dice el encargo. Falta ver una pasada
  completa de un miércoles, desde la búsqueda del enlace.
