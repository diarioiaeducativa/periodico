# 92. La columna de opinión de los miércoles, escrita por un modelo de otra casa

Fecha: 2026-11-19 · Actualizado: 2026-12-11 (GPT-6.3-Astra, a prueba) · Estado: aceptado

## Contexto

Todo lo que publica el diario es información: en «Debates» se exponen las posturas sin tomar partido. Juanjo
propuso (19-11-2026) un artículo de opinión semanal escrito por «un agente de alto nivel», GPT-6.2-Astra, sobre
un tema polémico de la semana. Se descartó una columna diaria: en los grupos no hay un debate de verdad cada día,
y un mismo columnista a diario repite sus manías de estilo. Pidió además que siempre haya una de reserva, como con el
reportaje: «al ser de opinión no es tan importante la fecha… en el momento de publicar se elige uno y el otro se
descarta». La primera salió en el número del 18-11-2026, sin anunciarla; ese mismo día pidió contarla en «La
redacción» «y donde haga falta».

El resto del diario lo escriben modelos de Claude. Que la opinión la firme un modelo de otra casa la separa a la
vista de la información y evita que todo salga de la misma voz.

## Decisión

- **Una columna los miércoles**, en la sección «Opinión» (`opinion`, en `SECCIONES_FUERA`: con su página y sin
  entrada en el menú, con enlace en el pie), sin dibujo. El día que sale, en la portada y en la página de
  su número, un anuncio en un recuadro a la derecha de la apertura, en un tercio del ancho, con el titular, la firma,
  la entradilla y «Leer la columna», y la apertura a su lado con el titular a lo ancho y, debajo, la entradilla y el
  dibujo (`apertura_portada()`); por debajo de 64 rem, el anuncio pasa debajo de la apertura. Es para llamar la
  atención ese día (Juanjo, 19-11-2026: «es para llamar la atención ese dia y romper la monotonia del diario, el resto
  de dias no cambia»). Los días siguientes sigue en la portada, como el reportaje (`opinion_reciente()`), en una franja
  a todo el ancho después de la viñeta, con el reportaje, lo más reciente primero (`tras_la_vineta()`). El titular de
  la columna va en redonda, como los demás: la cursiva, que puso el agente para distinguirla, se confundía con un
  antetítulo y no estaba en la página de la columna (Juanjo, 19-11-2026: «quitalo»). En la página de la sección, las columnas van una debajo de otra en recuadros
  de texto: en la rejilla de las secciones, sin dibujo, ocupaban la casilla de un dibujo con el icono. La columna lleva al final una nota fija:
  el diario comprueba sus datos y la opinión es del modelo.
- **La firma, como la de un columnista** (Juanjo, 19-11-2026: «la firma de opinión, ¿se podría humanizar algo?»): encima
  del titular, como en La Vanguardia y elDiario.es (que se consultaron ese día), un dibujo en un círculo, como la foto
  del columnista, y al lado «Astra» y debajo «Columnista de IA · GPT-6.3-Astra, de OpenAI», en cada lengua
  (`opinion_quien`). «Astra» sale del nombre del modelo, y la segunda línea dice que es una IA y su nombre exacto.
  El dibujo es una columna dórica con cara: la columnista hecha columna. Lo dibujó Fable, con tres propuestas; se
  descartaron una estrella (dibujada antes por Opus), por ser un lugar común de la IA («hay que huir de las frases
  hechas, en este caso de dibujos hechos»), y una columna jónica, porque sus volutas parecían cuernos. El columnista
  se busca por el campo `autor` en `COLUMNISTAS` (`generar.py`), con su nombre, su modelo, su casa y su dibujo; un
  autor que no esté allí firma «Por {autor}». Ni la firma ni la nota las escribe el columnista: las pone el
  generador, en cada lengua.
- **La página del columnista**: en «Opinión», arriba, la ficha de cada columnista (`ficha_columnista()`), como la
  página de un columnista en un diario: el dibujo en grande, el nombre, quién es y una biografía corta, en cada
  lengua (`bio` en `COLUMNISTAS`), que solo cuenta lo que hace en el diario. Debajo, las columnas sin la firma, que
  repetida en cada una «no quedará bien» (Juanjo, 19-11-2026); si un día hay más de un columnista, cada columna
  vuelve a llevarla, para saber de quién es.
- **La línea de la opinión** (Juanjo, 19-11-2026, al preguntar si la opinión debía tener tendencia y si se le podían
  pasar sus propias ideas a Astra): sus ideas no, porque la nota dejaría de ser verdad («la opinión es del modelo») y
  la columna se leería como la del administrador de los grupos con otra firma; una línea pública, sí, como en los
  diarios. Siete principios en las normas públicas (apartado «La línea de la opinión» de `docs/como-se-hace.md`): el
  aprendizaje primero, los datos del alumnado protegidos, la IA como herramienta, al alcance de cualquier docente,
  equidad, transparencia y rigor antes que contundencia. Cinco salen de criterios de Juanjo; el primero y la equidad
  los añadió el agente; Juanjo los aprobó así («déjalo así»). No dicen qué pensar de cada debate, sino desde dónde se
  opina. Astra los recibe con su encargo, sacados de ese apartado (`principios()` en `scripts/columna.py`), y elige
  dentro de ellos; el verificador no publica la que vaya contra alguno, sin cambiarle la tesis (así cuenta también
  cuando no hay columna de reserva), y el juez descarta la que choque con ellos, o las dos («ninguna»). La nota de
  cada columna y la biografía enlazan el apartado (`#apartado-10`: los apartados de las normas llevan un ancla por su
  número, la misma en todas las lenguas).
- **El columnista elige el tema**, se documenta y escribe (Juanjo, 19-11-2026, al ver que Claude buscaba el debate
  por él: «eso no debería hacerlo codex?»). Encargo: `encargos/columna.md`. Tesis clara, la postura contraria en su
  mejor versión, ideas y no personas, datos con su enlace, de 600 a 800 palabras.
- **Datos comprobados, opinión libre**: el verificador (Sonnet, `39-columna-verificacion`) contrasta cada dato y que
  no aparezca nadie de los grupos, sin tocar la tesis, los argumentos ni el tono. Un programa
  (`scripts/columna.py comprobar`) mira la medida, el titular, los enlaces y la forma.
- **Siempre una de reserva** (`reserva/columnas/`): si hay una cuando sale la nueva, el juez (Opus,
  `40-columna-eleccion`) elige la mejor y la otra se descarta; si la nueva no vale, sale la de reserva. La mañana
  siguiente, `reserva.sh` escribe otra si no queda ninguna (con los mensajes de la última semana y las piezas de
  las cuatro últimas, sobre un debate que no dependa de unos días). Así, cada semana Astra escribe dos columnas.
  El informe del día la cuenta en «RESERVA» y avisa si falta (`scripts/informe-dia.py`; añadido el 21-11-2026,
  cuando Juanjo vio que no salía).
- **Dónde corre el columnista** (`nas/columnista.sh`, cada minuto en el crontab del NAS): `scripts/columna.sh`, en el
  contenedor del diario, deja en `columnas-trabajo/<clave>/` el encargo con todo el material dentro (`prompt.md`), la
  forma de la respuesta (`esquema.json`) y un `pedido`; el NAS lanza Codex en la caja del agente de noticias
  (`noticias-chatgpt-ia-edu`: sistema de archivos de solo lectura, sin privilegios, con su cuenta de ChatGPT), sin
  terminal (`--disable shell_tool`), con la búsqueda en la web y la respuesta comprobada contra el esquema. Deja
  `columna.json` y `hecho`, que es lo que espera `columna.sh` (50 minutos como mucho).
- **Horario**: la noche del martes al miércoles, en `noche.sh` (o con `COLUMNA=1`), y la de reserva a las 8:00 en
  `reserva.sh`. Ninguna coincide con el agente de noticias (de 4:39 a 5:10), que usa la misma cuenta de ChatGPT.
- **Traducción**: la de siempre (`traducir 38-columna-traduccion columna`, tipo `columna` en `idiomas.py`), que
  conserva el tono y la fuerza de cada argumento. Las comprobaciones nocturnas de estilo, autoría y erratas incluyen
  `columnas/`.
- Sin columna, el número sale igual; si no hay ni nueva ni de reserva, `incidencia`.

## Evidencia y validación

- La prueba del 19-11-2026 en el portátil: GPT-6.2-Astra con razonamiento alto eligió el tema (qué se califica
  cuando se permite la IA, de tres conversaciones de ChatGPT-IA-edu), con 687 palabras y dos fuentes, que se
  comprobaron (el informe de la Office for Students y Advance HE del 11-11-2026 y el modelo de declaración del
  INTEF). Gastó unos 111.000 tokens: 13 puntos de la sesión de 5 horas de Codex y 2 del límite semanal.
- Codex no puede ejecutar órdenes dentro de Docker con su caja (`workspace-write` pide bubblewrap y falla); con la
  caja desactivada, una instrucción colada en un mensaje de los grupos podría usar la terminal con la cuenta de
  ChatGPT a mano. Por eso va sin terminal y con el material en el encargo, como el agente de noticias (unos 380 kB
  con siete días de mensajes, sin los «Contexto: día anterior», que se repiten).
- El anuncio, el artículo y la sección se probaron en Chromium y Firefox, en escritorio, tableta y móvil, con tema claro y
  oscuro.

## Riesgos

- La consulta de Codex depende del acceso de la cuenta de ChatGPT del agente de noticias, que este renueva cada
  día al ejecutarse; si un día caduca, falla la columna nueva y sale la de reserva.
- «La redacción» la cuenta en los cinco idiomas: 18 agentes, el columnista y el juez de la columna en el equipo
  («Los miércoles»), su fila en el organigrama, el apartado de «El diario por dentro» y la excepción a «Son agentes
  de Claude». Las normas (`docs/como-se-hace.md`) la recogen en el número, en la tabla de normas, en «Quién hace cada
  cosa», en el horario, en la reserva y en las revisiones. Si cambia el modelo que la escribe, hay que cambiarlo en
  todos esos sitios.

## Cambio de modelo: GPT-6.3-Astra, a prueba (11-12-2026)

Juanjo decidió probar GPT-6.3-Astra, también con razonamiento alto, como columnista: «para la columna probaremos gpt
6.3 Astra con razonamiento alto». La primera columna con él es la de la noche del martes 15-12-2026.

- El Codex de la caja del agente de noticias (0.170.0) no lo conocía: «The 'gpt-6.3-astra' model is not supported
  when using Codex with a ChatGPT account». Se subió a la 0.177.1 (publicada el 11-12-2026; `CODEX_VERSION` y
  `CODEX_SHA256` del `Dockerfile` de `noticias-chatgpt-ia-edu`, con la suma de la publicación oficial). Con ella
  responden GPT-6.3-Astra (alto) y GPT-6.2-Sol (bajo), el modelo de las noticias, que comparte la caja.
- Cada columna lleva en `autor` el modelo que la escribió. Las de GPT-6.2-Astra, también las de reserva escritas
  antes, conservan su firma: `COLUMNISTAS` tiene las dos entradas. En la página «Opinión» sale una sola ficha de
  Astra, la del modelo más reciente; si hay columnas de los dos, cada una lleva su firma.
- Cambia en los mismos sitios que enumera «Riesgos»: `scripts/columna.sh`, `nas/columnista.sh`, `reserva.sh`,
  «La redacción» (`generar.py` e `idiomas_web.py`), el organigrama en las cinco lenguas y las normas con sus traducciones (solo el
  nombre del modelo, con la huella nueva).
- Hipótesis sin comprobar todavía: que escriba una columna completa dentro del tiempo (45 minutos) y con un gasto de
  la suscripción parecido al de GPT-6.2-Astra. Si falla, sale la de reserva, como siempre; volver atrás es cambiar
  el modelo en `scripts/columna.sh` (o `MODELO_COLUMNA` y `AUTOR_COLUMNA`).

## El público, en el encargo (16-12-2026)

Juanjo encontró difícil de seguir la primera columna de GPT-6.3-Astra (la del 16-12-2026, con una igualdad de primaria
como ejemplo) y pidió decirle al columnista para quién escribe. El libro de estilo, que recibe con el material, ya lo
decía, pero su encargo solo le dedicaba media línea. Ahora `encargos/columna.md` nombra al público, pide un solo hilo y
que los ejemplos expliquen qué se hace, qué resulta y qué demuestran. Hipótesis sin comprobar: que baste con eso; se verá
en las próximas columnas.

## Alternativas descartadas

- **Una columna diaria**: no hay un debate de verdad cada día y la voz de un solo columnista cansa.
- **Que Claude elija el tema y prepare el debate para Astra**: lo que firma un agente lo hace entero ese agente.
- **Codex dentro del contenedor del diario, con terminal**: tendría a mano las claves de publicación del diario.
