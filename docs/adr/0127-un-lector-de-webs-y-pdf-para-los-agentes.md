# 127. Un lector de webs y PDF para los agentes

Fecha: 2026-12-25 · Estado: aceptado

## Contexto

Los agentes comprueban cada dato en su fuente con WebFetch, que no lee tres cosas: un PDF (llega comprimido o solo con sus
metadatos), una página que se dibuja con JavaScript (da solo el título) y el final de un documento muy largo (corta a los
100.000 caracteres). La revisión de la experiencia del 25-12-2026 (ADR 0119) contó 37 apuntes de ocho agentes en 18 días: 18
de PDF (la AEPD, el INTEF, arXiv) y 19 de webs con JavaScript (Qwen Chat, MiClase). Cuando pasa, el agente se apoya en lo que
dicen otros o descarta el tema.

Juanjo lo aprobó ese día, con el ajuste de los traductores: «Hazlo todo y si hace falta instalar algo para que vean las
webs, instalalo».

## Decisión

- **`leer_web`**, otra herramienta de `scripts/buscar-mcp.py`: con una dirección, devuelve el texto literal; el de un PDF, con
  el número de cada página. Con `buscar`, el comienzo del documento y los trozos donde sale la frase o sus palabras; con
  `desde`, sigue por donde iba. Los agentes usan antes WebFetch, que es más rápido.
- **El navegador va en un contenedor aparte**, `diario-ia-educativa-lector` (`nas/lector/lector.py`), y no en el del diario.
  Abre páginas que propone cualquiera en los grupos, y en el del diario están el token de Claude y las claves para publicar
  (ADR 0002). El lector no tiene claves, ni las carpetas del diario, ni la red de los bots; su disco es de solo lectura. Usa
  la misma imagen, que ya traía Chromium (ADR 0005); se le añade `poppler-utils`, por `pdftotext`.
- **No llega a la red de casa.** Todo lo que piden el programa y el navegador (también redirecciones, WebSocket y lo que
  cargue la página) sale por un proxy propio que resuelve el nombre, rechaza el que tenga alguna dirección privada, solo
  admite los puertos 80 y 443 y se conecta a la dirección que ha comprobado, para que un cambio de DNS no lo engañe.
- **No se salta a quien no quiere lectura automática.** Cumple robots.txt (el grupo de Claude-User o el general), se
  presenta como navegador automático, no insiste ante un 401, 402, 403, 429 o 451 ni ante una comprobación contra robots, y
  tiene una lista de webs que ya han respondido así a WebFetch (`NO_LEER`: la OCDE, el New York Times, X…).
- Lo que se abre con `leer_web` cuenta como fuente abierta en la comprobación del repaso (`scripts/antecedentes.py`, ADR 0103).
- **Los traductores buscan la versión oficial en su lengua solo de las fuentes de administraciones y organismos.** Antes se
  les pedía de cualquier fuente que la tuviera; no sabían cuáles mirar y muchas noches no miraban ninguna (18 apuntes).

## Alternativas descartadas

- **Abrir el navegador en el contenedor del diario**: más sencillo, pero un fallo de Chromium dejaría a una web ajena junto
  a las claves.
- **Dar a los agentes permiso para leer los PDF que guarda WebFetch**: no sirve para JavaScript y abre una carpeta del home.
- **Un servicio de lectura de terceros**: manda fuera lo que se consulta.

## Riesgos y limitaciones

- Un fallo de Chromium que dejara ejecutar programas en el lector sí alcanzaría la red de casa, porque el filtro es del
  programa y no del cortafuegos del NAS. Allí no encontraría claves.
- Un PDF escaneado no tiene texto y se dice. No entra en webs que piden cuenta.
- Lo que devuelve es texto de terceros: la respuesta se lo recuerda al agente, y sigue sin tener terminal.
- Si el lector no responde, el agente recibe un aviso y sigue con WebFetch: nunca impide el número.

## Validación

- `pruebas/test_lector.py`, en el contenedor: direcciones privadas en todas sus formas, una redirección a la red de casa,
  robots.txt y códigos de rechazo.
- Desde una página abierta en el lector, `fetch`, navegación, WebSocket y redirección a la red de casa: rechazados.
- Con las fuentes que fallaban: la guía de la AEPD (76 páginas), arXiv, Qwen Chat, el Reglamento de IA en EUR-Lex y el Real
  Decreto 243/2022 en el BOE (1,3 millones de caracteres), de 1 a 23 segundos.
- El robots.txt del BOE pasa de 500 KB. La primera versión lo cortaba a media línea, quedaba «Disallow: /» y lo prohibía
  todo; ahora se corta por líneas enteras.
- Un agente con los permisos de la noche (Haiku 5.5) leyó el PDF y Qwen Chat, y no leyó la OCDE ni la vista previa de casa.
- Falta verlo en la redacción real: en la revisión semanal, los apuntes de fuentes que no se leen tienen que bajar.
