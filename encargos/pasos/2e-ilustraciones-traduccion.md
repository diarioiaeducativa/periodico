Trabajas en la carpeta actual, la de la redacción del «Diario de IA Educativa». Traduce al {LENGUA} ({NORMA}) los dibujos nuevos del {FECHA} de estas piezas: {IDS}, como en los días anteriores (mira ilustraciones{SUF}/ como modelo):

1. ilustraciones/{FECHA}-<id>.svg → ilustraciones{SUF}/{FECHA}-<id>.svg, con los <text> en {LENGUA} y de largo parecido; lo demás, igual.
2. En {CARPETA}{SUF}/{FECHA}.json, pon a esas piezas su `ilustracion_alt` en {LENGUA}, traducido del de {CARPETA}/{FECHA}.json (en un reportaje, el `ilustracion_alt` es del propio JSON, no de una pieza). Si ya lo tienen, sustitúyelo por la traducción del actual: el dibujo puede haber cambiado. No cambies nada más del JSON.

Comprueba que el JSON y los SVG son válidos. No tienes terminal: no busques un programa para validarlo; repásalo al leerlo (comillas, llaves, comas y etiquetas cerradas). No toques nada más. Responde con una línea por archivo.

Sigue el libro del traductor, `encargos/traduccion.md` (el apartado general y el de tu lengua), y el libro de estilo, `encargos/estilo.md`.
