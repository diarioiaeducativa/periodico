# 30. Comentarios con giscus, en las Discussions de GitHub

Fecha: 2026-11-07 · Estado: aceptado

## Contexto

Raül Torres propuso comentarios en cada artículo «para que la gente pudiera opinar» (07-11-2026). El
diario es un sitio estático en GitHub Pages: no hay servidor que reciba y guarde comentarios, y el NAS
no se abre al público (trabaja solo, sin que nadie se conecte a él).

## Decisión

- **giscus** (<https://giscus.app>), de código abierto, gratuito, sin anuncios ni rastreo. Los
  comentarios se guardan en las Discussions del repositorio del sitio
  (`diarioiaeducativa/diarioiaeducativa.github.io`), categoría «Comentarios», de tipo anuncio: solo
  giscus y los administradores abren hilos, y cualquiera responde. La app de giscus está instalada solo
  en ese repositorio, con permiso de leer metadatos y escribir en Discussions.
- **Solo GitHub**: para comentar hace falta una cuenta de GitHub. Juanjo descartó añadir un enlace a la
  conversación de Telegram para quien no la tenga. Tampoco quiso abrirlos a quien no tenga cuenta con
  Cusdis (comentarios con solo un nombre y aprobación a mano), propuesto el 07-11-2026: «cusdis
  descartado» (18-11-2026). Un aviso encima del recuadro lo dice y enlaza el
  alta: «Para comentar hace falta una cuenta gratuita de GitHub. Los comentarios son públicos y se
  guardan en GitHub.»
- **Un hilo por pieza, el mismo en los cinco idiomas**: `mapping=specific` con la ruta de la pieza sin
  idioma (`AAAA-MM-DD/id`, `AAAA-MM-DD/breve-N`) y `strict=1` (giscus busca por el hash del término, sin
  coincidencias aproximadas). El hilo se crea con el primer comentario.
- **Dónde** (desde el 05-12-2026): el botón «Comentar» va en la fila de «Compartir», «Imprimir» y «Para tu
  web» de artículos, editoriales, reportajes y breves, y los comentarios salen justo debajo de esa fila,
  dentro del `<article>` y antes de «Comprobado en», con `data-pagefind-ignore`. Sin comentarios, la sección no
  ocupa nada; con ellos, se ven ahí y el botón dice cuántos («Comentar (2)»); al pulsarlo se abren ahí mismo el
  aviso de la cuenta y giscus. Hasta entonces iban al pie, tras la viñeta y «Más en…», y en tres semanas nadie
  había comentado (solo dos pruebas de Juanjo): Juanjo pidió llevarlos «a la zona de compartir» y que el
  agente decidiera dónde. Carga diferida (`loading=lazy`), caja de escribir arriba, sin reacciones.
  Validación: Chromium del contenedor, 1280 y 390 px, una pieza con un comentario, otra sin ninguno (al
  pulsar salen el aviso y giscus) y un breve: sin errores de JavaScript ni desbordamiento. Firefox y WebKit no
  están en el NAS: sin probar en ellos.
- **Idioma y tema**: giscus en el idioma de la edición; el gallego, en castellano, porque giscus no lo
  tiene. Tema `light` o `transparent_dark` según el del diario, y cambia al momento con el botón de tema
  (un `MutationObserver` sobre `data-theme` manda `setConfig` al iframe).
- **Aviso de cada comentario**, a Juanjo y a Raül Torres (lo pidió Juanjo, 07-11-2026), el mismo mensaje
  por el Bot de IA Educativa: pieza, autor, el texto entero (en varios mensajes si pasa de 3.000
  caracteres) y enlaces a la pieza y al comentario en
  GitHub. A nadie se le avisa de lo que escribe él (`jjdeharo`, `raultorres-ia`). Lo manda una acción de
  GitHub del repositorio del sitio (`.github/workflows/avisar-comentario.yml`, evento
  `discussion_comment`, y el programa en `.github/avisar-comentario.py`). El Markdown llega con formato:
  el programa pide a GitHub el comentario ya convertido a HTML (`bodyHTML`) y se queda con lo que Telegram
  muestra (negrita, cursiva, tachado, enlaces, código y citas; listas con viñeta, imágenes como enlace);
  sin ese HTML, o si Telegram lo rechaza, va el texto tal cual. Usa los secretos `BOT_IAEDUCATIVA_TOKEN`, `JUANJO_CHAT` y `RAUL_CHAT` de ese
  repositorio. La publicación diaria sincroniza el sitio sin tocar `.github/` (`--exclude .github` en
  `publicar-nas.sh`, `publicar.sh` y `vigilante.sh`), o la borraría.
- **Configuración**: `GISCUS` y `comentarios()` en `generar.py`; textos en `comentarios`,
  `comentarios_aviso` y `comentarios_cuenta` de cada idioma; estilo en `diario.css`.
- **Lo ya comentado se lee sin pulsar nada, de una copia en el propio sitio; giscus, solo para escribir**
  (13-11-2026). El primer arreglo de la privacidad (aprobado por Juanjo entre las medidas del examen del diario,
  ADR 0055) cargaba giscus solo al pulsar «Ver los comentarios»: así ningún lector se conectaba a un tercero
  (antes, cada pieza pedía `giscus.app/client.js` al abrirse y la página de privacidad decía «Quien no comenta
  no envía nada», que no era cierto), pero había que pulsar sin saber si había algo. Juanjo: «Eso no es
  práctico». Ahora:
  - El NAS hace la copia cada dos minutos (`scripts/copiar-comentarios.sh`, en un bucle aparte de
    `nas/reloj.sh`; el programa, `scripts/copiar-comentarios.py`): lee de GitHub todos los hilos de la categoría
    y deja uno por pieza en `comentarios/AAAA-MM-DD/id.json` del sitio, con autor, enlace a su perfil, fecha
    (UTC), enlace al comentario y texto. Siempre lo rehace todo, así que lo editado, borrado u ocultado al
    moderar también cambia en la copia. Trabaja en un clon propio y parcial del sitio (`~/comentarios-sitio`,
    solo `comentarios/`), para no cruzarse con `/sitio`, y sube solo si algo ha cambiado; si entretanto ha
    salido el número, se pone encima (cinco intentos). Si falla, avisa a Juanjo una vez y otra al volver a
    funcionar (`estado/comentarios.fallo`, `registro/comentarios.log`). Lee con un token de grano fino de
    Juanjo (`~/.config/diario-comentarios/github`, copia del de `API_GitHub_diario-vigilante.txt`: solo da
    escritura en las Actions de `periodico`, y para leer las Discussions, que son públicas, basta). Cada vuelta
    es una consulta GraphQL de unos 16 puntos (30 hilos por página, 50 comentarios por hilo y 30 respuestas por
    comentario), unos 500 a la hora de los 5.000 que da GitHub.
    Por qué no es una acción de GitHub, que se lanzaría con cada comentario: lo que sube una acción con
    `GITHUB_TOKEN` no despliega la web («Commits pushed by a GitHub Actions workflow that uses the
    `GITHUB_TOKEN` do not trigger a GitHub Pages build», documentación de GitHub Pages), y las claves de
    despliegue del NAS no pueden subir flujos («refusing to allow an OAuth App to create or update workflow»),
    así que habría dependido del portátil. Lo que sube el NAS con su clave sí despliega la web.
  - El texto es el HTML que da GitHub, pasado por una lista cerrada de etiquetas de texto: sin atributos salvo
    el destino de los enlaces (solo `http`, `https` y `mailto`), sin scripts, estilos ni SVG, y sin imágenes,
    que quedan como enlace, para que leer no cargue nada de fuera. Sin avatares. Un comentario ocultado no
    sale; uno borrado, solo si tiene respuestas («Comentario borrado»), para no dejarlas sueltas.
  - La pieza mira primero el índice de las piezas con comentarios (`comentarios/indice.json`, que escribe la copia
    en cada vuelta, también vacío) y, si está en él, pide su archivo al propio diario y enseña los comentarios con
    sus respuestas (desde el 05-12-2026, debajo de la fila de «Compartir»; antes, encima del aviso y del botón), que ahora dice «Comentar» (en los cinco idiomas). Si no está, no
    pide nada más y solo queda el botón. Hasta el 19-11-2026 pedía siempre su archivo, y cada pieza sin comentarios
    dejaba un 404 en la consola (Juanjo: «arregla lo del error de los comentarios»). Si falta el índice, pide el
    archivo directamente, como antes, para que un fallo del índice no esconda los comentarios. Al pulsarlo se carga giscus como antes y la copia se oculta, porque
    giscus enseña el hilo entero. La fecha, con las mismas reglas que el resto del diario (`fecha_corta` y
    `fecha_con_anyo`, el año solo si no es el actual) y la hora local: el euskera no está en todos los navegadores.
  - La publicación no toca `comentarios/` (`--exclude /comentarios/` en `publicar-nas.sh`, `publicar-web.sh`,
    `publicar.sh` y `vigilante.sh`). Como la copia del NAS puede subir al sitio mientras sale el número, esos scripts
    actualizan con `pull --rebase` (la nota del modelo sigue a su commit con `notes.rewriteRef`) y, si la
    subida falla, se ponen encima y lo intentan otra vez.
  - La frase de privacidad lo dice en los cinco idiomas: los comentarios se leen de una copia del diario y
    giscus se carga solo al pulsar «Comentar».
  Validación: el programa, con una respuesta de GitHub guardada que incluía enlaces `javascript:`, atributos
  `onclick`, `<script>`, SVG, una imagen de `camo`, casillas, emoji, un comentario ocultado y otro borrado con y
  sin respuestas. La página, con dos comentarios y una respuesta simulados, en Chromium, Firefox y WebKit, en el
  ordenador (1280 px) y en el móvil (360 px), tema claro y oscuro, en castellano, catalán y euskera: sin errores
  de JavaScript ni desbordamiento y ninguna petición fuera del diario antes de pulsar; después, `giscus.app` y
  `github.githubassets.com`, y la copia oculta.

## Alternativas descartadas

- **Widget de discusión de Telegram**: necesita un canal público por el que pasen los artículos, y el
  canal ya se descartó.
- **Respuestas de Bluesky**: la web solo las muestra; para comentar hay que ir a Bluesky.
- **Sistema propio en el hosting de bilateria.org**: otro servidor público que mantener y vigilar contra
  el spam.

## Consecuencias

- Moderación desde GitHub: ocultar, borrar o bloquear en la Discussion de cada pieza.
- Leer los comentarios no conecta con nadie de fuera; `giscus.app` se pide solo al pulsar «Comentar», y es la
  única petición a un tercero del diario.
- Lo que se comenta tarda en salir en la copia hasta dos minutos, más lo que tarda GitHub Pages en desplegar;
  en giscus sale al momento. Con el NAS apagado no se copia nada nuevo, pero giscus lo enseña igual.
- La copia lleva como mucho 50 comentarios por pieza y 30 respuestas por comentario; giscus, el hilo entero.
- Si se renombra la categoría, hay que cambiar `GISCUS["category"]` (giscus la busca por nombre).

## Riesgos y limitaciones

- La cuenta de GitHub deja fuera a buena parte del profesorado: aceptado por Juanjo.
- giscus es un servicio de un tercero alojado en Vercel; si cae, el recuadro no carga y el resto de la
  página sigue igual.
- Sin gallego en giscus.

## Validación

Aviso: hilo de prueba con un comentario; la acción tardó unos 10 s desde el comentario hasta el
mensaje. El mensaje para Raül, probado desviado a Juanjo; el hilo de prueba, borrado. Formato: un comentario real
con títulos, negrita, cursiva, tachado, enlaces, cita, listas numeradas y anidadas, tareas, código,
tabla, imagen, mención y emoji, convertido y aceptado por Telegram; un comentario de 16.000 caracteres,
partido en cinco mensajes sin romper el formato; prueba completa desde GitHub en 10 s.

Chromium, Firefox y WebKit, en el ordenador y en el móvil (Pixel 7 e iPhone 15), tema claro y oscuro:
sin errores de JavaScript ni desbordamiento; el único 404 es el de giscus preguntando por un hilo que aún
no existe. Cambio de tema en directo comprobado en Chrome. Revisado en pantalla por Juanjo antes de
publicar.
