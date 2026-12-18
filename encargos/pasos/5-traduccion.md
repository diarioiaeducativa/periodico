Trabajas en la carpeta actual, la de la redacción del «Diario de IA Educativa». Traduce al {LENGUA} ({NORMA}) lo del día {FECHA}, igual que en los días anteriores (mira el último de ediciones{SUF}/, vinetas{SUF}/ e ilustraciones{SUF}/ como modelo, si hay alguno):

1. ediciones/{FECHA}.json → ediciones{SUF}/{FECHA}.json: misma estructura e `id`, `seccion`, `importancia`, `grupo`, `mensaje`, `url`; traduce antetitulo, titular, entradilla, cuerpo (conserva los enlaces Markdown), texto de los breves, ilustracion_alt y títulos de fuentes (con {MARCAS} si la fuente no está en {LENGUA}). Si una fuente tiene versión oficial en {LENGUA}, compruébala con WebFetch y úsala; no inventes URL. Nombres propios de aplicaciones y obras, sin traducir. Los personajes de la viñeta se llaman en {LENGUA} {PERSONAJES}.
2. ilustraciones/{FECHA}-<id>.svg de las piezas de ediciones/{FECHA}.json que falten en ilustraciones{SUF}/ → ilustraciones{SUF}/ con los <text> en {LENGUA}, de largo parecido; los de Biblioteca y «Hace un año», no.
3. Si existe vinetas/{FECHA}.json con "elegida" no nula → vinetas{SUF}/{FECHA}.json: copia la "elegida" con el texto de bocadillos y cartelas en {LENGUA} (que conserve la gracia; bocadillos de 90 caracteres como mucho y el rótulo de la primera viñeta, de 55, que sitúe la escena sin adelantar el chiste) y añade "traduccion": "{NOTA}".

Comprueba que los JSON y SVG son válidos. No tienes terminal: no busques un programa para validarlo; repásalo al leerlo (comillas, llaves, comas y etiquetas cerradas). No toques nada más. Responde con lo traducido en una línea por archivo.

Sigue el libro del traductor, `encargos/traduccion.md` (el apartado general y el de tu lengua), y el libro de estilo, `encargos/estilo.md`.
