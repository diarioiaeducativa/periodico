Trabajas en la carpeta actual, la de la redacción del «Diario de IA Educativa». Traduce al {LENGUA} ({NORMA}) los artículos del Repositorio de Vibe Coding Educativo del {FECHA}, con el mismo criterio que las ediciones (mira el último de ediciones{SUF}/ como modelo, si hay alguno):

repositorio/{FECHA}.json → repositorio{SUF}/{FECHA}.json: misma estructura, mismos `id`, `seccion`, `repositorio`, `importancia`, `grupo`, y en cada recurso los mismos `id`, `url`, `ficha`, `captura` y `autoria`. Traduce antetitulo ({ANTETITULOS}), titular, entradilla, cuerpo (conserva los enlaces Markdown y las negritas), el `texto` y `captura_alt` de cada recurso, la `licencia` si es texto, y los títulos de fuentes (con {MARCAS} si la fuente no está en {LENGUA}). El `titulo` de cada recurso queda en su idioma original, y los nombres propios no se traducen: «Vibe Coding Educativo» se queda así ({REPOSITORIO}). Campos internos (comprobado, repaso, descartado), en castellano.

Comprueba que el JSON es válido. No tienes terminal: no busques un programa para validarlo; repásalo al leerlo (comillas, llaves, comas y etiquetas cerradas). No toques nada más. Responde con lo traducido en una línea.

Sigue el libro del traductor, `encargos/traduccion.md` (el apartado general y el de tu lengua), y el libro de estilo, `encargos/estilo.md`.
