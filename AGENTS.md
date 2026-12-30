# Instrucciones para agentes

Este repositorio escribe y publica cada día el Diario de IA Educativa
(<https://diarioiaeducativa.github.io/>), a partir de lo que se habla en los
grupos ChatGPT-IA-edu, Vibe Coding Educativo y EduMedia-IAG. El porqué de cada
pieza está en `docs/adr/`; aquí, lo que hay que saber para trabajar en él.

## Dónde corre

- **En el NAS**, en el contenedor `diario-ia-educativa`
  (`/volume1/docker/diario-ia-educativa`; `compose.yml` y `Dockerfile` se
  copian de `nas/`). Cambiar el `Dockerfile` exige `docker compose build &&
  docker compose up -d`; cambiar `nas/reloj.sh`, reiniciar el contenedor. Lo
  demás lo trae `noche.sh` con `git pull`.
- **El NAS sube cada mañana a este repositorio**: `git pull` antes de tocar
  nada.
- **Horario** (`nas/reloj.sh`): a la 1:00, `noche.sh` con las conversaciones
  del día anterior; a las 5:00, vista previa en la red de casa (ADR 0025); a
  las 6:30, aviso si no está; a las 6:50, `publicar-nas.sh` (sitio,
  repositorio y avisos al bot, que los publica a las 7:00); a las 7:05, el
  carrusel de Instagram (ADR 0015).
- **El informe del día** (ADR 0069): `scripts/informe-dia.py FECHA` (`--listo`, `--enviar`), que manda `reloj.sh` a Juanjo
  en cuanto ha salido todo; el estado del dominical, en `/dominical` (del boletín, solo lectura).
- **Estado y registro**: `estado/<fecha>.{listo,publicado,sin-numero,intentos,avisado}`
  y `registro/<fecha>.log`.
- **El reparador** (ADR 0087): lo que falla no se le avisa directamente a Juanjo; pasa por
  `scripts/reparador.py incidencia "qué ha fallado"`, que lanza un agente con terminal (Opus 5.6,
  `encargos/reparador.md`) en una copia. Un programa comprueba su arreglo (lo protegido, los JSON, el
  texto de los artículos, el generador y las medidas de `reparador.py medir FECHA`) y solo entonces lo
  aplica; si es código, lo guarda en git. A Juanjo le llega un mensaje con lo arreglado, o el aviso de
  siempre con el diagnóstico. `reparador.py estado` dice qué ha hecho (`registro/reparador.jsonl` y
  `registro/reparador-<id>.log`); `touch estado/reparador/apagado` lo desconecta. Un aviso de fallo
  nuevo se manda con `incidencia`, no con `avisar-juanjo`; `--sin-aviso` para lo que antes solo iba al
  registro, `--bloqueo` si el número no ha llegado a prepararse y `--tipo revisar` si es algo que mirar.
- **Todo aviso a Juanjo lleva su tipo** (ADR 0109): `avisar-juanjo --tipo fallo|resuelto|revisar|hecho|info…`, y
  `avisar "texto" tipo` en los scripts que tienen esa función (sin tipo, fallo). Si no, se le mezclan los mensajes.

## Lo que no se puede olvidar

- **La experiencia de los agentes** (ADR 0119): `scripts/experiencia.py` añade a cada encargo las lecciones de ese agente
  y guarda lo que se le corrige. Lo que Juanjo corrija del trabajo de un agente se apunta, en el NAS, con
  `experiencia.py juanjo AGENTE "qué"`. Las lecciones no se editan a mano. Un `agente()` nuevo lleva las llamadas
  (`hoja PASO antes`, delante del encargo; `hoja PASO despues`, detrás, y `recoge`) y las dos prohibiciones de
  `experiencia/`; un paso nuevo, su línea en `AGENTE`. El redactor lee además sus últimas correcciones y repasa su
  borrador en su misma conversación con las sospechas de `scripts/marcas-estilo.py` (ADR 0125).
- **El libro de estilo es `encargos/estilo.md`** (ADR 0078): lo común de todo lo que lee el público. Las guías de
  `encargos/` solo llevan lo propio de su tarea y empiezan remitiendo a él. Una norma de estilo nueva se escribe allí,
  no en cada guía. Cada guía sale además como página del diario (`guia-<nombre>.html`, solo en castellano, ADR 0093),
  y su lista, en la página del libro de estilo, la añade `generar.py`: no se escribe en `estilo.md`.
- **El libro del traductor es `encargos/traduccion.md`** (ADR 0079): norma, obras de consulta, formatos y vocabulario
  de la IA de cada lengua. Una forma nueva de una lengua se fija allí. La terminología del TERMCAT, por sus
  diccionarios abiertos (el Cercaterm tiene una protección contra robots que no se salta): `scripts/termcat.py`, que
  `noche.sh` pone al día cada 30 días, y la herramienta `buscar_termcat` de los agentes (ADR 0094).
- **Las tres normas públicas, en cada lengua** (ADR 0085): el original es el castellano; la traducción, en
  `docs/traducciones/<lengua>/`. **Quien cambie un original lo traduce en el mismo trabajo** (Juanjo, 19-11-2026):
  `scripts/normas-traducir.sh` en el contenedor, `generar.py` y publicar la web, subiendo también
  `docs/traducciones/`; si no, al publicar, esas lenguas pasan a enseñar el castellano. La pasada de `noche.sh` es solo
  la red.
- **El número de reserva** (ADR 0068): piezas, viñeta, «Hace un año» por adelantado y reportaje, listos y
  repuestos cada mañana (`reserva.sh`). Cada mañana, antes de reponer, `reserva.py caducar` retira también la pieza de reserva
  cuyo recurso o mensaje de origen ya está publicado (ADR 0105), y se repone ese mismo día. `reserva.py usar FECHA relleno`, cada noche antes de traducir, completa
  el número hasta tres piezas y pone la viñeta y «Hace un año» si faltan; la web no lo dice.
- **Rescatar lo descartado por error** (ADR 0114): si Juanjo pide contar un mensaje de un día ya publicado,
  `rescatar/<FECHA del número que lo contará>.json` con `[{"mensaje": "grupo:id", "motivo": "…"}]`; `preparar.py` lo
  mete como bloque «RESCATADO» en la entrada de la redacción. Lo de los autores del diario se valora como lo de
  cualquiera: no se descarta por ser suyo.
- **Siempre sale un número** (ADR 0021 y 0028): si fallan los dos intentos,
  la reserva (`reserva/`, del fondo del repositorio y de la biblioteca, alternados; que `reserva.sh` repone cada mañana; las piezas
  caducan a los 60 días y los reportajes a los 28) y reintentos cada 10
  minutos hasta las 9:00. El vigilante de GitHub Actions
  (`.github/workflows/vigilante.yml`) lo comprueba desde las 9:10 (desde las 7:30 si el NAS no responde desde fuera,
  y entonces `publicar-nas.sh` no pisa lo suyo si el NAS vuelve) hasta el final del día; lo lanza
  a su hora el hosting de IONOS (`ionos/lanzar-vigilante.sh`, en `~/.diario-vigilante/`), porque
  el horario de GitHub se retrasa horas. Cambiar ese script exige copiarlo allí.
- **Los avisos de los grupos tienen que valer** (ADR 0120): `scripts/avisos-comprobar.py` (se leen, los tres grupos, saludo
  y de dos a tres puntos). Si no valen, la noche los repite y luego los pasa al reparador; a las 6:50 no se le dan al bot,
  y el reparador, al arreglarlos, se los da (hasta las 12:00). Un JSON nuevo que un agente deja roto se borra y el agente
  se repite. Si se cambian los avisos a mano después de las 6:50, hay que dárselos al bot (`entregar_avisos()`).
- **Publicar la web a mano sin repetir avisos**: en el contenedor,
  `generar.py`, Pagefind, `rsync` a `/sitio` y commit con push. Nunca
  `publicar-nas.sh`, que copia los avisos al bot.
- **La nota del modelo se añade después de `git pull`, no antes**: la copia de trabajo descarga las notas
  (`refs/notes/*`) pisando las locales, así que una nota puesta antes de actualizar se pierde sin aviso. El
  orden es el de `publicar-nas.sh`: `git pull --rebase`, la nota, `git push` y `git push origin refs/notes/ia`.
- **Un artículo de cada grupo, como mínimo** (Juanjo, 16-11-2026; ADR 0076): la reserva completa primero con los
  grupos que faltan; hay reserva de los tres, dos piezas de cada uno (la de EduMedia-IAG, «Del fondo de EduMedia»,
  con `scripts/edumedia-fondo.sh`, ADR 0077; caduca a los 30 días). Y cada agente de `noche.sh` trabaja con copia de los JSON del
  número: si deja uno roto, vuelve a la copia y se repite una vez.
- **Cambiar un número antes de que salga**: editar
  `ediciones|vinetas(-ca)/FECHA.json` en el NAS y `docker exec
  diario-ia-educativa python3 /proyecto/generar.py`.
  **Todo cambio antes de las 7:00 se comprueba en lo que se distribuye a
  partir del número** (Juanjo, 14-11-2026: «cuando hagamos un cambio antes
  de las 7 se debe comprobar si este cambio afecta a los mensajes que se van
  a distribuir»): los avisos de los tres grupos (`avisos/<día de
  publicación>.json`, que el bot publica a las 7:00), los privados a quien
  sale en el número (su lista `personas`, con titulares), el carrusel de
  Instagram de las 7:05 (`scripts/instagram.py imagenes`, que se rehace) y
  la imagen al compartir de cada pieza si cambia un titular
  (`scripts/og-numero.py FECHA`).
  **Y se rehace lo que ya se ha generado a partir de lo cambiado** (Juanjo, 15-11-2026: «tienes que rehacerlos al hacer
  cambios! que no se te olvide»): no basta con mirarlo. El domingo, si cambia el reportaje o una pieza de la semana,
  también el dominical (`dominical/FECHA.json`, sus textos corto y largo para X, Bluesky y LinkedIn) y «La semana en
  vídeo» (`reels/FECHA.json`, su texto de Instagram, y el vídeo, que cierra con el reportaje: `scripts/reel-semana.sh`),
  antes de las 9:00, que es cuando salen. El 15-11-2026 se cambió el reportaje a las 6:51 y el dominical y el vídeo
  salieron a las 9:00 con el anterior. El 14-11-2026 se cambió la viñeta y el
  aviso de ChatGPT-IA-edu salió hablando de la anterior. Ya enviado, un
  aviso se edita con el bot (`editMessageText`, ADR 0037 del bot): son dos mensajes, la portada y el texto
  (ADR 0054 del bot), y sus números están en `datos/diario/<fecha>.publicado.json` del bot.
- **Reportaje especial por encargo** (ADR 0110): cuando Juanjo pida un reportaje sobre un tema para un número
  concreto, escribir el encargo en `estado/FECHA.reportaje-especial` (FECHA, la noche que se prepara: el día antes de
  que salga), con el tema, lo que tiene que explicar y, si es un documento, su texto completo en
  `reportajes-borrador/FECHA-documento.txt`. `noche.sh` lo escribe esa noche con el equipo del reportaje y sale con
  el rótulo «Reportaje especial».
- **Reportaje de reserva a propósito**: crear `estado/<sábado>.reportaje-reserva`
  (ADR 0028).
- **Reportajes de reserva, uno por semana y varios a la vez** (ADR 0028): se escribe uno cuando el más reciente
  cumple 7 días; caducan a los 28. El juez del sábado (`11b`) compara el nuevo con todos y devuelve «nuevo» o
  la clave; `reserva_reportaje.py candidatos` los lista y `usar FECHA CLAVE` pone uno.
- **La rama `instagram` del sitio se rehace cada día con push forzado**:
  GitHub ofrece «Compare & pull request»; no se fusiona nunca.
- **Sin huecos** (ADR 0041): ninguna composición puede dejar espacios vacíos con ninguna cantidad de
  piezas; se comprueba con pocas y con muchas. En la portada, cada sección enseña sus tres más recientes.
  Toda rejilla de piezas en número variable pasa por `en_filas()` (filas de tres y de dos, nunca una suelta;
  ADR 0045). Sin columna ni resumen junto a la apertura, la destacada que sobra (1, 4, 7…) va en ese sitio, en un
  recuadro como el del resumen (ADR 0115).
  Antes de enseñar o publicar un cambio de maqueta, `scripts/revisar-maqueta.js` con `probar-web -s` en
  todas las páginas, idiomas y anchuras (cómo, en su cabecera), y `scripts/revisar-anchos.js` para las
  intermedias: tiene que salir sin avisos. La comprobación está en `scripts/maqueta-pagina.js`; cada madrugada la pasa
  `scripts/revisar-maqueta.py` sobre la vista previa y avisa con la captura si queda un hueco. Dos avisos conocidos se dejan como están (Juanjo, 13-11-2026):
  la fila incompleta de `nb-grupos` en la página de la semana en tableta (tres grupos en dos columnas) y
  el hueco de `lista-videos` en `videos.html` mientras hay menos vídeos que columnas.
- **Lectura automática bloqueada a propósito** (UNESCO en la Biblioteca): no
  se salta.
- **Quién es quién, por la cuenta y no por el nombre** (ADR 0066): el material de los agentes marca a los
  autores del diario (`[autor del diario: …]`) y a quien comparte nombre visible (`scripts/personas.py`); los
  números de cuenta de los autores están solo en `~/.config/diario-autores.json` del contenedor, no aquí.
  Otro «Juanjo» no es Juan José de Haro. `scripts/revisar-autoria.py --dia FECHA` (en `noche.sh`, con su
  corrector `28-autoria`) busca lo que se les atribuye y es de otra cuenta; `--todo` lo pasa por todo lo publicado.
- **Normas de estilo comprobadas** (ADR 0067): ni «quien» ni «quienes» con el sentido de «la persona que», y ninguna
  cita solo en inglés en una edición no inglesa (va con su traducción al lado). Ni el cargo de una persona en el diario («responsable de este diario») si el artículo no trata del diario. `scripts/revisar-estilo.py` las
  busca cada noche (con su corrector `29-estilo`); los «quien» publicados antes del 15-11-2026 no se tocan. También
  los ladillos de los reportajes (ADR 0098): ni moldes de etiqueta («Qué…», «Lo que…», «X o Y»…) ni uno ya usado; el
  mismo molde de pregunta o «Lo que…», tampoco en los antetítulos de ninguna sección; el reportero recibe los publicados en `reportajes-borrador/ladillos-usados.txt`.
- **Corregir una pieza publicada** (ADR 0055): el cambio va en los cinco idiomas a la vez
  (`ediciones`, `biblioteca`, `hace-un-ano` o `reportajes`, y sus `-ca`, `-gl`, `-eu`, `-en`), con la nota en
  `correccion` («Corregido el…», «Actualización del…» o «Nota añadida el…») y el día en `corregido`
  (`AAAA-MM-DD`). Si cambia un rótulo del dibujo, también el SVG de cada idioma y su `ilustracion_alt`. Antes,
  comprobar el dato en su fuente: un aviso de error también puede estar equivocado. Lo que añadió la revisión
  manual (una «Nota de la redacción» lo dice) no se toca sin preguntar.
- **Lo que afirma «La redacción» obliga** (ADR 0055 y 0058): una persona responde de lo publicado; no hay
  publicidad; cuando una pieza trata del propio diario, lo dice. El pie y «Las personas» ya no dicen que una
  persona revisa cada número antes de que salga (Juanjo, 13-11-2026): la vista previa de las 5:00 sigue, pero
  el diario no la promete. No volver a escribirlo sin que lo pida.

## Piezas

- **Qué sale cada día** (el detalle, en cada pieza): el reportaje, el domingo (se escribe la noche del sábado, con la fecha del sábado en `reportajes/`); la columna de opinión, el miércoles (la noche del martes); el comentario de la semana, con el número del lunes (la noche del domingo); «La semana del repositorio», el viernes; «Hace un año», cada día; «La semana en vídeo», la noche del sábado, y el dominical, el domingo a las 9:00.
- **Reportaje del domingo** (ADR 0004): `scripts/reportaje.sh`, que lanza
  `noche.sh` los sábados (o con `REPORTAJE=1`).
  Los sábados de `BALANCES` (`scripts/cifras_ano.py`; en 2026, el 12, el 19 y el 26 de diciembre) es el balance del
  año de un grupo (ADR 0108, `encargos/balance.md`), con las cifras del año calculadas sin IA en `cifras/AÑO/`; los
  miembros los sube el crontab del portátil de Juanjo (`scripts/miembros-grupos.sh`).
  La noche del 30 de diciembre (`ESPECIALES`) es el **número especial de fin de año** (ADR 0116, `encargos/especial-ano.md`):
  `noche.sh` prepara el material del año y las cifras fijas de su portada (`especiales/AÑO.json`, que sí va a git), el
  encargo del reportaje especial (ADR 0110) y la viñeta del año (`estado/FECHA.PASO.extra`); la portada propia, en
  `franja_especial_ano()` de `generar.py`. El 25 de diciembre, el 1 y el 6 de enero, la felicitación con su dibujo, arriba de
  la portada (ADR 0117, `fiestas.py` y `franja_fiesta()`); el 24 y el 25, nieve en la cabecera (`fiestas.nieve()`); en las vacaciones de Navidad, el espumillón por encima de la
  cabecera (`fiestas.espumillon()`).
  El 28 de diciembre, la inocentada (ADR 0118): una noticia falsa sobre el diario, aprobada por Juanjo, en
  `inocentadas/AÑO.json` (fuera de `ediciones/`), y la llufa a Algoritmo en la cabecera; el 29, la nota que la aclara.
- **Revisión de dibujos** (ADR 0005 y 0111): `scripts/revisar-dibujos.py`; lo que
  sigue mal va a `revision/FECHA/retirados/` (con lo que dijo el revisor en `motivos.json`) y el reparador lo
  corrige y lo vuelve a poner: ninguna pieza sale sin dibujo (Juanjo, 01-12-2026). Sus rótulos en cada idioma,
  `scripts/traducir-dibujos.sh FECHA`.
  Los rótulos con número (ADR 0089): el revisor dice de cada uno de qué frase sale y cuántos objetos lo
  representan, y `scripts/recuentos.py comprobar FECHA` lo comprueba; `recuentos.py inventario` lista los dibujos con cifras.
- **Biblioteca** (ADR 0006): `scripts/biblioteca.sh FECHA [ids]`. Su entrada, y la del Repositorio, lleva al final lo ya publicado más parecido a cada
  documento o recurso, para enlazarlo (ADR 0106, `antecedentes.seccion_parecidas()`).
- **Repositorio de VCE** (ADR 0008 y 0018): `scripts/repositorio.sh FECHA
  [urls]`; la cola se calcula cada noche; los viernes, «La semana del
  repositorio», con la lista de lo ya contado en la semana; cada día, hasta dos de la cola (`MAX_DIA`); un día flojo con la cola vacía, el fondo. El umbral de día flojo (`UMBRAL=4`) es
  provisional. La línea de enlaces de cada recurso lleva también a su ficha en el campus de VCE (ADR 0126, `url_campus()`), con la
  lista que deja cada noche `scripts/campus-vce.py`.
- **Dibujos** (ADR 0009 y 0014): `scripts/dibujar.sh FECHA [ids]`, en el NAS
  con `docker exec`. Los iconos de Lucide son un recurso, no una plantilla:
  vigilar que los dibujos no se uniformicen. Al probar un redibujo, quitar
  antes `ilustracion_alt`, o el ilustrador calca lo que describe.
- **Comentarios** (ADR 0030): giscus, en las Discussions del repositorio del
  sitio (categoría «Comentarios»); un hilo por pieza, el mismo en los cinco
  idiomas. El botón «Comentar» va en la fila de «Compartir» y los comentarios salen
  justo debajo (desde el 05-12-2026). giscus se carga solo al pulsarlo: antes, la página no
  se conecta con nadie, y la política de privacidad lo dice; no volver a
  cargarlos solos. Se moderan desde GitHub. Si se renombra la categoría, cambiar
  `GISCUS` en `generar.py`. El aviso de cada comentario (a Juanjo y a Raül,
  por el Bot de IA Educativa) es una acción del repositorio del sitio: por eso
  la publicación no toca `.github/`.
- **Buscadores para los agentes** (ADR 0061): `scripts/buscar.py` para lo publicado y `scripts/buscar_mensajes.py` para
  todo el historial de los grupos (índice en `cache/`, rehecho cada noche; también a mano: `python3 scripts/buscar.py
  vilela`, `--parecidas "texto"`, `buscar_mensajes.py --contexto vce:14875`). Los agentes los usan como herramientas
  `mcp__diario__*` por `scripts/buscar-mcp.py`. Un agente nuevo que escriba o revise lleva `--mcp-config
  scripts/buscar-mcp.json` y el permiso `mcp__diario`; `Bash` sigue prohibido.
- **Los PDF y las webs con JavaScript, con `leer_web`** (ADR 0127): la da `scripts/buscar-mcp.py`, pero abre las páginas el
  contenedor `diario-ia-educativa-lector` (`nas/lector/lector.py`), aparte a propósito: ahí no se añaden claves, carpetas
  ni redes. No se salta a quien no quiere lectura automática (robots.txt, 403 y la lista `NO_LEER`). Al cambiarlo:
  `docker compose restart lector` y `docker exec -i diario-ia-educativa-lector python3 -B - < pruebas/test_lector.py`.
  Su modo `parecidas` usa también el buscador de significados (ADR 0104, `scripts/significado.py`): los vectores de
  los mensajes son los del índice del bot (`/bot-datos/<grupo>/indice/`), los de lo publicado se guardan en
  `cache/significado-publicado.npz`, y los de la consulta los da el servicio `bot-significado`. Sin él, solo palabras.
- **Lo ya contado y la comprobación del repaso** (ADR 0103): antes del revisor, `scripts/antecedentes.py reunir FECHA`
  deja en `ediciones-borrador/FECHA-antecedentes.md` lo parecido ya publicado y los mensajes anteriores (palabras y
  significados juntos, ADR 0104) y los titulares de 60 días; el revisor
  da un veredicto por artículo y breve en `FECHA-veredictos.json`. Después, `antecedentes.py comprobar FECHA SESIONES`
  mira los veredictos y, en la conversación del revisor (cada `agente()` lleva `--session-id` y lo suma a `SESIONES`),
  que abrió cada fuente y cada mensaje; si falta algo, `1-repaso-completar` con `FECHA-falta.md`. El programa solo
  reúne: lo repetido lo juzga el revisor, porque ningún buscador basta.
- **Lo que queda sin confirmar vuelve** (ADR 0128): el redactor y el revisor dejan en `FECHA-pendientes.json` los temas que
  no se pudieron comprobar y los avisos de que algo publicado está mal; `scripts/pendientes.py` los guarda en
  `pendientes/` (solo en el NAS; `pendientes.py ver`). Un tema se busca tres noches. Un aviso lo comprueba el verificador
  (`41-errores`), lo aprueba el revisor en otra sesión (`42-errores-repaso`) y lo aplica el programa en los cinco idiomas;
  a las tres noches sin resolverse, se avisa a Juanjo. Para corregir a mano sirve `pendientes.py corregir FECHA --sin-sesion`.
- **Enlaces en el texto** (ADR 0011 y 0031): lo ya publicado y cada fuente
  nombrada, en su primera mención (`encargos/enlaces.md`). Para enlazar las
  fuentes de piezas ya escritas, `scripts/enlazar-fuentes.py`, que no deja
  cambiar ni un carácter del texto.
- **Noticias en columnas** (ADR 0044): en el ordenador, las noticias y el reportaje (`en-columnas`) van en
  columnas de periódico, con el botón «Una columna» en la línea de la sección; las reglas, al final de
  `estaticos/diario.css`. Lo que tenga que cortar las columnas (un bloque nuevo dentro de `.cuerpo`) se
  añade a su lista de `column-span: all`. «La redacción» también (ADR 0047), en bloques por tema: un apartado nuevo
  de `secciones` se coloca en `BLOQUES_DENTRO` (va en «El diario por dentro», ADR 0082), en el mismo orden en los cinco idiomas. «La redacción» es la versión
  breve: organigrama, «Cómo se hace cada número», cuatro ideas, «Para saber más» y las comunidades. Sus textos son para lectores (ADR 0065): sin detalles técnicos,
  «artículo» y no «pieza», y la cifra de agentes de la entrada, al día si cambia el equipo.
- **Buscador** (ADR 0007): Pagefind, tras `generar.py`, solo en los
  `<article>` con `data-pagefind-body`.
- **Vídeos** (ADR 0016 y 0027): «La semana en vídeo» la noche del sábado
  (`scripts/reel-semana.sh`), como mínimo una pieza de cada número y con
  música distinta cada vez; el dominical sale el domingo a las 9:00 en
  Instagram, X, Bluesky y LinkedIn desde el contenedor del boletín
  (`scripts/redes/dominical.sh`; probar con `--comprobar`). Los `.mp4` van a Internet Archive
  (`diarioiaeducativa_<año>`, ADR 0037) con `scripts/subir-videos.py`, que marca `archive` en su JSON
  tras comprobar la descarga; no se suben a los repositorios.
- **Para tu web** (ADR 0032): `para-tu-web.html` (configurador), `insertar.html` (el widget, para un
  iframe), `noticias*.json`, `datos/AAAA-MM.json`, `feed-*.xml` e `ilustraciones/*.svg` en cada idioma,
  y el botón de cada pieza con su `<template id="republicar">`. Los nombres de archivos y parámetros no
  se cambian: hay widgets pegados en otras webs.
- **Contador de visitas** (ADR 0033): `CONTADOR` en `generar.py` y `ionos/estadisticas/`, desplegado
  a mano en `app/diario-ia-educativa/` del hosting (`config.php`, con las contraseñas, solo allí; no
  sobrescribirlo). Panel privado en <https://bilateria.org/app/diario-ia-educativa/>. Para probar sin
  contar, Playwright ya no cuenta; a mano, `?nocontar=1`. El panel marca solo los navegadores de los autores
  (salto con `volver=1`): publicar el sitio antes que un cambio del panel que dependa de él.
- **Buscadores** (ADR 0039): `robots.txt`, la dirección canónica de cada página y los datos
  estructurados de cada pieza salen de `generar.py` (`cabeza()`, `datos_noticia()`). El diario está en
  Google Search Console, con la cuenta de Juanjo: `estaticos/google0f64171555c8a8ac.html` lo verifica y no
  se borra; de esa verificación depende también la de Bing Webmaster Tools. Una página nueva que deba indexarse pasa por `cabeza()` y entra en `sitemap()`.
  `sitemap-news.xml` (ADR 0063) lleva las piezas y breves de las últimas 48 horas en los cinco idiomas, para Google
  Noticias: un tipo de pieza nuevo entra también en `noticias_recientes()`.
- **Wayback Machine** (ADR 0046): `publicar-nas.sh` lanza en segundo plano `scripts/archivar.py FECHA`, que
  pide a Internet Archive (Save Page Now, sin cuenta) la portada, el día y cada pieza en los cinco idiomas,
  una cada 20 s; registro en `registro/archivo.log`. Para un día ya publicado, a mano con la misma orden.
- **Aviso a la web personal de Juanjo** (ADR 0121): `publicar-nas.sh` lanza también `scripts/avisar-portada.py FECHA`,
  que espera a que el número esté en línea y lanza la tarea «Actualizar» de jjdeharo.github.io, para que su quiosco de
  prensa lo copie; la clave, en `~/.config/diario-portada.json` del contenedor; registro en `registro/portada.log`.
- **La semana y el mes** (ADR 0034): `semana/AAAA-WW/` (semana de los mensajes, selector `?grupo=`),
  `mes/AAAA-MM/` y la hemeroteca por semanas. El boletín deja el pódcast y el vídeo de cada grupo en
  `multimedia/AAAA-WW.json` (formato en su `LEEME.md`) y `reloj.sh` vuelve a publicar solo la web con
  `scripts/publicar-web.sh`, con el número del día ya publicado.
- **Hace un año** (ADR 0040): `scripts/hace-un-ano.sh FECHA`, cada noche: los mensajes del mismo día
  del año anterior al de publicación (±1 día solo si el justo no da para nada, con el motivo en `otro_dia`, que contrasta el verificador), una pieza en `hace-un-ano/` de 150 a 250 palabras, sin
  repetir tema del último mes, con un díptico «Entonces / Ahora»; en la portada, un recuadro a todo el
  ancho con lo de hoy; sección sin entrada en el menú (`SECCIONES_FUERA`), con enlace en el pie.
- **La columna de opinión** (ADR 0092): los miércoles, `scripts/columna.sh FECHA` (la noche del martes, o con
  `COLUMNA=1`), en `columnas/`, sección `opinion` (sin menú, como «Hace un año»), firmada por el modelo (`autor`). La
  escribe GPT-6.3-Astra, que elige el tema: el contenedor deja el encargo con el material y un `pedido` en
  `columnas-trabajo/<clave>/`, y `nas/columnista.sh` (crontab del NAS, cada minuto) lanza Codex en la caja del agente de
  noticias, sin terminal. El verificador no toca la tesis. Siempre una de reserva (`reserva/columnas/`, la escribe
  `reserva.sh`): el juez elige entre las dos y la otra se descarta. En la portada sigue toda la semana, como el
  reportaje: el día que sale, en un anuncio a la derecha de la apertura (`apertura_portada()`; debajo, por debajo
  de 64 rem), para llamar la atención ese día; los siguientes, en su franja después de la viñeta. La firma, encima del titular: el dibujo en un
  círculo, «Astra» y «Columnista de IA · …» (`COLUMNISTAS` en `generar.py`, con la biografía de la ficha de
  «Opinión» en las cinco lenguas); si cambia el columnista, va allí. Escribe dentro de los principios del diario, el
  apartado «La línea de la opinión» de las normas, que `scripts/columna.py` le pasa tal cual: cambiarlos es cambiar
  ese apartado (y traducirlo). Está
  en «La redacción» (equipo, organigrama, «El diario por dentro») y en las normas (`docs/como-se-hace.md`).
- **Comentario de la semana** (ADR 0038): `scripts/comentario-semana.sh AAAA-WW`, que lanza `noche.sh`
  la noche del domingo (o con `COMENTARIO=1`): uno general y uno por grupo en `comentario-semana/`,
  de 150 a 250 palabras; `scripts/comentario_semana.py comprobar` dice si vale.
  El lunes, la portada lo anuncia junto a la apertura (`anuncio_semana()`, ADR 0100), con los dibujos de la semana que quepan (`miniaturas_semana()`, ADR 0107).
- **Resumen del vídeo semanal, traducido** (ADR 0057): cuando el boletín deja o cambia `multimedia/AAAA-WW.json`,
  `publicar-web.sh` lanza antes `scripts/multimedia-traducir.sh`, que traduce el resumen de cada grupo a
  `multimedia-XX/` (un agente por idioma) solo si falta o si el resumen ha cambiado; `scripts/multimedia.py
  pendientes` dice qué falta. Sin traducción al día, esa edición lo enseña en castellano y lo dice.
  Desde la semana 2026-47 llega también el del pódcast (`resumen_podcast`, ADR 0101); los dos salen plegados en
  su entradilla (`resumen_plegado()`).
- **App de Android y lectura sin conexión** (ADR 0042): `estaticos/sw.js` (primero la red; sin ella,
  lo guardado y `sin-conexion.html`); si cambia lo que guarda, subir `CACHE`. La app es una TWA en
  `android/` (`construeix.sh`, con la clave en `~/.config/diario-ia-educativa/android/`), vinculada por
  `estaticos/.well-known/assetlinks.json`, que no se borra. Sin Chrome, abre en el WebView de Android (ADR 0096), donde
  la web no sabe que está en la app. La política de privacidad de la ficha es
  `privacidad.html` (ADR 0070): que siga diciendo lo que guarda el dispositivo.
- **Imagen al compartir** (ADR 0010): la del número (`og/numeros/`) y la de cada pieza en cada idioma
  (`og/piezas/<idioma>/<fecha>-<id>.png`, aligeradas con Pillow); las hace `scripts/og-numero.py` en
  `publicar-nas.sh`. Tras corregir un titular en los cinco idiomas, `scripts/og-numero.py FECHA` rehace las de
  ese día.
- **Compartir** (ADR 0090): el botón «Compartir» de cada artículo despliega el enlace (compartir o copiar) y una
  imagen de 1080 × 1350 que dibuja el navegador (`estaticos/compartir.js`) con lo que hay en la página (compartir,
  copiar o guardar); la viñeta, el mismo botón (`boton_vineta()`), con la tira en horizontal y su «A partir de»;
  no se guarda ninguna imagen. Si cambian las clases de la cabecera, del titular, de la entradilla o de la sección,
  o la meta `imagen` de Pagefind, comprobar que la tarjeta sigue saliendo entera.
- **Comprobaciones sin IA** (ADR 0056): cada noche, `scripts/revisar-idiomas.py --dia FECHA` busca castellano
  colado en las ediciones traducidas (`registro/FECHA-idiomas.txt`); un aviso falso se arregla en sus listas
  (`PROPIOS`, `SOLO_ES`, `FUERTES`). Los miércoles, `scripts/revisar-enlaces.py --encargar` busca enlaces caídos
  (`registro/enlaces.log`, estado en `estado/enlaces.json`) y le encarga al reparador la nota de cada pieza en los cinco
  idiomas (ADR 0130); a Juanjo le llega ya hecha. Lo resuelto queda en `enlaces_anotados` de la pieza.
- **Erratas de regla fija y titulares largos** (ADR 0059): cada noche, antes de generar, `scripts/corregir-erratas.py
  --dia FECHA` corrige sin IA «y» ante «i», «o» ante «o» y, en inglés, las comillas españolas, y avisa en el
  registro de los titulares de más de 90 caracteres (el tope está en los encargos). Una regla nueva se añade
  allí y se prueba con `--mirar`; sin `--dia` repasa todo lo escrito.
- **Saltar al contenido** (ADR 0059): lo pone `cabecera()`, y `escribir()` marca el `<main>` como destino; una
  página nueva con cabecera lo lleva sola. Las fuentes de «Comprobado en» van en rejilla, no con `columns`, y la
  tabla de un reportaje corta las columnas al imprimir: no volver atrás sin probar Firefox, Safari y el papel.
- **Contacto** (ADR 0051 y 0064): `contacto.html`, con el correo (`CORREO_CONTACTO`, un buzón de IONOS que reenvía) y enlace en el pie de todas las
  páginas; es la dirección de la declaración de noticias de Google Play: no se renombra ni se quita del pie.
- **Normas editoriales** (ADR 0088): `normas.html`, enlazada en el pie de todas las páginas como «Normas editoriales»;
  es la dirección de las directrices editoriales de la declaración de Google Play: no se renombra ni se quita del pie.
- **Privacidad** (ADR 0070): `privacidad.html`, con enlace en el pie; en «La redacción», el apartado de las visitas solo
  lleva a ella (conserva el ancla `#privacidad`). Si cambia el contador, el alojamiento, lo que guarda el dispositivo o un
  servicio de terceros, se cambia en los cinco idiomas.
- **Anuncio de la app** (ADR 0071): franja bajo las secciones de la portada hasta `PROMO_APP_HASTA` (22-11-2026); no
  sale dentro de la app ni en iPhone, y se puede cerrar.
- **Hemeroteca** (ADR 0053): un calendario por la fecha de cabecera, con el número elegido a la derecha (sus
  titulares, de `datos/AAAA-MM.json`, y su portada en miniatura, que `scripts/portadas.py` captura en
  `publicar-nas.sh` y se guarda en `portadas/`) y el resumen de cada semana. El día se elige con un clic, nunca
  al pasar el ratón. En las páginas de un número anterior, el menú lleva a su portada («‹ Núm. 9 ›») y a la de hoy.
- **Las páginas que acumulan** (ADR 0050 y 0062): las secciones, «Breves», «Reportajes» y «La viñeta» enseñan lo
  reciente (`RECIENTES`) y, al pie, los meses en un selector como la hemeroteca (`selector_meses()`); la página de
  un mes de una sección o de «Reportajes» es un índice de titulares (`indice_mes()`). Cada una lleva un buscador
  de la sección (`buscador_lista()`), que abre `buscar.html` con la sección elegida: su valor es el nombre de la
  sección en cada idioma, el filtro de Pagefind. La miniatura de cada resultado es la meta `imagen` que pone
  `indexado()`; lo que devuelve `indexado()` acaba en `</span` y lo cierra quien lo llama.
- **Lectura en voz alta** (ADR 0073): «Escuchar» en artículos y reportajes, con la voz del dispositivo (Web Speech
  API) y solo voces locales, salvo en Firefox, eligiendo la mejor (`puntos()`); sin voz del idioma, no sale. `boton_escuchar()` y `SCRIPT_LECTOR` en
  `generar.py`. Si cambia lo que se lee o lo que se guarda (`diario.velocidad`), también la página de privacidad.
- **Tamaño de la letra** (ADR 0113): el menú «AA» de la cabecera (`boton_letra()`, cuatro tamaños) multiplica la letra del
  contenido por `--letra` (×1 a ×1,5, guardado en `diario.letra`). Un `font-size` nuevo del contenido en `diario.css`
  va como `calc(Xrem * var(--letra))`, o con `var(--letra-t)` si es de 1,4 rem o más; la cabecera, el menú y el pie,
  sin multiplicar. Al cambiar la maqueta, `revisar-maqueta.js` también con `-l diario.letra=4`.
- **Edición en papel** (ADR 0054): botón «Imprimir» en cada pieza y `FECHA/papel.html` para el número entero; la
  maqueta, en el `@media print` de `estaticos/diario.css`. Lo que solo va en papel lleva `solo-papel` y no sale nunca
  en pantalla. El QR lo dibuja segno (en el `Dockerfile`). No se guarda ningún PDF. El aviso de IA, de
  traducción y la licencia van al final (`creditos_papel()`), porque el pie no se imprime.
- **Aviso privado a quien sale en el número** (ADR 0052): `scripts/avisos-personas.py` añade `personas` a los
  avisos (quién aportó cada pieza, con los datos del bot) y el bot les escribe por privado a las 7:00.
- **Avisos del número** (ADR 0043): la app mira `ultimo.json` (no se renombra: hay apps que lo leen) hacia
  las 7:00 y cada 15 minutos hasta las 9:30. Su código está en `android/avisos/` y lo engancha `aplicar.py`
  (lo lanza `construeix.sh`), porque `bubblewrap update` lo borra del manifiesto. Para probar, el emulador
  `prueba-twa` (`ANDROID_AVD_HOME=~/.config/.android/avd`), sin ventana; el registro, `adb logcat -s Avisos`.
  Dentro de la app, la portada los ofrece en una tarjeta («Activar» · «Ahora no», ADR 0095) hasta que se pulsa
  un botón o el enlace del pie, que se queda para apagarlos o encenderlos después.
- **La forma de las piezas** (ADR 0077): el cuerpo es una lista de párrafos. `scripts/forma.py ARCHIVO`, sin IA,
  parte el que llega como texto seguido; lo llama `traducir` antes de cada traducción, y `cargar()` lo parte al
  leer. Un encargo nuevo con modelo de JSON lo pide como lista.
- **Una traducción que no vale no deja el número en castellano** (ADR 0026, cambio del 17-11-2026): `traducir`
  (`scripts/traducir.sh`) repite una vez la que no pasa la comprobación o no se ha escrito, diciéndole al
  traductor qué falló; si la segunda tampoco vale entera, `idiomas.py comprobar --conservar` deja en castellano
  solo los artículos que fallan (`sin_traducir`) y el resto traducido. Un tipo nuevo de pieza que se traduzca
  entra en `PRINCIPAL` de `idiomas.py`, o no se sabrá que falta.
- **Rehacer una traducción quitada antes de publicar**: arreglar el original y, en el contenedor,
  `scripts/traducir-dia.sh FECHA` (traduce solo lo que falta), `generar.py` y `scripts/revisar-idiomas.py --dia FECHA`.
- **Ninguna lengua se queda sin número** (ADR 0129): si la traducción falla, sale en castellano, y
  `scripts/idiomas.py salen FECHA` compara las cinco ediciones del sitio generado, de noche y antes de publicar.
- **Cinco idiomas** (ADR 0026): `/ca/`, `/gl/`, `/eu/` y `/en/`;
  traducción nocturna (`scripts/traducir.sh`) y de un día ya publicado
  (`scripts/traducir-dia.sh FECHA [idiomas]`, en una copia fuera de `/home`).
  Vídeos solo en castellano y catalán; avisos e Instagram, solo en castellano.

## Probar en local

En una copia en el directorio temporal, con `CLAUDE_CONFIG_DIR` apuntando a
una copia de las credenciales de Claude Code (borrarla al acabar), para no
usar el perfil de quien trabaja. Para el repositorio de VCE,
`REPOSITORIO_MODO=dia|semana|fondo`.
