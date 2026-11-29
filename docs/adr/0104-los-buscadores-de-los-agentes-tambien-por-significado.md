# 104. Los buscadores de los agentes, también por significado

Fecha: 2026-11-29 · Estado: aceptado

## Contexto

Las dos herramientas de búsqueda de los agentes (ADR 0061), la de lo publicado (`buscar`) y la del historial de
los grupos (`buscar_mensajes`), comparaban palabras y raíces. En su modo `parecidas` no veían el mismo asunto
contado con otras palabras: con el borrador de las skills del 28-11, la de mensajes respondía que el texto «no se
parece a nada», cuando la duda de la que salía estaba en el grupo desde el día anterior. El ADR 0061 había
descartado buscar por significado porque necesitaba un modelo y su mantenimiento.

El mismo día, el ADR 0103 llevó al diario el servicio de significado que ya comparten los bots en el NAS
(`bot-significado`, EmbeddingGemma; ADR 0012 del Bot de IA Educativa) para ordenar lo ya contado. Juanjo preguntó
por usar los dos tipos de buscador también en las herramientas, y aprobó el cambio tras ver la medición
(«Hazlo», 29-11-2026).

## Decisión

- **`scripts/significado.py`**, común a todo el diario: pide los vectores al servicio (`SIGNIFICADO_URL`), guarda
  los de lo publicado en `cache/significado-publicado.npz` (por la huella de su texto, con una sonda que detecta
  un cambio de modelo y los rehace todos) y funde los puestos de varios buscadores (RRF, k = 60).
- **Los mensajes, con el índice del bot**: el bot ya guarda un vector por mensaje de los tres grupos, con el mismo
  modelo, y lo pone al día varias veces al día (`datos/<grupo>/indice/mensajes.npy` y `mensajes-ids.json`). El
  contenedor del diario ya montaba esa carpeta en solo lectura (`/bot-datos`), así que no se calcula nada. Se lee
  del disco a medida que hace falta, sin cargarlo entero en memoria. Le faltan los mensajes muy cortos y los de la
  Biblioteca de ChatGPT-IA-edu (43.726 de los 50.333 del diario): no hacen falta para buscar temas.
- **Solo el modo `parecidas` cambia**, en las dos herramientas: lo parecido sale de los dos buscadores juntos. La
  búsqueda por palabras, que sirve para encontrar un nombre exacto, sigue igual, y también la de mensajes ordenada
  por fecha. La descripción de las herramientas lo dice a los agentes.
- **El programa de lo ya contado** (ADR 0103) usa el mismo módulo; sus mensajes anteriores salen ahora también de
  los dos juntos.
- **Si el servicio o el índice del bot no responden**, las herramientas lo avisan en la primera línea y siguen
  solo con palabras, como antes.

## Alternativas descartadas

- **Calcular aquí los vectores de los 50.000 mensajes**: horas de cálculo en el NAS para obtener lo que el bot ya
  tiene.
- **Solo significados en `parecidas`**: con los mensajes, juntos aciertan casi lo mismo (ver «Cómo se validó») y
  con lo publicado aciertan más (ADR 0103); además no pierden lo que solo comparte un nombre.

## Consecuencias

- El diario depende de dos piezas del Bot de IA Educativa: su servicio de significado y el formato de su índice.
  Si cambian el modelo, la dirección, la red o los archivos del índice, cambia también aquí (lo dice su ADR 0012).
  Si fallan, el diario sigue buscando por palabras.
- Una consulta de mensajes tarda menos de un segundo; una de lo publicado, unos cuatro, casi todo en leer lo
  publicado, como antes.

## Cómo se validó

- **Medición con los mensajes**, el 29-11-2026: para cada uno de 107 artículos publicados, se busca con su titular
  y su entradilla el mensaje del que salió, entre los de su grupo hasta ese día.

  | Buscador | El mensaje, el primero | Entre los 5 primeros | Entre los 15 |
  |---|---|---|---|
  | Palabras | 52 | 78 | 84 |
  | Significados | 59 | 87 | 95 |
  | Los dos juntos | 57 | 85 | 94 |

- **En el NAS, con el borrador de las skills del 28-11**: la búsqueda de mensajes da la pregunta original del grupo
  (ChatGPT-IA-edu 54736) y la respuesta que la resolvía (54742). La de lo publicado da el artículo de hoy, los de
  Opal, ChatGPT para docentes y el breve de las skills de MotionVideo. La búsqueda por palabras exactas da lo mismo
  que antes.
- **Sin el servicio** (en el portátil): las dos herramientas avisan y responden solo por palabras.
