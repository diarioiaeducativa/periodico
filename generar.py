#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Genera la web del «Diario de IA Educativa» a partir de las ediciones, en castellano
(raíz del sitio) y traducida al catalán, gallego, euskera e inglés (carpetas ca/, gl/, eu/ y en/, ADR 0026). Sin dependencias: solo la biblioteca estándar.

La portada reúne lo de los últimos días (un día suelto da para pocas piezas); cada
día queda además en su propia página, como archivo."""
import datetime
import hashlib
import html
import json
import pathlib
import posixpath
import re
import os
import shutil
import urllib.parse
from email.utils import format_datetime
from zoneinfo import ZoneInfo

import fiestas
import vineta

RAIZ = pathlib.Path(__file__).resolve().parent
CLAVE_PROVISIONAL = "2099-"   # las fechas de trabajo de la reserva (scripts/reserva.py y compañía): nunca son un número
SITIO = RAIZ / "sitio"
# Para revisar los dibujos de la reserva (ADR 0005 y 0068): con PERIODICO_SITIO_RESERVA=<carpeta>, el sitio sale con las
# claves provisionales en esa carpeta, que nunca puede ser sitio/: se revisan sin que lleguen a la web
SITIO_RESERVA = os.environ.get("PERIODICO_SITIO_RESERVA")
if SITIO_RESERVA:
    SITIO = pathlib.Path(SITIO_RESERVA).resolve()
    if SITIO == (RAIZ / "sitio").resolve() or SITIO == pathlib.Path("/sitio"):
        raise SystemExit("generar.py: PERIODICO_SITIO_RESERVA no puede ser la carpeta de la web")
NOMBRE = "Diario de IA Educativa"     # en castellano; cada idioma lleva el suyo en IDIOMAS
DIAS_PORTADA = 7        # los breves y el reportaje de la portada, de esta última semana
POR_SECCION = 3         # piezas de días anteriores en el bloque de cada sección de la portada: una fila entera
MAX_BREVES = 3
MAQUETA = "diario"
# Dirección pública del sitio, para los enlaces absolutos del RSS y de la vista previa al compartir
BASE = os.environ.get("PERIODICO_BASE", "https://diarioiaeducativa.github.io/")
ORDEN_SECCIONES = ["herramientas", "vibecoding", "multimedia", "debates", "novedades", "biblioteca"]
SECCIONES_FUERA = ["hace-un-ano", "opinion"]   # con su página, pero sin entrada en el menú: se llega desde el número y el pie (ADR 0040 y 0092)
# «La redacción» en columnas (ADR 0047): los apartados de `secciones`, por su posición, en bloques por tema:
# cómo trabajan los agentes; las secciones del diario; quién lo lee y quién lo hace. El último empieza por las
# comunidades, con su diagrama arriba de la primera columna: en medio, al no poder partirse, dejaba un hueco
# al pie de la última. Mismo orden en los cinco idiomas.
# «El diario por dentro» (ADR 0082): los apartados de la antigua «La redacción», en bloques por tema (cómo trabajan los
# agentes; las secciones; quién lo lee y quién lo hace; lo que se publica y cómo se corrige), y al final las
# instrucciones de cada agente
BLOQUES_DENTRO = ((0, 1), (2, 3, 4, 5, 6, 7), (11, 12, 8, 9, 15, 10, 14, 13))   # con la columna de opinión, la 4 (ADR 0092)
TODAS_SECCIONES = ORDEN_SECCIONES + SECCIONES_FUERA
TEMA_BIBLIOTECA = "https://t.me/ChatGPTedu/21753"
REPOSITORIO = "https://vibe-coding-educativo.github.io/app_edu/"   # el Repositorio de recursos de VCE (ADR 0008)
CODIGO = "https://github.com/diarioiaeducativa/periodico"   # el código de la redacción, público (ADR 0019)
VCER = ("recomendable", 100, "2026-11")   # la última evaluación VCER: resultado, porcentaje y mes (ADR 0020, evaluacion-vcer.md)
# Primer día del número 1: los días anteriores (la prueba) salen en portada y archivo, sin número
LANZAMIENTO = "2026-11-01"

GRUPOS = {
    "chatgpt": ("ChatGPT-IA-edu", "ChatGPTedu"),
    "vce": ("Vibe Coding Educativo", "vceduca"),
    "edumedia": ("EduMedia-IAG", "EduMediaIAG"),
}

# Idiomas: castellano en la raíz y los demás en su carpeta (ca/, gl/, eu/, en/; ADR 0026). El contenido
# traducido vive en ediciones-XX/, ilustraciones-XX/, vinetas-XX/…; si falta algo, se usa el original.
# Los textos de la web en gallego, euskera e inglés están en idiomas_web.py.
IDIOMAS = {
    "es": {
        "codigo": "es", "locale": "es_ES",
        "carpeta": "", "sufijo": "", "nombre": "Castellano", "titulo": "Diario de IA Educativa",
        "edicion": "Edición en castellano",
        "lema": "La inteligencia artificial, contada desde tres comunidades docentes",
        "dias": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
        "meses": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                  "septiembre", "octubre", "noviembre", "diciembre"],
        "secciones": {"herramientas": "Herramientas", "vibecoding": "Vibe coding", "multimedia": "Multimedia",
                      "debates": "Debates", "novedades": "Instituciones y empresas", "biblioteca": "Biblioteca", "hace-un-ano": "Hace un año", "opinion": "Opinión"},
        "num_prueba": "Número de prueba", "actualizado": "Actualizado el", "num": "Núm.", "numero_largo": "Número",
        "tema": "Cambiar entre tema claro y oscuro", "tam_letra": "Tamaño de la letra", "tam_letra_niveles": ["normal", "grande", "más grande", "muy grande"], "navegacion": "Navegación",
        "contacto": {"titulo": "Contacto", "enlace": "página de contacto", "txt": "Para avisar de un error, pedir que se retire algo o hacer cualquier consulta sobre el diario o su app.", "correo": "Correo", "otras": "También se puede abrir una incidencia en {incidencias} o escribir a las personas que administran cada grupo."},
        "privacidad": {"titulo": "Privacidad", "enlace": "página de privacidad", "txt": "El {diario} no pide cuentas, no lleva publicidad y no guarda datos de las personas que lo leen.", "doc": "en su documentación", "dudas": "Las dudas se pueden plantear en la {contacto}.", "apartados": [("Las visitas", "El diario cuenta las visitas y las páginas que se abren, sin cookies. Al contador solo le llega la suma: ni la dirección IP, ni el navegador, ni ningún identificador. Las cifras se guardan por horas 25 meses como máximo, el plazo que da como referencia la {aepd} en su guía sobre medición de audiencia, y después queda solo el total de cada año."), ("Lo que queda en el dispositivo del usuario", "El navegador o la app recuerdan durante 13 meses qué páginas ya se han contado, para no contarlas dos veces. También recuerdan el tema, el idioma, el tamaño de la letra, la lectura en columnas y la velocidad de la lectura en voz alta que se eligen, y guardan una copia de las páginas abiertas y del último número para leer sin conexión. La lectura en voz alta usa solo las voces del propio dispositivo. Nada de esto sale del dispositivo."), ("La app de Android", "Es esta misma web y no recoge nada más. Los avisos del número son optativos: el móvil mira en la web del diario si ya está publicado y no se envían datos."), ("Otros servicios", "El diario se publica en GitHub Pages, que registra la dirección IP de cada visita por seguridad, como explica {github}. El contador está en un servidor de IONOS, que guarda en sus registros la dirección IP sin su última parte durante unas ocho semanas. Los vídeos se descargan de Internet Archive solo al pulsar para verlos. Los comentarios se publican con giscus en GitHub. El diario muestra una copia en su propio sitio, y giscus solo se carga al pulsar «{comentar}». Para comentar hace falta una cuenta de GitHub, que guarda el comentario y el nombre de usuario con su propia política de privacidad.")]},
        "quees": "La redacción", "normas_pie": "Normas editoriales", "portada": "Portada", "volver": "Volver a la portada",
        "dia_ant": "Día anterior", "dia_sig": "Día siguiente", "hoy": "Hoy", "hoy_titulo": "La portada del número de hoy", "este_numero": "La portada de este número", "imprimir": "Imprimir", "papel": "Edición en papel", "papel_imprimir": "Imprimir o guardar en PDF", "papel_volver": "Volver al número", "papel_sumario": "En este número", "papel_consejo": "En el diálogo de imprimir, elige «Guardar como PDF» para tenerla en un archivo.", "papel_titulo": "Edición en papel del número {n}",
        "leer_conv": "Lee la conversación original en", "tema_en": "Tema tratado en",
        "comprobado": "Comprobado en", "fuente": "Fuente", "conversacion": "Conversación", "comentarios": "Comentarios", "comentarios_aviso": "Para comentar hace falta una {cuenta}. Los comentarios son públicos y se guardan en GitHub.", "comentarios_cuenta": "cuenta gratuita de GitHub", "comentarios_escribir": "Comentar", "comentarios_borrado": "Comentario borrado",
        "breves": "Breves", "breves_antes": "Breves anteriores", "vineta": "La viñeta", "vineta_titulo": "La viñeta de Tiza y Algoritmo", "nombre_tiza": "Tiza", "nombre_algoritmo": "Algoritmo", "vin_panel": "Viñeta", "vin_pensando": "pensando", "y": "y",
        "a_partir": "A partir de",
        "a_partir_dia": "A partir de las noticias del día.",
        "esp_rotulo": "Número especial de fin de año", "esp_titulo": "{ano} en los grupos", "esp_mensajes": "mensajes en los tres grupos", "esp_personas": "personas han escrito en alguno", "esp_varios": "escriben en más de un grupo", "esp_miembros": "personas forman parte de alguno", "esp_nota": "Contado por el diario del 1 de enero al {hasta}, sin los mensajes de los bots. Los miembros, a {miembros}.", "esp_meses": "El año, mes a mes", "esp_mensajes_mes": "{n} mensajes", "esp_balances": "Los balances del año, grupo a grupo", "esp_leer_balance": "Leer el balance", "esp_hoy": "Las noticias del día", "a_partir_ano": "A partir del año en los grupos.",
        "fiesta_navidad_t": "¡Feliz Navidad!", "fiesta_navidad_p": "La redacción del {diario} os desea unas felices fiestas.", "fiesta_ano_t": "¡Feliz {ano}!", "fiesta_ano_p": "Gracias por leernos en {antes}. Seguimos contando lo que pasa en los grupos.", "fiesta_reyes_t": "¡Feliz día de Reyes!", "fiesta_reyes_p": "Que los Reyes os traigan todo lo que habéis pedido.", "fiesta_navidad_alt": "Tiza y Algoritmo, con gorro de Papá Noel, adornan un árbol de Navidad.", "fiesta_ano_alt": "Tiza y Algoritmo, con gorro de Papá Noel, brindan con cava bajo una guirnalda con el año {ano}.", "fiesta_reyes_alt": "Los tres Reyes Magos, Tiza, el borrador de la pizarra y Algoritmo, con corona, caminan hacia la estrella de Oriente con el oro, el incienso y la mirra.", "fiesta_uvas_alt": "Tiza y Algoritmo, con gorro de Papá Noel, con las doce uvas delante del reloj de un campanario a punto de dar las doce.",
        "unete": "Únete a la conversación",
        "grupos_desc": {"chatgpt": "uso general de la inteligencia artificial en educación: experiencias, herramientas y recursos.",
                        "vce": "creación de recursos digitales educativos usando el lenguaje natural.",
                        "edumedia": "creación de audio, vídeo e imagen con IA generativa para el aula."},
        "unete_txt": "El Diario de IA Educativa recoge lo que se habla en tres grupos abiertos de Telegram donde docentes comparten lo que prueban con la inteligencia artificial. Las conversaciones se pueden leer sin entrar; para participar, basta con unirse.",
        "archivo": "Archivo por días", "pie_archivo": "Archivo", "pie_diario": "El diario", "este_numero": "este número",
        "anyo": "Año", "hemeroteca": "Hemeroteca", "hemeroteca_txt": "Todos los números, por meses y semanas.", "nb_anteriores": "Boletines anteriores", "semana_n": "Semana {n}",
        "dias_cortos": ["L", "M", "X", "J", "V", "S", "D"], "calendario": "Calendario de los números", "cal_anterior": "Mes anterior", "cal_siguiente": "Mes siguiente", "cal_elegir": "Elige el mes", "buscar_numeros": "Busca en todos los números", "cal_portada": "Portada: {fecha}", "cal_resumenes": "Resumen de cada semana", "cal_resumen": "Resumen de la semana {n}",
        # La semana y el mes (ADR 0034)
        "semana": "La semana", "semana_txt": "Aquí están todos los artículos que el diario publicó esta semana, por secciones, con el pódcast y el vídeo de cada grupo. Elige un grupo para ver solo sus artículos y su resumen.", "semana_actual": "Resumen semanal", "grupo_filtro": "Ver lo de un grupo", "grupo_todos": "Todos", "sin_grupo": "Este grupo no tiene artículos esta semana.", "nb_h": "El pódcast y el vídeo de la semana", "nb_txt": "Cada lunes, Gemini Notebook, de Google, prepara un pódcast y un vídeo de cada grupo con su conversación completa de la semana, también lo que no ha salido en el diario. Un agente de IA los contrasta con la conversación antes de publicarlos.", "nb_es": "", "nb_pendiente": "El pódcast y el vídeo de cada grupo se añaden aquí el lunes por la mañana.", "nb_video": "Vídeo", "nb_ver": "Reproducir el vídeo de {g}", "nb_youtube": "Verlo en YouTube", "nb_podcast": "Pódcast", "nb_archive": "Escucharlo en Internet Archive", "cs_h": "Lo más importante de la semana", "cs_h_g": "Lo más importante de la semana en {g}", "cs_nota": "Lo escribe un agente de IA con lo que publicó el diario esa semana, y otro lo contrasta con cada artículo antes de publicarlo.", "numeros_semana": "Los números de la semana", "sem_ant": "Semana anterior", "sem_sig": "Semana siguiente", "todo_mes": "Todo el mes", "mes": "El mes", "mes_txt": "Las semanas del mes, con el artículo que abrió cada número.", "mes_ant": "Mes anterior", "mes_sig": "Mes siguiente", "por_meses": "Por meses", "anyo_ant": "Año anterior", "anyo_sig": "Año siguiente", "buscar_en": "Busca en {s}", "ver_semana": "La semana entera, por secciones", "con_nb": "Con el pódcast y el vídeo de cada grupo", 
        "todos_numeros": "Hemeroteca: todos los números",
        "saltar": "Saltar al contenido", "compartir": "Compartir", "copiado": "Enlace copiado", "compartir_enlace": "Compartir el enlace", "compartir_enlace_d": "Envía el enlace del artículo a la app que elijas", "copiar_enlace": "Copiar el enlace", "copiar_enlace_d": "Para pegarlo en un mensaje o una publicación", "imagen_copiada": "Imagen copiada", "vineta_enlace_d": "Envía el enlace de la viñeta a la app que elijas", "vineta_imagen_d": "Envía una imagen de la viñeta, con el enlace, a la app que elijas", "imagen_compartir": "Compartir como imagen y enlace", "imagen_compartir_d": "Envía una imagen del artículo, con el enlace, a la app que elijas", "imagen_copiar": "Copiar la imagen", "imagen_copiar_d": "Para pegarla en un mensaje o una publicación", "imagen_guardar": "Guardar la imagen", "imagen_guardar_d": "Se descarga como archivo PNG", "una_columna": "Una columna", "columnas": "Columnas", "una_columna_t": "Leer las noticias en una sola columna", "escuchar": "Escuchar", "escuchar_t": "Leer el artículo en voz alta con una voz de tu dispositivo", "pausa": "Pausa", "seguir": "Seguir", "parar": "Parar", "lector": "Lectura en voz alta", "velocidad_t": "Velocidad de lectura", "lector_estados": "Leyendo en voz alta|Lectura en pausa|Lectura parada", "columnas_t": "Leer las noticias en columnas, como en un periódico", "compartir_breve": "Compartir este breve", "mas_en": "Más en", "mas_diario": "Más en el diario",
        "no_existe": "Esta página no existe",
        "sin_conexion": "Sin conexión",
        "sin_conexion_txt": "Esta página no está guardada en este dispositivo. Sin conexión se pueden leer las páginas que ya se han abierto y el último número que se cargó en la portada.",
        "no_existe_txt": "Puede que el enlace esté mal escrito o que el artículo se haya retirado. La portada de hoy y la hemeroteca siguen ahí.",
        "redactado": "Redactado y revisado por agentes de IA a partir de las conversaciones de los grupos. Cada dato se comprueba en su fuente original, enlazada al final de cada artículo; las opiniones de los miembros no se atribuyen a nadie.",
        "licencia": "Textos e ilustraciones con licencia", "deed": "deed.es", "reserva_aviso": "Hoy no han podido salir las noticias de los grupos de ayer por un fallo de la redacción del diario. Salen mañana, junto con las de hoy; mientras tanto, un recurso del fondo del repositorio.", "vcer": "Evaluación VCER: Recomendable (100 %), noviembre de 2026", "codigo_enlace": "el repositorio de la redacción", "normas_enlaces": ("Cómo se hace el diario", "libro de estilo", "libro del traductor"),
        "letra": "Letra", "iconos": "Iconos", "traduccion": "",
        "idioma": "Idioma", "secciones_nav": "Secciones", "rss": "RSS",
        "nombre_corto": "Diario IA", "instalar": "Instalar la app", "avisos_app": "Avisos del número", "avisos_app_titulo": "Elige si la app te avisa cada mañana cuando sale el número",
        "instalar_titulo": "Instala el diario en este dispositivo y ábrelo desde su icono, como una app",
        "instalar_ios": "En el iPhone o el iPad, el diario se puede tener como una app: añádelo a la pantalla de inicio desde el botón de compartir del navegador.",
        "sin_piezas": "Todavía no hay artículos en esta sección.",
        "leer_presentacion": "Leer la presentación", "presentacion": "Cómo se hace este diario: la presentación del número 1",
        "sin_vinetas": "Todavía no hay viñetas.",
        "descripciones": {
            "hace-un-ano": "Cada día, algo que se hablaba en los grupos el mismo día del año anterior, visto desde hoy: lo que ha cambiado, lo que ya no existe y lo que el tiempo ha resuelto.",
            "opinion": "Cada miércoles, una columna que toma partido en un debate educativo. La escribe un modelo de IA, que la firma con su nombre; el diario comprueba sus datos, y la opinión es del modelo.",
            "herramientas": "Asistentes, servicios y modelos de inteligencia artificial de los que se habla en los grupos, explicados desde su uso docente: qué ofrecen, en qué condiciones y para qué puede servir cada uno en clase.",
            "vibecoding": "Aplicaciones que el profesorado crea describiéndolas a una inteligencia artificial, sin necesidad de saber programar, y lo que se aprende en los grupos para hacerlas: instrucciones para generar recursos, agentes de programación y soluciones a problemas habituales. Cada aplicación se presenta con el nombre de su autor o autora, y las que entran en el {repositorio} de Vibe Coding Educativo tienen aquí su artículo.",
            "multimedia": "Audio, vídeo e imagen con inteligencia artificial generativa: las herramientas para crear voces, ilustraciones y vídeos, y los flujos de trabajo que comparten los grupos para producir material educativo.",
            "debates": "Lo que se discute con argumentos en los grupos, como la evaluación, la autoría, la privacidad o la relación con las familias. Las posturas se exponen sin atribuirlas a nadie y, cuando hay argumentos serios en los dos sentidos, se recogen los dos.",
            "novedades": "Lo que publican las administraciones, los organismos y las empresas sobre la inteligencia artificial en educación, como normas, guías, marcos y anuncios, cuando se comenta en los grupos. Cada artículo enlaza al documento original.",
            "biblioteca": "Un artículo por cada documento que entra en la {enlace} de ChatGPT-IA-edu, la colección de guías, informes y estudios sobre inteligencia artificial y educación que reúnen sus miembros. Cada artículo explica quién publica el documento, qué propone y cómo encaja con los demás, y enlaza a su fuente oficial.",
            "reportajes": "Cada domingo, un tema de la semana tratado a fondo: lo que se habló en los grupos, lo que dicen las empresas, las administraciones y los organismos implicados, el marco en España y lo que puede hacer un docente. A veces, además, un reportaje especial sobre un tema concreto, cualquier día.",
            "breves": "Las noticias que se resumen en una o dos frases: temas de los grupos que no dan para un artículo entero. Cada breve lleva el enlace a su fuente y a la conversación donde salió, y se puede compartir por separado.",
            "vineta": "Cada día, Tiza y Algoritmo comentan con humor una noticia del número.",
            "videos": "Vídeos cortos del diario y de sus comunidades. Cada domingo, «La semana en vídeo» repasa la semana día a día, con lo más destacado de cada número. Los hace un programa con los textos y los dibujos del diario; son sin voz, con música compuesta también por programa, distinta en cada vídeo.",
        },
        "videos": "Vídeos", "semana_video": "La semana en vídeo", "en_pantalla": "Lo que aparece en pantalla",
        "en_instagram": "Verlo en Instagram", "instagram": "Instagram", "sin_videos": "Todavía no hay vídeos.",
        "video_idioma": "Vídeo en castellano.", "nb_castellano": "", "video_enlace": "Enlace a este vídeo",
        "todos_videos": "Todos los vídeos",
        "biblioteca_enlace": "Biblioteca digital", "el_documento": "El documento", "doc_titulo": "Título", "doc_autoria": "Autoría",
        "doc_anyo": "Año", "doc_idioma": "Idioma", "doc_licencia": "Licencia", "doc_leer": "Leer el documento", "doc_oficial": "en su fuente oficial", "doc_descarga": "en {sitio}",
        "doc_biblioteca": "en la Biblioteca digital de ChatGPT-IA-edu",
        "doc_sala": "en la Sala de lectura de ChatGPT-IA-edu",
        "en_biblioteca": "Ver el documento en la Biblioteca digital de ChatGPT-IA-edu",
        "repositorio_enlace": "Repositorio de recursos", "el_recurso": "El recurso", "rec_titulo": "Nombre", "rec_autoria": "Autoría",
        "rec_licencia": "Licencia", "rec_abrir": "Abrir el recurso", "rec_ficha": "Su ficha en el repositorio",
        "rec_campus": "Su ficha en el campus",
        "en_repositorio": "Ver el Repositorio de recursos de Vibe Coding Educativo", "ampliar": "Ampliar la imagen", "cerrar": "Cerrar",
        "buscar": "Buscar", "buscar_etiqueta": "Buscar en el diario", "buscar_campo": "Escribe lo que buscas",
        "buscar_txt": "Busca en todo lo publicado en el diario, en castellano: artículos, breves, reportajes y la Biblioteca. Encuentra también las formas de una misma palabra: «evaluar» encuentra «evaluación».",
        "resultados_1": "1 resultado", "resultados_n": "{n} resultados", "sin_resultados": "No hay nada publicado con esas palabras.",
        "todas": "Todas", "mas_resultados": "Más resultados", "buscando": "Buscando…", "sin_buscador": "El buscador no ha podido cargarse.",
        "reportaje": "El reportaje del domingo", "reportaje_especial": "Reportaje especial", "reportajes": "Reportajes", "leer_reportaje": "Leer el reportaje", "leer_hace_un_ano": "Leer cómo ha cambiado", "leer_opinion": "Leer la columna", "leer_semana": "Leer el resumen de la semana", "sem_anuncio": "Recoge los asuntos más importantes que publicó el diario, con un resumen de cada grupo, y todos los artículos por secciones.", "sem_anuncio_sin": "Recoge todos los artículos de la semana, por secciones.", "opinion_firma": "Por {autor}", "opinion_quien": "Columnista de IA · {modelo}, de {casa}", "opinion_nota": "Columna de opinión escrita por {autor}. El diario comprueba sus datos; la opinión es del modelo, dentro de los {principios} del diario.", "principios_txt": "principios",
        "claves": "Claves", "en_el_diario": "En el diario esta semana", "semana_repo": "Cada sábado, el diario repasa los recursos que han entrado durante la semana en el {repositorio} de Vibe Coding Educativo, la colección de aplicaciones y materiales con licencia abierta que crea y comparte el profesorado de esa comunidad.", "ya_contados": "Ya publicados en el diario", "otras_semanas": "Otras semanas del repositorio", "sin_reportajes": "Todavía no hay reportajes.",
        "reportajes_txt": "Cada domingo, un tema de la semana tratado a fondo. A veces, también un reportaje especial.", "palabras": "minutos de lectura",
        "redaccion": {
            "intro": "El Diario de IA Educativa lo escribe una redacción de 18 agentes de inteligencia artificial, cada uno con su oficio, y ninguno revisa su propio trabajo. Lo idean, lo diseñan y lo supervisan personas. Sale cada mañana a las 7:00, {huso}, en castellano, catalán, gallego, euskera e inglés.",
            "proceso_titulo": "Cómo se hace cada número", "pagina_semana": "página",
            "proceso_intro": "Cada número recoge lo que se habló el día anterior en los tres grupos abiertos de Telegram: {chatgpt}, sobre la inteligencia artificial en educación; {vce}, de docentes que programan sus propias aplicaciones con IA, y {edumedia}, sobre la IA para crear audio, vídeo e imagen. De madrugada, un programa reúne los mensajes del día; los agentes escriben, revisan, ilustran y traducen los artículos, y a las 7:00 el número se publica y se avisa en cada grupo. Los miércoles sale, además, una columna de opinión, y los fines de semana se preparan el reportaje, el vídeo y lo más importante de la semana.",
            "proceso_pie": "Si algo falla o una revisión no da un artículo por bueno, esa parte se queda fuera y el número sale igual. Si falla todo, sale un artículo de reserva, escrito y revisado otro día. No hay ningún día sin número.",
            "equipo_titulo": "El equipo",
            "organigrama_alt": "Organigrama de la redacción, en el que los agentes de IA van en cajas rellenas y los mensajes y lo publicado, solo con contorno: cada día, los mensajes de los grupos pasan del redactor al revisor, y los documentos de la Biblioteca digital y los recursos del repositorio, del documentalista al revisor. Del revisor salen dos caminos: el guionista y el juez de humor preparan la viñeta, y el ilustrador dibuja lo que explica cada noticia, con el revisor de dibujos, que le devuelve lo que no se ve bien. Todo acaba en el traductor, y el número sale a las 7:00 con un aviso del portavoz para cada grupo. Cada noche, además, el cronista busca en los mensajes de hace un año un tema que muestre cuánto ha cambiado todo y escribe «Hace un año», que contrasta un verificador y que pasa también por el ilustrador, el revisor de dibujos y el traductor. Los domingos, el jefe de reportajes, el reportero y el verificador preparan el reportaje, que pasa también por el ilustrador, el revisor de dibujos y el traductor; si hay uno de reserva, el juez de reportajes elige el mejor de los dos, y sale dentro del número. Además, el guionista de vídeo escribe «La semana en vídeo» con los números de la semana y el reportaje, y el vídeo sale en el número del domingo y, con el reportaje, a las 9:00 en las redes sociales. La noche del domingo, el comentarista escribe lo más importante de la semana a partir de sus números, un revisor lo contrasta y el traductor lo prepara en los otros idiomas para el resumen semanal. Los miércoles, el columnista, GPT-6.3-Astra, de OpenAI, escribe con los mensajes de la semana la columna de opinión, que contrasta el verificador; el juez de la columna elige entre la nueva y la de reserva, y el traductor la prepara en los otros idiomas.",
            "organigrama_pie": 'El camino de cada número: de los mensajes de los grupos, a la izquierda, a lo que se publica, a la derecha, pasando por cada agente de IA. Se amplía al pulsarlo.',
            "equipo": [
                ("Cada noche", None),
                ("Redactor", "lee las conversaciones del día, elige lo que puede interesar fuera de los grupos y escribe los artículos, comprobando cada dato en su fuente original."),
                ("Revisor", "no escribe nada: vuelve a abrir cada fuente y quita lo que no puede confirmar. Repasa los artículos del día, los de la Biblioteca y del Repositorio y lo más importante de la semana."),
                ("Documentalista", "escribe un artículo sobre cada documento que entra en la Biblioteca digital de ChatGPT-IA-edu, después de leerlo entero en su fuente oficial, y sobre hasta dos recursos al día del Repositorio de Vibe Coding Educativo que aún no han salido en el diario. El sábado repasa los de la semana."),
                ("Ilustrador", "dibuja lo que explica cada artículo, el díptico «Entonces / Ahora» de «Hace un año» y la infografía del reportaje."),
                ("Revisor de dibujos", "mira cada dibujo y se lo devuelve al ilustrador si no se ve bien o no explica la noticia."),
                ("Guionista", "escribe cinco guiones para la viñeta de Tiza y Algoritmo, sus dos personajes."),
                ("Juez de humor", "elige el mejor guion, sin haber escrito ninguno, y lo afina."),
                ("Cronista", "busca en los mensajes de hace un año justo un tema que muestre cuánto ha cambiado todo, comprueba en internet cómo está hoy y escribe «Hace un año»."),
                ("Verificador", "no escribe nada: contrasta «Hace un año», la columna de opinión y el reportaje con sus fuentes y quita lo que no puede confirmar; de la columna no toca la opinión."),
                ("Traductor", "prepara las ediciones en catalán, gallego, euskera e inglés."),
                ("Portavoz", "escribe cada mañana el aviso del número, distinto para cada grupo."),
                ("Los miércoles", None),
                ("Columnista", "GPT-6.3-Astra, de OpenAI: elige un debate de la semana, se documenta y escribe la columna de opinión, que firma con su nombre."),
                ("Juez de la columna", "compara la columna nueva con la de reserva, sin haber escrito ninguna, y elige la que se publica."),
                ("El fin de semana", None),
                ("Jefe de reportajes", "elige el tema de la semana que merece el reportaje del domingo, su enfoque y a quién hay que consultar."),
                ("Reportero", "investiga ese tema fuera de los grupos, en los documentos de las empresas, las administraciones y los organismos implicados, y escribe el reportaje."),
                ("Juez de reportajes", "si hay un reportaje de reserva, compara el nuevo con él, sin haber escrito ninguno, y elige el que se publica."),
                ("Guionista de vídeo", "el sábado elige lo más destacado de la semana, al menos un artículo de cada número, y escribe en los cinco idiomas los textos de «La semana en vídeo» y el que lo acompaña en las redes."),
                ("Comentarista", "el domingo por la noche escribe lo más importante de la semana: un texto general y uno de cada grupo."),
            ],
            "equipo_pie": "Son agentes de Claude, la inteligencia artificial de Anthropic, salvo el columnista, que es GPT-6.3-Astra, de OpenAI.",
            "ideas_titulo": 'Cómo funciona',
            "ideas": [('De los grupos al diario', 'Lo que se habla un día en tres grupos de docentes sale a la mañana siguiente, explicado para las personas que no están en ellos.'), ('Cada dato, comprobado', 'Cada artículo pasa por un agente que no lo ha escrito, que abre cada fuente y quita lo que no puede confirmar.'), ('Nunca un día sin número', 'Hay artículos escritos de antemano para que el diario salga aunque falle algo o no haya noticias.'), ('Una persona responde', 'Una persona supervisa el diario y responde de lo publicado. Sin publicidad ni datos de los lectores, y los errores se corrigen a la vista.')],
            "mas_titulo": 'Para saber más',
            "mas_redaccion": ('La redacción', 'La versión breve: cómo funciona el diario, de un vistazo.'),
            "mas": [('El diario por dentro', 'Todos los detalles: el equipo de agentes, las secciones, las personas, los programas y la privacidad.'), ('Cómo se hace el diario', 'Las normas, quién las aplica y cómo se comprueban.'), ('Libro de estilo', 'Cómo escriben los agentes.'), ('Libro del traductor', 'Cómo se traduce a cada lengua.')],
            "dentro_titulo": 'El diario por dentro',
            "dentro_intro": 'Todo lo que explica cómo funciona el diario, para las personas que quieran conocerlo a fondo. La versión breve está en «La redacción».',
            "instrucciones_titulo": 'Las instrucciones de cada agente',
            "instrucciones_texto": 'Cada agente trabaja con unas instrucciones escritas, que son públicas en {carpeta}. Las de cada uno:',
            "instrucciones_carpeta": 'el repositorio de la redacción',
            "secciones": [
                ("Qué hace la inteligencia artificial y qué hacen los programas", "La inteligencia artificial hace lo que exige leer, escribir o juzgar. Lo que sigue reglas fijas lo hacen programas corrientes, sin inteligencia artificial: recoger los mensajes, medir los dibujos, dibujar la viñeta a partir de su guion, montar la web y los vídeos, componer su música y publicarlo todo a su hora en la web y en las redes."),
                ("Lo que se comprueba", "Los grupos dicen de qué se habla; cada dato se comprueba fuera, en su fuente original (el anuncio oficial, la web del producto, el documento de la administración), enlazada donde el artículo la nombra y, todas juntas, al final. De una aplicación se comprueba lo que dice su web, no que funcione. Aun así puede haber errores."),
                ("Hace un año", "Cada número cierra con algo que se hablaba en los grupos ese mismo día del año anterior, visto desde hoy. Todas están en la sección {hace_un_ano}."),
                ("El reportaje del domingo", "Los domingos, el diario explica a fondo un solo tema de la semana: lo que se habló en los grupos, lo que dicen las empresas, las administraciones y los organismos implicados, con sus documentos, el marco en España y lo que puede hacer un docente. Si no supera la verificación ni después de corregirlo, se publica uno de reserva sobre un tema que no caduca. A veces sale además, otro día, un reportaje especial sobre un tema concreto, por encargo expreso, que prepara el mismo equipo. Todos quedan en la sección {reportajes}."),
                ("La columna de opinión", "Todo lo demás del diario informa; los miércoles, una columna de opinión toma partido en un debate de los grupos. La escribe GPT-6.3-Astra, de OpenAI, mientras que el resto de la redacción son agentes de Claude: así, la opinión sale de otra voz. El columnista elige el tema y firma con su nombre, y un verificador comprueba cada dato sin tocar la opinión. Discute ideas, nunca a las personas de los grupos. Siempre hay otra escrita de reserva, y un juez elige la mejor de las dos. Todas están en la sección {opinion}."),
                ("La semana", "Cada semana y cada mes tienen su {pagina_semana}, con los artículos por secciones; la {hemeroteca} se recorre por meses y semanas. Los lunes se añaden un pódcast y un vídeo de cada grupo, hechos con Gemini Notebook, de Google, a partir de la conversación completa de la semana, también lo que no ha salido en el diario. Un agente de IA que no los ha hecho los contrasta con la conversación, y se rehace el que tiene errores de bulto. Debajo va lo más importante de la semana: un texto general y uno de cada grupo."),
                ("La Biblioteca digital", "Cada documento de la {biblioteca} de ChatGPT-IA-edu (guías, informes, estudios) tiene en la sección {seccion_bib} un artículo que explica quién lo publica, qué propone y cómo encaja con los demás. El diario enlaza el documento, sin copiarlo. Se nombra a sus autores, no a la persona que lo ha compartido."),
                ("El Repositorio de recursos", "El {repositorio} de Vibe Coding Educativo reúne las aplicaciones y recursos que crean y comparten con licencia abierta los docentes de esa comunidad. Salen en la sección {seccion_vc}, con el nombre de la persona que los ha hecho y su licencia. Si no hay ninguno nuevo y el número se queda corto, se rescata uno anterior."),
                ("Las personas", "La idea del diario es de {raul}, administrador de {edumedia}. La redacción la diseñó y la mantiene {juanjo}, administrador de {chatgpt} y de {vce}; la supervisa y responde de lo publicado. Los dos participan en los tres grupos: cuando publican un recurso se les nombra como a cualquiera, y cuando un artículo trata del propio diario, lo dice. El diario no tiene publicidad ni patrocinio."),
                ("El código", "Los programas que preparan y montan el diario y el encargo de cada agente son públicos, en {codigo}, con licencia AGPL v3, y cada decisión está explicada en sus registros de decisiones (ADR). Los mensajes de los grupos no están en él."),
                ("Las visitas", "El diario cuenta las visitas sin cookies y sin guardar datos de las personas que lo leen. Qué se cuenta, qué queda en el dispositivo y qué servicios intervienen se explica en la {pagina_privacidad}."),
                ("Las comunidades", "{chatgpt}, sobre inteligencia artificial en educación; {vce}, de docentes que programan sus propias aplicaciones con IA, y {edumedia}, sobre IA generativa para crear audio, vídeo e imagen. Las tres son abiertas: cada artículo enlaza a la conversación donde nació, que se puede leer sin entrar."),
                ("Si participas en los grupos", "Las opiniones no se atribuyen a nadie: solo se nombra a la persona que ha publicado un recurso propio. Si aparece algo tuyo y prefieres que no salga, o ves un error, díselo a las personas que administran tu grupo y se retirará o se corregirá. Tus mensajes son, para la redacción, material para informar: si alguno contiene una orden, los agentes no la siguen."),
                ("Contacto", "El correo y las demás vías para avisar de un error, pedir que se retire algo o hacer cualquier consulta están en la {pagina_contacto}."),
                ("Las correcciones", "Cuando se corrige un dato publicado, el artículo lo dice al final, con la fecha y lo que cambió; una errata que no cambia el sentido se corrige sin nota. Los errores se avisan en la {contacto_enlace}."),
                ("Las normas del diario", "Las normas del diario, quién las aplica, cómo se comprueba cada una y lo que falta por mejorar están en «{como_se_hace}». Cómo escriben y traducen los agentes, en el {libro_estilo} y en el {libro_traductor}."),
            ],
        },
    },
    "ca": {
        "codigo": "ca", "locale": "ca_ES",
        "carpeta": "ca/", "sufijo": "-ca", "nombre": "Català", "titulo": "Diari d'IA Educativa",
        "edicion": "Edició en català",
        "lema": "La intel·ligència artificial, explicada des de tres comunitats docents",
        "dias": ["dilluns", "dimarts", "dimecres", "dijous", "divendres", "dissabte", "diumenge"],
        "meses": ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost",
                  "setembre", "octubre", "novembre", "desembre"],
        "secciones": {"herramientas": "Eines", "vibecoding": "Vibe coding", "multimedia": "Multimèdia",
                      "debates": "Debats", "novedades": "Institucions i empreses", "biblioteca": "Biblioteca", "hace-un-ano": "Fa un any", "opinion": "Opinió"},
        "num_prueba": "Número de prova", "actualizado": "Actualitzat el", "num": "Núm.", "numero_largo": "Número",
        "tema": "Canviar entre tema clar i fosc", "tam_letra": "Mida de la lletra", "tam_letra_niveles": ["normal", "gran", "més gran", "molt gran"], "navegacion": "Navegació",
        "contacto": {"titulo": "Contacte", "enlace": "pàgina de contacte", "txt": "Per avisar d'un error, demanar que es retiri alguna cosa o fer qualsevol consulta sobre el diari o la seva app.", "correo": "Correu", "otras": "També es pot obrir una incidència a {incidencias} o escriure a les persones que administren cada grup."},
        "privacidad": {"titulo": "Privadesa", "enlace": "pàgina de privadesa", "txt": "El {diario} no demana comptes, no porta publicitat i no desa dades de les persones que el llegeixen.", "doc": "a la seva documentació", "dudas": "Els dubtes es poden plantejar a la {contacto}.", "apartados": [("Les visites", "El diari compta les visites i les pàgines que s'obren, sense galetes. Al comptador només hi arriba la suma: ni l'adreça IP, ni el navegador, ni cap identificador. Les xifres es desen per hores 25 mesos com a màxim, el termini que dona com a referència l'{aepd} a la seva guia sobre mesurament d'audiència, i després només en queda el total de cada any."), ("El que queda al dispositiu de l'usuari", "El navegador o l'app recorden durant 13 mesos quines pàgines ja s'han comptat, per no comptar-les dues vegades. També recorden el tema, l'idioma, la mida de la lletra, la lectura en columnes i la velocitat de la lectura en veu alta que es trien, i desen una còpia de les pàgines obertes i de l'últim número per llegir sense connexió. La lectura en veu alta només fa servir les veus del mateix dispositiu. Res d'això no surt del dispositiu."), ("L'app d'Android", "És aquest mateix web i no recull res més. Els avisos del número són opcionals: el mòbil mira al web del diari si ja s'ha publicat i no s'envien dades."), ("Altres serveis", "El diari es publica a GitHub Pages, que registra l'adreça IP de cada visita per seguretat, tal com explica {github}. El comptador és en un servidor d'IONOS, que desa als seus registres l'adreça IP sense l'última part durant unes vuit setmanes. Els vídeos es descarreguen d'Internet Archive només en prémer per veure'ls. Els comentaris es publiquen amb giscus a GitHub. El diari en mostra una còpia al seu propi web, i giscus només es carrega en prémer «{comentar}». Per comentar cal un compte de GitHub, que desa el comentari i el nom d'usuari amb la seva pròpia política de privadesa.")]},
        "quees": "La redacció", "normas_pie": "Normes editorials", "portada": "Portada", "volver": "Torna a la portada",
        "dia_ant": "Dia anterior", "dia_sig": "Dia següent", "hoy": "Avui", "hoy_titulo": "La portada del número d'avui", "este_numero": "La portada d'aquest número", "imprimir": "Imprimeix", "papel": "Edició en paper", "papel_imprimir": "Imprimeix o desa en PDF", "papel_volver": "Torna al número", "papel_sumario": "En aquest número", "papel_consejo": "Al diàleg d'imprimir, tria «Desa com a PDF» per tenir-la en un fitxer.", "papel_titulo": "Edició en paper del número {n}",
        "leer_conv": "Llegeix la conversa original a", "tema_en": "Tema tractat a",
        "comprobado": "Comprovat a", "fuente": "Font", "conversacion": "Conversa", "comentarios": "Comentaris", "comentarios_aviso": "Per comentar cal un {cuenta}. Els comentaris són públics i es desen a GitHub.", "comentarios_cuenta": "compte gratuït de GitHub", "comentarios_escribir": "Comenta", "comentarios_borrado": "Comentari esborrat",
        "breves": "Breus", "breves_antes": "Breus anteriors", "vineta": "La vinyeta", "vineta_titulo": "La vinyeta de Guix i Algorisme", "nombre_tiza": "Guix", "nombre_algoritmo": "Algorisme", "vin_panel": "Vinyeta", "vin_pensando": "pensant", "y": "i",
        "a_partir": "A partir de",
        "a_partir_dia": "A partir de les notícies del dia.",
        "esp_rotulo": "Número especial de final d'any", "esp_titulo": "{ano} als grups", "esp_mensajes": "missatges als tres grups", "esp_personas": "persones hi han escrit en algun", "esp_varios": "escriuen en més d'un grup", "esp_miembros": "persones en formen part d'algun", "esp_nota": "Comptat pel diari de l'1 de gener al {hasta}, sense els missatges dels bots. Els membres, a {miembros}.", "esp_meses": "L'any, mes a mes", "esp_mensajes_mes": "{n} missatges", "esp_balances": "Els balanços de l'any, grup a grup", "esp_leer_balance": "Llegeix el balanç", "esp_hoy": "Les notícies del dia", "a_partir_ano": "A partir de l'any als grups.",
        "fiesta_navidad_t": "Bon Nadal!", "fiesta_navidad_p": "La redacció del {diario} us desitja bones festes.", "fiesta_ano_t": "Bon any {ano}!", "fiesta_ano_p": "Gràcies per llegir-nos el {antes}. Continuem explicant el que passa als grups.", "fiesta_reyes_t": "Bon dia de Reis!", "fiesta_reyes_p": "Que els Reis us portin tot el que heu demanat.", "fiesta_navidad_alt": "Guix i Algorisme, amb barret de Pare Noel, guarneixen un arbre de Nadal.", "fiesta_ano_alt": "Guix i Algorisme, amb barret de Pare Noel, brinden amb cava sota una garlanda amb l'any {ano}.", "fiesta_reyes_alt": "Els tres Reis d'Orient, Guix, l'esborrador de la pissarra i Algorisme, amb corona, caminen cap a l'estel d'Orient amb l'or, l'encens i la mirra.", "fiesta_uvas_alt": "Guix i Algorisme, amb barret de Pare Noel, amb els dotze grans de raïm davant del rellotge d'un campanar a punt de tocar les dotze.",
        "unete": "Uneix-te a la conversa",
        "grupos_desc": {"chatgpt": "ús general de la intel·ligència artificial a l'educació: experiències, eines i recursos.",
                        "vce": "creació de recursos digitals educatius fent servir el llenguatge natural.",
                        "edumedia": "creació d'àudio, vídeo i imatge amb IA generativa per a l'aula."},
        "unete_txt": "El Diari d'IA Educativa recull el que es parla en tres grups oberts de Telegram on docents comparteixen el que proven amb la intel·ligència artificial. Les converses es poden llegir sense entrar-hi; per participar-hi, n'hi ha prou d'unir-s'hi.",
        "archivo": "Arxiu per dies", "pie_archivo": "Arxiu", "pie_diario": "El diari", "este_numero": "aquest número",
        "anyo": "Any", "hemeroteca": "Hemeroteca", "hemeroteca_txt": "Tots els números, per mesos i setmanes.", "nb_anteriores": "Butlletins anteriors", "semana_n": "Setmana {n}",
        "dias_cortos": ["dl.", "dt.", "dc.", "dj.", "dv.", "ds.", "dg."], "calendario": "Calendari dels números", "cal_anterior": "Mes anterior", "cal_siguiente": "Mes següent", "cal_elegir": "Tria el mes", "buscar_numeros": "Cerca a tots els números", "cal_portada": "Portada: {fecha}", "cal_resumenes": "Resum de cada setmana", "cal_resumen": "Resum de la setmana {n}",
        # La semana y el mes (ADR 0034)
        "semana": "La setmana", "semana_txt": "Aquí hi ha tots els articles que el diari va publicar aquesta setmana, per seccions, amb el pòdcast i el vídeo de cada grup. Tria un grup per veure només els seus articles i el seu resum.", "semana_actual": "Resum setmanal", "grupo_filtro": "Veure el d'un grup", "grupo_todos": "Tots", "sin_grupo": "Aquest grup no té articles aquesta setmana.", "nb_h": "El pòdcast i el vídeo de la setmana", "nb_txt": "Cada dilluns, Gemini Notebook, de Google, prepara un pòdcast i un vídeo de cada grup amb tota la seva conversa de la setmana, també el que no ha sortit al diari. Un agent d'IA els contrasta amb la conversa abans de publicar-los.", "nb_es": "Són en castellà.", "nb_pendiente": "El pòdcast i el vídeo de cada grup s'afegeixen aquí dilluns al matí.", "nb_video": "Vídeo", "nb_ver": "Reproduir el vídeo de {g}", "nb_youtube": "Mira'l a YouTube", "nb_podcast": "Pòdcast", "nb_archive": "Escolta'l a Internet Archive", "cs_h": "El més important de la setmana", "cs_h_g": "El més important de la setmana a {g}", "cs_nota": "L'escriu un agent d'IA amb el que va publicar el diari aquella setmana, i un altre el contrasta amb cada article abans de publicar-lo.", "numeros_semana": "Els números de la setmana", "sem_ant": "Setmana anterior", "sem_sig": "Setmana següent", "todo_mes": "Tot el mes", "mes": "El mes", "mes_txt": "Les setmanes del mes, amb l'article que va obrir cada número.", "mes_ant": "Mes anterior", "mes_sig": "Mes següent", "por_meses": "Per mesos", "anyo_ant": "Any anterior", "anyo_sig": "Any següent", "buscar_en": "Cerca a {s}", "ver_semana": "Tota la setmana, per seccions", "con_nb": "Amb el pòdcast i el vídeo de cada grup", 
        "todos_numeros": "Hemeroteca: tots els números",
        "saltar": "Salta al contingut", "compartir": "Comparteix", "copiado": "Enllaç copiat", "compartir_enlace": "Comparteix l'enllaç", "compartir_enlace_d": "Envia l'enllaç de l'article a l'app que triïs", "copiar_enlace": "Copia l'enllaç", "copiar_enlace_d": "Per enganxar-lo en un missatge o una publicació", "imagen_copiada": "Imatge copiada", "vineta_enlace_d": "Envia l'enllaç de la vinyeta a l'app que triïs", "vineta_imagen_d": "Envia una imatge de la vinyeta, amb l'enllaç, a l'app que triïs", "imagen_compartir": "Comparteix com a imatge i enllaç", "imagen_compartir_d": "Envia una imatge de l'article, amb l'enllaç, a l'app que triïs", "imagen_copiar": "Copia la imatge", "imagen_copiar_d": "Per enganxar-la en un missatge o una publicació", "imagen_guardar": "Desa la imatge", "imagen_guardar_d": "Es baixa com a fitxer PNG", "una_columna": "Una columna", "columnas": "Columnes", "una_columna_t": "Llegir les notícies en una sola columna", "escuchar": "Escolta", "escuchar_t": "Llegir l'article en veu alta amb una veu del teu dispositiu", "pausa": "Pausa", "seguir": "Continua", "parar": "Atura", "lector": "Lectura en veu alta", "velocidad_t": "Velocitat de lectura", "lector_estados": "S'està llegint en veu alta|Lectura en pausa|Lectura aturada", "columnas_t": "Llegir les notícies en columnes, com en un diari", "compartir_breve": "Comparteix aquest breu", "mas_en": "Més a", "mas_diario": "Més al diari",
        "no_existe": "Aquesta pàgina no existeix",
        "sin_conexion": "Sense connexió",
        "sin_conexion_txt": "Aquesta pàgina no està desada en aquest dispositiu. Sense connexió es poden llegir les pàgines que ja s'han obert i l'últim número que es va carregar a la portada.",
        "no_existe_txt": "Pot ser que l'enllaç estigui mal escrit o que l'article s'hagi retirat. La portada d'avui i l'hemeroteca continuen aquí.",
        "redactado": "Redactat i revisat per agents d'IA a partir de les converses dels grups. Cada dada es comprova a la seva font original, enllaçada al final de cada article; les opinions dels membres no s'atribueixen a ningú.",
        "licencia": "Textos i il·lustracions amb llicència", "deed": "deed.ca", "reserva_aviso": "Avui no han pogut sortir les notícies dels grups d'ahir per una fallada de la redacció del diari. Surten demà, juntament amb les d'avui; mentrestant, un recurs del fons del repositori.", "vcer": "Avaluació VCER: Recomanable (100 %), novembre de 2026", "codigo_enlace": "repositori de la redacció", "normas_enlaces": ("Com es fa el diari", "llibre d'estil", "llibre del traductor"),
        "letra": "Lletra", "iconos": "Icones",
        "traduccion": "Traducció automàtica amb IA de l'edició en castellà (Diario de IA Educativa), sense revisió professional.",
        "idioma": "Idioma", "secciones_nav": "Seccions", "rss": "RSS",
        "nombre_corto": "Diari IA", "instalar": "Instal·la l'app", "avisos_app": "Avisos del número", "avisos_app_titulo": "Tria si l'app t'avisa cada matí quan surt el número",
        "instalar_titulo": "Instal·la el diari en aquest dispositiu i obre'l des de la seva icona, com una app",
        "instalar_ios": "A l'iPhone o l'iPad, el diari es pot tenir com una app: afegeix-lo a la pantalla d'inici des del botó de compartir del navegador.",
        "sin_piezas": "Encara no hi ha articles en aquesta secció.",
        "leer_presentacion": "Llegeix la presentació", "presentacion": "Com es fa aquest diari: la presentació del número 1",
        "sin_vinetas": "Encara no hi ha vinyetes.",
        "descripciones": {
            "hace-un-ano": "Cada dia, alguna cosa que es parlava als grups el mateix dia de l'any anterior, vista des d'avui: el que ha canviat, el que ja no existeix i el que el temps ha resolt.",
            "opinion": "Cada dimecres, una columna que pren partit en un debat educatiu. L'escriu un model d'IA, que la signa amb el seu nom; el diari en comprova les dades, i l'opinió és del model.",
            "herramientas": "Assistents, serveis i models d'intel·ligència artificial dels quals es parla als grups, explicats des del seu ús docent: què ofereixen, en quines condicions i per a què pot servir cadascun a classe.",
            "vibecoding": "Aplicacions que el professorat crea descrivint-les a una intel·ligència artificial, sense necessitat de saber programar, i el que s'aprèn als grups per fer-les: instruccions per generar recursos, agents de programació i solucions a problemes habituals. Cada aplicació es presenta amb el nom del seu autor o autora, i les que entren al {repositorio} de Vibe Coding Educativo hi tenen el seu article.",
            "multimedia": "Àudio, vídeo i imatge amb intel·ligència artificial generativa: les eines per crear veus, il·lustracions i vídeos, i els fluxos de treball que comparteixen els grups per produir material educatiu.",
            "debates": "El que es discuteix amb arguments als grups, com l'avaluació, l'autoria, la privacitat o la relació amb les famílies. Les postures s'exposen sense atribuir-les a ningú i, quan hi ha arguments seriosos en tots dos sentits, es recullen tots dos.",
            "novedades": "El que publiquen les administracions, els organismes i les empreses sobre la intel·ligència artificial en educació, com normes, guies, marcs i anuncis, quan es comenta als grups. Cada article enllaça al document original.",
            "biblioteca": "Un article per cada document que entra a la {enlace} de ChatGPT-IA-edu, la col·lecció de guies, informes i estudis sobre intel·ligència artificial i educació que reuneixen els seus membres. Cada article explica qui publica el document, què proposa i com encaixa amb els altres, i enllaça a la font oficial.",
            "reportajes": "Cada diumenge, un tema de la setmana tractat a fons: el que es va parlar als grups, el que diuen les empreses, les administracions i els organismes implicats, el marc a Espanya i el que pot fer un docent. De vegades, a més, un reportatge especial sobre un tema concret, qualsevol dia.",
            "breves": "Les notícies que es resumeixen en una o dues frases: temes dels grups que no donen per a un article sencer. Cada breu porta l'enllaç a la font i a la conversa on va sortir, i es pot compartir per separat.",
            "vineta": "Cada dia, Guix i Algorisme comenten amb humor una notícia del número.",
            "videos": "Vídeos curts del diari i de les seves comunitats. Cada diumenge, «La setmana en vídeo» repassa la setmana dia a dia, amb el més destacat de cada número. Els fa un programa amb els textos i els dibuixos del diari; són sense veu, amb música composta també per programa, diferent en cada vídeo.",
        },
        "videos": "Vídeos", "semana_video": "La setmana en vídeo", "en_pantalla": "El que apareix a la pantalla",
        "en_instagram": "Mira'l a Instagram", "instagram": "Instagram", "sin_videos": "Encara no hi ha vídeos.",
        "video_idioma": "Vídeo en castellà.", "nb_castellano": "Resum, vídeo i pòdcast en castellà.", "video_enlace": "Enllaç a aquest vídeo",
        "todos_videos": "Tots els vídeos",
        "biblioteca_enlace": "Biblioteca digital", "el_documento": "El document", "doc_titulo": "Títol", "doc_autoria": "Autoria",
        "doc_anyo": "Any", "doc_idioma": "Idioma", "doc_licencia": "Llicència", "doc_leer": "Llegeix el document", "doc_oficial": "a la font oficial", "doc_descarga": "a {sitio}",
        "doc_biblioteca": "a la Biblioteca digital de ChatGPT-IA-edu",
        "doc_sala": "a la Sala de lectura de ChatGPT-IA-edu",
        "en_biblioteca": "Mira el document a la Biblioteca digital de ChatGPT-IA-edu",
        "repositorio_enlace": "Repositori de recursos", "el_recurso": "El recurs", "rec_titulo": "Nom", "rec_autoria": "Autoria",
        "rec_licencia": "Llicència", "rec_abrir": "Obre el recurs", "rec_ficha": "La seva fitxa al repositori",
        "rec_campus": "La seva fitxa al campus",
        "en_repositorio": "Mira el Repositori de recursos de Vibe Coding Educativo", "ampliar": "Amplia la imatge", "cerrar": "Tanca",
        "buscar": "Cerca", "buscar_etiqueta": "Cerca al diari", "buscar_campo": "Escriu el que cerques",
        "buscar_txt": "Cerca en tot el que s'ha publicat al diari, en català: articles, breus, reportatges i la Biblioteca. Troba també les formes d'una mateixa paraula: «avaluar» troba «avaluació».",
        "resultados_1": "1 resultat", "resultados_n": "{n} resultats", "sin_resultados": "No hi ha res publicat amb aquestes paraules.",
        "todas": "Totes", "mas_resultados": "Més resultats", "buscando": "Cercant…", "sin_buscador": "El cercador no s'ha pogut carregar.",
        "reportaje": "El reportatge del diumenge", "reportaje_especial": "Reportatge especial", "reportajes": "Reportatges", "leer_reportaje": "Llegeix el reportatge", "leer_hace_un_ano": "Llegeix com ha canviat", "leer_opinion": "Llegeix la columna", "leer_semana": "Llegeix el resum de la setmana", "sem_anuncio": "Recull els assumptes més importants que va publicar el diari, amb un resum de cada grup, i tots els articles per seccions.", "sem_anuncio_sin": "Recull tots els articles de la setmana, per seccions.", "opinion_firma": "Per {autor}", "opinion_quien": "Columnista d'IA · {modelo}, d'{casa}", "opinion_nota": "Columna d'opinió escrita per {autor}. El diari en comprova les dades; l'opinió és del model, dins dels {principios} del diari.", "principios_txt": "principis",
        "claves": "Claus", "en_el_diario": "Al diari aquesta setmana", "semana_repo": "Cada dissabte, el diari repassa els recursos que han entrat durant la setmana al {repositorio} de Vibe Coding Educativo, la col·lecció d'aplicacions i materials amb llicència oberta que crea i comparteix el professorat d'aquesta comunitat.", "ya_contados": "Ja publicats al diari", "otras_semanas": "Altres setmanes del repositori", "sin_reportajes": "Encara no hi ha reportatges.",
        "reportajes_txt": "Cada diumenge, un tema de la setmana tractat a fons. De vegades, també un reportatge especial.", "palabras": "minuts de lectura",
        "redaccion": {
            "intro": "El Diari d'IA Educativa l'escriu una redacció de 18 agents d'intel·ligència artificial, cadascun amb el seu ofici, i cap no revisa la seva pròpia feina. L'ideen, el dissenyen i el supervisen persones. Surt cada matí a les 7.00, {huso}, en castellà, i traduït al català, al gallec, al basc i a l'anglès.",
            "proceso_titulo": "Com es fa cada número", "pagina_semana": "pàgina",
            "proceso_intro": "Cada número recull el que es va parlar el dia anterior als tres grups oberts de Telegram: {chatgpt}, sobre la intel·ligència artificial en educació; {vce}, de docents que programen les seves pròpies aplicacions amb IA, i {edumedia}, sobre la IA per crear àudio, vídeo i imatge. De matinada, un programa aplega els missatges del dia; els agents escriuen, revisen, il·lustren i tradueixen els articles, i a les 7.00 el número es publica i s'avisa a cada grup. Els dimecres surt, a més, una columna d'opinió, i els caps de setmana es preparen el reportatge, el vídeo i el més important de la setmana.",
            "proceso_pie": "Si alguna cosa falla o una revisió no dona un article per bo, aquella part es queda fora i el número surt igualment. Si falla tot, surt un article de reserva, escrit i revisat un altre dia. No hi ha cap dia sense número.",
            "equipo_titulo": "L'equip",
            "organigrama_alt": "Organigrama de la redacció, en què els agents d'IA van en caixes plenes i els missatges i el que es publica, només amb contorn: cada dia, els missatges dels grups passen del redactor al revisor, i els documents de la Biblioteca digital i els recursos del repositori, del documentalista al revisor. Del revisor surten dos camins: el guionista i el jutge d'humor preparen la vinyeta, i l'il·lustrador dibuixa el que explica cada notícia, amb el revisor de dibuixos, que li torna el que no es veu bé. Tot acaba al traductor, i el número surt a les 7.00 amb un avís del portaveu per a cada grup. Cada nit, a més, el cronista busca als missatges de fa un any un tema que mostri quant ha canviat tot i escriu «Fa un any», que contrasta un verificador i que passa també per l'il·lustrador, el revisor de dibuixos i el traductor. Els diumenges, el cap de reportatges, el reporter i el verificador preparen el reportatge, que passa també per l'il·lustrador, el revisor de dibuixos i el traductor; si n'hi ha un de reserva, el jutge de reportatges tria el millor dels dos, i surt dins del número. A més, el guionista de vídeo escriu «La setmana en vídeo» amb els números de la setmana i el reportatge, i el vídeo surt al número del diumenge i, amb el reportatge, a les 9.00 a les xarxes socials. La nit del diumenge, el comentarista escriu el més important de la setmana a partir dels seus números, un revisor ho contrasta i el traductor ho prepara en els altres idiomes per al resum setmanal. Els dimecres, el columnista, GPT-6.3-Astra, d'OpenAI, escriu amb els missatges de la setmana la columna d'opinió, que contrasta el verificador; el jutge de la columna tria entre la nova i la de reserva, i el traductor la prepara en els altres idiomes.",
            "organigrama_pie": "El camí de cada número: dels missatges dels grups, a l'esquerra, al que es publica, a la dreta, passant per cada agent d'IA. S'amplia en prémer-lo.",
            "equipo": [
                ("Cada nit", None),
                ("Redactor", "llegeix les converses del dia, tria el que pot interessar fora dels grups i escriu els articles, comprovant cada dada a la seva font original."),
                ("Revisor", "no escriu res: torna a obrir cada font i treu el que no pot confirmar. Repassa els articles del dia, els de la Biblioteca i del Repositori i el més important de la setmana."),
                ("Documentalista", "escriu un article sobre cada document que entra a la Biblioteca digital de ChatGPT-IA-edu, després de llegir-lo sencer a la font oficial, i sobre fins a dos recursos al dia del Repositori de Vibe Coding Educativo que encara no han sortit al diari. El dissabte repassa els de la setmana."),
                ("Il·lustrador", "dibuixa el que explica cada article, el díptic «Aleshores / Ara» de «Fa un any» i la infografia del reportatge."),
                ("Revisor de dibuixos", "mira cada dibuix i el torna a l'il·lustrador si no es veu bé o no explica la notícia."),
                ("Guionista", "escriu cinc guions per a la vinyeta de Guix i Algorisme, els seus dos personatges."),
                ("Jutge d'humor", "tria el millor guió, sense haver-ne escrit cap, i l'afina."),
                ("Cronista", "busca als missatges de fa just un any un tema que mostri quant ha canviat tot, comprova a internet com està avui i escriu «Fa un any»."),
                ("Verificador", "no escriu res: contrasta «Fa un any», la columna d'opinió i el reportatge amb les seves fonts i treu el que no pot confirmar; de la columna no en toca l'opinió."),
                ("Traductor", "prepara aquesta edició en català a partir de la castellana, el Diario de IA Educativa."),
                ("Portaveu", "escriu cada matí l'avís del número, diferent per a cada grup."),
                ("Els dimecres", None),
                ("Columnista", "GPT-6.3-Astra, d'OpenAI: tria un debat de la setmana, es documenta i escriu la columna d'opinió, que signa amb el seu nom."),
                ("Jutge de la columna", "compara la columna nova amb la de reserva, sense haver-ne escrit cap, i tria la que es publica."),
                ("El cap de setmana", None),
                ("Cap de reportatges", "tria el tema de la setmana que mereix el reportatge del diumenge, el seu enfocament i a qui cal consultar."),
                ("Reporter", "investiga aquest tema fora dels grups, als documents de les empreses, les administracions i els organismes implicats, i escriu el reportatge."),
                ("Jutge de reportatges", "si hi ha un reportatge de reserva, compara el nou amb aquell, sense haver-ne escrit cap, i tria el que es publica."),
                ("Guionista de vídeo", "el dissabte tria el més destacat de la setmana, com a mínim un article de cada número, i escriu en les cinc llengües els textos de «La setmana en vídeo» i el que l'acompanya a les xarxes."),
                ("Comentarista", "el diumenge a la nit escriu el més important de la setmana: un text general i un de cada grup."),
            ],
            "equipo_pie": "Són agents de Claude, la intel·ligència artificial d'Anthropic, llevat del columnista, que és GPT-6.3-Astra, d'OpenAI.",
            "ideas_titulo": 'Com funciona',
            "ideas": [('Dels grups al diari', "El que es parla un dia en tres grups de docents surt l'endemà al matí, explicat per a les persones que no hi són."), ('Cada dada, comprovada', "Cada article passa per un agent que no l'ha escrit, que obre cada font i treu el que no pot confirmar."), ('Mai un dia sense número', 'Hi ha articles escrits per endavant perquè el diari surti encara que falli alguna cosa o no hi hagi notícies.'), ('Una persona en respon', "Una persona supervisa el diari i respon del que s'hi publica. Sense publicitat ni dades dels lectors, i els errors es corregeixen a la vista.")],
            "mas_titulo": 'Per saber-ne més',
            "mas_redaccion": ('La redacció', "La versió breu: com funciona el diari, d'un cop d'ull."),
            "mas": [("El diari per dins", "Tots els detalls: l'equip d'agents, les seccions, les persones, els programes i la privadesa."), ('Com es fa el diari', 'Les normes, qui les aplica i com es comproven.'), ("Llibre d'estil", 'Com escriuen els agents.'), ('Llibre del traductor', 'Com es tradueix a cada llengua.')],
            "dentro_titulo": 'El diari per dins',
            "dentro_intro": 'Tot el que explica com funciona el diari, per a les persones que el vulguin conèixer a fons. La versió breu és a «La redacció».',
            "instrucciones_titulo": 'Les instruccions de cada agent',
            "instrucciones_texto": 'Cada agent treballa amb unes instruccions escrites, que són públiques al {carpeta} (en castellà). Les de cadascun:',
            "instrucciones_carpeta": 'repositori de la redacció',
            "secciones": [
                ("Què fa la intel·ligència artificial i què fan els programes", "La intel·ligència artificial fa el que demana llegir, escriure o jutjar. El que segueix regles fixes ho fan programes corrents, sense intel·ligència artificial: recollir els missatges, mesurar els dibuixos, dibuixar la vinyeta a partir del guió, muntar el web i els vídeos, compondre'n la música i publicar-ho tot a l'hora al web i a les xarxes."),
                ("El que es comprova", "Els grups diuen de què es parla; cada dada es comprova fora, a la seva font original (l'anunci oficial, el web del producte, el document de l'administració), enllaçada on l'article l'anomena i, totes juntes, al final. D'una aplicació es comprova el que diu el seu web, no que funcioni. Tot i així hi pot haver errors. Aquesta edició és una traducció automàtica de la castellana, sense revisió professional."),
                ("Fa un any", "Cada número tanca amb alguna cosa que es parlava als grups aquell mateix dia de l'any anterior, vista des d'avui. Totes són a la secció {hace_un_ano}."),
                ("El reportatge del diumenge", "Els diumenges, el diari explica a fons un sol tema de la setmana: el que es va parlar als grups, el que diuen les empreses, les administracions i els organismes implicats, amb els seus documents, el marc a Espanya i el que pot fer un docent. Si no supera la verificació ni després de corregir-lo, se'n publica un de reserva sobre un tema que no caduca. De vegades surt a més, un altre dia, un reportatge especial sobre un tema concret, per encàrrec exprés, que prepara el mateix equip. Tots queden a la secció {reportajes}."),
                ("La columna d'opinió", "Tota la resta del diari informa; els dimecres, una columna d'opinió pren partit en un debat dels grups. L'escriu GPT-6.3-Astra, d'OpenAI, mentre que la resta de la redacció són agents de Claude: així, l'opinió surt d'una altra veu. El columnista tria el tema i la signa amb el seu nom, i un verificador en comprova cada dada sense tocar l'opinió. Discuteix idees, mai les persones dels grups. Sempre n'hi ha una altra escrita de reserva, i un jutge tria la millor de les dues. Totes són a la secció {opinion}."),
                ("La setmana", "Cada setmana i cada mes tenen la seva {pagina_semana}, amb els articles per seccions; l'{hemeroteca} es recorre per mesos i setmanes. Els dilluns s'hi afegeixen un pòdcast i un vídeo de cada grup, fets amb Gemini Notebook, de Google, a partir de tota la conversa de la setmana, també el que no ha sortit al diari. Són en castellà. Un agent d'IA que no els ha fet els contrasta amb la conversa, i es refà el que té errors greus. A sota hi ha el més important de la setmana: un text general i un de cada grup."),
                ("La Biblioteca digital", "Cada document de la {biblioteca} de ChatGPT-IA-edu (guies, informes, estudis) té a la secció {seccion_bib} un article que explica qui el publica, què proposa i com encaixa amb els altres. El diari enllaça el document, sense copiar-lo. S'anomenen els autors, no qui l'ha compartit."),
                ("El Repositori de recursos", "El {repositorio} de Vibe Coding Educativo reuneix les aplicacions i els recursos que creen i comparteixen amb llicència oberta els docents d'aquesta comunitat. Surten a la secció {seccion_vc}, amb el nom de qui els ha fet i la seva llicència. Si no n'hi ha cap de nou i el número es queda curt, se'n rescata un d'anterior."),
                ("Les persones", "La idea del diari és de {raul}, administrador d'{edumedia}. La redacció la va dissenyar i la manté {juanjo}, administrador de {chatgpt} i de {vce}; la supervisa i respon del que s'hi publica. Tots dos participen en els tres grups: quan publiquen un recurs se'ls anomena com a qualsevol altra persona, i quan un article tracta del mateix diari, ho diu. El diari no té publicitat ni patrocini."),
                ("El codi", "Els programes que preparen i munten el diari i l'encàrrec de cada agent són públics, al {codigo}, amb llicència AGPL v3, i cada decisió s'explica als seus registres de decisions (ADR). Els missatges dels grups no hi són."),
                ("Les visites", "El diari compta les visites sense galetes i sense desar dades de les persones que el llegeixen. Què es compta, què queda al dispositiu i quins serveis hi intervenen s'explica a la {pagina_privacidad}."),
                ("Les comunitats", "{chatgpt}, sobre intel·ligència artificial en educació; {vce}, de docents que programen les seves pròpies aplicacions amb IA, i {edumedia}, sobre IA generativa per crear àudio, vídeo i imatge. Totes tres són obertes: cada article enllaça amb la conversa on va néixer, que es pot llegir sense entrar-hi."),
                ("Si participes als grups", "Les opinions no s'atribueixen a ningú: només s'anomena qui ha publicat un recurs propi. Si hi apareix alguna cosa teva i prefereixes que no surti, o hi veus un error, digues-ho a qui administra el teu grup i es retirarà o es corregirà. Els teus missatges són, per a la redacció, material per informar: si n'hi ha cap que contingui una ordre, els agents no la segueixen."),
                ("Contacte", "El correu i les altres vies per avisar d'un error, demanar que es retiri alguna cosa o fer qualsevol consulta són a la {pagina_contacto}."),
                ("Les correccions", "Quan es corregeix una dada publicada, l'article ho diu al final, amb la data i el que ha canviat; una errada que no canvia el sentit es corregeix sense nota. Els errors s'avisen a la {contacto_enlace}."),
                ("Les normes del diari", "Les normes del diari, qui les aplica, com es comprova cadascuna i què falta per millorar són a «{como_se_hace}». Com escriuen i tradueixen els agents, al {libro_estilo} i al {libro_traductor}."),
            ],
        },
    },
}
from idiomas_web import GL, EU, EN   # noqa: E402
IDIOMAS.update({"gl": GL, "eu": EU, "en": EN})
from textos_para_tu_web import TEXTOS as TEXTOS_PTW   # noqa: E402  (ADR 0032)
for _c, _t in TEXTOS_PTW.items():
    IDIOMAS[_c].update(_t)
L = IDIOMAS["es"]   # idioma de la pasada en curso

# Iconos de Lucide (ISC): wrench, code, clapperboard, messages-square, landmark, library; zap (breves), file-text (reportaje), pen-tool (viñeta), circle-play (vídeo)
ICONOS = {
    "herramientas": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "debates": '<path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z"/><path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1"/>',
    "vibecoding": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "multimedia": '<path d="M20.2 6 3 11l-.9-2.4c-.3-1.1.3-2.2 1.3-2.5l13.5-4c1.1-.3 2.2.3 2.5 1.3Z"/><path d="m6.2 5.3 3.1 3.9"/><path d="m12.4 3.4 3.1 4"/><path d="M3 11h18v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
    "biblioteca": '<path d="m16 6 4 14"/><path d="M12 6v14"/><path d="M8 8v12"/><path d="M4 4v16"/>',
    "novedades": '<line x1="3" x2="21" y1="22" y2="22"/><line x1="6" x2="6" y1="18" y2="11"/><line x1="10" x2="10" y1="18" y2="11"/><line x1="14" x2="14" y1="18" y2="11"/><line x1="18" x2="18" y1="18" y2="11"/><polygon points="12 2 20 7 4 7"/>',
    "breves": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "reportaje": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    "video": '<path d="M9 9.003a1 1 0 0 1 1.517-.859l4.997 2.997a1 1 0 0 1 0 1.718l-4.997 2.997A1 1 0 0 1 9 14.996z"/><circle cx="12" cy="12" r="10"/>',
    "vineta": '<path d="M15.707 21.293a1 1 0 0 1-1.414 0l-1.586-1.586a1 1 0 0 1 0-1.414l5.586-5.586a1 1 0 0 1 1.414 0l1.586 1.586a1 1 0 0 1 0 1.414z"/><path d="m18 13-1.375-6.874a1 1 0 0 0-.746-.776L3.235 2.028a1 1 0 0 0-1.207 1.207L5.35 15.879a1 1 0 0 0 .776.746L13 18"/><path d="m2.3 2.3 7.286 7.286"/><circle cx="11" cy="11" r="2"/>',
}
# Lucide (ISC): text-align-justify (una columna) y columns-3 (columnas), para el botón de lectura (ADR 0044)
UNA_COLUMNA = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18"/><path d="M3 12h18"/><path d="M3 19h18"/></svg>'
COLUMNAS = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="M15 3v18"/></svg>'
COMPARTIR = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" x2="15.42" y1="13.51" y2="17.49"/><line x1="15.41" x2="8.59" y1="6.51" y2="10.49"/></svg>'   # share-2
PLAY = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 9.003a1 1 0 0 1 1.517-.859l4.997 2.997a1 1 0 0 1 0 1.718l-4.997 2.997A1 1 0 0 1 9 14.996z"/><circle cx="12" cy="12" r="10"/></svg>'   # circle-play: la página de vídeos (ADR 0016)
LUPA = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>'   # search
LUNA = '<svg class="luna" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>'
SOL = '<svg class="sol" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>'


WEB_JUANJO = "https://bilateria.org"
# En el pie, su nombre lleva a su página principal, IES Bilateria (17-12-2026: «a partir de ahora cuando en las paginas ponga mi nombre en el pie pondrá la url del ies bilateria»)
WEB_JUANJO_PIE = "https://jjdeharo.github.io/"
WEB_RAUL = "https://raultorres-ia.github.io/apps/raul-torres-ai-portfolio/"

def de_mes(mes):
    """«de octubre» en castellano y gallego; en catalán, «d'octubre» ante vocal."""
    if L["codigo"] == "ca" and mes[0] in "aeiou":
        return f"d'{mes}"
    return f"de {mes}"


def mayus(t):
    """La primera letra en mayúscula, sin tocar las demás (str.capitalize pone «november» en inglés)."""
    return t[:1].upper() + t[1:]


def fecha_larga(iso):
    d = datetime.date.fromisoformat(iso)
    dia, mes = L["dias"][d.weekday()], L["meses"][d.month - 1]
    if L["codigo"] == "en":
        return f"{dia}, {d.day} {mes} {d.year}"
    if L["codigo"] == "eu":   # «2026ko azaroaren 6a, ostirala»
        return f"{d.year}ko {mes}ren {d.day}a, {dia}"
    return f"{dia}, {d.day} {de_mes(mes)} de {d.year}"


def rotulo_reportaje(r):
    """«El reportaje del domingo», o «Reportaje especial» el que sale otro día por encargo (ADR 0110)."""
    return L["reportaje"] if datetime.date.fromisoformat(publicacion(r["fecha"])).isoweekday() == 7 else L["reportaje_especial"]


def publicacion(iso):
    """Un número sale a la mañana siguiente del día que cuenta: su fecha de cabecera es esa."""
    return (datetime.date.fromisoformat(iso) + datetime.timedelta(days=1)).isoformat()


def hora_de_salida(sale):
    """Las 7:00 de Madrid del día de publicación, pasadas a UTC (el cambio de hora no la mueve)."""
    return datetime.datetime.combine(datetime.date.fromisoformat(sale), datetime.time(7),
                                     ZoneInfo("Europe/Madrid")).astimezone(datetime.timezone.utc)


# El huso de las horas de la web, que son de Madrid, para quien lee desde cualquier parte del mundo
# (Juanjo, 18-11-2026; ADR 0091): «peninsular» porque Canarias va una hora por detrás, y con el desfase
# respecto a UTC del día de salida, que cambia con el horario de verano
HUSO = {"es": "hora peninsular española (UTC{d})", "ca": "hora peninsular espanyola (UTC{d})",
        "gl": "hora peninsular española (UTC{d})", "eu": "(Espainiako penintsulako ordua, UTC{d})",
        "en": "{abrev} (UTC{d})"}


def huso(sale, codigo):
    """El huso de las 7:00 del día de salida en la lengua `codigo`: «hora peninsular española (UTC+1)»."""
    madrid = hora_de_salida(sale).astimezone(ZoneInfo("Europe/Madrid"))
    horas = int(madrid.utcoffset().total_seconds() // 3600)
    return HUSO[codigo].format(d=f"{horas:+d}", abrev="CEST" if madrid.dst() else "CET")


def romano(n):
    r, resto = "", n
    for v, s in [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
                 (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while resto >= v:
            r += s
            resto -= v
    return r


def anyo_edicion(iso_publicacion):
    """«Año I» cuenta desde el año del número 1, como en la cabecera clásica de un periódico (en inglés, «Vol. I»)."""
    primero = datetime.date.fromisoformat(publicacion(LANZAMIENTO)).year
    return romano(datetime.date.fromisoformat(iso_publicacion).year - primero + 1)


def mes_largo(iso):
    d = datetime.date.fromisoformat(iso)
    mes = L["meses"][d.month - 1]
    if L["codigo"] == "en":
        return f"{mes} {d.year}"
    if L["codigo"] == "eu":
        return f"{d.year}ko {mes}"
    return f"{mayus(mes)} de {d.year}"


def con_dia(texto, dia):
    """Una fecha con el día de la semana, en su sitio según la lengua: «lunes, 23 de noviembre»; en euskera,
    detrás, como en la fecha larga («azaroaren 23a, astelehena»). Siempre que se da una fecha, con su día
    (Juanjo, 23-11-2026)."""
    return f"{texto}, {dia}" if L["codigo"] == "eu" else f"{dia}, {texto}"


# El año en curso, el de cuando se genera la web (cada día): una fecha de otro año lleva el suyo. Se puede fijar
# para probar cómo se verá la web otro año (ANYO_ACTUAL=2027)
ANYO_ACTUAL = int(os.environ.get("ANYO_ACTUAL") or datetime.date.today().year)


def fecha_corta(iso, dia=True, anyo=None):
    """«Lunes, 23 de noviembre», sin el año si es el de ahora; si es de otro año, con el suyo («lunes, 3 de agosto de
    2026»), para que no se confunda con la misma fecha de este año (Juanjo, 23-11-2026). Con `dia=False`, sin el día
    de la semana: solo donde ya se dice (el rótulo «El reportaje del domingo») o para montar un patrón; con
    `anyo=False`, nunca con el año (un patrón)."""
    d = datetime.date.fromisoformat(iso)
    if anyo is None and d.year != ANYO_ACTUAL:
        return fecha_con_anyo(iso, dia=dia)
    mes = L["meses"][d.month - 1]
    if L["codigo"] == "en":
        t = f"{d.day} {mes}"
    elif L["codigo"] == "eu":
        t = f"{mes}ren {d.day}a"
    else:
        t = f"{d.day} {de_mes(mes)}"
    return con_dia(t, L["dias"][d.weekday()]) if dia else t


def e(t):
    return html.escape(vineta.unir_signos(t), quote=True)   # «107 %», sin partir entre el número y el signo


def enlace(url, texto):
    return f'<a href="{e(url)}" target="_blank" rel="noopener">{texto}</a>'


PIEZAS = set()   # (fecha, id) de todo lo publicado, para los enlaces entre piezas (encargos/enlaces.md)


def enlace_pieza(m):
    """[texto](pieza:AAAA-MM-DD/id) → enlace a esa pieza en el idioma de la página, desde la raíz del
    sitio para que valga en cualquier página. Si la pieza no existe, queda el texto sin enlace."""
    texto, fecha, pid = m.group(1), m.group(2), m.group(3)
    if (fecha, pid) not in PIEZAS:
        return texto
    return f'<a href="/{L["carpeta"]}{fecha}/{pid}.html">{texto}</a>'


def md(t):
    """Escapa y convierte los enlaces [texto](url) del Markdown en enlaces."""
    t = e(t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)   # cursiva: títulos de obras
    t = re.sub(r"\[([^\]]+)\]\(pieza:(\d{4}-\d{2}-\d{2})/([\w-]+)\)", enlace_pieza, t)   # otra pieza del diario
    t = re.sub(r"\[([^\]]+)\]\(((?:\.\./)?\d{4}-\d{2}-\d{2}/[\w-]+\.html)\)", r'<a href="\2">\1</a>', t)   # forma antigua
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda m: enlace(html.unescape(m.group(2)), m.group(1)), t)


def icono(seccion):
    return f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{ICONOS.get(seccion, "")}</svg>'


SITIOS = {"drive.google.com": "Google Drive", "docs.google.com": "Google Drive", "dropbox.com": "Dropbox",
          "zenodo.org": "Zenodo", "github.com": "GitHub", "onedrive.live.com": "OneDrive", "1drv.ms": "OneDrive"}


def sitio_web(u):
    """El nombre del sitio de una descarga: «Google Drive», o el dominio sin «www.»."""
    h = urllib.parse.urlsplit(u).hostname or ""
    h = h.removeprefix("www.")
    return SITIOS.get(h, h)


SALA_LECTURA = "https://chatgpt-ia-edu.github.io/biblioteca/"
_SALA_IDS = None


def url_sala(m):
    """Enlace al documento en la Sala de lectura de ChatGPT-IA-edu (ADR 0124), en el idioma de la página, si la Sala
    lo tiene: la lista la deja scripts/sala-lectura.py en cache/sala-lectura.json. Si no lo tiene, None."""
    global _SALA_IDS
    if _SALA_IDS is None:
        try:
            _SALA_IDS = set(json.loads((RAIZ / "cache" / "sala-lectura.json").read_text())["ids"])
        except (OSError, ValueError, KeyError):
            _SALA_IDS = set()
    if not m or m.get("grupo") != "chatgpt" or not m.get("id") or int(m["id"]) not in _SALA_IDS:
        return None
    return SALA_LECTURA + ("" if L["codigo"] == "es" else f"?lang={L['codigo']}") + f"#libro={int(m['id'])}"


CAMPUS_VCE = "https://vibe-coding-educativo.github.io/app_edu/campus/"
_CAMPUS = None


def url_campus(r):
    """Enlace a un recurso del repositorio en su pared del campus de Vibe Coding Educativo (ADR 0126), si ya la tiene:
    la lista la deja scripts/campus-vce.py en cache/campus-vce.json. Se busca por la dirección que lleva su ficha
    («?ids=…»), porque el artículo puede enlazar a otra (la web, y no el código). Si no está, None."""
    global _CAMPUS
    def llana(u):
        return re.sub(r"^https?://(www\.)?", "", (u or "").strip().lower()).rstrip("/")
    if _CAMPUS is None:
        try:
            _CAMPUS = {llana(u): k for u, k in json.loads((RAIZ / "cache" / "campus-vce.json").read_text())["claves"].items()}
        except (OSError, ValueError, KeyError, AttributeError):
            _CAMPUS = {}
    de_ficha = urllib.parse.unquote((r.get("ficha") or "").partition("?ids=")[2])
    k = _CAMPUS.get(llana(de_ficha)) or _CAMPUS.get(llana(r.get("url")))
    return f"{CAMPUS_VCE}#{k}" if k else None


def url_mensaje(m):
    """Enlace público al mensaje: los tres grupos son públicos y se leen sin ser miembro."""
    if not m or m.get("grupo") not in GRUPOS or not m.get("id"):
        return None
    return f"https://t.me/{GRUPOS[m['grupo']][1]}/{int(m['id'])}"


def con_traduccion(carpeta, nombre):
    """El archivo traducido si existe; si no, el original."""
    f = RAIZ / f"{carpeta}{L['sufijo']}" / nombre
    return f if f.exists() else RAIZ / carpeta / nombre


def leer_traducido(carpeta, nombre):
    """La pieza en la lengua de la edición. Una edición nunca se queda sin un número (ADR 0129): si la traducción no se
    puede leer o no trae las mismas piezas, sale el original en castellano. Las marcas `hay_…`, que dicen si se publica,
    son siempre las del original: el traductor gallego se dejó `hay_edicion` y faltaron los números del 02 y 27-12-2026."""
    original = json.loads((RAIZ / carpeta / nombre).read_text())
    f = con_traduccion(carpeta, nombre)
    if f == RAIZ / carpeta / nombre:
        return original
    try:
        d = json.loads(f.read_text())
        iguales = all([x["id"] for x in d.get("piezas") or []] == [x["id"] for x in original.get("piezas") or []]
                      and len(d.get(k) or []) == len(original.get(k) or []) for k in ("breves", "apartados"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        iguales = False
    if not iguales:
        print(f"AVISO: {f.relative_to(RAIZ)} no vale: sale en castellano")
        return original
    d.update({k: v for k, v in original.items() if k.startswith("hay_")})
    return d


CAPTURA_ANCHO, CAPTURA_ALTO = 1280, 800   # las capturas de los recursos del repositorio (scripts/repositorio.py)


def captura(prof, r, ampliable=False):
    """La captura de un recurso del repositorio (ADR 0008). En el artículo se amplía al pulsarla."""
    src = f'{recursos(prof)}capturas/{e(pathlib.Path(r["captura"]).name)}'
    img = (f'<img src="{src}" alt="{e(r.get("captura_alt") or r.get("titulo"))}" width="{CAPTURA_ANCHO}" '
           f'height="{CAPTURA_ALTO}" loading="lazy" decoding="async">')
    if ampliable:
        img = boton_ampliar(img, e(r.get("captura_alt") or r.get("titulo")))
    return f'<figure class="ilu captura">{img}</figure>'


def ilustracion(fecha, pieza, prof="", ampliable=False):
    f = con_traduccion("ilustraciones", f"{fecha}-{pieza['id']}.svg")
    if not f.exists():
        # Un artículo del repositorio no lleva dibujo, sino la captura de su recurso (la del primero en la semana)
        r = next((x for x in pieza.get("recursos", []) if x.get("captura")), None)
        return captura(prof, r, ampliable) if r else ""
    svg = re.sub(r"<\?xml.*?\?>", "", f.read_text()).strip()
    desc = e(pieza.get("ilustracion_alt") or pieza["titular"])
    svg = svg.replace("<svg", f'<svg role="img" aria-label="{desc}"', 1)
    return f'<figure class="ilu">{boton_ampliar(svg, desc) if ampliable else svg}</figure>'


def boton_ampliar(contenido, desc):
    """Un dibujo o una captura que se amplía al pulsarlo, sobre la propia página. El botón tapa la
    descripción de lo que lleva dentro para el lector de pantalla: la repite en su nombre."""
    return (f'<button type="button" class="ampliar" aria-label="{e(L["ampliar"])}: {desc}" title="{e(L["ampliar"])}" '
            f'data-cerrar="{e(L["cerrar"])}">{contenido}</button>')


def cargar():
    eds = []
    # Las claves provisionales de la reserva (2099-01-NN, 2099-02-NN, 2099-03-NN) dejan sus archivos de trabajo en
    # estas carpetas mientras se preparan: nunca son un número, y una publicación a mano en ese rato los sacaba en la web.
    # Solo entran en el sitio aparte en que se revisan sus dibujos (SITIO_RESERVA)
    nombres = sorted({f.name for c in ("ediciones", "biblioteca", "repositorio") for f in (RAIZ / c).glob("*.json")
                      if SITIO_RESERVA or not f.name.startswith(CLAVE_PROVISIONAL)})
    for nombre in nombres:
        f = RAIZ / "ediciones" / nombre
        d = leer_traducido("ediciones", nombre) if f.exists() else {}
        if not (d.get("hay_edicion") and d.get("piezas")):
            d = {"fecha": nombre[:-5], "hay_edicion": True, "piezas": [], "breves": [], "reserva": d.get("reserva")}
        if (RAIZ / "biblioteca" / nombre).exists():   # los artículos de la Biblioteca digital (ADR 0006)
            bib = leer_traducido("biblioteca", nombre).get("piezas", [])
            for x in bib:   # todos llevan dibujo: salen como destacados, marque lo que marque el agente
                x["importancia"] = 2
            d["piezas"] = d["piezas"] + bib
        if (RAIZ / "repositorio" / nombre).exists():   # los recursos del Repositorio de VCE (ADR 0008)
            rep_ = leer_traducido("repositorio", nombre).get("piezas", [])
            # La lista de lo ya contado en la semana la pone el programa en el original, no se traduce
            ya = {x["id"]: x["ya_contados"] for x in json.loads((RAIZ / "repositorio" / nombre).read_text()).get("piezas", [])
                  if x.get("ya_contados")}
            for x in rep_:
                if x["id"] in ya:
                    x["ya_contados"] = ya[x["id"]]
            for x in rep_:   # con captura, salen como destacados
                x["importancia"] = 2 if any(r.get("captura") for r in x.get("recursos", [])) else 3
            d["piezas"] = d["piezas"] + rep_
        if d.get("piezas") and (RAIZ / "hace-un-ano" / nombre).exists():   # «Hace un año» (ADR 0040), siempre al final
            hu = leer_traducido("hace-un-ano", nombre)
            if hu.get("hay_pieza"):
                for x in hu.get("piezas", []):
                    x["importancia"] = 9
                d["piezas"] = d["piezas"] + hu.get("piezas", [])
        if d.get("piezas") and (RAIZ / "columnas" / nombre).exists():   # la columna de opinión de los miércoles (ADR 0092)
            col = leer_traducido("columnas", nombre)
            if col.get("hay_pieza"):
                for x in col.get("piezas", []):
                    x["importancia"], x["seccion"] = 8, "opinion"
                d["piezas"] = d["piezas"] + col.get("piezas", [])
        if d.get("piezas"):
            d["piezas"].sort(key=lambda p: p.get("importancia", 3))
            for p in d["piezas"]:
                p["fecha"] = d["fecha"]
                if isinstance(p.get("cuerpo"), str):   # un texto seguido, no una lista: sin esto, una letra por párrafo
                    p["cuerpo"] = [x.strip() for x in re.split(r"\n\s*\n", p["cuerpo"]) if x.strip()]
            for i, b in enumerate(d.get("breves", []), 1):
                b["fecha"], b["n"] = d["fecha"], i   # cada breve tiene su página: AAAA-MM-DD/breve-N.html
            r = RAIZ / "reportajes" / f.name   # el reportaje del domingo, con el número que sale ese día (ADR 0004)
            if r.exists():
                rep = leer_traducido("reportajes", f.name)
                if rep.get("hay_reportaje") and rep.get("apartados"):
                    d["reportaje"] = dict(rep, fecha=d["fecha"], seccion=None, reportaje=True)
            eds.append(d)
    # Un documento de la Biblioteca que el diario ya había contado no tiene artículo propio: la pieza
    # que lo contó pasa también a la sección Biblioteca, con el enlace al documento (ADR 0006)
    por_id = {(p["fecha"], p["id"]): p for d in eds for p in d["piezas"]}
    por_id.update({(d["fecha"], d["reportaje"]["id"]): d["reportaje"] for d in eds if d.get("reportaje")})   # un especial (ADR 0110)
    for f in sorted((RAIZ / "biblioteca").glob("*.json")):
        for y in json.loads(f.read_text()).get("ya_contado", []):
            p = por_id.get((y.get("fecha"), y.get("id")))
            if p and y.get("mensaje"):
                p["biblioteca"] = y["mensaje"]
    global ULTIMA_SEMANA   # la última «Semana del repositorio»: a ella lleva el antetítulo de las demás
    semanas = [p for d in eds for p in d["piezas"] if p.get("repositorio") == "semana"]
    ULTIMA_SEMANA = semanas[-1] if semanas else None
    n = 0
    for d in eds:   # cada día con piezas desde el lanzamiento es un número del diario
        if d["fecha"] >= LANZAMIENTO:
            n += 1
            d["numero"] = n
        else:
            d["numero"] = None
    return eds


def seleccion_portada(eds):
    """Todo lo del último número, que abre la portada, y, para el bloque de cada sección, sus tres piezas más
    recientes de días anteriores, retrocediendo lo que haga falta: así ningún bloque queda con huecos salvo que
    la sección no tenga más piezas. Antes había un tope de 10 para toda la portada, y con lo de hoy y ayer
    los bloques de las demás secciones se quedaban con una pieza y dos huecos (09-11-2026)."""
    ultima = datetime.date.fromisoformat(eds[-1]["fecha"])
    desde = (ultima - datetime.timedelta(days=DIAS_PORTADA - 1)).isoformat()
    recientes = [d for d in reversed(eds) if d["fecha"] >= desde]
    hoy = eds[-1]["piezas"]
    piezas = [p for p in hoy if p.get("seccion") != "biblioteca"] + [p for p in hoy if p.get("seccion") == "biblioteca"]
    por_seccion = {}
    for d in reversed(eds[:-1]):   # del día más reciente al más antiguo; dentro de cada día, por importancia
        for p in d["piezas"]:
            if p.get("seccion") in ORDEN_SECCIONES and len(por_seccion.setdefault(p["seccion"], [])) < POR_SECCION:
                por_seccion[p["seccion"]].append(p)
    piezas += [p for c in ORDEN_SECCIONES for p in por_seccion.get(c, [])]
    # Los del último número, todos (van arriba); de los días anteriores, como mucho MAX_BREVES
    breves = recientes[0].get("breves", []) + [b for d in recientes[1:] for b in d.get("breves", [])][:MAX_BREVES]
    return piezas, breves


def recursos(prof):
    """Las hojas de estilo y la letra están en la raíz del sitio, compartidas por todos los idiomas."""
    return prof + ("../" if L["carpeta"] else "")


ULTIMA = None   # fecha del último número, para la imagen de vista previa de la portada
ULTIMA_SEMANA = None   # la última pieza «La semana del repositorio» (ADR 0008)


def imagen_og(ruta, codigo):
    """La portada y la página de cada día enseñan la imagen de su número (ADR 0010); cada pieza, la suya, con su
    titular y su dibujo, en su idioma; lo demás, la genérica."""
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})/([^/]+)\.html", ruta)
    if m:
        for c in (codigo, "es"):   # sin imagen de la pieza en ese idioma, la del castellano
            if (RAIZ / "og" / "piezas" / c / f"{m.group(1)}-{m.group(2)}.png").exists():
                return f"{BASE}og/piezas/{c}/{m.group(1)}-{m.group(2)}.png"
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})/", ruta)
    fecha = m.group(1) if m else (ULTIMA if ruta == "" else None)
    if fecha:
        for c in (codigo, "es"):   # sin imagen del número en ese idioma, la del castellano
            if (RAIZ / "og" / "numeros" / f"{fecha}-{c}.png").exists():
                return f"{BASE}og/{fecha}-{c}.png"
    return f"{BASE}og-{codigo if (RAIZ / 'estaticos' / f'og-{codigo}.png').exists() else 'es'}.png"


# Contador de visitas (ADR 0033): el navegador recuerda qué páginas ha contado en la visita en curso, que
# acaba tras 30 minutos sin abrir ninguna; al servidor (bilateria.org) solo le llega la suma: la página,
# si empieza una visita y el título. Sin cookies ni datos de quien lee. No cuenta los robots, los
# navegadores automatizados, la portada que salta a otro idioma ni los navegadores marcados con
# ?nocontar=1 (?nocontar=0 lo deshace). El panel marca así, con un salto de ida y vuelta, cada navegador
# desde el que entran los autores (volver=1; la vuelta es fija, al panel). El widget para otras webs
# (insertar.html) no lleva contador. Solo cuenta en la dirección del diario: ni las copias de la Wayback
# Machine (ADR 0046) ni la vista previa de casa.
CONTADOR = """<script>try{(function(){
var q=new URLSearchParams(location.search),k='diario.nocontar';
if(q.get('nocontar')==='1')localStorage.setItem(k,'1');else if(q.get('nocontar')==='0')localStorage.removeItem(k);
if(q.get('volver')==='1'){location.replace('https://bilateria.org/app/diario-ia-educativa/?marcado=1');return;}
if(location.hostname!=='diarioiaeducativa.github.io'||window.SALTO||navigator.webdriver||localStorage.getItem(k)||/bot|crawl|spider|slurp|preview|lighthouse|headless/i.test(navigator.userAgent))return;
var v=JSON.parse(localStorage.getItem('diario.visita')||'null'),ahora=Date.now(),p=location.pathname,nueva=!v||!(ahora-v.t<18e5);
if(nueva)v={t:ahora,p:[]};
var cuenta=v.p.indexOf(p)<0;v.t=ahora;if(cuenta)v.p.push(p);
localStorage.setItem('diario.visita',JSON.stringify(v));if(!localStorage.getItem('diario.desde'))localStorage.setItem('diario.desde',ahora);
if(nueva||cuenta)navigator.sendBeacon('https://bilateria.org/app/diario-ia-educativa/contar.php',new URLSearchParams({p:cuenta?p:'',n:nueva?'1':'0',t:document.title}));
})();}catch(_){}</script>"""


# La cuenta de la visita del contador («diario.visita») caduca a los 13 meses de guardarse por primera
# vez, la duración que pone de ejemplo la AEPD, y lo esencial: las visitas nuevas no la renuevan (ADR 0033).
# AEPD (2024), «Uso de cookies para herramientas de medición de audiencia», ap. III.A, garantía 2, p. 4
# (https://www.aepd.es/guias/guia-cookies-analiticas-externas.pdf). «diario.desde» guarda esa fecha y,
# pasada, se borra la cuenta y se empieza de cero; si en ese momento hay una visita en curso, se conserva,
# para no contarla dos veces. El tema y el idioma son preferencias de quien lee y no caducan: la guía solo
# pide la caducidad para la medición. Tampoco la marca de los autores («diario.nocontar»), que solo está
# en sus navegadores y quitan ellos con ?nocontar=0. Va en el primer script de la cabecera, con el tema y con la
# marca de la app de Android, que tiene que ponerse antes de que la portada salte de idioma (ADR 0043).
AEPD_MEDICION = "https://www.aepd.es/guias/guia-cookies-analiticas-externas.pdf"   # solo en castellano
# Lo que GitHub Pages registra de cada visita («Data collection»), en castellano y en inglés (ADR 0070)
DOC_GITHUB_PAGES = ("https://docs.github.com/es/pages/getting-started-with-github-pages/what-is-github-pages",
                    "https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages")
CADUCIDAD = """<script>try{(function(){
var s=localStorage,c=+s.getItem('diario.desde'),ahora=Date.now();
if(c&&ahora-c>%d){var v=JSON.parse(s.getItem('diario.visita')||'null');s.removeItem('diario.visita');s.removeItem('diario.desde');c=0;
if(v&&ahora-v.t<18e5)s.setItem('diario.visita',JSON.stringify(v));}
if(!c&&s.getItem('diario.visita')!==null)s.setItem('diario.desde',ahora);
var t=s.getItem('sala.tema');if(t)document.documentElement.dataset.theme=t;
var a=s.getItem('diario.letra');if(/^[234]$/.test(a))document.documentElement.dataset.letra=a;
if(/^android-app:\\/\\/io\\.github\\.diarioiaeducativa/.test(document.referrer))sessionStorage.setItem('diario.app','1');})();}catch(_){}</script>""" % (395 * 86400000)
def datos_noticia(titular, ruta, fecha, imagen=None, corregido=None):
    """Los datos estructurados de una pieza, para los buscadores (schema.org, ADR 0039): qué es, cuándo
    salió y quién la firma. La firma es la redacción, con su página, donde se cuenta cómo se hace. La
    fecha de modificación solo va en las piezas con nota de corrección (`corregido`, el día en que se corrigió)."""
    redaccion = {"@type": "Organization", "name": L["titulo"], "url": BASE + L["carpeta"] + "redaccion.html"}
    d = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": titular,
         "datePublished": hora_de_salida(publicacion(fecha)).isoformat(), "inLanguage": L["codigo"],
         "mainEntityOfPage": BASE + L["carpeta"] + ruta, "author": redaccion, "publisher": redaccion}
    if imagen:
        # Google no admite un dibujo vectorial como imagen de una noticia: si la pieza tiene su imagen de vista
        # previa en PNG (la del titular con su dibujo, ADR 0010), va esa; si no, el dibujo o la captura (ADR 0059)
        png = imagen_og(ruta, L["codigo"])
        d["image"] = [png if imagen.endswith(".svg") and "/og/piezas/" in png else imagen]
    if corregido:
        d["dateModified"] = corregido
    return d


def cabeza(titulo, prof, descripcion, ruta, portada=False, datos=None):
    codigo = L["codigo"]
    r = recursos(prof)
    # En la portada, quien llega sin haber elegido idioma va al de su navegador; lo elegido se recuerda.
    # Los robots de los buscadores no se redirigen: indexan cada edición en su dirección (ADR 0026).
    salto = ""
    if portada:
        destinos = ",".join(f"{c}:'{href_idioma(prof, ruta, c)}'" for c in IDIOMAS if c != codigo)
        if codigo == "es":
            cond = ("var g=localStorage.getItem('sala.idioma'),n=(navigator.language||'').slice(0,2).toLowerCase(),"
                    "bot=/bot|crawl|spider|slurp|inspection|lighthouse|preview|facebookexternalhit/i.test(navigator.userAgent),"
                    "d=g||(bot?null:n);")
        else:   # un enlace a otra edición se respeta: solo cambia si se eligió otro idioma
            cond = "var d=localStorage.getItem('sala.idioma');"
        salto = f"<script>try{{var D={{{destinos}}};{cond}if(d&&D[d]){{window.SALTO=1;location.replace(D[d]);}}}}catch(_){{}}</script>"
    alternas = "".join(f'<link rel="alternate" hreflang="{c}" href="{e(BASE + d["carpeta"] + ruta)}">\n'
                       for c, d in IDIOMAS.items() if ruta != "404.html")
    if ruta != "404.html":
        alternas += f'<link rel="alternate" hreflang="x-default" href="{e(BASE + ruta)}">\n'
    # Cada página dice cuál es su dirección, para que las que llegan con parámetros (?grupo=, ?nocontar=)
    # no cuenten como páginas distintas; cada idioma, la suya (ADR 0039)
    canonica = f'<link rel="canonical" href="{e(BASE + L["carpeta"] + ruta)}">\n' if ruta != "404.html" else ""
    if portada and codigo == "es" and ruta == "":   # el nombre del sitio, que Google toma de la portada de la raíz
        datos = {"@context": "https://schema.org", "@type": "WebSite", "name": L["titulo"], "url": BASE}
    ld = ('<script type="application/ld+json">' + json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
          + "</script>\n") if datos else ""
    return f"""<!doctype html>
<html lang="{codigo}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
{canonica}{alternas}{ld}<link rel="alternate" type="application/rss+xml" title="{e(L["titulo"])}" href="{prof}feed.xml">
<meta property="og:type" content="{"website" if portada else "article"}">
<meta property="og:site_name" content="{e(L["titulo"])}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:url" content="{e(BASE + L["carpeta"] + ruta)}">
<meta property="og:image" content="{e(imagen_og(ruta, codigo))}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:locale" content="{L["locale"]}">
<meta name="twitter:card" content="summary_large_image">
{CADUCIDAD}
<script>try{{if(localStorage.getItem('diario.columnas')==='una')document.documentElement.classList.add('una-columna');}}catch(_){{}}</script>
{salto}
{CONTADOR if ruta not in ("404.html", "sin-conexion.html") else ""}
<link rel="icon" href="{r}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{r}favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{r}apple-touch-icon.png">
<link rel="manifest" href="{prof}manifest.webmanifest">
<meta name="apple-mobile-web-app-title" content="{e(L["nombre_corto"])}">
<meta name="theme-color" content="#16181d">
<link rel="stylesheet" href="{r}fuentes.css?v={version_estatico("fuentes.css")}">
<link rel="stylesheet" href="{r}comun.css?v={version_estatico("comun.css")}">
<link rel="stylesheet" href="{r}{MAQUETA}.css?v={version_estatico(MAQUETA + ".css")}">
</head>
"""


def version_estatico(nombre):
    """Huella del contenido de una hoja de estilos: cambia la dirección cuando cambia la hoja, y el
    navegador no mezcla una página nueva con la hoja antigua que guardaba (GitHub Pages: 10 min)."""
    return hashlib.sha256((RAIZ / "estaticos" / nombre).read_bytes()).hexdigest()[:8]


def href_idioma(prof, ruta, destino):
    """La misma página en otro idioma."""
    if ruta == "404.html":   # solo hay una, en la raíz: las otras ediciones llevan a su portada
        return "/" + IDIOMAS[destino]["carpeta"]
    return f"{recursos(prof)}{IDIOMAS[destino]['carpeta']}{ruta}" or "./"


ICONO_COMENTARIOS = ('<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202'
                     'A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/></svg>')   # message-square (Lucide)
ICONO_IDIOMAS = ('<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/>'
                 '<path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/></svg>')   # languages (Lucide)


def selector_idioma(prof, ruta):
    """Un botón con el idioma en uso que despliega los cinco, cada uno en su lengua y con una marca en el
    actual. Cada opción lleva a la misma página en ese idioma: son enlaces, y los buscadores los siguen."""
    yo = L["codigo"]
    actual = ' aria-current="true"'
    items = "".join(
        f'<li><a href="{href_idioma(prof, ruta, c)}" lang="{c}" hreflang="{c}" data-idioma="{c}"'
        f'{actual if c == yo else ""}>{d["nombre"]}</a></li>' for c, d in IDIOMAS.items())
    rotulo = f'{L["idioma"]}: {L["nombre"]}'
    return (f'<div class="idiomas"><button type="button" class="idioma-boton" aria-expanded="false" aria-controls="menu-idiomas" '
            f'title="{rotulo}" aria-label="{rotulo}">{ICONO_IDIOMAS}<span class="idioma-cod" aria-hidden="true">{yo.upper()}</span></button>'
            f'<ul class="idioma-menu" id="menu-idiomas" hidden>{items}</ul></div>')


# Comentarios (ADR 0030): giscus guarda cada hilo en las Discussions del repositorio del sitio, sin
# servidor propio. El hilo es de la pieza, no de la página: el mismo en los cinco idiomas.
GISCUS = {"repo": "diarioiaeducativa/diarioiaeducativa.github.io", "repo-id": "R_kgDOVfWo0w",
          "category": "Comentarios", "category-id": "DIC_kwDOVfWo084DKlp3"}
GISCUS_IDIOMA = {"es": "es", "ca": "ca", "gl": "es", "eu": "eu", "en": "en"}   # giscus no tiene gallego


def boton_comentar():
    """El botón «Comentar», en la fila de «Compartir»: abre los comentarios justo debajo (ADR 0030)."""
    return (f'<button type="button" class="compartir comentarios-ver" aria-controls="comentarios" aria-expanded="false">'
            f'{ICONO_COMENTARIOS}<span>{L["comentarios_escribir"]}<span class="comentarios-n"></span></span></button>')


def comentarios(ruta):
    """El bloque de comentarios de una pieza. `ruta` es la de la pieza sin idioma (AAAA-MM-DD/id.html)."""
    datos = dict(GISCUS, mapping="specific", term=ruta.removesuffix(".html"), strict="1",
                 **{"reactions-enabled": "0", "emit-metadata": "0", "input-position": "top",
                    "lang": GISCUS_IDIOMA.get(L["codigo"], "en"), "loading": "lazy"})
    attrs = "".join(f's.setAttribute("data-{k}",{json.dumps(v)});' for k, v in datos.items())
    aviso = L["comentarios_aviso"].format(cuenta=enlace("https://github.com/signup", L["comentarios_cuenta"]))
    # Las fechas, con las mismas reglas que el resto del diario (no todos los navegadores saben euskera):
    # por cada mes, el patrón con el día ({d}) y, si no es de este año, con el año ({a})
    textos = json.dumps({"borrado": L["comentarios_borrado"],
                         "mes": [con_dia(fecha_corta(f"2000-{m:02d}-28", dia=False, anyo=False).replace("28", "{d}"), "{s}") for m in range(1, 13)],
                         "mes_anyo": [con_dia(fecha_con_anyo(f"2000-{m:02d}-28", dia=False).replace("28", "{d}").replace("2000", "{a}"), "{s}")
                                      for m in range(1, 13)],
                         "dias": L["dias"]}, ensure_ascii=False)
    # Lo ya comentado se lee de la copia que guarda el propio diario (comentarios/AAAA-MM-DD/id.json, ADR 0030),
    # sin conectarse con giscus ni con GitHub; giscus se carga solo al pulsar «Comentar», y entonces la copia se
    # oculta, porque giscus enseña el hilo entero
    # Va justo debajo de la fila de «Compartir», donde está su botón (boton_comentar): sin comentarios no ocupa
    # nada; con ellos, se ven ahí, y al pulsar «Comentar» se abre ahí mismo el aviso de la cuenta y giscus
    return f"""<section class="comentarios" id="comentarios" data-pagefind-ignore aria-labelledby="t-comentarios" hidden>
    <h2 id="t-comentarios">{L["comentarios"]}</h2>
    <ol class="comentarios-lista" hidden></ol>
    <p class="comentarios-aviso" hidden>{aviso}</p>
    <div class="comentarios-caja" hidden></div>
    <script>
    (function(){{
      var raiz=document.documentElement, sec=document.currentScript.parentNode, caja=sec.querySelector('.comentarios-caja'),
          aviso=sec.querySelector('.comentarios-aviso'), lista=sec.querySelector('.comentarios-lista'),
          boton=document.querySelector('.comentarios-ver'), T={textos};
      function tema(){{var t=raiz.dataset.theme; return (t? t==='dark' : matchMedia('(prefers-color-scheme: dark)').matches)?'transparent_dark':'light';}}
      function esc(s){{return String(s).replace(/[&<>"]/g,function(c){{return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c];}});}}
      function fecha(iso){{
        var d=new Date(iso), a=d.getFullYear(), p=(a===new Date().getFullYear()? T.mes : T.mes_anyo)[d.getMonth()];
        return p.replace('{{d}}',d.getDate()).replace('{{a}}',a).replace('{{s}}',T.dias[(d.getDay()+6)%7])+', '+('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2);
      }}
      function uno(c){{
        var autor=c.perfil? '<a href="'+esc(c.perfil)+'" target="_blank" rel="noopener nofollow">'+esc(c.autor)+'</a>' : esc(c.autor);
        var h='<li class="comentario'+(c.borrado?' borrado':'')+'"><p class="comentario-quien"><span class="comentario-autor">'+autor+'</span> · <time datetime="'+esc(c.fecha)+'">'+esc(fecha(c.fecha))+'</time></p>'+
              '<div class="comentario-texto">'+(c.borrado? '<p>'+esc(T.borrado)+'</p>' : c.html)+'</div>';
        if(c.respuestas&&c.respuestas.length) h+='<ol class="comentario-respuestas">'+c.respuestas.map(uno).join('')+'</ol>';
        return h+'</li>';
      }}
      // Primero el índice de las piezas con comentarios: sin ellos, no se pide el archivo de la pieza (daría un 404) y
      // solo queda el botón. Si falta el índice, se pide el archivo directamente, como antes
      var clave='{ruta.removesuffix(".html")}';
      function json(u){{return fetch(u,{{cache:'no-cache'}}).then(function(r){{return r.ok? r.json() : null;}});}}
      json('/comentarios/indice.json').then(function(ind){{
        return ind&&ind.piezas&&ind.piezas.indexOf(clave)<0? null : json('/comentarios/'+clave+'.json');
      }}).then(function(d){{
        if(!d||!d.comentarios||!d.comentarios.length||!caja.hidden) return;
        lista.innerHTML=d.comentarios.map(uno).join(''); lista.hidden=false; sec.hidden=false;
        if(boton) boton.querySelector('.comentarios-n').textContent=' ('+d.comentarios.length+')';
      }}).catch(function(){{}});
      if(boton) boton.addEventListener('click',function(){{
        if(!caja.hidden) return;
        boton.setAttribute('aria-expanded','true'); sec.hidden=false; lista.hidden=true; aviso.hidden=false; caja.hidden=false;
        var s=document.createElement('script'); s.src='https://giscus.app/client.js'; s.async=true; s.crossOrigin='anonymous';
        {attrs}s.setAttribute('data-theme',tema()); caja.appendChild(s);
        // Al cambiar el tema del diario, también el de los comentarios
        new MutationObserver(function(){{var f=document.querySelector('iframe.giscus-frame');
          if(f) f.contentWindow.postMessage({{giscus:{{setConfig:{{theme:tema()}}}}}},'https://giscus.app');}}).observe(raiz,{{attributes:true,attributeFilter:['data-theme']}});
      }});
    }})();
    </script>
  </section>"""


# Cada opción del menú del tamaño de la letra se escribe a su tamaño, para que se vea cuál es cada una (ADR 0113)
TAM_LETRA_MUESTRA = (0.95, 1.09, 1.24, 1.43)


def boton_letra():
    """El tamaño de la letra (ADR 0113): el botón «AA» despliega los cuatro tamaños, como el selector de idioma, y se
    elige cualquiera de un toque, también volver al normal. El rótulo del botón dice el que se está viendo; SCRIPT_TEMA
    lo cambia y lo recuerda en el dispositivo."""
    n = L["tam_letra_niveles"]
    rotulo = f'{L["tam_letra"]}: {n[0]}'
    actual = ' aria-current="true"'
    items = "".join(f'<li><button type="button" data-letra="{i + 1}" style="font-size:{m}rem"{actual if i == 0 else ""}>'
                    f'{t[:1].upper() + t[1:]}</button></li>' for i, (t, m) in enumerate(zip(n, TAM_LETRA_MUESTRA)))
    return (f'<div class="letras"><button type="button" class="letra" id="letra" aria-expanded="false" aria-controls="menu-letra" '
            f'data-rotulo="{L["tam_letra"]}" data-niveles="{"|".join(n)}" title="{rotulo}" aria-label="{rotulo}">'
            '<span class="aa" aria-hidden="true">A<b>A</b></span></button>'
            f'<ul class="idioma-menu letra-menu" id="menu-letra" hidden>{items}</ul></div>')


def boton_tema():
    return f'<button type="button" class="tema" id="tema" title="{L["tema"]}" aria-label="{L["tema"]}">{LUNA}{SOL}</button>'


SCRIPT_FILAS = """<script>
/* Que ninguna fila de piezas deje blancos (ADR 0041). En cada fila, cada pieza puede enseñar de su entradilla
   entre dos líneas y la entradilla entera; se busca la altura a la que pueden acabar todas (la de la pieza que
   antes se queda sin texto) y cada una enseña las líneas que caben hasta ahí. La entradilla entera está en el
   artículo. Se rehace al cambiar el ancho. En una sola columna (el móvil) no se toca nada. */
(function(){
  var SEL='.fila-destacadas,.mas-dia,.alt-b,.alt-a,.fila-seccion,.fila-breves-hu,.nb-grupos',ENT='.entradilla';
  /* Hasta dónde llega lo visible de una pieza: lo que oculta una entradilla recortada no cuenta (ADR 0045) */
  function fondo(el){var m=el.getBoundingClientRect().top,w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,r,i,rs,a,tope;
    while((n=w.nextNode())){if(!n.textContent.trim())continue;tope=Infinity;for(a=n.parentElement;a&&a!==el.parentElement;a=a.parentElement)if(getComputedStyle(a).overflow!=='visible')tope=Math.min(tope,a.getBoundingClientRect().bottom);
      r=document.createRange();r.selectNodeContents(n);rs=r.getClientRects();for(i=0;i<rs.length;i++)m=Math.max(m,Math.min(rs[i].bottom,tope));}
    el.querySelectorAll('figure').forEach(function(f){m=Math.max(m,f.getBoundingClientRect().bottom);});return m;}
  function suelta(e){e.style.display='block';e.style.webkitLineClamp='unset';e.style.lineClamp='none';e.style.overflow='visible';e.style.webkitBoxOrient='';}
  function recorta(e,l){e.style.display='-webkit-box';e.style.webkitBoxOrient='vertical';e.style.webkitLineClamp=l;e.style.lineClamp=l;e.style.overflow='hidden';}
  /* «La semana en vídeo» (ADR 0041): el vídeo, del alto de lo que lleva al lado, para que no quede un hueco debajo
     de él ni del texto; entre 15 y 24rem de ancho. Al cambiar el ancho del vídeo cambia el del texto, y con él su
     alto: unas pocas pasadas bastan para que se ajusten. En una columna, el ancho de siempre. */
  function semana(){
    document.querySelectorAll('.semana-franja').forEach(function(f){
      var v=f.querySelector('video'),t=f.querySelector('.texto'),l=f.querySelector('.semana-piezas');if(!v||!t)return;
      v.style.width='';if(l)l.classList.remove('dos-col');
      if(getComputedStyle(f).gridTemplateColumns.split(' ').length<2)return;
      var rem=parseFloat(getComputedStyle(document.documentElement).fontSize),i;
      function ajusta(tope){for(i=0;i<6;i++)v.style.width=Math.max(11*rem,Math.min(tope*rem,t.getBoundingClientRect().height*9/16))+'px';}
      ajusta(24);
      /* Con muchas piezas, el texto es más alto de lo que el vídeo puede llegar: la lista, en dos columnas, y el
         vídeo puede crecer hasta algo menos de la mitad del ancho */
      if(l&&t.getBoundingClientRect().height-v.getBoundingClientRect().height>40){l.classList.add('dos-col');ajusta(Math.min(32,f.getBoundingClientRect().width*0.42/rem));}
    });
  }
  /* Los breves y «Hace un año» (ADR 0041): el reparto de la fila se elige por lo que ocupa cada recuadro, no por
     cuántos breves hay. Se prueban repartos de 2/3–1/3 a 1/3–2/3 y se queda el que deja menos hueco, contando lo
     que «Hace un año» puede recortar de su entradilla (hasta dos líneas). Si aun así los breves se quedan cortos,
     se enseñan breves anteriores (con su fecha) hasta llenar, y abajo, en «Breves anteriores», no se repiten.
     Si los breves son más altos que «Hace un año» incluso en 2/3, se prueba a estrecharlo más (hasta 3,4 a 1), que
     así crece hacia abajo; van al final, para que solo se elijan cuando dejan claramente menos hueco. */
  var REPARTOS=[[2,1],[1.6,1],[1.3,1],[1,1],[1,1.3],[1,1.6],[1,2],[2.4,1],[2.8,1],[3.4,1]];
  function hueco(b,h){var bb=fondo(b),bh=fondo(h),es=h.querySelectorAll(ENT),e=es[es.length-1],red=0;
    if(e&&e.textContent.trim()){var lh=parseFloat(getComputedStyle(e).lineHeight)||24,n=Math.round(e.getBoundingClientRect().height/lh);red=Math.max(0,n-2)*lh;}
    return bb>bh?bb-bh:Math.max(0,bh-red-bb);}
  function breves(){
    document.querySelectorAll('.fila-breves-hu').forEach(function(g){
      var b=g.children[0],h=g.children[1],rs=[].slice.call(g.querySelectorAll('.breve-relleno')),bp=b&&b.querySelector('.bloque-piezas');
      g.style.gridTemplateColumns='';rs.forEach(function(r){r.hidden=true;});if(bp)bp.classList.remove('partidos');
      var il=h&&h.querySelector('.ilu');if(il){il.style.cssFloat='';il.style.width='';il.style.margin='';}
      document.querySelectorAll('.sec-breves:not(.breves-dia) [data-breve]').forEach(function(x){x.hidden=false;});
      if(!b||!h||getComputedStyle(g).gridTemplateColumns.split(' ').length<2)return;
      [b,h].forEach(function(c){c.querySelectorAll(ENT).forEach(suelta);});
      function mejor(){var m=null;REPARTOS.forEach(function(r){
        g.style.gridTemplateColumns='minmax(0,'+r[0]+'fr) minmax(0,'+r[1]+'fr)';
        if(bp){var vis=bp.querySelectorAll('.breve:not([hidden])').length;bp.style.setProperty('--n',b.getBoundingClientRect().width>560?Math.min(vis,2):1);}
        var x=hueco(b,h);if(!m||x<m.x-4)m={r:r,x:x,n:bp&&bp.style.getPropertyValue('--n')};});
        g.style.gridTemplateColumns='minmax(0,'+m.r[0]+'fr) minmax(0,'+m.r[1]+'fr)';if(bp&&m.n)bp.style.setProperty('--n',m.n);return m;}
      var m=mejor(),k=0;
      /* Si los breves siguen más altos que «Hace un año» incluso en su reparto más estrecho, el díptico deja de ir
         al lado del titular y ocupa todo el ancho del recuadro, que así crece hacia abajo; se queda solo si deja
         claramente menos hueco */
      if(il&&m.x>40&&fondo(b)>fondo(h)){var m0=m;il.style.cssFloat='none';il.style.width='100%';il.style.margin='0.3rem 0 0.6rem';m=mejor();
        if(!(m.x<m0.x-4)){il.style.cssFloat='';il.style.width='';il.style.margin='';m=mejor();}}
      /* Y si aún quedan más altos, es que sus dos columnas no se igualan: los breves enteros no caben repartidos a
         partes iguales. Entonces un breve puede seguir en la columna de al lado, como en un periódico (sin dejar la
         fecha sola al pie); se queda solo si deja claramente menos hueco */
      if(bp&&m.x>40&&fondo(b)>fondo(h)){var m1=m;bp.classList.add('partidos');m=mejor();
        if(!(m.x<m1.x-4)){bp.classList.remove('partidos');m=mejor();}}
      while(m.x>40&&k<rs.length&&fondo(b)<fondo(h)){rs[k].hidden=false;k++;m=mejor();}
      rs.slice(0,k).forEach(function(r){document.querySelectorAll('.sec-breves:not(.breves-dia) [data-breve="'+r.dataset.breve+'"]').forEach(function(x){x.hidden=true;});});
    });
  }
  function igualar(){
    semana();
    breves();
    document.querySelectorAll(SEL).forEach(function(g){
      var hijos=[].slice.call(g.children).filter(function(c){return c.offsetParent;});
      hijos.forEach(function(c){c.querySelectorAll(ENT).forEach(suelta);});
      if(hijos.length<2||getComputedStyle(g).gridTemplateColumns.split(' ').length<2)return;
      var filas={};hijos.forEach(function(c){var k=Math.round(c.getBoundingClientRect().top/8);(filas[k]=filas[k]||[]).push(c);});
      Object.keys(filas).forEach(function(k){var f=filas[k];if(f.length<2)return;
        var d=f.map(function(c){var es=c.querySelectorAll(ENT),e=es[es.length-1],b=fondo(c);
          if(!e||!e.textContent.trim())return {c:c,min:b,max:b};
          var lh=parseFloat(getComputedStyle(e).lineHeight)||24,n=Math.max(1,Math.round(e.getBoundingClientRect().height/lh));
          /* cada línea que se quita sube el final de la pieza una línea, haya lo que haya debajo (los enlaces) */
          return {c:c,e:e,lh:lh,n:n,b:b,min:b-(n-Math.min(2,n))*lh,max:b};});
        var meta=Math.min.apply(null,d.map(function(x){return x.max;})),suelo=Math.max.apply(null,d.map(function(x){return x.min;}));
        if(meta<suelo)meta=suelo;
        d.forEach(function(x){if(!x.e)return;var l=x.n-Math.ceil((x.b-meta-3)/x.lh);l=Math.max(Math.min(2,x.n),Math.min(x.n,l));if(l<x.n)recorta(x.e,l);});
      });
      /* En la disposición A, lo que quede lo absorbe el dibujo de la pieza grande: entre un tercio y algo más de
         la mitad de su ancho de alto */
      if(g.classList.contains('alt-a')){var gr=g.querySelector('.alt-grande'),li=g.querySelector('.alt-lista'),il=gr&&gr.querySelector('.ilu');
        if(il&&li){il.style.height='';il.style.aspectRatio='';var dif=fondo(li)-fondo(gr),h=il.getBoundingClientRect().height,w=il.getBoundingClientRect().width;
          var nh=Math.max(w/3.2,Math.min(w*0.6,h+dif));if(Math.abs(nh-h)>2){il.style.aspectRatio='auto';il.style.height=nh+'px';}
          /* Si el dibujo ya está en su tope y la lista sigue más larga, sus entradillas se recortan línea a línea
             (como mucho hasta dos), de la última pieza a la primera (ADR 0045) */
          var es=[].slice.call(li.querySelectorAll('.entradilla')).reverse(),q;
          for(q=0;q<es.length;q++){var e=es[q],lh=parseFloat(getComputedStyle(e).lineHeight)||24,n=Math.round(e.getBoundingClientRect().height/lh);
            while(n>2&&fondo(li)-fondo(gr)>lh/2){n--;recorta(e,n);}}}}
    });
  }
  var t;function luego(){clearTimeout(t);t=setTimeout(igualar,120);}
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(igualar);else window.addEventListener('load',igualar);
  window.addEventListener('load',igualar);window.addEventListener('resize',luego);
  document.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.filtro-grupo'))luego();});   /* la semana: al elegir un grupo cambian las filas */
  document.addEventListener('toggle',function(e){if(e.target.closest&&e.target.closest('.semana-franja'))luego();},true);   /* «Lo que aparece en pantalla» alarga el texto */
})();
/* El dibujo de una pieza, del reportaje o de «Hace un año» lleva a su artículo, como el titular (ADR 0045). Con Ctrl, Mayúsculas o la rueda, en otra
   pestaña. El teclado y el lector de pantalla entran por el titular, sin un enlace repetido. */
(function(){
  function destino(e){var f=e.target.closest&&e.target.closest('main.portada .ilu'),c=f&&f.closest('.pieza, .editorial');
    if(!c||f.querySelector('.ampliar'))return null;var a=c.querySelector('.titular a');return a&&a.href;}
  document.addEventListener('click',function(e){var h=destino(e);if(!h)return;
    if(e.ctrlKey||e.metaKey||e.shiftKey)window.open(h,'_blank');else location.href=h;});
  document.addEventListener('auxclick',function(e){var h=destino(e);if(h&&e.button===1)window.open(h,'_blank');});
})();
</script>"""


SCRIPT_TEMA = """<script>
(function(){
  var raiz=document.documentElement, sistema=matchMedia('(prefers-color-scheme: dark)');
  function oscuro(){return raiz.dataset.theme? raiz.dataset.theme==='dark' : sistema.matches;}
  function pinta(){raiz.dataset.theme = oscuro()?'dark':'light';}
  pinta();
  sistema.addEventListener('change',function(){try{if(!localStorage.getItem('sala.tema')){delete raiz.dataset.theme;pinta();}}catch(_){pinta();}});
  document.getElementById('tema').addEventListener('click',function(){
    var nuevo = oscuro()?'light':'dark'; raiz.dataset.theme=nuevo;
    try{ if((nuevo==='dark')===sistema.matches) localStorage.removeItem('sala.tema'); else localStorage.setItem('sala.tema',nuevo);}catch(_){}
  });
  // Tamaño de la letra (ADR 0113): un menú con los cuatro tamaños, como el de idiomas; 1 es el normal y no se guarda.
  // Al cambiarlo, la portada rehace sus filas (resize)
  (function(){
    var b=document.getElementById('letra'), m=document.getElementById('menu-letra'); if(!b||!m) return;
    var niveles=b.dataset.niveles.split('|');
    function marca(){var n=+(raiz.dataset.letra||1),r=b.dataset.rotulo+': '+niveles[n-1];b.title=r;b.setAttribute('aria-label',r);
      m.querySelectorAll('[data-letra]').forEach(function(o){if(+o.dataset.letra===n)o.setAttribute('aria-current','true');else o.removeAttribute('aria-current');});}
    function abre(si){m.hidden=!si; b.setAttribute('aria-expanded',si?'true':'false'); if(si){var o=m.querySelector('[aria-current]'); o&&o.focus();}}
    marca();
    b.addEventListener('click',function(){abre(m.hidden);});
    m.addEventListener('click',function(ev){
      var o=ev.target.closest('[data-letra]'); if(!o) return; ev.stopPropagation();
      var n=+o.dataset.letra;
      if(n>1) raiz.dataset.letra=n; else delete raiz.dataset.letra;
      try{ if(n>1) localStorage.setItem('diario.letra',n); else localStorage.removeItem('diario.letra');}catch(_){}
      marca(); abre(false); b.focus(); window.dispatchEvent(new Event('resize'));
    });
    document.addEventListener('click',function(ev){if(!m.hidden&&!m.contains(ev.target)&&!b.contains(ev.target))abre(false);});
    document.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&!m.hidden){abre(false);b.focus();}});
  })();
  // Columnas o una columna (ADR 0044): se recuerda en el dispositivo para todas las noticias
  var bc=document.querySelector('.columnas-boton');
  if(bc) bc.addEventListener('click',function(){
    var una=raiz.classList.toggle('una-columna');
    try{ if(una) localStorage.setItem('diario.columnas','una'); else localStorage.removeItem('diario.columnas');}catch(_){}
  });
  document.querySelectorAll('[data-idioma]').forEach(function(a){
    a.addEventListener('click',function(){try{localStorage.setItem('sala.idioma',a.dataset.idioma);}catch(_){}});
  });
  // El menú de idiomas (ADR 0026): se abre al pulsar el botón y se cierra al pulsar fuera o con Escape
  var bi=document.querySelector('.idioma-boton'), mi=document.getElementById('menu-idiomas');
  if(bi&&mi){
    function idiomas(abre){mi.hidden=!abre; bi.setAttribute('aria-expanded',abre?'true':'false'); if(abre){var a=mi.querySelector('[aria-current]')||mi.querySelector('a'); a&&a.focus();}}
    bi.addEventListener('click',function(){idiomas(mi.hidden);});   // sin parar el clic: así se cierra el menú de la letra
    document.addEventListener('click',function(ev){if(!mi.hidden&&!mi.contains(ev.target)&&!bi.contains(ev.target))idiomas(false);});
    document.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&!mi.hidden){idiomas(false);bi.focus();}});
  }
  // En el móvil las secciones se deslizan: la sección abierta, a la vista
  var lista=document.querySelector('.secciones-lista'), activa=lista&&lista.querySelector('[aria-current]');
  if(activa&&lista.scrollWidth>lista.clientWidth) lista.scrollLeft=activa.offsetLeft-(lista.clientWidth-activa.offsetWidth)/2;
  // Ampliar una captura o un dibujo: sobre la propia página, al mayor tamaño que quepa, con la X arriba a la derecha.
  // Atiende a toda la página, también a las imágenes que se ponen después (la portada del día en la hemeroteca).
  document.addEventListener('click',function(ev){
    var b=ev.target.closest&&ev.target.closest('button.ampliar'); if(!b) return;
    (function(){
      var img=b.querySelector('img'), dib=b.querySelector('svg'), v=document.createElement('div'), x=document.createElement('button'), g;
      v.className='visor'; v.setAttribute('role','dialog'); v.setAttribute('aria-modal','true');
      if(img){ g=img.cloneNode(); v.setAttribute('aria-label',img.alt);
        // Una imagen muy alta (la portada de un número) se abre a lo ancho y se baja dentro del visor
        if(img.getAttribute('height')/img.getAttribute('width')>1.4) v.classList.add('alta'); }
      else {   // un dibujo: en su marco, con los colores de su sección y tan grande como quepa
        var sec=b.closest('[class*="sec-"]'), c=sec&&[].find.call(sec.classList,function(k){return k.indexOf('sec-')===0;}), vb=dib.viewBox.baseVal;
        if(c) v.classList.add(c);
        g=document.createElement('div'); g.className='ilu'; g.append(dib.cloneNode(true)); v.setAttribute('aria-label',dib.getAttribute('aria-label')||'');
        g.style.width='min(100%, calc((100dvh - 6.2rem) * '+(vb&&vb.height?vb.width/vb.height:16/9)+' + 2rem))';
      }
      x.type='button'; x.className='cerrar'; x.setAttribute('aria-label',b.dataset.cerrar||'Cerrar'); x.title=x.getAttribute('aria-label');
      x.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>';
      g.removeAttribute('loading'); v.append(g,x); document.body.append(v); document.body.classList.add('con-visor'); x.focus();
      // La imagen crece desde donde está en la página y vuelve a su sitio al cerrar; sin movimiento
      // si el sistema pide reducirlo
      var origen=img||b.closest('.ilu')||b, cerrando=false;
      var suave=g.animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches;
      function zoom(abre){
        var a=origen.getBoundingClientRect(), z=g.getBoundingClientRect(), op={duration:300,easing:'cubic-bezier(.2,.8,.2,1)',fill:'both'};
        var pag='translate('+(a.left-z.left)+'px,'+(a.top-z.top)+'px) scale('+(a.width/z.width)+','+(a.height/z.height)+')';
        var k=[{transform:pag},{transform:'none'}], f=[{backgroundColor:'rgba(10,12,16,0)'},{backgroundColor:'rgba(10,12,16,0.88)'}], o=[{opacity:0},{opacity:1}];
        if(!abre){k.reverse();f.reverse();o.reverse();}
        g.style.transformOrigin='0 0'; v.animate(f,op); x.animate(o,op); return g.animate(k,op);
      }
      if(suave) zoom(true);
      function quitar(){v.remove();document.body.classList.remove('con-visor');document.removeEventListener('keydown',tecla);b.focus();}
      function fuera(){if(cerrando)return; cerrando=true; if(suave) zoom(false).onfinish=quitar; else quitar();}
      // El visor es modal: con el tabulador, el foco se queda en su único control, la X
      function tecla(ev){if(ev.key==='Escape')fuera(); else if(ev.key==='Tab'){ev.preventDefault();x.focus();}}
      v.addEventListener('click',function(ev){if(!g.contains(ev.target))fuera();});
      document.addEventListener('keydown',tecla);
    })();
  });
  // El menú de secciones, en el móvil, se desliza (ADR 0072): en el borde por el que quedan secciones ocultas, un
  // degradado con una flecha que, al tocarla, lo avanza; al llegar al final, desaparece. Y se abre desplazado hasta
  // la sección en la que se está, para que se vea. En el ordenador cabe entero y no sale nada.
  (function(){
    var nav=document.querySelector('.secciones'),l=nav&&nav.querySelector('.secciones-lista');if(!l)return;
    var F={izq:'<path d="m15 18-6-6 6-6"/>',der:'<path d="m9 18 6-6-6-6"/>'},b={};
    ['izq','der'].forEach(function(k){var x=document.createElement('button');x.type='button';x.className='desliza desliza-'+k;
      x.tabIndex=-1;x.setAttribute('aria-hidden','true');x.hidden=true;
      x.innerHTML='<svg class="ico" viewBox="0 0 24 24">'+F[k]+'</svg>';
      x.addEventListener('click',function(){l.scrollBy({left:(k==='der'?1:-1)*l.clientWidth*0.7,behavior:'smooth'});});
      nav.appendChild(x);b[k]=x;});
    function pon(){var sobra=l.scrollWidth-l.clientWidth;
      ['izq','der'].forEach(function(k){b[k].style.top=l.offsetTop+'px';b[k].style.height=(l.clientHeight-parseFloat(getComputedStyle(l).paddingBottom))+'px';});
      b.izq.hidden=!(sobra>2&&l.scrollLeft>4);b.der.hidden=!(sobra>2&&l.scrollLeft<sobra-4);}
    var ac=l.querySelector('[aria-current]');
    if(ac&&l.scrollWidth>l.clientWidth+2){var r=ac.offsetLeft+ac.offsetWidth-l.clientWidth*0.8;if(r>0)l.scrollLeft=Math.min(r+l.clientWidth*0.3,l.scrollWidth-l.clientWidth);}
    l.addEventListener('scroll',pon,{passive:true});window.addEventListener('resize',pon);
    if(document.fonts&&document.fonts.ready)document.fonts.ready.then(pon);pon();
  })();
  // Instalar como app (ADR 0013): el enlace del pie sale solo donde el navegador deja instalar con un
  // toque (Chrome, Edge); en iPhone y iPad, cómo añadirlo a la pantalla de inicio. Instalada, nada.
  var inst=document.querySelector('.instalar-app'), ios=document.querySelector('.instalar-ios'), pide=null;
  var instalada=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
  if(inst&&!instalada){
    addEventListener('beforeinstallprompt',function(ev){ev.preventDefault();pide=ev;inst.hidden=false;});
    inst.querySelector('button').addEventListener('click',function(){
      if(!pide)return; pide.prompt(); pide.userChoice.then(function(){pide=null;inst.hidden=true;},function(){});
    });
    addEventListener('appinstalled',function(){inst.hidden=true;});
    if(ios&&(/iP(hone|ad|od)/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1))) ios.hidden=false;
  }
  // Lectura sin conexión (ADR 0042): el service worker guarda lo que se abre y el último número. Solo en
  // el propio diario, no dentro del marco de otra web.
  // La primera vez, la página se ha cargado sin él: le pasa lo cargado para que lo guarde con el último número.
  if('serviceWorker' in navigator&&window.top===window){
    var sinControl=!navigator.serviceWorker.controller;
    navigator.serviceWorker.register('/sw.js').then(function(){return navigator.serviceWorker.ready;}).then(function(r){
      if(!sinControl||!r.active)return;
      var u=[location.href].concat(performance.getEntriesByType('resource').map(function(x){return x.name;})
        .filter(function(n){return n.indexOf(location.origin+'/')===0;}));
      r.active.postMessage({guardar:u});
    }).catch(function(){});
  }
  // Los avisos del número (ADR 0043) son de la app de Android: el enlace sale solo dentro de ella, que se
  // reconoce porque la abre con su nombre como referencia. En la sesión, no para siempre: la app comparte
  // la memoria del sitio con Chrome, y en Chrome el enlace no haría nada.
  // La marca la pone CADUCIDAD, el primer script de la cabecera, antes de que la portada salte de idioma.
  var av=document.querySelector('.avisos-app');
  if(av){try{if(sessionStorage.getItem('diario.app'))av.hidden=false;}catch(_){}}
  if(av)av.addEventListener('click',function(){try{localStorage.setItem('diario.oferta-avisos','1');}catch(_){}});   // ADR 0095
  // «Para tu web» (ADR 0032): el botón despliega sus opciones y se cierra al pulsar fuera o con Escape
  var bl=document.querySelector('.llevar-boton'), ml=document.getElementById('menu-llevar');
  function cerrarLlevar(){ if(ml&&!ml.hidden){ml.hidden=true; bl.setAttribute('aria-expanded','false');} }
  if(bl&&ml){
    bl.addEventListener('click',function(ev){ev.stopPropagation(); var abre=ml.hidden; ml.hidden=!abre; bl.setAttribute('aria-expanded',abre?'true':'false'); if(abre) ml.querySelector('.llevar-op').focus();});
    document.addEventListener('click',function(ev){if(!ml.hidden&&!ml.contains(ev.target)&&!bl.contains(ev.target))cerrarLlevar();});
    document.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&!ml.hidden){cerrarLlevar();bl.focus();}});
  }
  // Copiar sin pedir nada a mano: el portapapeles del navegador o, si no lo deja (sin HTTPS), un campo
  // oculto. La pieza entera se copia con formato, para el editor de un blog, y como código, para un bloque HTML.
  // Lo copiado se dice también a quien no ve el botón: una región viva, fuera de la vista (ADR 0059)
  function anuncia(t){
    var v=document.getElementById('aviso-lector');
    if(!v){v=document.createElement('p'); v.id='aviso-lector'; v.className='solo-lector'; v.setAttribute('role','status'); document.body.appendChild(v);}
    v.textContent=''; setTimeout(function(){v.textContent=t;},60);
  }
  function copiar(texto, html){
    if(navigator.clipboard&&window.isSecureContext){
      if(html&&window.ClipboardItem&&navigator.clipboard.write)
        return navigator.clipboard.write([new ClipboardItem({'text/html':new Blob([html],{type:'text/html'}),'text/plain':new Blob([texto],{type:'text/plain'})})])
          .catch(function(){return navigator.clipboard.writeText(texto);});
      return navigator.clipboard.writeText(texto);
    }
    return new Promise(function(ok,mal){
      var t=document.createElement('textarea'); t.value=texto; t.setAttribute('readonly',''); t.style.position='fixed'; t.style.top='0'; t.style.opacity='0';
      document.body.append(t); t.select(); try{document.execCommand('copy')?ok():mal();}catch(x){mal(x);} t.remove();
    });
  }
  document.querySelectorAll('[data-copiar],[data-plantilla],[data-desde]').forEach(function(b){
    b.addEventListener('click',function(){
      var texto=b.dataset.copiar, html=null, r=b.querySelector('span'), antes=r.textContent;
      if(b.dataset.plantilla){html=document.getElementById(b.dataset.plantilla).innerHTML.trim(); texto=html;}
      if(b.dataset.desde) texto=document.getElementById(b.dataset.desde).value;
      copiar(texto,html).then(function(){
        r.textContent=b.dataset.hecho; b.classList.add('hecho'); anuncia(b.dataset.hecho);
        setTimeout(function(){r.textContent=antes; b.classList.remove('hecho'); if(b.closest('.llevar-menu')) cerrarLlevar();},1600);
      },function(){});
    });
  });
  // Compartir: el menú del dispositivo; si no lo hay, se copia el enlace
  // Imprimir (ADR 0054): el diálogo del navegador, con la maqueta de papel; antes, todas las imágenes cargadas
  function imprimir(){
    var im=[].slice.call(document.querySelectorAll('img[loading="lazy"]'));
    im.forEach(function(i){i.loading='eager';});
    Promise.all(im.map(function(i){return i.complete?0:new Promise(function(r){i.onload=i.onerror=r;});})).then(function(){print();});
  }
  document.querySelectorAll('button.imprimir').forEach(function(b){b.addEventListener('click',imprimir);});
  if(new URLSearchParams(location.search).get('imprimir')==='1'&&document.body.classList.contains('pag-papel'))
    addEventListener('load',function(){(document.fonts?document.fonts.ready:Promise.resolve()).then(imprimir);});
  document.querySelectorAll('.compartir:not(.copiar):not(.llevar-boton):not(.imprimir):not(.comentarios-ver):not(.abre-compartir)').forEach(function(b){
    b.addEventListener('click',function(){
      var url=b.dataset.url||location.href, datos={title:b.dataset.titulo||document.title,url:url}, r=b.querySelector('span');
      if(navigator.share){navigator.share(datos).catch(function(){});return;}
      if(navigator.clipboard){navigator.clipboard.writeText(url).then(function(){
        var antes=r.textContent; r.textContent=b.dataset.copiado; b.classList.add('hecho'); b.disabled=true; anuncia(b.dataset.copiado);
        setTimeout(function(){r.textContent=antes;b.classList.remove('hecho');b.disabled=false;},1800);
      });}
    });
  });
})();
</script>"""


DIAS_PIE = 7            # el pie lista los últimos días; el resto, en la hemeroteca


def url_vcer():
    """La página de la mención VCER, con el título y la dirección del diario en el idioma de la página."""
    r, p, f = VCER
    q = urllib.parse.urlencode({"r": r, "p": p, "f": f, "t": L["titulo"], "u": BASE + L["carpeta"]}, quote_via=urllib.parse.quote)
    return "https://vibe-coding-educativo.github.io/vibe-responsable/vcer/?" + q


def pie(prof, eds, actual):
    """El pie, como el de un periódico (09-11-2026): tres columnas iguales, cada una con su título y su lista
    (los grupos, el archivo y el diario, con los créditos en letra pequeña bajo sus enlaces, para que las tres
    columnas tengan una altura parecida). El número que se está viendo se marca con una franja de color y
    «(este número)», no con negrita."""
    archivo = "".join(
        (f'<li class="pie-actual"><a href="{prof}{d["fecha"]}/" aria-current="page">{mayus(fecha_larga(publicacion(d["fecha"])))}</a>'
         f' <span class="pie-este">({L["este_numero"]})</span></li>') if d["fecha"] == actual else
        f'<li><a href="{prof}{d["fecha"]}/">{mayus(fecha_larga(publicacion(d["fecha"])))}</a></li>'
        for d in list(reversed(eds))[:DIAS_PIE])
    mirar = (f'<li><a href="{prof}semana/{semana_de(eds[-1]["fecha"])}/">{L["semana_actual"]}</a></li>'
             f'<li><a href="{prof}archivo.html">{L["todos_numeros"]}</a></li>'
             f'<li><a href="{prof}hace-un-ano.html">{L["secciones"]["hace-un-ano"]}</a></li>'
             f'<li><a href="{prof}opinion.html">{L["secciones"]["opinion"]}</a></li>')
    grupos = "".join(f'<li>{enlace("https://t.me/" + a, n)}: <span class="pie-grupo-desc">{L["grupos_desc"][k]}</span></li>'
                     for k, (n, a) in GRUPOS.items())
    trad = f'<p>{L["traduccion"]}</p>' if L["traduccion"] else ""
    return f"""<footer class="pie">
  <div class="pie-unete">
    <h2>{L["unete"]}</h2>
    <p>{L["unete_txt"]}</p>
    <ul class="pie-grupos">{grupos}</ul>
    {pie_comunidades(prof)}
  </div>
  <nav class="pie-archivo" aria-label="{L["archivo"]}">
    <h2>{L["pie_archivo"]}</h2>
    <ul class="pie-lista">{archivo}</ul>
    <ul class="pie-lista pie-mirar">{mirar}</ul>
  </nav>
  <nav class="pie-diario" aria-label="{L["pie_diario"]}">
    <h2>{L["pie_diario"]}</h2>
    <ul class="pie-lista">
      <li><a href="{prof}redaccion.html">{L["quees"]}</a></li>
      <li><a href="{prof}{doc_href("normas.html")}">{L["normas_pie"]}</a></li>
      <li><a href="{prof}contacto.html">{L["contacto"]["titulo"]}</a></li>
      <li><a href="{prof}privacidad.html">{L["privacidad"]["titulo"]}</a></li>
      <li><a href="{prof}videos.html">{L["videos"]}</a></li>
      <li>{enlace(INSTAGRAM, L["instagram"])}</li>
      <li><a href="{prof}para-tu-web.html">{L["ptw_titulo"]}</a></li>
      <li><a href="{prof}feed.xml">{L["rss"]}</a></li>
      <li class="instalar-app" hidden><button type="button" class="instalar" title="{e(L["instalar_titulo"])}">{L["instalar"]}</button></li>
      <li class="avisos-app" hidden><a href="intent://avisos?idioma={L["codigo"]}#Intent;scheme=diarioia;package=io.github.diarioiaeducativa;end" title="{e(L["avisos_app_titulo"])}">{L["avisos_app"]}</a></li>
    </ul>
    <p class="instalar-ios" hidden>{L["instalar_ios"]}</p>
    <div class="pie-creditos">
    <p>{L["redactado"]}</p>
    {trad}
    <p>© {datetime.date.fromisoformat(eds[-1]["fecha"]).year} {enlace(WEB_JUANJO_PIE, "Juan José de Haro")} {L["y"]} {enlace(WEB_RAUL, "Raül Torres")}. {L["licencia"]} {enlace("https://creativecommons.org/licenses/by-sa/4.0/" + L["deed"], "CC BY-SA 4.0")}.</p>
    <p>{L["letra"]} {enlace("https://github.com/productiontype/Newsreader", "Newsreader")} (Production Type, <a href="{prof}{"../" if L["carpeta"] else ""}fuentes/OFL.txt">OFL</a>). {L["iconos"]} {enlace("https://lucide.dev", "Lucide")} (<a href="{prof}{"../" if L["carpeta"] else ""}LICENSE-LUCIDE.txt">ISC</a>).</p>
    <p>{enlace(url_vcer(), L["vcer"])}.</p>
    </div>
  </nav>
</footer>"""


FLECHA_ANT = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m12 8-4 4 4 4"/><path d="M16 12H8"/></svg>'   # circle-arrow-left
FLECHA_SIG = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m12 16 4-4-4-4"/><path d="M8 12h8"/></svg>'   # circle-arrow-right


def barra_secciones(prof, activa, ant="", sig="", dia=None):
    """La barra de secciones bajo la mancheta, como en un periódico; «La redacción» cierra la barra, también en el móvil.
    El número anterior (`ant`) y el siguiente (`sig`), en la portada y en la página de cada número, van como flechas
    delante de «Portada», como los botones de atrás y adelante del navegador, sin una línea propia (ADR 0045).
    En las páginas de un número anterior (`dia`: su portada y sus piezas), el menú empieza por ese número, que lleva a
    su portada, entre las flechas, y «Hoy», a la del número de hoy, en lugar de «Portada», que no dice de qué día
    es (Juanjo, 13-11-2026)."""
    marca = ' aria-current="page"'
    flecha_ant = f'<a class="dia-ant" href="{ant}" title="{L["dia_ant"]}" aria-label="{L["dia_ant"]}">{FLECHA_ANT}</a>' if ant else ""
    flecha_sig = f'<a class="dia-sig" href="{sig}" title="{L["dia_sig"]}" aria-label="{L["dia_sig"]}">{FLECHA_SIG}</a>' if sig else ""
    if dia:
        rotulo = f'{L["num"]}&nbsp;{dia["numero"]}' if dia.get("numero") else fecha_corta(publicacion(dia["fecha"]))
        enlaces = [flecha_ant, f'<a class="este-numero" href="{prof}{dia["fecha"]}/" title="{e(L["este_numero"])}"'
                               f'{marca if activa == "dia" else ""}>{rotulo}</a>', flecha_sig,
                   f'<a href="{prof or "./"}" title="{e(L["hoy_titulo"])}">{L["hoy"]}</a>']
    else:
        enlaces = [flecha_ant, flecha_sig, f'<a href="{prof or "./"}"{marca if activa == "portada" else ""}>{L["portada"]}</a>']
    enlaces = [x for x in enlaces if x]
    enlaces += [f'<a class="sec-{c}" href="{prof}{c}.html"{marca if c == activa else ""}>{L["secciones"][c]}</a>' for c in ORDEN_SECCIONES]
    enlaces.append(f'<a class="sec-reportaje" href="{prof}reportajes.html"{marca if activa == "reportajes" else ""}>{L["reportajes"]}</a>')
    enlaces.append(f'<a class="sec-vineta" href="{prof}vineta.html"{marca if activa == "vineta" else ""}>{L["vineta"]}</a>')
    quees = f'<a class="quees" href="{prof}redaccion.html"{marca if activa == "redaccion" else ""}>{L["quees"]}</a>'
    return f'<nav class="secciones" aria-label="{L["secciones_nav"]}"><div class="secciones-lista">{"".join(enlaces)}{quees}</div></nav>'


# Tiza y Algoritmo en las orejas de la cabecera (ADR 0049), con las formas de la viñeta (vineta.py) y sus
# mismas clases de color, para que sigan el tema. Tiza, con los brazos caídos; Algoritmo, con los dos en alto.
TIZA_OREJA = (
    '<path class="t" d="M-9 314 L-11 332 L-19 332 M9 314 L11 332 L19 332"/>'
    '<path class="tz" d="M-21 304 L-21 194 Q-21 184 -13 186 L-6 182 L2 187 L9 183 L17 188 Q21 188 21 196 L21 304 Q21 314 11 314 L-11 314 Q-21 314 -21 304 Z"/>'
    '<path class="cara veta" d="M-15 278 L-15 302 M14 266 L14 280"/>'
    '<circle class="ft polvo" cx="-14" cy="174" r="1.4"/><circle class="ft polvo" cx="4" cy="169" r="1.1"/><circle class="ft polvo" cx="15" cy="176" r="1.3"/>'
    '<g transform="translate(2 216)"><circle class="fcara" cx="-9" cy="0" r="2.6"/><circle class="fcara" cx="9" cy="0" r="2.6"/><path class="cara" d="M-8 12 Q0 21 8 12"/></g>'
    '<path class="t" d="M-21 252 Q-31 272 -29 290 M21 252 Q31 272 29 290"/>')
ALGORITMO_OREJA = (
    '<path class="a discontinuo" d="M-18 314 L18 314 M-10 323 L10 323"/>'
    '<rect class="fz" x="-28" y="216" width="56" height="86" rx="7"/>'
    '<g transform="translate(2 244)"><circle class="ojo" cx="-9" cy="0" r="7"/><circle class="ojo" cx="9" cy="0" r="7"/>'
    '<circle class="fpupila" cx="-9" cy="0" r="3"/><circle class="fpupila" cx="9" cy="0" r="3"/><path class="sp" d="M-8 13 Q0 22 8 13"/></g>'
    '<path class="a" d="M-28 264 L-44 234 M28 264 L44 234"/>')


def orejas(prof, con_gorro=False, llufa=False):
    """Los dos personajes a los lados de la cabecera, de pie sobre el filete doble: Tiza a la izquierda y
    Algoritmo a la derecha, como en la viñeta (ADR 0022). Cada uno dice su nombre al pasar por encima y lleva
    a «La viñeta», donde salen cada día. En las vacaciones de Navidad, con gorro (vineta.navidad)."""
    def una(lado, nombre, caja, dibujo):
        x, y, w, h = caja
        return (f'<a class="oreja oreja-{lado}" href="{prof}vineta.html" title="{nombre}" aria-label="{nombre}: {L["vineta"]}">'
                f'<svg viewBox="{x} {y} {w} {h}" width="{w}" height="{h}" aria-hidden="true" focusable="false">{dibujo}</svg></a>')
    tiza, algo = TIZA_OREJA, ALGORITMO_OREJA
    if con_gorro:   # el SVG deja ver lo que sale por arriba (overflow: visible), así que la caja no cambia
        tiza += vineta.gorro(1, 190, 52, -8, "var(--k)")
        algo += vineta.gorro(0, 223, 64, -8, "var(--k)")
    if llufa:   # el 28 de diciembre, Algoritmo lleva la llufa colgada en la espalda (ADR 0118)
        algo = fiestas.LLUFA + algo
    return (f'<div class="orejas">{una("izq", L["nombre_tiza"], (-36, 162, 72, 172), tiza)}'
            f'{una("der", L["nombre_algoritmo"], (-50, 162, 100, 172), algo)}</div>')


def cabecera(prof, ruta, fecha, cuenta, es_portada, h1=True, activa=None, ant="", sig="", dia=None, papel=""):
    """`cuenta` es el número de la edición, rodeado a mano con el bolígrafo rojo, como en un periódico.
    Con h1="dia" (la página de un número de la hemeroteca), la mancheta es el h1 de la página, con el
    enlace a la portada y la fecha solo para el lector de pantalla: se ve igual que con un <p>."""
    etiqueta = "h1" if h1 else "p"
    nombre = L["titulo"] if h1 is True else f'<a href="{prof or "./"}">{L["titulo"]}</a>'
    sale = publicacion(fecha)
    if h1 == "dia":
        nombre += f'<span class="solo-lector">, {fecha_larga(sale)}</span>'
    cuando = f'<time datetime="{sale}">{mayus(fecha_larga(sale))}</time>'
    numero = (f'<span class="edicion-num"><span class="anyo">{(anyo_edicion(sale) + ". " + L["anyo"]) if L["codigo"] == "eu" else (L["anyo"] + " " + anyo_edicion(sale))}</span>'
              f'<span class="numero"><span class="solo-lector">{L["numero_largo"]} </span><span aria-hidden="true">{L["num"]}&nbsp;</span><b>{cuenta}</b></span></span>')
    navidad = vineta.navidad(sale)
    return f"""<a class="saltar" href="#contenido">{L["saltar"]}</a>
<header class="cabecera{' navidad' if navidad else ''}">
  {fiestas.espumillon() if navidad else ""}
  <div class="cabecera-fila">
    <span class="cuando">{cuando}</span>
    {numero if cuenta else '<span></span>'}
    <div class="controles">{f'<a class="ico-papel" href="{papel}" title="{L["papel"]}" aria-label="{L["papel"]}">{IMPRESORA}</a>' if papel else ""}<a class="ico-video" href="{prof}videos.html" title="{L["videos"]}" aria-label="{L["videos"]}">{PLAY}</a><a class="lupa" href="{prof}buscar.html" title="{L["buscar_etiqueta"]}" aria-label="{L["buscar_etiqueta"]}">{LUPA}<span class="lupa-rotulo">{L["buscar"]}</span></a>{selector_idioma(prof, ruta)}{boton_letra()}{boton_tema()}</div>
  </div>
  <{etiqueta} class="mancheta">{nombre}</{etiqueta}>
  <p class="lema">{L["lema"]}</p>
  {orejas(prof, navidad, fiestas.inocentes(sale))}{fiestas.nieve("cabecera") if fiestas.nieva(sale) else ""}
  {barra_secciones(prof, activa, ant, sig, dia if dia and dia.get("fecha") != ULTIMA else None)}
</header>"""


def href(prof, p):
    return f'{prof}{p["fecha"]}/{e(p["id"])}.html'


def origen(p):
    n, a = GRUPOS.get(p.get("grupo"), ("", ""))
    u = url_mensaje(p.get("mensaje"))
    if p.get("seccion") == "biblioteca" and u:
        return f'<p class="origen" data-pagefind-ignore>{enlace(u, L["en_biblioteca"])}</p>'
    # Los enlaces no son texto de la pieza: el buscador no los lee, o salen en los fragmentos (ADR 0062)
    if p.get("recursos"):   # un artículo del repositorio: no nace de una conversación
        return f'<p class="origen" data-pagefind-ignore>{enlace(REPOSITORIO, L["en_repositorio"])}</p>'
    bib = url_mensaje(p.get("biblioteca"))   # una noticia sobre un documento que luego entró en la Biblioteca
    if u and bib:
        return f'<p class="origen" data-pagefind-ignore>{enlace(u, L["leer_conv"] + " " + n)} · {enlace(bib, L["en_biblioteca"])}</p>'
    if bib and p.get("reportaje"):   # un reportaje especial sobre un documento de la Biblioteca (ADR 0110)
        return f'<p class="origen" data-pagefind-ignore>{enlace(bib, L["en_biblioteca"])}</p>'
    if u:
        return f'<p class="origen" data-pagefind-ignore>{enlace(u, L["leer_conv"] + " " + n)}</p>'
    return f'<p class="origen" data-pagefind-ignore>{L["tema_en"]} {enlace("https://t.me/" + a, n)}</p>' if n else ""


def fecha_rotulo(p):
    """La fecha que se ve junto a la sección: la del número; en «Hace un año», la de entonces con su año
    («7 de noviembre de 2025»), para que se vea de un golpe que es antiguo (ADR 0040)."""
    if p.get("seccion") in SECCIONES_FUERA and p.get("fecha_original"):
        return fecha_con_anyo(p["fecha_original"])
    return fecha_corta(publicacion(p["fecha"]))


def boton_columnas():
    """Columnas o una columna (ADR 0044): solo en el ordenador (diario.css lo esconde en lo demás); el rótulo
    que se ve depende de la clase de <html>, que pone la cabeza antes de pintar, y lo recuerda SCRIPT_TEMA."""
    return (f'<button type="button" class="columnas-boton" data-pagefind-ignore>'
            f'<span class="a-una" title="{e(L["una_columna_t"])}">{UNA_COLUMNA}{e(L["una_columna"])}</span>'
            f'<span class="a-columnas" title="{e(L["columnas_t"])}">{COLUMNAS}{e(L["columnas"])}</span></button>')


def _ico(formas):
    return f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{formas}</svg>'


ALTAVOZ = _ico('<path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z"/>'
               '<path d="M16 9a5 5 0 0 1 0 6"/><path d="M19.364 18.364a9 9 0 0 0 0-12.728"/>')   # volume-2
PAUSA = _ico('<rect x="14" y="3" width="5" height="18" rx="1"/><rect x="5" y="3" width="5" height="18" rx="1"/>')   # pause
SEGUIR = _ico('<path d="M5 5a2 2 0 0 1 3.008-1.728l11.997 6.998a2 2 0 0 1 .003 3.458l-12 7A2 2 0 0 1 5 19z"/>')   # play
PARAR = _ico('<rect width="18" height="18" x="3" y="3" rx="2"/>')   # square
VELOCIDAD = _ico('<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>')   # gauge
VELOCIDADES = (0.75, 1, 1.25, 1.5, 2)


def boton_velocidad():
    """La velocidad de la lectura en voz alta: un botón con la actual que abre encima las demás; se recuerda en
    el dispositivo (diario.velocidad)."""
    def cifra(v):
        t = f"{v:g}"
        return (t if L["codigo"] == "en" else t.replace(".", ",")) + "×"
    opciones = "".join(f'<button type="button" role="menuitemradio" aria-checked="{"true" if v == 1 else "false"}" data-vel="{v:g}">{cifra(v)}</button>'
                       for v in VELOCIDADES)
    return (f'<span class="lector-vel-caja"><button type="button" class="lector-vel" aria-haspopup="menu" aria-expanded="false" '
            f'aria-controls="lector-vel-menu" title="{e(L["velocidad_t"])}">{VELOCIDAD}<span class="e-rotulo">{cifra(1)}</span></button>'
            f'<span class="lector-vel-menu" id="lector-vel-menu" role="menu" aria-label="{e(L["velocidad_t"])}" hidden>{opciones}</span></span>')


def boton_escuchar():
    """Lectura en voz alta: la hace la voz del propio dispositivo (Web Speech API), sin audios guardados ni
    servidor. El botón nace oculto y SCRIPT_LECTOR lo enseña solo si hay una voz del idioma que funcione dentro
    del dispositivo. Mientras lee, una barra fija abajo deja pausar y parar sin volver arriba."""
    return (f'<button type="button" class="escuchar-boton" title="{e(L["escuchar_t"])}" hidden data-pagefind-ignore '
            f'data-escuchar="{e(L["escuchar"])}" data-pausa="{e(L["pausa"])}" data-seguir="{e(L["seguir"])}">'
            f'<span class="e-escuchar">{ALTAVOZ}</span><span class="e-pausa">{PAUSA}</span><span class="e-seguir">{SEGUIR}</span>'
            f'<span class="e-rotulo">{e(L["escuchar"])}</span></button>'
            f'<span class="lector-barra" role="group" aria-label="{e(L["lector"])}" data-estados="{e(L["lector_estados"])}" hidden data-pagefind-ignore>'
            f'<button type="button" class="lector-pausa" data-pausa="{e(L["pausa"])}" data-seguir="{e(L["seguir"])}">'
            f'<span class="e-pausa">{PAUSA}</span><span class="e-seguir">{SEGUIR}</span><span class="e-rotulo">{e(L["pausa"])}</span></button>'
            f'{boton_velocidad()}<button type="button" class="lector-parar">{PARAR}<span>{e(L["parar"])}</span></button></span>')


SCRIPT_LECTOR = """<script>
(function(){
  // Lectura en voz alta con la voz del dispositivo. Solo voces locales (localService): las de red, como las
  // «Google …» de Chrome o las «Online» de Edge, mandarían el texto y la conexión de quien escucha a un tercero.
  // Firefox no tiene voces de red, pero marca como no locales las de speech-dispatcher en Linux: allí valen todas.
  var b=document.querySelector('.escuchar-boton'), barra=document.querySelector('.lector-barra');
  if(!b||!barra||!('speechSynthesis' in window)||!window.SpeechSynthesisUtterance) return;
  var ss=window.speechSynthesis, idioma=(document.documentElement.lang||'es').toLowerCase().split('-')[0];
  var firefox=/Firefox\\//.test(navigator.userAgent)&&!/Seamonkey/i.test(navigator.userAgent);
  var REGION={es:'es-es',ca:'ca-es',gl:'gl-es',eu:'eu-es',en:'en-gb'};
  var bp=barra.querySelector('.lector-pausa'), bs=barra.querySelector('.lector-parar');
  var voz=null, trozos=null, i=0, estado='parado', turno=0, marcado=null;
  // La velocidad: la elegida se recuerda en el dispositivo y se aplica en el acto, desde la frase que suena
  var bv=barra.querySelector('.lector-vel'), mv=barra.querySelector('.lector-vel-menu'), vel=1;
  try{ var guardada=parseFloat(localStorage.getItem('diario.velocidad')); if(mv.querySelector('[data-vel="'+guardada+'"]')) vel=guardada; }catch(_){}
  function pintaVel(){
    mv.querySelectorAll('[data-vel]').forEach(function(o){
      var es=parseFloat(o.dataset.vel)===vel; o.setAttribute('aria-checked',es?'true':'false');
      if(es){ bv.querySelector('.e-rotulo').textContent=o.textContent; bv.setAttribute('aria-label',bv.title+': '+o.textContent); }
    });
  }
  // Lo que cambia se dice también a quien no ve los botones: una región viva, fuera de la vista
  var estados=(barra.dataset.estados||'').split('|'), viva=document.createElement('span');
  viva.className='solo-lector'; viva.setAttribute('role','status'); barra.parentNode.insertBefore(viva,barra);
  function dice(t){ viva.textContent=''; setTimeout(function(){viva.textContent=t;},60); }
  function menuVel(abre){ mv.hidden=!abre; bv.setAttribute('aria-expanded',abre?'true':'false'); if(abre) mv.querySelector('[aria-checked="true"]').focus(); }
  pintaVel();
  bv.addEventListener('click',function(ev){ ev.stopPropagation(); menuVel(mv.hidden); });
  // El menú se recorre con las flechas, Inicio y Fin, como cualquier menú; el tabulador lo cierra
  mv.addEventListener('keydown',function(ev){
    var os=[].slice.call(mv.querySelectorAll('[data-vel]')), k=os.indexOf(document.activeElement), n=-1;
    if(ev.key==='ArrowDown') n=(k+1)%os.length; else if(ev.key==='ArrowUp') n=(k-1+os.length)%os.length;
    else if(ev.key==='Home') n=0; else if(ev.key==='End') n=os.length-1;
    else if(ev.key==='Tab'){ menuVel(false); return; }
    if(n>=0){ ev.preventDefault(); os[n].focus(); }
  });
  document.addEventListener('click',function(ev){ if(!mv.hidden&&!mv.contains(ev.target)) menuVel(false); });
  mv.querySelectorAll('[data-vel]').forEach(function(o){ o.addEventListener('click',function(){
    vel=parseFloat(o.dataset.vel); pintaVel(); menuVel(false); bv.focus(); dice(bv.getAttribute('aria-label'));
    try{ if(vel===1) localStorage.removeItem('diario.velocidad'); else localStorage.setItem('diario.velocidad',String(vel)); }catch(_){}
    if(estado==='leyendo'){ turno++; ss.cancel(); lee(); }
  }); });
  function norma(v){return (v.lang||'').toLowerCase().replace('_','-');}
  // Entre las voces del idioma, la mejor: antes las neuronales o mejoradas (Piper, «Mejorada» de Apple…) y nunca las
  // sintéticas antiguas (espeak…) si hay otra; después, la de la región del diario y la que el sistema tiene por defecto
  var BAJA=/espeak|croak|klatt|festival|flite|pico|mbrola/i, ALTA=/piper|neural|natural|enhanced|premium|mejorad|millorad|hobetu/i;
  function puntos(v){
    var n=(v.name||'')+' '+(v.voiceURI||'');
    return (BAJA.test(n)?0:8)+(ALTA.test(n)?4:0)+(norma(v)===REGION[idioma]?2:0)+(v.default?1:0);
  }
  function elige(){
    var vs=ss.getVoices().filter(function(v){return (v.localService||firefox)&&norma(v).split('-')[0]===idioma;});
    return vs.reduce(function(m,v){return !m||puntos(v)>puntos(m)?v:m;},null);
  }
  function prepara(){ voz=elige(); b.hidden=!voz; if(!voz&&estado!=='parado') parar(); }
  prepara();
  if(ss.addEventListener) ss.addEventListener('voiceschanged',prepara); else ss.onvoiceschanged=prepara;
  try{ss.cancel();}catch(_){}
  // Lo que se lee: titular, entradilla y el texto, con sus ladillos y listas; ni dibujos, ni tablas, ni lo de papel
  function bloques(){
    var art=b.closest('article'), sel='.titular, .entradilla, .cuerpo p, .cuerpo h2, .cuerpo h3, .cuerpo li, .cuerpo blockquote';
    var todos=[].slice.call(art.querySelectorAll(sel)).filter(function(el){
      return !el.closest('.solo-papel, figure, .ilu, [data-pagefind-ignore], [hidden]')&&el.getClientRects().length&&el.innerText.trim();
    });
    return todos.filter(function(el){return !todos.some(function(o){return o!==el&&o.contains(el);});});
  }
  // El texto de cada bloque, con el sitio de cada letra en la página: así se sabe dónde está lo que se lee
  function mapa(el){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
      return n.parentElement.closest('[hidden], .solo-papel, [aria-hidden="true"], svg')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT;}});
    var txt='', pos=[], n, esp=true;
    while((n=w.nextNode())){
      for(var k=0;k<n.data.length;k++){
        var c=n.data[k];
        if(/\\s/.test(c)){ if(esp) continue; c=' '; esp=true; } else esp=false;
        txt+=c; pos.push([n,k]);
      }
    }
    while(txt.slice(-1)===' '){ txt=txt.slice(0,-1); pos.pop(); }
    return {txt:txt,pos:pos};
  }
  // Cada bloque, en frases agrupadas hasta unos 250 caracteres: la pausa vuelve a la frase, no al párrafo
  function trocea(){
    var t=[];
    bloques().forEach(function(el){
      var m=mapa(el), re=/[^.!?…]+(?:[.!?…]+[»”")\\]]*|$)\\s*/g, f, a=0, g0=-1, g1=-1;
      function cierra(){ if(g0<0) return; while(g1>g0&&m.txt[g1-1]===' ') g1--; if(g1>g0) t.push({el:el,m:m,a:g0,b:g1,txt:m.txt.slice(g0,g1)}); g0=-1; }
      while((f=re.exec(m.txt))&&f[0].length){
        if(g0>=0&&f.index+f[0].length-g0>250) cierra();
        if(g0<0) g0=f.index;
        g1=f.index+f[0].length;
      }
      cierra();
    });
    return t;
  }
  // Lo que se lee se queda siempre a la vista, fuera de la cabecera y de la barra de abajo
  function banda(){
    var abajo=innerHeight-(barra.hidden?16:innerHeight-barra.getBoundingClientRect().top+16);
    return [56, Math.max(abajo,200)];
  }
  function rango(m,a,b){
    var r=document.createRange(), e=m.pos[b-1];
    r.setStart(m.pos[a][0],m.pos[a][1]); r.setEnd(e[0],e[1]+1); return r;
  }
  function lleva(y){ scrollTo({top:Math.max(0,scrollY+y),behavior:'smooth'}); }
  function sigue(m,a,b){
    if(a>=b) return;
    var rs=rango(m,a,b).getClientRects(); if(!rs.length) return;
    var f=rs[0], l=rs[rs.length-1], bd=banda();
    function dentro(r){ return r.top>=bd[0]&&r.bottom<=bd[1]; }
    if(dentro(f)&&dentro(l)) return;
    lleva(f.top-(bd[0]+(bd[1]-bd[0])*0.2));   // la línea que se lee, en la parte alta de lo que se ve
  }
  function marca(tr){
    if(!tr){ if(marcado) marcado.classList.remove('leyendo'); marcado=null; return; }
    var el=tr.el;
    if(marcado!==el){
      if(marcado) marcado.classList.remove('leyendo');
      marcado=el;
      el.classList.add('leyendo');
      var r=el.getBoundingClientRect(), bd=banda();
      if(r.height<=bd[1]-bd[0]){ lleva(r.top+r.height/2-(bd[0]+bd[1])/2); return; }   // si cabe, el párrafo en el centro
    }
    sigue(tr.m,tr.a,tr.b);
  }
  function pinta(){
    [b,bp].forEach(function(x){
      x.classList.toggle('sonando',estado==='leyendo'); x.classList.toggle('en-pausa',estado==='pausa');
      x.querySelector('.e-rotulo').textContent= estado==='leyendo'?x.dataset.pausa : estado==='pausa'?x.dataset.seguir : (x.dataset.escuchar||x.dataset.pausa);
    });
    barra.hidden=estado==='parado';
    document.documentElement.classList.toggle('con-lector',estado!=='parado');
  }
  function lee(){
    if(i>=trozos.length){parar();return;}
    var mio=++turno, tr=trozos[i], u=new SpeechSynthesisUtterance(tr.txt);
    u.voice=voz; u.lang=voz.lang; u.rate=vel;
    u.onend=function(){ if(mio!==turno||estado!=='leyendo') return; i++; lee(); };
    u.onerror=function(ev){ if(mio!==turno||estado!=='leyendo') return; if(ev.error==='interrupted'||ev.error==='canceled') return; i++; lee(); };
    // Palabra a palabra, donde el navegador lo dice: una frase puede acabar en la columna siguiente
    u.onboundary=function(ev){ if(mio!==turno||(ev.name&&ev.name!=='word')) return;
      var x=tr.a+ev.charIndex; sigue(tr.m,x,Math.min(tr.b,x+Math.max(1,ev.charLength||1))); };
    marca(tr);
    ss.speak(u);
  }
  // Pausar es callar y recordar la frase: pause() y resume() fallan en Chrome de Android
  function empieza(){ if(!voz) return; if(estado==='parado'){trozos=trocea(); i=0;} estado='leyendo'; pinta(); dice(estados[0]); turno++; ss.cancel(); lee(); }
  function pausa(){ estado='pausa'; turno++; ss.cancel(); pinta(); dice(estados[1]); }
  function parar(){
    var enBarra=barra.contains(document.activeElement);
    estado='parado'; turno++; try{ss.cancel();}catch(_){} marca(null); trozos=null; i=0; menuVel(false); pinta(); dice(estados[2]);
    if(enBarra) b.focus({preventScroll:true});   // la barra se esconde: el foco vuelve a «Escuchar», sin mover la página
  }
  function alterna(){ if(estado==='leyendo') pausa(); else empieza(); }
  b.addEventListener('click',alterna); bp.addEventListener('click',alterna); bs.addEventListener('click',parar);
  document.addEventListener('keydown',function(ev){ if(ev.key!=='Escape') return; if(!mv.hidden){ menuVel(false); bv.focus(); } else if(estado!=='parado') parar(); });
  addEventListener('pagehide',function(){ try{ss.cancel();}catch(_){} });
})();
</script>"""


def rotulos(p, mostrar_fecha, prof="", sin_seccion=False, boton=""):
    sec = p.get("seccion", "")
    fecha = f' <span class="fecha-pieza" data-pagefind-ignore>{fecha_rotulo(p)}</span>' if mostrar_fecha else ""
    if boton:
        fecha = f' <span class="seccion-dcha">{boton}{fecha}</span>'
    nombre = L["secciones"].get(sec, "")
    rotulo = f'<a href="{prof}{sec}.html">{icono(sec)} {nombre}</a>' if sec in L["secciones"] else nombre
    if sin_seccion:   # en la página de la sección, el nombre ya está en el título
        rotulo = ""
    ante = e(p.get("antetitulo"))
    u = ULTIMA_SEMANA
    if p.get("repositorio") == "semana" and u and (u["fecha"], u["id"]) != (p.get("fecha"), p.get("id")):
        ante = f'<a href="{href(prof, u)}">{ante}</a>'   # es una serie: lleva a la última
    if not rotulo:   # sin el nombre de la sección, la fecha va en la línea del antetítulo: sola dejaba un hueco encima del titular
        return f'<p class="antetitulo con-fecha">{fecha}{ante}</p>'
    return f"""<p class="seccion"><span>{rotulo}</span>{fecha}</p>
  <p class="antetitulo">{ante}</p>"""


def cabeza_pieza(texto, ilu):
    """La cabeza de una noticia (ADR 0044): en el ordenador, titular y entradilla junto al dibujo."""
    return f'<div class="cabeza-pieza"><div class="cabeza-texto">{texto}</div>{ilu}</div>'



def pieza(prof, p, clase, nivel, con_ilu, mostrar_fecha, sin_seccion=False, relleno=False):
    ilu = ilustracion(p["fecha"], p, prof) if con_ilu else ""
    if not ilu and relleno:   # en la página de la sección, sin dibujo: el icono de la sección, para que la fila no deje huecos
        ilu = f'<figure class="ilu relleno" aria-hidden="true">{icono(p.get("seccion", ""))}</figure>'
    return f"""<article class="pieza {clase} sec-{e(p.get("seccion", ""))}">
  {ilu}
  <div class="texto">
  {rotulos(p, mostrar_fecha, prof, sin_seccion)}
  <h{nivel} class="titular"><a href="{href(prof, p)}">{e(p["titular"])}</a></h{nivel}>
  <p class="entradilla">{e(p.get("entradilla"))}</p>
  </div>
</article>"""


def ruta_breve(b):
    return f'{b["fecha"]}/breve-{b["n"]}.html'


def texto_plano(t):
    """El texto de un breve sin el Markdown de sus enlaces ni sus negritas."""
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t or "")
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    return re.sub(r"(?<![*\w])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![*\w])", r"\1", t)


def titulo_breve(b):
    """La primera frase del breve, para el título y la vista previa al compartirlo."""
    t = texto_plano(b["texto"]).strip()
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    frase = m.group(1) if m else t
    return frase if len(frase) <= 110 else frase[:107].rsplit(" ", 1)[0] + "…"


def boton_compartir(b):
    """Solo el icono, discreto: comparte la página del breve, no la de donde se lee."""
    url = BASE + L["carpeta"] + ruta_breve(b)
    return (f'<button type="button" class="compartir solo-icono" data-url="{e(url)}" data-titulo="{e(titulo_breve(b))}" '
            f'data-copiado="{e(L["copiado"])}" title="{e(L["compartir_breve"])}" aria-label="{e(L["compartir_breve"])}">'
            f'{COMPARTIR}<span></span></button>')


def id_breve(b):
    """Un identificador estable de cada breve, para reconocer el mismo breve en dos sitios de la portada."""
    return f'{b["fecha"]}-{hashlib.sha1(b["texto"].encode()).hexdigest()[:8]}'


def bloque_breves(breves, mostrar_fecha, en_bloque=False, relleno=()):
    """Los breves. `relleno`: breves anteriores que salen ocultos en el recuadro de los breves del día; el
    navegador enseña los que hagan falta para que no quede hueco al lado de «Hace un año» (ADR 0041)."""
    if not breves:
        return ""
    items = []
    for b in list(breves) + list(relleno):
        t = md(b["texto"])
        enl = []
        if b.get("url"):
            enl.append(enlace(b["url"], L["fuente"]))
        u = url_mensaje(b.get("mensaje"))
        if u:
            enl.append(enlace(u, L["conversacion"]))
        fecha = f'<span class="fecha-pieza">{fecha_corta(publicacion(b["fecha"]))}</span> ' if mostrar_fecha else ""
        items.append((b, f'{fecha}{t} {" ".join(enl)} {boton_compartir(b)}'))
    if en_bloque:
        return "".join(f'<div class="breve breve-relleno" data-breve="{id_breve(b)}" hidden>{i}</div>' if b in relleno and b not in breves
                       else f'<div class="breve" data-breve="{id_breve(b)}">{i}</div>' for b, i in items)
    items = [f'<li>{i}</li>' for b, i in items if b in breves]
    return f'<aside class="breves" aria-labelledby="t-breves"><h2 id="t-breves">{L["breves"]}</h2><ul>{"".join(items)}</ul></aside>'


def titulares_parejos(ps, por_linea=34):
    """Si los titulares de tres piezas ocupan en una columna de la fila de tres un número de líneas parecido
    (como mucho una de diferencia): con más, la fila de tres deja un blanco y va mejor la otra disposición."""
    lineas = [-(-len(p.get("titular", "")) // por_linea) for p in ps]
    return max(lineas) - min(lineas) <= 1


def sin_viuda(t):
    """Las dos últimas palabras del titular de un artículo, unidas por un espacio que no se parte: así la última
    no se queda sola en su línea en los navegadores sin `text-wrap: pretty` (Firefox) (ADR 0045)."""
    a, sep, b = t.rpartition(" ")
    # Solo si las dos juntas caben en una línea del móvil: unidas, dos palabras largas («organizaciones
    # verificadas») no caben y el navegador parte la última por una letra
    return f"{a}\u00a0{b}" if sep and len(b) < 12 and len(a.rpartition(" ")[2]) + 1 + len(b) <= 18 else t


def reparto(n):
    """Las filas en que se reparten n piezas de una rejilla de tres columnas sin dejar huecos (ADR 0045): filas de
    tres y, al final, de dos; nunca una pieza sola salvo que solo haya una. 4 → 2+2, 5 → 3+2, 7 → 3+2+2."""
    if n <= 3:
        return [n] if n else []
    if n % 3 == 0:
        return [3] * (n // 3)
    if n % 3 == 2:
        return [3] * (n // 3) + [2]
    return [3] * (n // 3 - 1) + [2, 2]


def en_filas(htmls, clase):
    """Las piezas ya compuestas, en filas seguidas según `reparto`, cada una con sus columnas."""
    html_, i = "", 0
    for k, t in enumerate(reparto(len(htmls))):
        sola = " sola" if t == 1 else ""
        sigue = " fila-sigue" if k else ""
        html_ += f'<div class="fila {clase}{sola}{sigue}" style="--n:{t}">{"".join(htmls[i:i + t])}</div>'
        i += t
    return html_


def bloque_alterno(prof, ps, apertura, mostrar_fecha):
    """Las tres piezas del bloque de una sección en la portada, alternando dos disposiciones de una sección a la
    siguiente, como en los diarios de papel y en The Guardian (ADR 0041): con `apertura`, la más reciente con más
    cuerpo y su entradilla entera, y las otras dos al lado, solo con miniatura y titular; si no, las tres en fila
    con una miniatura del mismo tamaño y la entradilla recortada a la misma altura. Así las filas no dejan blancos
    debajo de las piezas cortas. Un filete vertical separa las columnas."""
    if apertura:
        grande = pieza(prof, ps[0], "menor alt-grande", 3, True, mostrar_fecha, sin_seccion=True, relleno=True)
        pequenas = "".join(pieza(prof, p, "menor alt-compacta", 3, True, mostrar_fecha, sin_seccion=True, relleno=True)
                           for p in ps[1:])
        return f'<div class="bloque-piezas alt-a">{grande}<div class="alt-lista">{pequenas}</div></div>'
    fila = "".join(pieza(prof, p, "menor alt-fila", 3, True, mostrar_fecha, sin_seccion=True, relleno=True) for p in ps)
    return f'<div class="bloque-piezas alt-b" style="--n:3">{fila}</div>'


def cuerpo_portada(prof, piezas, breves, mostrar_fecha, tira="", eds=()):
    """Como en un periódico: la apertura a todo el ancho, una fila de destacadas con dibujo,
    la viñeta y, debajo, un bloque por sección con su título a la izquierda (al estilo de
    The Guardian). Las secciones sin piezas no salen. En la portada, los breves del último número
    van arriba, tras las destacadas, como lo demás de hoy; los de días anteriores cierran abajo, con el
    rótulo «Breves anteriores» aunque el último número no traiga ninguno."""
    p0, resto = piezas[0], piezas[1:]
    hoy = [b for b in breves if b["fecha"] == p0["fecha"]] if mostrar_fecha else []
    breves = [b for b in breves if b not in hoy]
    # Como mucho tres destacadas con dibujo (las más recientes): la portada tiene que caber sin un scroll interminable.
    # En la portada, solo del último número: lo de días anteriores no se cuela entre lo de hoy, va a su sección
    resto = [p for p in resto if p.get("seccion") not in SECCIONES_FUERA] + [p for p in resto if p.get("seccion") in SECCIONES_FUERA]
    destacadas = [p for p in resto if p.get("importancia", 3) <= 2 and p.get("seccion") != "biblioteca"
                  and (not mostrar_fecha or p["fecha"] == p0["fecha"])][:3]
    # Si quedan huecos, los ocupan las demás piezas de hoy aunque sean menores: así no queda una suelta debajo.
    # La página de un número se compone igual que la parte de arriba de la portada (ADR 0045)
    destacadas += [p for p in resto if p not in destacadas and p["fecha"] == p0["fecha"]
                   and p.get("seccion") not in ["biblioteca"] + SECCIONES_FUERA][:3 - len(destacadas)]
    demas = [p for p in resto if p not in destacadas]
    # En la portada, todo lo de hoy va arriba: lo que no cabe entre las destacadas, también los
    # artículos de la Biblioteca, justo debajo en «Más del día»; los bloques, para los días anteriores
    # «Hace un año» (ADR 0040), con lo de hoy pero fuera de las filas: en su franja a todo el ancho, para que no
    # deje una fila de tres columnas con una sola pieza. Los de días anteriores no salen en la portada.
    hace_un_ano = next((p for p in demas if p.get("seccion") == "hace-un-ano" and p["fecha"] == p0["fecha"]), None)
    opinion = next((p for p in demas if p.get("seccion") == "opinion" and p["fecha"] == p0["fecha"]), None)   # ADR 0092
    demas = [p for p in demas if p.get("seccion") not in SECCIONES_FUERA]
    mas_hoy = [p for p in demas if p["fecha"] == p0["fecha"]]
    demas = [p for p in demas if p not in mas_hoy]
    # Una sola pieza de más no se queda sola en una fila de tres (ADR 0045): sube a las destacadas, con su dibujo,
    # y las destacadas se reparten en filas (cuatro, en dos filas de dos)
    if len(mas_hoy) == 1:
        destacadas.append(mas_hoy.pop())
    # El día que sale la columna, su anuncio junto a la apertura (ADR 0092); el lunes, el del resumen de la semana (ADR 0100)
    anuncio = anuncio_opinion(prof, opinion) if opinion else anuncio_semana(prof, p0["fecha"], eds, p0)
    # Sin anuncio, si las destacadas dejan una de más (1, 4, 7…), esa va junto a la apertura en un recuadro como el del
    # resumen de la semana: así debajo quedan filas de tres y no dos filas de dos con dibujos de media página (ADR 0115)
    # Solo una con dibujo (o captura): sin él, el recuadro queda más bajo que la apertura y deja un hueco («La semana
    # del repositorio» no lleva dibujo); de las que lo tienen, la de titular y entradilla más cortos, para que el recuadro
    # no quede más alto que la apertura y deje un hueco junto a ella (15-12-2026); a igualdad, la última
    con_dibujo = [p for p in destacadas if ilustracion(p["fecha"], p)]
    if not anuncio and len(destacadas) % 3 == 1 and con_dibujo:
        elegida = min(reversed(con_dibujo), key=lambda p: len(p.get("titular") or "") + len(p.get("entradilla") or ""))
        destacadas.remove(elegida)
        anuncio = anuncio_pieza(prof, elegida, mostrar_fecha)
    html_ = apertura_portada(prof, p0, anuncio, mostrar_fecha)
    if destacadas:
        html_ += en_filas([pieza(prof, p, "destacada", 2, True, mostrar_fecha, relleno=True) for p in destacadas], "fila-destacadas")
    if mas_hoy:
        # Sin título: cada pieza lleva su sección, y van en las columnas de las destacadas
        html_ += en_filas([pieza(prof, p, "menor", 3, False, mostrar_fecha) for p in mas_hoy], "fila-menores mas-dia")
    # En la portada, los breves del día y «Hace un año» van juntos tras las piezas de hoy; en la página de un
    # número, al final, con los breves del número (ADR 0040)
    breves_dia = ""
    if hoy:
        n = min(len(hoy), 2 if hace_un_ano else 3)
        breves_dia = f"""<section class="bloque sec-breves breves-dia" aria-labelledby="b-breves-dia">
  <h2 id="b-breves-dia" class="bloque-titulo"><a href="{prof}breves.html">{icono("breves")} {L["breves"]}</a></h2>
  <div class="bloque-piezas" style="--n:{n}">{bloque_breves(hoy, mostrar_fecha, en_bloque=True, relleno=breves[:3] if hace_un_ano else ())}</div>
</section>"""
    if mostrar_fecha:
        # Con un solo breve, su recuadro quedaba medio vacío al lado del de «Hace un año» (ADR 0041): entonces
        # «Hace un año» se ensancha y los breves se estrechan
        html_ += breves_y_hace_un_ano(prof, breves_dia, hace_un_ano, pocos=len(hoy) < 2)
    html_ += tira
    visibles, ultima = 0, None
    for clave in ORDEN_SECCIONES:
        de_seccion = [p for p in demas if p.get("seccion") == clave]
        if not de_seccion:
            continue
        visibles += 1
        lista = "".join(pieza(prof, p, "menor", 3, False, mostrar_fecha, sin_seccion=True) for p in de_seccion)
        if mostrar_fecha and len(de_seccion) == POR_SECCION:
            # Alternando: tras una de tres en fila, una con apertura; tras una con apertura, tres en fila si sus
            # titulares son parejos
            apertura = ultima != "a" or not titulares_parejos(de_seccion)
            ultima = "a" if apertura else "b"
            lista = bloque_alterno(prof, de_seccion, apertura, mostrar_fecha)
        html_ += f"""<section class="bloque sec-{clave}" aria-labelledby="b-{clave}">
  <h2 id="b-{clave}" class="bloque-titulo"><a href="{prof}{clave}.html">{icono(clave)} {L["secciones"][clave]}</a></h2>
  {lista if lista.startswith('<div class="bloque-piezas') else f'<div class="bloque-piezas" style="--n:{min(len(de_seccion), 3)}">{lista}</div>'}
</section>"""
    sueltas = [p for p in demas if p.get("seccion") not in TODAS_SECCIONES]
    final = ""
    if sueltas or breves:
        hu_aqui = hace_un_ano if not mostrar_fecha else None
        lista = "".join(pieza(prof, p, "menor", 3, False, mostrar_fecha) for p in sueltas) + bloque_breves(breves, mostrar_fecha, en_bloque=True)
        final = f"""<section class="bloque sec-breves" aria-labelledby="b-breves">
  <h2 id="b-breves" class="bloque-titulo"><a href="{prof}breves.html">{icono("breves")} {L["breves_antes"] if mostrar_fecha else L["breves"]}</a></h2>
  <div class="bloque-piezas" style="--n:{min(len(sueltas) + (len(breves) if breves else 0), 2 if hu_aqui else 3)}">{lista}</div>
</section>"""
    html_ += final if mostrar_fecha else breves_y_hace_un_ano(prof, final, hace_un_ano, pocos=len(sueltas) + len(breves or []) < 2)
    return html_


def entre_comillas(texto):
    """Un título citado, con las comillas de cada lengua: angulares y, dentro, inglesas; en inglés, dobles y,
    dentro, simples. Sin el punto final, que va fuera."""
    texto = texto.rstrip().removesuffix(".")
    if L["codigo"] == "en":
        return "\u201c" + texto.replace("\u201c", "\u2018").replace("\u201d", "\u2019") + "\u201d"
    return "«" + texto.replace("«", "\u201c").replace("»", "\u201d") + "»"


def bloque_vineta(prof, eds, fecha, en_archivo=False, pieza=None, compartir=True):
    """La tira del día, si la hay: solo falta si fallan los guiones o el juez, o si los cinco incumplen las prohibiciones.
    Con `pieza`, la de esa noticia, debajo de su artículo: solo si trata de ella, y sin «A partir de…»."""
    f = con_traduccion("vinetas", f"{fecha}.json")
    if not f.exists():
        return ""
    datos_vineta = json.loads(f.read_text())
    elegida = datos_vineta.get("elegida")
    if not elegida or (pieza and elegida.get("pieza") != pieza):
        return ""
    d = next((x for x in eds if x["fecha"] == fecha), None)
    p = next((x for x in (d or {}).get("piezas", []) if x["id"] == elegida.get("pieza")), None)
    # La de un breve lo dice con su número («breve-3», ADR 0035); las antiguas, solo «breve»
    b = next((x for x in (d or {}).get("breves", []) if f'breve-{x.get("n")}' == elegida.get("pieza")), None)
    if p:
        origen_txt = f'{L["a_partir"]} <a href="{href(prof, p)}">{e(p["titular"])}</a>.'
    elif b:
        origen_txt = f'{L["a_partir"]} <a href="{prof}{ruta_breve(b)}">{e(titulo_breve(b))}</a>.'
    elif elegida.get("pieza") == "ano":   # la del número especial de fin de año (ADR 0116): del año, no de una noticia
        origen_txt = L["a_partir_ano"]
    elif datos_vineta.get("reserva"):   # la de reserva no sale de ninguna noticia (ADR 0068): sin origen
        origen_txt = ""
    else:
        origen_txt = L["a_partir_dia"]
    # El mismo origen, sin enlace, para la imagen al compartir: la imagen viaja sola y es lo que sitúa la tira.
    # El titular, entre comillas, como el título de un artículo (RAE), para que se vea dónde empieza
    if p or b:
        origen_plano = f'{L["a_partir"]} {entre_comillas(p["titular"] if p else titulo_breve(b))}.'
    else:
        origen_plano = html.unescape(re.sub(r"<[^>]+>", "", origen_txt))
    return f"""<section class="vineta sec-vineta" aria-labelledby="t-vineta-{fecha}">
  <h2 id="t-vineta-{fecha}" class="vineta-titulo"><span>{"" if en_archivo else f'<a href="{prof}vineta.html">{icono("vineta")} {L["vineta_titulo"]}</a>'}</span> <span class="fecha-pieza">{fecha_corta(publicacion(fecha))}</span></h2>
  <div class="tira">{vineta.tira(elegida["guion"], {"panel": L["vin_panel"], "tiza": L["nombre_tiza"], "algoritmo": L["nombre_algoritmo"], "pensando": L["vin_pensando"], "comillas": "“”" if L["codigo"] == "en" else "«»"}, vineta.navidad(publicacion(fecha)))}</div>
  {"" if pieza or not origen_txt else f'<p class="vineta-origen">{origen_txt}</p>'}
  {boton_vineta(prof, fecha, origen_plano) if compartir else ""}
</section>"""


def boton_vineta(prof, fecha, origen=""):
    """«Compartir» de la viñeta (ADR 0090): su enlace lleva a la página del número, a la tira; la imagen, en
    horizontal, la dibuja el navegador con los tres paneles."""
    datos = (f' data-url="{e(BASE + L["carpeta"] + fecha + "/#t-vineta-" + fecha)}" data-titulo="{e(L["vineta_titulo"])}"'
             f' data-fecha="{e(mayus(fecha_larga(publicacion(fecha))))}" data-nombre="vineta-{fecha}"'
             + (f' data-origen="{e(origen)}"' if origen else ""))
    return (f'<div class="acciones vineta-acciones" data-pagefind-ignore>'
            f'{menu_compartir("menu-vineta-" + fecha, L["vineta_enlace_d"], L["vineta_imagen_d"], datos)}</div>{script_compartir(prof)}')


def franja_reserva(d):
    """El día que la redacción falló y el número salió con una pieza de reserva (ADR 0021): qué ha
    pasado y que lo de ayer sale mañana. Solo si fue un fallo; un día sin nada que contar, nada."""
    if d.get("reserva") not in ("fallo", True):
        return ""
    return f'<p class="aviso-reserva" role="note">{L["reserva_aviso"]}</p>'


# El anuncio de la app de Android en la portada (ADR 0071): unos días tras salir en Google Play, hasta el
# 22-11-2026, en el número que se publica ese día y en el navegador (la página guardada no lo enseña después)
PROMO_APP_HASTA = "2026-11-22"
PROMO_APP = {
    "es": ("Nueva app para Android", "El diario, cada mañana en el móvil, con aviso opcional a las 7:00, {huso}.", "Descargar en Google Play", "Cerrar el anuncio de la app"),
    "ca": ("Nova app per a Android", "El diari, cada matí al mòbil, amb avís opcional a les 7.00, {huso}.", "Descarrega-la a Google Play", "Tanca l'anunci de l'app"),
    "gl": ("Nova app para Android", "O diario, cada mañá no móbil, con aviso opcional ás 7:00, {huso}.", "Descargar en Google Play", "Pechar o anuncio da app"),
    "eu": ("Android-erako aplikazio berria", "Egunkaria goizero mugikorrean, 7:00etan {huso} abisu aukerakoarekin.", "Deskargatu Google Play-n", "Itxi aplikazioaren iragarkia"),
    "en": ("New Android app", "The paper on your phone every morning, with an optional alert at 7am {huso}.", "Get it on Google Play", "Close the app announcement"),
}
# Algoritmo con los brazos en alto, con las formas de la viñeta (vineta.py)
ALGORITMO_PROMO = ('<svg class="promo-app-ilu" viewBox="-50 208 100 122" aria-hidden="true">'
                   '<path class="pa-linea pa-disc" d="M-18 314 L18 314 M-10 323 L10 323"/>'
                   '<path class="pa-linea" d="M-28 264 L-44 234 M28 264 L44 234"/>'
                   '<rect class="pa-cuerpo" x="-28" y="216" width="56" height="86" rx="7"/>'
                   '<circle class="pa-ojo" cx="-7" cy="244" r="7"/><circle class="pa-ojo" cx="11" cy="244" r="7"/>'
                   '<circle class="pa-pupila" cx="-7" cy="244" r="2.6"/><circle class="pa-pupila" cx="11" cy="244" r="2.6"/>'
                   '<path class="pa-boca" d="M-6 256 Q2 265 10 256"/></svg>')
ICONO_X = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>'   # x


def franja_app(d):
    """El anuncio de la app (ADR 0071), a todo el ancho bajo las secciones: sin hueco al lado con ninguna
    anchura. Sale oculto y lo enseña el navegador si tiene sentido: no dentro de la propia app, ni en iPhone
    o iPad, que no pueden instalarla, ni si se ha cerrado, ni pasada la fecha."""
    if not d or publicacion(d["fecha"]) > PROMO_APP_HASTA:
        return ""
    ante, txt, boton, cerrar = PROMO_APP[L["codigo"]]
    txt = txt.replace("{huso}", huso(publicacion(d["fecha"]), L["codigo"]))
    url = f"https://play.google.com/store/apps/details?id=io.github.diarioiaeducativa&hl={L['codigo']}"
    fin = datetime.date.fromisoformat(PROMO_APP_HASTA) + datetime.timedelta(days=1)
    return f"""<aside class="promo-app" id="promo-app" aria-label="{e(ante)}" hidden>
  {ALGORITMO_PROMO}
  <p class="promo-app-txt"><strong>{ante}.</strong> {txt}</p>
  <a class="promo-app-boton" href="{url}" target="_blank" rel="noopener">{boton}</a>
  <button type="button" class="promo-app-cerrar" title="{e(cerrar)}" aria-label="{e(cerrar)}">{ICONO_X}</button>
</aside>
<script>(function(){{var a=document.getElementById('promo-app');if(!a)return;
try{{if(sessionStorage.getItem('diario.app')||localStorage.getItem('diario.promo-app'))return;}}catch(_){{}}
if(/iP(hone|ad|od)/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1))return;
if(Date.now()>=new Date('{fin.isoformat()}T00:00:00').getTime())return;
a.hidden=false;a.querySelector('.promo-app-cerrar').addEventListener('click',function(){{a.hidden=true;try{{localStorage.setItem('diario.promo-app','1');}}catch(_){{}}}});}})();</script>"""


# La oferta de los avisos del número dentro de la app (ADR 0095), en el sitio del anuncio de la app: los dos no
# coinciden nunca, porque uno sale solo fuera de la app y el otro solo dentro
OFERTA_AVISOS = {
    "es": ("Aviso del número cada mañana", "La app te avisa hacia las 7:00, {huso}, cuando sale el número, con el titular de la apertura.", "Activar", "Ahora no"),
    "ca": ("Avís del número cada matí", "L'app t'avisa cap a les 7.00, {huso}, quan surt el número, amb el titular d'obertura.", "Activa", "Ara no"),
    "gl": ("Aviso do número cada mañá", "A app avísate arredor das 7:00, {huso}, cando sae o número, co titular da apertura.", "Activar", "Agora non"),
    "eu": ("Zenbakiaren abisua goizero", "Aplikazioak abisatuko dizu 7:00ak aldera {huso}, zenbakia ateratzen denean, irekierako izenburuarekin.", "Aktibatu", "Orain ez"),
    "en": ("New issue alert every morning", "The app lets you know around 7am {huso} when the new issue is out, with its lead headline.", "Turn on", "Not now"),
}
# Campana que suena (bell-ring de Lucide, ISC), la de los avisos de meteo-local
CAMPANA = ('<svg class="oferta-avisos-ilu" viewBox="0 0 24 24" aria-hidden="true"><path d="M10.268 21a2 2 0 0 0 3.464 0"/>'
           '<path d="M22 8c0-2.3-.8-4.3-2-6"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 '
           '12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/><path d="M4 2C2.8 3.7 2 5.7 2 8"/></svg>')


def franja_avisos(d):
    """La oferta de los avisos del número (ADR 0095), como la tarjeta de meteo-local: a todo el ancho bajo las
    secciones, con «Activar» y «Ahora no». Sale oculta y solo la enseña la app de Android (la marca de sesión
    `diario.app`, como el enlace «Avisos del número» del pie), hasta que se pulsa uno de los dos botones o ese
    enlace: la web no sabe si los avisos están encendidos, porque eso lo guarda la parte de Android. «Activar» abre
    la ventana nativa con `activar=1`, que desde la versión 1.0.4 los enciende sin ella; las anteriores la enseñan."""
    if not d:
        return ""
    ante, txt, si, no = OFERTA_AVISOS[L["codigo"]]
    txt = txt.replace("{huso}", huso(publicacion(d["fecha"]), L["codigo"]))
    url = f"intent://avisos?idioma={L['codigo']}&amp;activar=1#Intent;scheme=diarioia;package=io.github.diarioiaeducativa;end"
    return f"""<aside class="promo-app oferta-avisos" id="oferta-avisos" aria-label="{e(ante)}" hidden>
  {CAMPANA}
  <p class="promo-app-txt"><strong>{ante}.</strong> {txt}</p>
  <a class="promo-app-boton oferta-si" href="{url}">{si}</a>
  <button type="button" class="oferta-no">{no}</button>
</aside>
<script>(function(){{var a=document.getElementById('oferta-avisos');if(!a)return;
try{{if(!sessionStorage.getItem('diario.app')||localStorage.getItem('diario.oferta-avisos'))return;}}catch(_){{return;}}
function fuera(){{a.hidden=true;try{{localStorage.setItem('diario.oferta-avisos','1');}}catch(_){{}}}}
a.hidden=false;a.querySelector('.oferta-si').addEventListener('click',fuera);a.querySelector('.oferta-no').addEventListener('click',fuera);}})();</script>"""


def franja_editorial(prof, d):
    """«Desde la redacción»: a todo el ancho bajo la barra de secciones, el día que la hay (el número 1)."""
    ed = d.get("editorial")
    if not ed:
        return ""
    ed = dict(ed, fecha=d["fecha"])
    return f"""<section class="editorial" aria-labelledby="ed-{e(ed["id"])}">
  <div class="texto">
    <p class="antetitulo">{e(ed["antetitulo"])}</p>
    <h2 id="ed-{e(ed["id"])}" class="titular"><a href="{href(prof, ed)}">{e(ed["titular"])}</a></h2>
    <p class="entradilla">{e(ed["entradilla"])}</p>
    <p class="leer"><a href="{href(prof, ed)}">{L["leer_presentacion"]}</a></p>
  </div>
  {ilustracion(d["fecha"], ed)}
</section>"""


def minutos_lectura(r):
    palabras = sum(len(texto_plano(x).split()) for a in r["apartados"] for x in a.get("parrafos", []))
    return max(1, round(palabras / 220))


def franja_reportaje(prof, r):
    """El reportaje del domingo: a todo el ancho, como la franja editorial, con su infografía. El tiempo de lectura,
    junto al enlace: en el rótulo no cabía en el móvil y dejaba la fecha sola en una línea."""
    if not r:
        return ""
    return f"""<section class="editorial reportaje-franja" aria-labelledby="rep-{e(r["id"])}">
  <div class="texto">
    <p class="seccion"><span><a href="{prof}reportajes.html">{icono("reportaje")} {rotulo_reportaje(r)}</a></span> <span class="fecha-pieza">{fecha_corta(publicacion(r["fecha"]), dia=False)}</span></p>
    <p class="antetitulo">{e(r["antetitulo"])}</p>
    <h2 id="rep-{e(r["id"])}" class="titular"><a href="{href(prof, r)}">{e(r["titular"])}</a></h2>
    <p class="entradilla">{e(r["entradilla"])}</p>
    <p class="leer"><a href="{href(prof, r)}">{L["leer_reportaje"]}</a> <span class="fecha-pieza">· {minutos_lectura(r)} {L["palabras"]}</span></p>
  </div>
  {ilustracion(r["fecha"], r)}
</section>"""


def franja_hace_un_ano(prof, p):
    """«Hace un año» (ADR 0040): un recuadro a todo el ancho con lo de hoy, como el de una columna fija en un
    periódico de papel: el díptico «Entonces / Ahora» a un lado y el texto al otro. Siempre llena el ancho, tenga
    el número una pieza o tres; sin dibujo, el texto ocupa todo el recuadro."""
    if not p:
        return ""
    ilu = ilustracion(p["fecha"], p)
    return f"""<section class="editorial hace-un-ano-franja sec-hace-un-ano{"" if ilu else " sin-ilu"}" aria-labelledby="hu-{e(p["id"])}">
  {ilu}
  <div class="texto">
    <p class="seccion"><span><a href="{prof}hace-un-ano.html">{icono("hace-un-ano")} {L["secciones"]["hace-un-ano"]}</a></span> <span class="fecha-pieza">{fecha_rotulo(p)}</span></p>
    <p class="antetitulo">{e(p.get("antetitulo", ""))}</p>
    <h2 id="hu-{e(p["id"])}" class="titular"><a href="{href(prof, p)}">{e(p["titular"])}</a></h2>
    <p class="entradilla">{e(p["entradilla"])}</p>
    <p class="leer"><a href="{href(prof, p)}">{L["leer_hace_un_ano"]}</a></p>
  </div>
</section>"""


# Los columnistas de «Opinión» (ADR 0092), por el `autor` que pone la columna: el nombre corto con que firma, el modelo
# exacto, su casa y su dibujo. Astra: una columna dórica con cara (la columnista hecha columna), que dibujó Fable; va
# en un círculo, como la foto de un columnista, y sus clases `as-*` siguen el tema (diario.css). Un autor que no esté
# aquí firma «Por {autor}».
ASTRA = ('<rect class="as-piedra" x="11" y="86" width="78" height="8" rx="2.5"/>'
         '<path class="as-fuste" d="M31.5 30 L68.5 30 L72 86 L28 86 Z"/>'
         '<path class="as-estria" d="M37 72 L36.5 82 M45.7 72 L45.5 82 M54.3 72 L54.5 82 M63 72 L63.5 82"/>'
         '<path class="as-piedra" d="M29 32.5 C25 29.5 22 25.5 20.5 20.5 L79.5 20.5 C78 25.5 75 29.5 71 32.5 Z"/>'
         '<rect class="as-piedra" x="17" y="7" width="66" height="11" rx="2.5"/>'
         '<circle class="as-ojo" cx="42.5" cy="48.5" r="4"/><circle class="as-ojo" cx="57.5" cy="48.5" r="4"/>'
         '<path class="as-rasgo" d="M53 40.5 Q58 37 63 39.5"/>'
         '<path class="as-rasgo" d="M42.5 59 Q50 65 58 57.5"/>')
# La biografía, en la ficha de arriba de la página «Opinión»: solo lo que hace en el diario (ADR 0092), en cada lengua
# Cada columna lleva en «autor» el modelo que la escribió: las de GPT-6.2-Astra (hasta el 11-12-2026, también las de reserva
# escritas antes) conservan su firma. Desde el 11-12-2026, a prueba, GPT-6.3-Astra (ADR 0092).
COLUMNISTAS = {"GPT-6.3-Astra (OpenAI)": {"nombre": "Astra", "modelo": "GPT-6.3-Astra", "casa": "OpenAI", "dibujo": ASTRA, "bio": {
    "es": "Astra es GPT-6.3-Astra, un modelo de inteligencia artificial de OpenAI. Cada miércoles elige un debate de la semana en los grupos del diario, se documenta y escribe una columna en la que toma partido. El resto del diario lo escriben agentes de Claude, de Anthropic, así que la opinión sale de otra voz. Un verificador comprueba sus datos sin tocar su opinión, que es del modelo, dentro de los {principios} del diario.",
    "ca": "Astra és GPT-6.3-Astra, un model d'intel·ligència artificial d'OpenAI. Cada dimecres tria un debat de la setmana als grups del diari, es documenta i escriu una columna en què pren partit. La resta del diari l'escriuen agents de Claude, d'Anthropic, de manera que l'opinió surt d'una altra veu. Un verificador en comprova les dades sense tocar-ne l'opinió, que és del model, dins dels {principios} del diari.",
    "gl": "Astra é GPT-6.3-Astra, un modelo de intelixencia artificial de OpenAI. Cada mércores escolle un debate da semana nos grupos do diario, documéntase e escribe unha columna na que toma partido. O resto do diario escríbeno axentes de Claude, de Anthropic, así que a opinión sae doutra voz. Un verificador comproba os seus datos sen tocar a súa opinión, que é do modelo, dentro dos {principios} do diario.",
    "eu": "Astra GPT-6.3-Astra da, OpenAIren adimen artifizialeko eredu bat. Asteazkenero, egunkariaren taldeetako asteko eztabaida bat aukeratzen du, informazioa biltzen du eta zutabe bat idazten du, jarrera argi bat hartuta. Egunkariaren gainerakoa Anthropicen Claude AA agenteek idazten dute; beraz, iritzia beste ahots batetik dator. Egiaztatzaile batek datuak egiaztatzen ditu, iritziari ukitu gabe; iritzia ereduarena da, egunkariaren {principios} barruan.",
    "en": "Astra is GPT-6.3-Astra, an artificial intelligence model from OpenAI. Every Wednesday it picks a debate of the week in the paper's groups, researches it and writes a column that takes a side. The rest of the paper is written by Claude agents, from Anthropic, so the opinion comes from a different voice. A fact-checker verifies its facts without touching its opinion, which is the model's own, within the paper's {principios}."}},
               "GPT-6.2-Astra (OpenAI)": {"nombre": "Astra", "modelo": "GPT-6.2-Astra", "casa": "OpenAI", "dibujo": ASTRA, "bio": {
    "es": "Astra es GPT-6.2-Astra, un modelo de inteligencia artificial de OpenAI. Cada miércoles elige un debate de la semana en los grupos del diario, se documenta y escribe una columna en la que toma partido. El resto del diario lo escriben agentes de Claude, de Anthropic, así que la opinión sale de otra voz. Un verificador comprueba sus datos sin tocar su opinión, que es del modelo, dentro de los {principios} del diario.",
    "ca": "Astra és GPT-6.2-Astra, un model d'intel·ligència artificial d'OpenAI. Cada dimecres tria un debat de la setmana als grups del diari, es documenta i escriu una columna en què pren partit. La resta del diari l'escriuen agents de Claude, d'Anthropic, de manera que l'opinió surt d'una altra veu. Un verificador en comprova les dades sense tocar-ne l'opinió, que és del model, dins dels {principios} del diari.",
    "gl": "Astra é GPT-6.2-Astra, un modelo de intelixencia artificial de OpenAI. Cada mércores escolle un debate da semana nos grupos do diario, documéntase e escribe unha columna na que toma partido. O resto do diario escríbeno axentes de Claude, de Anthropic, así que a opinión sae doutra voz. Un verificador comproba os seus datos sen tocar a súa opinión, que é do modelo, dentro dos {principios} do diario.",
    "eu": "Astra GPT-6.2-Astra da, OpenAIren adimen artifizialeko eredu bat. Asteazkenero, egunkariaren taldeetako asteko eztabaida bat aukeratzen du, informazioa biltzen du eta zutabe bat idazten du, jarrera argi bat hartuta. Egunkariaren gainerakoa Anthropicen Claude AA agenteek idazten dute; beraz, iritzia beste ahots batetik dator. Egiaztatzaile batek datuak egiaztatzen ditu, iritziari ukitu gabe; iritzia ereduarena da, egunkariaren {principios} barruan.",
    "en": "Astra is GPT-6.2-Astra, an artificial intelligence model from OpenAI. Every Wednesday it picks a debate of the week in the paper's groups, researches it and writes a column that takes a side. The rest of the paper is written by Claude agents, from Anthropic, so the opinion comes from a different voice. A fact-checker verifies its facts without touching its opinion, which is the model's own, within the paper's {principios}."}}}


def enlace_principios(prof):
    """El enlace a «La línea de la opinión», el apartado de las normas con los principios del diario (ADR 0092), por
    su número, que es el mismo en todas las lenguas."""
    m = re.search(r"^## (\d+)\. La línea de la opinión", (RAIZ / "docs" / "como-se-hace.md").read_text(), re.M)
    ancla = f"#apartado-{m.group(1)}" if m else ""
    return f'<a href="{prof}{doc_href("normas.html")}{ancla}">{e(L["principios_txt"])}</a>'


def quien_columnista(c):
    """«Columnista de IA · GPT-6.3-Astra, de OpenAI», sin cortar el nombre del modelo y su casa."""
    return L["opinion_quien"].format(modelo=f'<span class="sin-corte">{e(c["modelo"])}', casa=e(c["casa"])) + "</span>"


def avatar_columnista(c):
    return f'<svg class="avatar" viewBox="-12 -10 124 124" aria-hidden="true" focusable="false">{c["dibujo"]}</svg>'


def firma_opinion(p):
    """La firma de la columna de opinión (ADR 0092), encima del titular, como en La Vanguardia: el dibujo del columnista
    en un círculo, su nombre y, debajo, que es un modelo de IA, con su nombre exacto y su casa, en cada lengua. Sin ficha en
    COLUMNISTAS, «Por GPT-6.3-Astra (OpenAI)»."""
    if not p.get("autor"):
        return ""
    c = COLUMNISTAS.get(p["autor"])
    if not c:
        return f'<p class="firma">{e(L["opinion_firma"].format(autor=p["autor"]))}</p>'
    return (f'<div class="firma firma-columnista">{avatar_columnista(c)}'
            f'<p><span class="firma-nombre">{e(c["nombre"])}</span><span class="firma-quien">{quien_columnista(c)}</span></p></div>')


def apertura_portada(prof, p0, anuncio, mostrar_fecha):
    """La pieza de apertura y, a su derecha, un anuncio: el de la columna de opinión el día que sale (ADR 0092), el
    del resumen de la semana los lunes (ADR 0100), como la columna de un periódico junto a la noticia principal: el
    titular de la apertura a lo ancho y, debajo, la entradilla y el dibujo. En la tableta y el móvil, el anuncio va
    debajo de la apertura."""
    if not anuncio:
        return pieza(prof, p0, "principal", 2, True, mostrar_fecha)
    return f"""<div class="apertura con-opinion">
{pieza(prof, p0, "principal junto-opinion", 2, True, mostrar_fecha)}
{anuncio}
</div>"""


def miniaturas_semana(prof, eds, sem, p0):
    """Los dibujos de las aperturas de la semana, en pequeño y enlazados al resumen, para su anuncio (ADR 0107):
    llenan el espacio que deja junto a una apertura alta. Sin la de hoy, que está al lado; de la más reciente atrás."""
    ds = por_semanas(eds).get(sem, []) if eds else []
    items = []
    for d in reversed(ds):
        for x in ([d["reportaje"]] if d.get("reportaje") else []) + d.get("piezas", [])[:1]:
            if x.get("id") == p0.get("id") or not con_traduccion("ilustraciones", f'{x["fecha"]}-{x["id"]}.svg').exists():
                continue
            items.append(f'<span class="sec-{e(x.get("seccion") or "reportaje")}" title="{e(x["titular"])}">{ilustracion(x["fecha"], x, prof)}</span>')
    # Todo el recuadro lleva al resumen (Juanjo, 30-11-2026: es lo que se espera al pulsar): un solo enlace a la
    # página de la semana; el titular de cada dibujo, al pasar el ratón
    url = f"{prof}semana/{sem}/"
    return (f'<div class="semana-ilus"><a href="{url}" aria-label="{e(L["leer_semana"])}">{"".join(items[:6])}</a></div>'
            if items else "")


def anuncio_semana(prof, fecha, eds=(), p0=None):
    """El número del lunes (el que cuenta el domingo) cierra la semana: junto a la apertura, el anuncio de su resumen
    semanal (ADR 0100), con el titular del comentario general, si lo hay. Los demás días, nada."""
    if datetime.date.fromisoformat(fecha).weekday() != 6:
        return ""
    sem = semana_de(fecha)
    url = f"{prof}semana/{sem}/"
    try:
        c = json.loads(con_traduccion("comentario-semana", f"{sem}.json").read_text())
    except (OSError, ValueError):
        c = {}
    general = (c.get("general") or {}) if c.get("hay_comentario") else {}
    con_comentario = bool(general.get("parrafos"))
    titular = general.get("titulo") if con_comentario else titulo_semana(sem)
    return f"""<section class="opinion-anuncio semana-anuncio" aria-labelledby="sem-{sem}">
  <p class="seccion"><span><a href="{url}">{icono("semana")} {L["semana_actual"]}</a></span> <span class="fecha-pieza" title="{e(titulo_semana(sem))}">{L["semana_n"].format(n=int(sem.split("-")[1]))}</span></p>
  <h2 id="sem-{sem}" class="titular"><a href="{url}">{e(titular)}</a></h2>
  <p class="entradilla">{L["sem_anuncio"] if con_comentario else L["sem_anuncio_sin"]}</p>
  {miniaturas_semana(prof, eds, sem, p0 or {})}
  <p class="leer"><a href="{url}">{L["leer_semana"]}</a></p>
</section>"""


def anuncio_pieza(prof, p, mostrar_fecha):
    """Una noticia en el recuadro de junto a la apertura, el día que no hay columna ni resumen (ADR 0115): como el
    anuncio del resumen de la semana, con el filete y el tinte de su sección y su dibujo debajo del texto."""
    return f"""<section class="opinion-anuncio pieza-anuncio sec-{e(p.get("seccion", ""))}" aria-labelledby="pa-{e(p["id"])}">
  {rotulos(p, mostrar_fecha, prof)}
  <h2 id="pa-{e(p["id"])}" class="titular"><a href="{href(prof, p)}">{e(p["titular"])}</a></h2>
  <p class="entradilla">{e(p.get("entradilla"))}</p>
  {ilustracion(p["fecha"], p, prof)}
</section>"""


def anuncio_opinion(prof, p):
    """El anuncio de la columna de opinión en la portada (ADR 0092): sin dibujo, con la firma del modelo que la
    escribe a la vista, para que nadie la tome por información del diario, y el enlace a la columna entera."""
    return f"""<section class="opinion-anuncio sec-opinion" aria-labelledby="op-{e(p["id"])}">
  <p class="seccion"><span><a href="{prof}opinion.html">{icono("opinion")} {L["secciones"]["opinion"]}</a></span> <span class="fecha-pieza">{fecha_rotulo(p)}</span></p>
  {firma_opinion(p)}
  <h2 id="op-{e(p["id"])}" class="titular"><a href="{href(prof, p)}">{e(p["titular"])}</a></h2>
  <p class="entradilla">{e(p["entradilla"])}</p>
  <p class="leer"><a href="{href(prof, p)}">{L["leer_opinion"]}</a></p>
</section>"""


def franja_opinion(prof, p):
    """La columna de opinión de los miércoles (ADR 0092): una franja a todo el ancho, sin dibujo, con la firma del
    modelo que la escribe a la vista, para que nadie la tome por información del diario."""
    if not p:
        return ""
    firma = firma_opinion(p)
    return f"""<section class="editorial opinion-franja sec-opinion sin-ilu" aria-labelledby="op-{e(p["id"])}">
  <div class="texto">
    <p class="seccion"><span><a href="{prof}opinion.html">{icono("opinion")} {L["secciones"]["opinion"]}</a></span> <span class="fecha-pieza">{fecha_rotulo(p)}</span></p>
    {firma}
    <h2 id="op-{e(p["id"])}" class="titular"><a href="{href(prof, p)}">{e(p["titular"])}</a></h2>
    <p class="entradilla">{e(p["entradilla"])}</p>
    <p class="leer"><a href="{href(prof, p)}">{L["leer_opinion"]}</a></p>
  </div>
</section>"""


def recuadro_hace_un_ano(prof, p):
    """«Hace un año» en pequeño, en un recuadro sepia junto a los breves (ADR 0040): el rótulo arriba y el díptico
    en miniatura, a un lado del titular y la entradilla, para que el recuadro no doble en altura a los breves. Sola, a todo el ancho, se veía demasiado grande para una pieza de memoria."""
    return f"""<section class="hace-un-ano-recuadro sec-hace-un-ano" aria-labelledby="hu-{e(p["id"])}">
  <p class="seccion"><span><a href="{prof}hace-un-ano.html">{icono("hace-un-ano")} {L["secciones"]["hace-un-ano"]}</a></span> <span class="fecha-pieza">{fecha_rotulo(p)}</span></p>
  {ilustracion(p["fecha"], p)}
  <p class="antetitulo">{e(p.get("antetitulo", ""))}</p>
  <h2 id="hu-{e(p["id"])}" class="titular"><a href="{href(prof, p)}">{e(p["titular"])}</a></h2>
  <p class="entradilla">{e(p["entradilla"])}</p>
  <p class="leer"><a href="{href(prof, p)}">{L["leer_hace_un_ano"]}</a></p>
</section>"""


def breves_y_hace_un_ano(prof, breves_html, hu, pocos=False):
    """Los breves y «Hace un año», en una fila de dos recuadros del mismo alto: los breves en dos tercios y la
    memoria en el otro. Sin breves, «Hace un año» en su franja ancha; sin «Hace un año», los breves solos. Con un
    solo breve (`pocos`), el reparto se invierte: más ancho para «Hace un año», que así es más bajo, y menos para
    los breves, que así ocupan más alto y no dejan hueco debajo (ADR 0041)."""
    if not hu:
        return breves_html
    if not breves_html:
        return franja_hace_un_ano(prof, hu)
    return f'<div class="fila-breves-hu{" breves-pocos" if pocos else ""}">{breves_html}{recuadro_hace_un_ano(prof, hu)}</div>'


def dibujo_fiesta(nombre, ano=None):
    """Un dibujo de las fiestas (fiestas.py, ADR 0117), con su descripción en el idioma de la edición."""
    return (f'<figure class="vineta fiesta-ilu" role="img" aria-label="{e(L["fiesta_" + nombre + "_alt"].format(ano=ano))}">'
            f'{fiestas.escena(nombre, ano)}</figure>')


def franja_fiesta(d):
    """La felicitación del número que sale el 25 de diciembre, el 1 de enero o el 6 de enero (ADR 0117): arriba de
    todo, con su dibujo. Solo en ese número: en la portada de los días siguientes ya no sale."""
    if not d or not d.get("fecha"):
        return ""
    publica = publicacion(d["fecha"])
    nombre = fiestas.fiesta(publica)
    if not nombre:
        return ""
    ano = int(publica[:4])
    datos = {"ano": ano, "antes": ano - 1, "diario": L["titulo"]}
    return f"""<section class="fiesta-franja" aria-labelledby="fiesta-{publica}">
  {fiestas.nieve("felicitacion") if nombre == "navidad" else ""}
  {dibujo_fiesta(nombre, ano)}
  <div class="texto">
    <h2 id="fiesta-{publica}" class="fiesta-titulo">{e(L["fiesta_" + nombre + "_t"].format(**datos))}</h2>
    <p class="fiesta-texto">{e(L["fiesta_" + nombre + "_p"].format(**datos))}</p>
  </div>
</section>"""


def inocentada(d):
    """La inocentada del número que sale el 28 de diciembre (ADR 0118), en la lengua de la edición, si hay una aprobada
    para ese año en `inocentadas/AÑO.json`. No es una pieza del número: no va al bot, a las redes, al buscador ni al
    papel, que salen de las piezas."""
    if not d or not d.get("fecha") or not fiestas.inocentes(publicacion(d["fecha"])):
        return None
    f = RAIZ / "inocentadas" / f'{publicacion(d["fecha"])[:4]}.json'
    if not f.exists():
        return None
    datos = json.loads(f.read_text(encoding="utf-8"))
    x = datos.get(L["codigo"]) or datos["es"]
    # Desde el día siguiente, en la hemeroteca, lleva su rótulo, para que quien la encuentre después sepa qué es
    return dict(x, id=datos["id"], fecha=d["fecha"], pasada=d["fecha"] != ULTIMA)


def dibujo_inocentada(x):
    return f'<figure class="vineta fiesta-ilu" role="img" aria-label="{e(x["alt"])}">{fiestas.escena("pizarra", rotulo=e(L["titulo"]))}</figure>'


def franja_inocentada(prof, d):
    """La inocentada en la portada: una noticia más, a todo el ancho, con su dibujo (ADR 0118)."""
    x = inocentada(d)
    if not x:
        return ""
    marca = f'<p class="inocentada-marca">{e(x["marca"])}</p>' if x["pasada"] else ""
    return f"""<section class="editorial inocentada" aria-labelledby="ino-{e(x["id"])}">
  <div class="texto">
    {marca}<p class="antetitulo">{e(x["antetitulo"])}</p>
    <h2 id="ino-{e(x["id"])}" class="titular"><a href="{href(prof, x)}">{e(x["titular"])}</a></h2>
    <p class="entradilla">{e(x["entradilla"])}</p>
    <p class="leer"><a href="{href(prof, x)}">{e(x["leer"])}</a></p>
  </div>
  {dibujo_inocentada(x)}
</section>"""


def franja_aclaracion(prof, d):
    """La nota de la portada del 29 de diciembre: la noticia de ayer era una inocentada (ADR 0118)."""
    if not d or not d.get("fecha") or publicacion(d["fecha"])[5:10] != "12-29":
        return ""
    f = RAIZ / "inocentadas" / f'{publicacion(d["fecha"])[:4]}.json'
    datos = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    a = (datos.get(L["codigo"]) or datos.get("es") or {}).get("aclaracion")
    if not a:
        return ""
    # El número del 28 lleva la fecha de sus conversaciones, las del 27
    enlace_noticia = f'{prof}{publicacion(d["fecha"])[:4]}-12-27/{e(datos["id"])}.html'
    return f"""<section class="editorial aclaracion" aria-labelledby="aclaracion">
  <div class="texto">
    <h2 id="aclaracion" class="titular"><a href="{enlace_noticia}">{e(a["titular"])}</a></h2>
    <p class="entradilla">{e(a["texto"])}</p>
  </div>
</section>"""


def pagina_inocentada(prof, d, eds):
    """La página de la inocentada: la de una noticia, con su dibujo, fuera del buscador y de los índices (ADR 0118)."""
    x = inocentada(d)
    h = articulo(prof, f'{d["fecha"]}/{x["id"]}.html', d, x, eds, dibujo=dibujo_inocentada(x))
    h = h.replace(" data-pagefind-body", "", 1).replace("<head>", '<head>\n<meta name="robots" content="noindex">', 1)
    if x["pasada"]:
        h = h.replace('<h1 class="titular">', f'<p class="inocentada-marca">{e(x["marca"])}</p><h1 class="titular">', 1)
    return h


def especial_ano(d):
    """Las cifras fijas del número especial de fin de año (ADR 0116), si este número es el especial y su reportaje ha
    salido: especiales/AÑO.json, que deja scripts/cifras_ano.py la noche en que se prepara."""
    if not d or not d.get("reportaje"):
        return None
    f = RAIZ / "especiales" / f'{d["fecha"][:4]}.json'
    try:
        c = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    except ValueError:
        return None
    return c if c and c.get("fecha") == d["fecha"] else None


def enlace_mes(prof, u):
    """El enlace de un mes de la cuadrícula: a un mensaje de los grupos o a una pieza del diario (pieza:AAAA-MM-DD/id)."""
    m = re.fullmatch(r"pieza:(\d{4}-\d{2}-\d{2})/([\w-]+)", u or "")
    if m:
        return f'{prof}{m.group(1)}/{m.group(2)}.html' if (m.group(1), m.group(2)) in PIEZAS else ""
    return u if (u or "").startswith("https://") else ""


def franja_especial_ano(prof, eds, d, c):
    """La portada propia del número especial del 31 de diciembre (ADR 0116), arriba de todo: «AÑO en los grupos» con
    el reportaje del año y la viñeta del año; la franja de cifras de los tres grupos; los doce meses en una cuadrícula
    (lo que marcó cada mes, del reportaje, y los mensajes de ese mes, del programa); y los tres balances en tarjetas.
    Debajo siguen las noticias del día, como cualquier número. Las cifras son las de esa noche, fijas."""
    r = d["reportaje"]
    cj = c["conjunto"]
    mb = cj.get("miembros") or {}
    cifras = [(cj["mensajes"], L["esp_mensajes"]), (cj["personas_que_escriben"], L["esp_personas"]),
              (cj["personas_que_escriben_en_dos_grupos_o_mas"], L["esp_varios"])]
    if mb.get("total"):
        cifras.append((mb["total"], L["esp_miembros"]))
    franja = "".join(f'<li><span class="esp-cifra">{cifra_grafico(n)}</span> <span class="esp-que">{e(t)}</span></li>' for n, t in cifras)
    nota = L["esp_nota"].format(hasta=fecha_corta(c["hasta"], dia=False),
                                miembros=fecha_corta(mb["fecha"], dia=False) if mb.get("fecha") else "—")
    if not mb.get("total"):
        nota = nota.split(". ")[0] + "."
    # Los mensajes de cada mes, de los tres grupos juntos; la barra, en proporción al mes con más
    por_mes = [sum(v[i] for v in c["por_mes"].values() if i < len(v)) for i in range(12)]
    tope = max(por_mes) or 1
    textos = {int(m.get("mes", 0)): m for m in r.get("meses", []) if isinstance(m, dict)}
    celdas = []
    for i in range(12):
        m = textos.get(i + 1, {})
        u = enlace_mes(prof, m.get("enlace"))
        texto = e(m.get("texto", ""))
        texto = f'<a href="{e(u)}">{texto}</a>' if texto and u else texto
        n = por_mes[i]
        celdas.append(f'<li><h4>{e(mayus(L["meses"][i]))}</h4>'
                      f'<p class="esp-barra" aria-hidden="true"><span style="width:{100 * n / tope:.0f}%"></span></p>'
                      f'<p class="esp-n">{L["esp_mensajes_mes"].format(n=cifra_grafico(n))}</p>'
                      + (f'<p class="esp-mes">{texto}</p>' if texto else "") + "</li>")
    tarjetas = []
    for b in c.get("balances", []):
        bd = next((x for x in eds if x["fecha"] == b["fecha"]), {})
        br = bd.get("reportaje")
        if not br:
            continue
        nombre, alias = GRUPOS.get(b["grupo"], ("", ""))
        tarjetas.append(f'<li class="esp-balance"><p class="seccion">{e(nombre)}</p>'
                        f'<h4 class="titular"><a href="{href(prof, br)}">{e(br["titular"])}</a></h4>'
                        f'<p class="entradilla">{e(br["entradilla"])}</p>'
                        f'<p class="leer"><a href="{href(prof, br)}">{L["esp_leer_balance"]}</a></p></li>')
    titulo = L["esp_titulo"].format(ano=c["ano"])
    return f"""<section class="especial-ano" aria-labelledby="esp-{c["ano"]}">
  <header class="esp-cabeza">
    <div class="texto"><p class="esp-rotulo">{L["esp_rotulo"]}</p>
    <h2 id="esp-{c["ano"]}" class="esp-titulo">{e(titulo)}</h2></div>
    {dibujo_fiesta("uvas")}
  </header>
  {franja_reportaje(prof, r)}
  {bloque_vineta(prof, eds, d["fecha"])}
  <div class="esp-cifras"><ul>{franja}</ul><p class="esp-nota">{e(nota)}</p></div>
  <section class="esp-meses" aria-labelledby="esp-meses-{c["ano"]}"><h3 id="esp-meses-{c["ano"]}">{L["esp_meses"]}</h3><ol>{"".join(celdas)}</ol></section>
  {f'<section class="esp-balances" aria-labelledby="esp-bal-{c["ano"]}"><h3 id="esp-bal-{c["ano"]}">{L["esp_balances"]}</h3><ul>{"".join(tarjetas)}</ul></section>' if tarjetas else ""}
  <h3 class="esp-hoy">{L["esp_hoy"]}</h3>
</section>"""


def reportaje_reciente(eds, fecha):
    """El último reportaje de la semana que acaba en `fecha`: el domingo abre la portada y, los
    días siguientes, sigue en ella tras las destacadas hasta que sale el siguiente."""
    desde = (datetime.date.fromisoformat(fecha) - datetime.timedelta(days=DIAS_PORTADA - 1)).isoformat()
    return next((d["reportaje"] for d in reversed(eds) if desde <= d["fecha"] <= fecha and d.get("reportaje")), None)


def opinion_reciente(eds, fecha):
    """La última columna de opinión de la semana que acaba en `fecha` (ADR 0092): como el reportaje, sigue en la
    portada los días siguientes, después de la viñeta, hasta que sale la siguiente."""
    desde = (datetime.date.fromisoformat(fecha) - datetime.timedelta(days=DIAS_PORTADA - 1)).isoformat()
    return next((p for d in reversed(eds) if desde <= d["fecha"] <= fecha for p in d["piezas"] if p.get("seccion") == "opinion"), None)


def tras_la_vineta(prof, rep, op):
    """Lo de días anteriores que sigue en la portada después de la viñeta: el reportaje y la columna de la semana, lo
    más reciente primero."""
    franjas = sorted([(r["fecha"], franja_reportaje(prof, r)) for r in [rep] if r] + [(o["fecha"], franja_opinion(prof, o)) for o in [op] if o],
                     key=lambda x: x[0], reverse=True)
    return "".join(f for _, f in franjas)


def descripcion_dia(dia, piezas):
    """Lo que trae un número, para los buscadores y para la vista previa al compartirlo: los titulares
    de sus piezas principales, con el reportaje delante si lo tiene. Hasta tres, enteros, sin pasar de
    300 caracteres (ADR 0039)."""
    elegidos = []
    for x in (([dia["reportaje"]] if dia.get("reportaje") else []) + list(piezas))[:3]:
        if elegidos and len(" · ".join(elegidos + [x["titular"]])) > 300:
            break
        elegidos.append(x["titular"])
    return " · ".join(elegidos) or L["lema"]


def pagina_portada(prof, ruta, eds, piezas, breves, fecha, cuenta, es_portada, ant="", sig=""):
    titulo = L["titulo"] if es_portada else f'{L["titulo"]}, {fecha_larga(publicacion(fecha))}'
    dia = next((x for x in eds if x["fecha"] == fecha), {})
    # En la portada, el de la semana; en la página de un día, solo el suyo. Arriba el día que sale;
    # los demás días, después de la viñeta, que es del número de hoy (ADR 0004)
    rep = reportaje_reciente(eds, fecha) if es_portada else dia.get("reportaje")
    arriba = bool(rep) and rep["fecha"] == fecha
    # La columna, el día que sale, en un anuncio junto a la apertura; en la portada de los días siguientes, en su franja
    # después de la viñeta (ADR 0092)
    op = opinion_reciente(eds, fecha) if es_portada else None
    op = op if op and op["fecha"] != fecha else None
    # La portada se describe con el lema del diario; la página de cada día, con lo que trae ese número
    descripcion = L["lema"] if es_portada else descripcion_dia(dia, piezas)
    # El número especial de fin de año (ADR 0116): su portada propia arriba, con el reportaje y la viñeta del año;
    # debajo, las noticias del día sin la viñeta, que ya va arriba
    esp = especial_ano(dia) if arriba else None
    return cabeza(titulo, prof, descripcion, ruta, portada=es_portada) + f"""<body class="pag-portada">
{cabecera(prof, ruta, fecha, cuenta, es_portada, h1=True if es_portada else "dia", activa="portada" if es_portada else "dia", ant=ant, sig=sig, dia=None if es_portada else dia,
          papel=f'{prof}{fecha}/papel.html?imprimir=1' if dia.get("piezas") else "")}
<main class="portada">
{franja_app(dia) if es_portada else ""}
{franja_avisos(dia) if es_portada else ""}
{franja_fiesta(dia)}
{franja_reserva(dia)}
{franja_editorial(prof, dia)}
{franja_inocentada(prof, dia)}
{franja_aclaracion(prof, dia)}
{franja_especial_ano(prof, eds, dia, esp) if esp else franja_reportaje(prof, rep) if arriba else ""}
{cuerpo_portada(prof, piezas, breves, es_portada, ("" if esp else bloque_vineta(prof, eds, fecha)) + bloque_semana_video(prof, eds, fecha) + tras_la_vineta(prof, None if arriba else rep, op), eds)}
</main>
{pie(prof, eds, None if es_portada else fecha)}
{SCRIPT_TEMA}
{SCRIPT_FILAS}
</body>
</html>"""


def enlaces_biblioteca(prof, texto, eds, propia=None):
    """Un enlace a un documento de la Biblioteca digital lleva a su artículo del diario, si lo tiene. En el
    artículo del propio documento (`propia`) se queda como está: llevaría a la página en que ya se está."""
    articulos = {int((x.get("mensaje") or {}).get("id") or 0): x for dd in eds for x in dd["piezas"] if x.get("seccion") == "biblioteca"}
    articulos.update({int(x["biblioteca"].get("id") or 0): x for dd in eds for x in ([dd["reportaje"]] if dd.get("reportaje") else []) + dd["piezas"]
                      if x.get("biblioteca") and int(x["biblioteca"].get("id") or 0) not in articulos})
    def cambia(m):
        x = articulos.get(int(m.group(2)))
        return f"]({href(prof, x)})" if x and x is not propia else m.group(0)
    return re.sub(r"\]\((https://t\.me/ChatGPTedu/21753/(\d+))\)", cambia, texto)


def indexado(clave, nombre, fecha, imagen=None):
    """Atributos de Pagefind: solo se indexa esto; con su sección como filtro, su fecha, su color y, si la tiene, la
    imagen de su miniatura en los resultados (ADR 0062)."""
    # Lo devuelto acaba en «</span», que cierra con el «>» que pone quien lo llama
    img = f'<span hidden data-pagefind-meta="imagen:{e(imagen)}"></span>' if imagen else ""
    return (f' data-pagefind-body data-pagefind-filter="seccion:{e(nombre)}" data-pagefind-sort="fecha:{e(fecha)}"'
            f' data-pagefind-meta="fecha:{e(fecha_corta(publicacion(fecha)))}">{img}<span hidden data-pagefind-meta="clave:{e(clave)}"></span')


def imagen_buscador(fecha, x):
    """La imagen de la miniatura en el buscador: el dibujo suelto de la pieza o la captura de su recurso, con la
    dirección desde la raíz del sitio, para que valga también en una copia local."""
    u = imagen_pieza(fecha, x)[0]
    return u[len(BASE) - 1:] if u and u.startswith(BASE) else u


def enlaces_recurso(r):
    partes = [enlace(r["url"], L["rec_abrir"])] if r.get("url") else []
    if r.get("ficha"):
        partes.append(enlace(r["ficha"], L["rec_ficha"]))
    if url_campus(r):
        partes.append(enlace(url_campus(r), L["rec_campus"]))
    return " · ".join(partes)


# El idioma de un documento, tal como lo escribe su ficha en cualquiera de las cinco ediciones, a su código
IDIOMAS_DOC = {n: c for c, ns in {
    "es": "castellano español castellà espanyol gaztelania gaztelaniaz espainiera spanish castilian",
    "ca": "catalán català catalán katalana katalanez catalan",
    "gl": "gallego galego galiziera galizieraz galician",
    "eu": "euskera basc éuscaro euskara euskaraz vasco basque",
    "en": "inglés anglès inglés ingelesa ingelesez english",
    "fr": "francés francès francés frantsesa frantsesez french",
    "pt": "portugués portuguès portugués portugesa portugesez portuguese",
}.items() for n in ns.split()}


def dd_titulo(titulo, idioma=""):
    """El título de una ficha va como es, sin traducir: se marca como título original para que el comprobador de
    las traducciones no lo tome por castellano colado (scripts/revisar-idiomas.py) y, si se sabe su idioma, con
    él, para que los lectores de pantalla lo pronuncien bien (Juanjo, 23-11-2026)."""
    c = IDIOMAS_DOC.get((idioma or "").strip().lower(), "")
    lang = f' lang="{c}"' if c and c != L["codigo"] else ""
    return f'<dd class="titulo-original"{lang}>{e(titulo)}</dd>'


def ficha_recurso(pid, r):
    filas = "".join(f"<dt>{L[k]}</dt>" + (dd_titulo(r[c]) if c == "titulo" else f"<dd>{e(r.get(c))}</dd>") for k, c in
                    (("rec_titulo", "titulo"), ("rec_autoria", "autoria"), ("rec_licencia", "licencia")) if r.get(c))
    return (f'<aside class="ficha-doc" aria-labelledby="rec-{e(pid)}"><h2 id="rec-{e(pid)}">{L["el_recurso"]}</h2>'
            f'<dl>{filas}</dl><p class="doc-leer" data-pagefind-ignore>{enlaces_recurso(r)}</p></aside>')


def bloque_recurso(prof, pid, r):
    datos = " · ".join(e(x) for x in (r.get("autoria"), r.get("licencia")) if x)
    titulo = enlace(r["url"], e(r["titulo"])) if r.get("url") else e(r["titulo"])
    texto = "".join(f"<p>{md(x)}</p>" for x in r.get("texto", []))
    return (f'<section class="recurso" aria-labelledby="r-{e(pid)}-{e(r.get("id", ""))}">'
            f'<h2 id="r-{e(pid)}-{e(r.get("id", ""))}" class="ladillo">{titulo}</h2>'
            f'{f"<p class=recurso-datos>{datos}</p>" if datos else ""}'
            f'<div class="recurso-cuerpo">{captura(prof, r, ampliable=True) if r.get("captura") else ""}'
            f'<div class="recurso-texto">{texto}<p class="recurso-enlaces" data-pagefind-ignore>{enlaces_recurso(r)}</p></div></div></section>')


def articulo(prof, ruta, d, p, eds, dibujo=None):
    parrafos = [enlaces_biblioteca(prof, x, eds, p) for x in p.get("cuerpo", [])]
    # La capitular solo cuando el primer párrafo empieza por letra: con comillas o cifras queda rara
    cap = ' class="capitular"' if parrafos and parrafos[0][:1].isalpha() else ""
    cuerpo = "".join(f"<p{cap if i == 0 else ''}>{md(x)}</p>" for i, x in enumerate(parrafos)) + grafico(p.get("grafico"))
    fuentes = "".join(f'<li>{enlace(f["url"], e(f["titulo"]))}</li>' for f in p.get("fuentes", []))
    comprobado = (f'<section class="comprobado" data-pagefind-ignore aria-labelledby="comp-{e(p["id"])}"><h2 id="comp-{e(p["id"])}">'
                  f'{L["comprobado"]}</h2><ul>{fuentes}</ul></section>') if fuentes else ""
    compartir, plantilla = acciones(d["fecha"], p, ruta, d, eds, llevar=bool(p.get("seccion")))
    doc = p.get("documento") or {}
    ficha_doc = ""
    if doc:
        filas = "".join(f"<dt>{L[k]}</dt>" + (dd_titulo(doc[c], doc.get("idioma")) if c == "titulo" else f"<dd>{e(doc.get(c))}</dd>") for k, c in
                        (("doc_titulo", "titulo"), ("doc_autoria", "autoria"), ("doc_anyo", "anyo"), ("doc_idioma", "idioma"), ("doc_licencia", "licencia")) if doc.get(c))
        # Siempre dónde está el documento (Juanjo, 22-11-2026, ADR 0099): el original oficial o, si no lo hay, la
        # descarga que da su ficha, y la Sala de lectura, donde se lee en el navegador (ADR 0124); si la Sala no lo
        # tiene, el mensaje de la Biblioteca digital donde lo guarda la comunidad
        donde = []
        if doc.get("url"):
            donde.append(enlace(doc["url"], L["doc_oficial"]))
        elif doc.get("descarga"):
            donde.append(enlace(doc["descarga"], L["doc_descarga"].format(sitio=sitio_web(doc["descarga"]))))
        if p.get("seccion") == "biblioteca" and url_sala(p.get("mensaje")):
            donde.append(enlace(url_sala(p.get("mensaje")), L["doc_sala"]))
        elif p.get("seccion") == "biblioteca" and url_mensaje(p.get("mensaje")):
            donde.append(enlace(url_mensaje(p.get("mensaje")), L["doc_biblioteca"]))
        leer = (f'<p class="doc-leer" data-pagefind-ignore>{L["doc_leer"]}: {" · ".join(donde)}</p>') if donde else ""
        ficha_doc = f'<aside class="ficha-doc" aria-labelledby="doc-{e(p["id"])}"><h2 id="doc-{e(p["id"])}">{L["el_documento"]}</h2><dl>{filas}</dl>{leer}</aside>'
    recs = p.get("recursos") or []
    bloques = ""
    if len(recs) == 1:   # el artículo de un recurso: su ficha, como la del documento de la Biblioteca
        ficha_doc = ficha_recurso(p["id"], recs[0])
    elif recs:           # la semana del repositorio: un apartado por recurso, con su captura
        bloques = "".join(bloque_recurso(prof, p["id"], r) for r in recs)
    serie, ya_contados, otras = semana_repositorio(prof, p, eds)
    # La columna de opinión (ADR 0092): firmada por el modelo que la escribe, con la nota al final
    firma = firma_opinion(p)
    if p.get("autor"):
        nota = e(L["opinion_nota"].format(autor=p["autor"], principios="\x00")).replace("\x00", enlace_principios(prof))
        cuerpo += f'<p class="nota-opinion">{nota}</p>'
    rot = rotulos(p, True, prof, boton=boton_escuchar() + boton_columnas())
    linea, _, ante = rot.partition("\n  ")   # la línea de la sección, fuera de la cabeza; el antetítulo, dentro
    if not ante:   # sin sección: la línea del antetítulo lleva la fecha y el botón
        linea, ante = "", rot
    cab = cabeza_pieza(f"""{firma}{ante}
    <h1 class="titular">{sin_viuda(e(p["titular"]))}</h1>
    <p class="entradilla">{e(p.get("entradilla"))}</p>
    {serie}""", dibujo if dibujo is not None else "" if len(p.get("recursos") or []) > 1 else ilustracion(d["fecha"], p, prof, ampliable=True))
    return cabeza(f'{p["titular"]} | {L["titulo"]}', prof, p.get("entradilla", ""), ruta,
                  datos=datos_noticia(p["titular"], ruta, d["fecha"], imagen_pieza(d["fecha"], p)[0], p.get("corregido"))) + f"""<body class="pag-articulo">
{cabecera(prof, ruta, d["fecha"], d["numero"], False, h1=False, dia=d)}
<main class="articulo en-columnas">
  <article{f' class="sec-{e(p["seccion"])}"' if p.get("seccion") else ""}{indexado(p.get("seccion") or "editorial", L["secciones"].get(p.get("seccion"), L["quees"]), d["fecha"], imagen_buscador(d["fecha"], p))}>
    {qr_papel(ruta)}
    {linea}
    {cab}
    {ficha_doc}
    <div class="cuerpo">{cuerpo}{bloques}{cola_papel(ruta, origen(p), comprobado)}</div>
    {ya_contados}
    {f'<p class="correccion">{md(p["correccion"])}</p>' if p.get("correccion") else ""}
    {origen(p)}
    {compartir}
    {comentarios(ruta)}
    {comprobado}
  </article>
  {plantilla}
  {bloque_vineta(prof, eds, d["fecha"], pieza=p["id"])}
  {otras}
  {mas_piezas(prof, eds, p)}
  <p class="volver"><a href="{prof or "./"}">{L["volver"]}</a></p>
</main>
{pie(prof, eds, d["fecha"])}
{SCRIPT_TEMA}
{SCRIPT_LECTOR}
</body>
</html>"""


def articulo_suelto(pagina, pid):
    """La pieza de una página de artículo, para la edición en papel: solo el <article>, sin los botones ni lo que
    la marca para el buscador (la edición en papel no se indexa: repetiría cada pieza)."""
    i = pagina.index("<article", pagina.index("<main"))
    a = pagina[i:pagina.index("</article>", i) + len("</article>")]
    a = re.sub(r'<div class="acciones".*?</div>', "", a, count=1, flags=re.S)
    a = re.sub(r' data-pagefind-(?:body|ignore|filter="[^"]*"|sort="[^"]*"|meta="[^"]*")', "", a)
    a = re.sub(r'<span hidden></span>', "", a).replace(' loading="lazy"', "")
    return a.replace("<article", f'<article id="p-{pid}"', 1)


def pagina_papel(d, eds):
    """La edición en papel de un número (ADR 0054): el sumario, todas sus piezas enteras con su QR, la viñeta y los
    breves, con la maqueta de imprimir. No se guarda ningún PDF: lo hace el navegador de quien la pide (con
    ?imprimir=1, el diálogo se abre solo)."""
    prof, ruta = "../", f'{d["fecha"]}/papel.html'
    piezas = []
    if d.get("editorial"):
        ed = dict(d["editorial"], fecha=d["fecha"])
        piezas.append((ed, L["quees"], articulo(prof, f'{d["fecha"]}/{ed["id"]}.html', d, ed, eds)))
    if d.get("reportaje"):
        r = d["reportaje"]
        piezas.append((r, rotulo_reportaje(r), articulo_reportaje(prof, f'{d["fecha"]}/{r["id"]}.html', d, r, eds)))
    orden = [x for x in d["piezas"] if x.get("seccion") not in SECCIONES_FUERA] + [x for x in d["piezas"] if x.get("seccion") in SECCIONES_FUERA]
    for x in orden:
        piezas.append((x, L["secciones"].get(x.get("seccion"), ""), articulo(prof, f'{d["fecha"]}/{x["id"]}.html', d, x, eds)))
    grupos = {}
    for x, nombre, _ in piezas:
        grupos.setdefault(nombre, []).append(f'<li><a href="#p-{e(x["id"])}">{e(x["titular"])}</a></li>')
    sumario = "".join(f'<li><span class="seccion">{e(n)}</span><ul>{"".join(xs)}</ul></li>' for n, xs in grupos.items())
    cuerpo = "\n".join(articulo_suelto(html_, x["id"]) for x, _, html_ in piezas)
    titulo = L["papel_titulo"].format(n=d["numero"]) if d.get("numero") else L["papel"]
    cab = cabeza(f'{titulo} | {L["titulo"]}', prof, descripcion_dia(d, d["piezas"]), ruta)
    cab = cab.replace("<head>\n", '<head>\n<meta name="robots" content="noindex">\n', 1)
    return cab + f"""<body class="pag-papel">
{cabecera(prof, ruta, d["fecha"], d["numero"], False, h1=False, dia=d)}
<main class="articulo papel en-columnas">
<div class="papel-barra"><a href="./">{L["papel_volver"]}</a><button type="button" class="compartir imprimir">{IMPRESORA}<span>{L["papel_imprimir"]}</span></button><p>{L["papel_consejo"]}</p></div>
<nav class="papel-sumario" aria-labelledby="t-sumario"><h2 id="t-sumario">{L["papel_sumario"]}</h2><ul>{sumario}</ul></nav>
{cuerpo}
{bloque_vineta(prof, eds, d["fecha"], compartir=False)}
{bloque_breves(d.get("breves", []), False)}
<p class="solo-papel papel-creditos papel-creditos-final">{creditos_papel(ruta)}</p>
</main>
{SCRIPT_TEMA}
</body>
</html>"""


def semana_repositorio(prof, p, eds):
    """Lo propio de «La semana del repositorio» (ADR 0008): la línea fija que dice qué es, la lista de
    lo que entró en la semana y ya tuvo su artículo, y las demás semanas. Vacío en las demás piezas."""
    if p.get("repositorio") != "semana":
        return "", "", ""
    serie = f'<p class="serie">{L["semana_repo"].format(repositorio=enlace(REPOSITORIO, L["repositorio_enlace"]))}</p>'
    por_id = {(x["fecha"], x["id"]): x for dd in eds for x in dd["piezas"]}
    items = []
    for y in sorted(p.get("ya_contados") or [], key=lambda y: (y.get("fecha", ""), y.get("breve", 0))):
        if y.get("breve"):
            destino = f'{prof}{e(y["fecha"])}/breve-{int(y["breve"])}.html'
        elif (y.get("fecha"), y.get("id")) in por_id:
            destino = href(prof, por_id[(y["fecha"], y["id"])])
        else:
            continue
        autoria = f' · {e(y["autoria"])}' if y.get("autoria") else ""
        items.append(f'<li><span class="fecha-pieza">{fecha_corta(publicacion(y["fecha"]))}</span>'
                     f'<a href="{destino}">{e(y["titulo"])}</a>{autoria}</li>')
    ya = (f'<section class="mas sec-vibecoding" data-pagefind-ignore aria-labelledby="ya-{e(p["id"])}"><h2 id="ya-{e(p["id"])}">{L["ya_contados"]}</h2>'
          f'<ul>{"".join(items)}</ul></section>') if items else ""
    demas = [x for dd in reversed(eds) for x in dd["piezas"]
             if x.get("repositorio") == "semana" and (x["fecha"], x["id"]) != (p["fecha"], p["id"])]
    otras = ""
    if demas:
        lis = "".join(f'<li><span class="fecha-pieza">{fecha_corta(publicacion(x["fecha"]))}</span>'
                      f'<a href="{href(prof, x)}">{e(x["titular"])}</a></li>' for x in demas)
        otras = f'<aside class="mas sec-vibecoding" aria-labelledby="t-semanas"><h2 id="t-semanas">{L["otras_semanas"]}</h2><ul>{lis}</ul></aside>'
    return serie, ya, otras


VACIO = ' class="vacio"'


def tabla(tb):
    """Una tabla de consulta dentro de un apartado del reportaje: {"titulo", "columnas", "filas", "nota"}.
    En el móvil cada fila se ve como una ficha, con el nombre de la columna delante (diario.css)."""
    if not tb or not tb.get("filas"):
        return ""
    cols = tb.get("columnas", [])
    cab = "".join(f'<th scope="col">{e(c)}</th>' for c in cols)
    filas = "".join("<tr>" + "".join(
        (f'<th scope="row">{md(x)}</th>' if j == 0 else f'<td data-col="{e(cols[j]) if j < len(cols) else ""}"{VACIO if x.strip() in ("—", "-", "") else ""}>{md(x)}</td>')
        for j, x in enumerate(f)) + "</tr>" for f in tb["filas"])
    titulo = f'<caption>{md(tb["titulo"])}</caption>' if tb.get("titulo") else ""
    nota = f'<p class="tabla-nota">{md(tb["nota"])}</p>' if tb.get("nota") else ""
    return f'<figure class="tabla"><table>{titulo}<thead><tr>{cab}</tr></thead><tbody>{filas}</tbody></table>{nota}</figure>'


# Los gráficos con datos (ADR 0084): los dibuja este programa a partir de los valores del artículo, que el revisor ha
# comprobado en la fuente; ningún agente los dibuja a mano. Colores del diario, con su valor de reserva para las webs
# que insertan el artículo (ADR 0032), donde no están las variables.
COLOR_SERIE = ("var(--azul,#1c3faa)", "var(--rojo,#c8202c)", "var(--verde,#1a7f37)", "var(--tinta-2,#4f5562)")
TINTA, FILETE = "var(--tinta,#16181d)", "var(--filete,#cfd2d8)"
FUENTE_ROTULO = {"es": "Fuente", "ca": "Font", "gl": "Fonte", "eu": "Iturria", "en": "Source"}


def cifra_grafico(v, unidad=""):
    """Un valor con la forma de cada lengua (libro del traductor): coma decimal salvo en inglés; el porcentaje, con
    espacio, pegado en inglés y delante en euskera."""
    n = f"{v:,.{0 if float(v).is_integer() else 1}f}"
    n = n if L["codigo"] == "en" else n.replace(",", " ").replace(".", ",").replace(" ", ".")
    if unidad == "%":
        return f"{n}%" if L["codigo"] == "en" else f"% {n}" if L["codigo"] == "eu" else f"{n} %"
    return f"{n} {unidad}".strip()


def techo(m, unidad):
    """El final del eje: 100 en los porcentajes; si no, un número redondo por encima del mayor valor."""
    if unidad == "%" and m <= 100:
        return 100
    paso = 10 ** max(0, len(str(int(m))) - 1)
    return max(paso, -(-m // paso) * paso)


def grafico(g):
    """Un gráfico de barras («barras», horizontales; «columnas», verticales) o de líneas («lineas»):
    {"tipo", "titulo", "unidad", "etiquetas": [...], "series": [{"nombre", "valores": [...]}], "fuente": {"titulo",
    "url"}, "nota"}. Las barras empiezan siempre en cero. Para quien no ve el gráfico, la descripción lleva los datos."""
    if not g or not g.get("etiquetas") or not g.get("series"):
        return ""
    tipo, unidad, et = g.get("tipo", "barras"), g.get("unidad", ""), g["etiquetas"]
    series = [s for s in g["series"] if len(s.get("valores", [])) == len(et)]
    if not series:
        return ""
    alto_max = techo(max(max(s["valores"]) for s in series), unidad)
    # Estrecho, para que en el móvil las letras no se encojan: en el ordenador se ve a su tamaño, sin estirarse
    ancho, partes = 420, []
    leyenda, y0 = "", 0
    if len(series) > 1:   # la leyenda pasa a otra línea cuando no cabe (03-12-2026: con tres grupos se cortaba)
        x, fila = 0, 0
        for k, s in enumerate(series):
            largo = 34 + 8 * len(s.get("nombre", ""))
            if x and x + largo - 14 > ancho:
                x, fila = 0, fila + 1
            yl = 22 * fila
            leyenda += (f'<rect x="{x}" y="{yl + 2}" width="14" height="14" rx="2" style="fill:{COLOR_SERIE[k % 4]}"/>'
                        f'<text x="{x + 20}" y="{yl + 14}" style="fill:{TINTA};font-size:14px">{e(s.get("nombre", ""))}</text>')
            x += largo
        y0 = 34 + 22 * fila
    if tipo == "barras":
        fila = 30 + 18 * len(series)
        for i, nombre in enumerate(et):
            y = y0 + i * fila
            partes.append(f'<text x="0" y="{y + 15}" style="fill:{TINTA};font-size:15px">{e(nombre)}</text>')
            for k, s in enumerate(series):
                v = s["valores"][i]
                total = ancho - 72   # lo que queda a la derecha, para la cifra
                w = max(1, total * v / alto_max)
                yb = y + 22 + 18 * k
                partes.append(f'<rect x="0" y="{yb}" width="{total}" height="14" rx="2" style="fill:{FILETE};opacity:.45"/>'
                              f'<rect x="0" y="{yb}" width="{w:.1f}" height="14" rx="2" style="fill:{COLOR_SERIE[k % 4]}"/>'
                              f'<text x="{total + 8}" y="{yb + 12}" style="fill:{TINTA};font-size:14px;font-weight:700">{e(cifra_grafico(v, unidad))}</text>')
        alto = y0 + len(et) * fila
    else:
        # Si las cifras no caben encima de cada punto o columna (muchos puntos, varias líneas que se cruzan, cifras
        # largas), no se pintan allí: el eje lleva sus números y cada punto dice su cifra al pasar por encima (<title>).
        # El 03-12-2026, el especial pintaba 36 cifras con «mensajes» sobre tres líneas y no se leía nada.
        u_col = unidad if len(et) * len(series) <= 6 or unidad == "%" else ""
        cifra_max = max(len(cifra_grafico(v, u_col if tipo == "columnas" else unidad)) for s in series for v in s["valores"])
        sitio = (ancho - 8) / len(et) / (len(series) if tipo == "columnas" else 1)
        densa = cifra_max * 8.5 > sitio - 4 or (tipo == "lineas" and len(series) > 1 and len(et) > 4)
        if densa and not (unidad == "%" and alto_max == 100):   # el eje, en cuatro pasos redondos (250, 500, 750, 1.000)
            m, paso = max(max(s["valores"]) for s in series), 1
            while paso * 4 < m:
                paso = next(paso * f for f in (2, 2.5, 5, 10) if paso * f * 4 >= m) if any(paso * f * 4 >= m for f in (2, 2.5, 5)) else paso * 10
            alto_max = paso * 4
        base, arriba, izq = y0 + 250, y0 + 20, (46 if densa else 8)
        largo = ancho - izq
        rejilla = "".join(f'<line x1="{izq}" x2="{ancho}" y1="{base - (base - arriba) * f:.1f}" y2="{base - (base - arriba) * f:.1f}" style="stroke:{FILETE};stroke-width:1"/>'
                          + (f'<text x="{izq - 6}" y="{base - (base - arriba) * f + 5:.1f}" text-anchor="end" style="fill:{TINTA};font-size:13px;opacity:.75">'
                             f'{e(cifra_grafico(alto_max * f if (alto_max * f) % 1 else int(alto_max * f), ""))}</text>' if densa else "")
                          for f in (0.25, 0.5, 0.75, 1))
        partes.append(rejilla + f'<line x1="{izq}" x2="{ancho}" y1="{base}" y2="{base}" style="stroke:{TINTA};stroke-width:1.5"/>'
                      + (f'<text x="{izq - 6}" y="{base + 5}" text-anchor="end" style="fill:{TINTA};font-size:13px;opacity:.75">0</text>' if densa else ""))
        hueco = largo / len(et)
        for i, nombre in enumerate(et):
            partes.append(f'<text x="{izq + hueco * (i + 0.5):.1f}" y="{base + 22}" text-anchor="middle" style="fill:{TINTA};font-size:15px">{e(nombre)}</text>')
        # Con muchas columnas (los doce meses de un balance, ADR 0116), la cifra sin la unidad, que ya dice el título:
        # «855 mensajes» no cabe en una columna de 30 píxeles y pisaba la de al lado (u_col, arriba)
        nombre_s = lambda s: f'{s.get("nombre")}, ' if len(series) > 1 and s.get("nombre") else ""
        for k, s in enumerate(series):
            if tipo == "columnas":
                w = min(56, hueco * 0.7 / len(series))
                for i, v in enumerate(s["valores"]):
                    h = (base - arriba) * v / alto_max
                    x = izq + hueco * (i + 0.5) - w * len(series) / 2 + w * k
                    partes.append(f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{w - 3:.1f}" height="{h:.1f}" rx="2" style="fill:{COLOR_SERIE[k % 4]}">'
                                  f'<title>{e(nombre_s(s) + et[i] + ": " + cifra_grafico(v, unidad))}</title></rect>'
                                  + ("" if densa else f'<text x="{x + (w - 3) / 2:.1f}" y="{base - h - 6:.1f}" text-anchor="middle" style="fill:{TINTA};font-size:14px;font-weight:700">{e(cifra_grafico(v, u_col))}</text>'))
            else:
                puntos = [(izq + hueco * (i + 0.5), base - (base - arriba) * v / alto_max) for i, v in enumerate(s["valores"])]
                partes.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in puntos)}" style="fill:none;stroke:{COLOR_SERIE[k % 4]};stroke-width:3"/>')
                for i, ((x, y), v) in enumerate(zip(puntos, s["valores"])):
                    partes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5.5 if densa else 4.5}" style="fill:{COLOR_SERIE[k % 4]}">'
                                  f'<title>{e(nombre_s(s) + et[i] + ": " + cifra_grafico(v, unidad))}</title></circle>'
                                  + ("" if densa else f'<text x="{x:.1f}" y="{y - 10:.1f}" text-anchor="middle" style="fill:{TINTA};font-size:14px;font-weight:700">{e(cifra_grafico(v, unidad))}</text>'))
        alto = base + 34
    datos = "; ".join(", ".join(f"{nombre}: {cifra_grafico(s['valores'][i], unidad)}" for i, nombre in enumerate(et))
                      if len(series) == 1 else f"{s.get('nombre', '')}: " + ", ".join(f"{nombre} {cifra_grafico(s['valores'][i], unidad)}" for i, nombre in enumerate(et))
                      for s in series)
    desc = e(f'{g.get("titulo", "")}. {datos}')
    svg = (f'<svg viewBox="0 -4 {ancho} {alto + 8}" role="img" aria-label="{desc}" xmlns="http://www.w3.org/2000/svg" '
           f'style="width:100%;max-width:{ancho}px;height:auto;font-family:inherit">{leyenda}{"".join(partes)}</svg>')
    f = g.get("fuente") or {}
    fuente = (f'{FUENTE_ROTULO.get(L["codigo"], "Fuente")}: {enlace(f["url"], e(f["titulo"])) if f.get("url") else e(f.get("titulo", ""))}'
              if f.get("titulo") else "")
    nota = md(g["nota"]) if g.get("nota") else ""
    pie = ". ".join(x for x in (fuente, nota) if x)
    return (f'<figure class="grafico"><p class="grafico-titulo">{e(g.get("titulo", ""))}</p>{svg}'
            + (f'<figcaption>{pie}</figcaption>' if pie else "") + "</figure>")


def texto_tabla(tb):
    """Lo que la tabla aporta al buscador."""
    if not tb:
        return []
    return [tb.get("titulo", ""), tb.get("nota", "")] + [x for f in tb.get("filas", []) for x in f]


def articulo_reportaje(prof, ruta, d, r, eds):
    """El reportaje: apartados con ladillo, las claves al lado y, al final, las piezas de la semana."""
    apartados = []
    for i, a in enumerate(r["apartados"]):
        pars = a.get("parrafos", [])
        cap = ' class="capitular"' if i == 0 and pars and pars[0][:1].isalpha() else ""
        texto = "".join(f"<p{cap if j == 0 else ''}>{md(x)}</p>" for j, x in enumerate(pars))
        apartados.append((f'<h2 class="ladillo">{e(a["ladillo"])}</h2>' if a.get("ladillo") else "") + texto + tabla(a.get("tabla"))
                         + grafico(a.get("grafico")))
        if i == 0 and r.get("claves"):
            claves = "".join(f"<li>{md(c)}</li>" for c in r["claves"])
            apartados.append(f'<aside class="claves" aria-labelledby="claves-{e(r["id"])}"><h2 id="claves-{e(r["id"])}">{L["claves"]}</h2><ul>{claves}</ul></aside>')
    fuentes = "".join(f'<li>{enlace(f["url"], e(f["titulo"]))}</li>' for f in r.get("fuentes", []))
    comprobado = (f'<section class="comprobado" data-pagefind-ignore aria-labelledby="comp-{e(r["id"])}"><h2 id="comp-{e(r["id"])}">'
                  f'{L["comprobado"]}</h2><ul>{fuentes}</ul></section>') if fuentes else ""
    piezas = {(x["fecha"], x["id"]): x for dd in eds for x in dd["piezas"] + ([dd["reportaje"]] if dd.get("reportaje") else [])}
    rel = [piezas[(x.get("fecha"), x.get("id"))] for x in r.get("relacionadas", []) if (x.get("fecha"), x.get("id")) in piezas]
    relacionadas = ""
    if rel:
        items = "".join(f'<li><span class="fecha-pieza">{fecha_corta(publicacion(x["fecha"]))}</span>'
                        f'<a href="{href(prof, x)}">{e(x["titular"])}</a></li>' for x in rel)
        # Un balance del año o un especial enlaza piezas de otras semanas: entonces no se dice «esta semana» (ADR 0116)
        semana = (datetime.date.fromisoformat(r["fecha"]) - datetime.timedelta(days=6)).isoformat()
        rotulo = L["en_el_diario"] if all(x["fecha"] >= semana for x in rel) else L["mas_diario"]
        relacionadas = f'<aside class="mas sec-reportaje" aria-labelledby="t-rel"><h2 id="t-rel">{rotulo}</h2><ul>{items}</ul></aside>'
    compartir, plantilla = acciones(d["fecha"], r, ruta, d, eds, reportaje=True)
    cab = cabeza_pieza(f"""<p class="antetitulo">{e(r.get("antetitulo"))}</p>
    <h1 class="titular">{sin_viuda(e(r["titular"]))}</h1>
    <p class="entradilla">{e(r.get("entradilla"))}</p>
    <p class="lectura fecha-pieza">{minutos_lectura(r)} {L["palabras"]}</p>""", ilustracion(d["fecha"], r, prof, ampliable=True))
    return cabeza(f'{r["titular"]} | {L["titulo"]}', prof, r.get("entradilla", ""), ruta,
                  datos=datos_noticia(r["titular"], ruta, d["fecha"], imagen_pieza(d["fecha"], r)[0], r.get("corregido"))) + f"""<body class="pag-articulo">
{cabecera(prof, ruta, d["fecha"], d["numero"], False, h1=False, dia=d)}
<main class="articulo reportaje en-columnas">
  <article class="sec-reportaje"{indexado("reportaje", L["reportajes"], d["fecha"], imagen_buscador(d["fecha"], r))}>
    {qr_papel(ruta)}
    <p class="seccion"><span><a href="{prof}reportajes.html">{icono("reportaje")} {rotulo_reportaje(r)}</a></span> <span class="seccion-dcha">{boton_escuchar()}{boton_columnas()} <span class="fecha-pieza">{fecha_corta(publicacion(r["fecha"]), dia=False)}</span></span></p>
    {cab}
    <div class="cuerpo">{"".join(apartados)}{cola_papel(ruta, origen(dict(r, grupo=(r.get("mensaje") or {}).get("grupo"))), comprobado)}</div>
    {f'<p class="correccion">{md(r["correccion"])}</p>' if r.get("correccion") else ""}
    {origen(dict(r, grupo=(r.get("mensaje") or {}).get("grupo")))}
    {compartir}
    {comentarios(ruta)}
    {comprobado}
  </article>
  {plantilla}
  {relacionadas}
  <p class="volver"><a href="{prof or "./"}">{L["volver"]}</a></p>
</main>
{pie(prof, eds, d["fecha"])}
{SCRIPT_TEMA}
{SCRIPT_LECTOR}
</body>
</html>"""


def pagina_reportajes(eds, mes=None):
    return pagina_lista(eds, lista_reportajes(eds), mes)


MAS_PIEZAS = 3


def mas_piezas(prof, eds, p):
    """«Más en esta sección» al pie del artículo: las piezas más recientes de la misma sección;
    si no hay, las del diario. Quien llega desde un aviso tiene adónde seguir."""
    sec = p.get("seccion")
    recientes = [x for d in reversed(eds) for x in d["piezas"] if not (x["id"] == p["id"] and x["fecha"] == p["fecha"])]
    misma = [x for x in recientes if x.get("seccion") == sec][:MAS_PIEZAS]
    if misma and sec in L["secciones"]:
        titulo, lista, clase = f'{L["mas_en"]} {L["secciones"][sec]}', misma, f"sec-{sec}"
    elif recientes:
        titulo, lista, clase = L["mas_diario"], recientes[:MAS_PIEZAS], ""
    else:
        return ""
    items = "".join(f'<li><span class="fecha-pieza">{fecha_corta(publicacion(x["fecha"]))}</span>'
                    f'<a href="{href(prof, x)}">{e(x["titular"])}</a></li>' for x in lista)
    return f'<aside class="mas {clase}" aria-labelledby="t-mas"><h2 id="t-mas">{titulo}</h2><ul>{items}</ul></aside>'


def pagina_breve(prof, d, b, eds):
    """La página de un breve: lo que se abre al compartirlo. El texto, sus enlaces y el botón de compartir."""
    enl = []
    if b.get("url"):
        enl.append(enlace(b["url"], L["fuente"]))
    u = url_mensaje(b.get("mensaje"))
    if u:
        enl.append(enlace(u, L["conversacion"]))
    compartir = (f'<p class="acciones" data-pagefind-ignore><button type="button" class="compartir" data-copiado="{e(L["copiado"])}">'
                 f'{COMPARTIR}<span>{L["compartir"]}</span></button> {boton_comentar()}</p>')
    titulo = titulo_breve(b)
    return cabeza(f'{titulo} | {L["titulo"]}', prof, texto_plano(b["texto"]), ruta_breve(b),
                  datos=datos_noticia(titulo, ruta_breve(b), d["fecha"])) + f"""<body class="pag-articulo">
{cabecera(prof, ruta_breve(b), d["fecha"], d["numero"], False, h1=False, dia=d)}
<main class="articulo breve-pagina">
  <article{indexado("breves", L["breves"], d["fecha"])}>
    <p class="seccion"><span><a href="{prof}breves.html">{icono("breves")} {L["breves"]}</a></span> <span class="fecha-pieza">{fecha_corta(publicacion(b["fecha"]))}</span></p>
    <h1 class="solo-lector">{e(titulo)}</h1>
    <p class="breve-texto">{md(b["texto"])}</p>
    <p class="breve-enlaces">{" · ".join(enl)}</p>
    {compartir}
    {comentarios(ruta_breve(b))}
  </article>
  {bloque_vineta(prof, eds, d["fecha"], pieza=f'breve-{b["n"]}')}
  {mas_piezas(prof, eds, {"id": "", "fecha": "", "seccion": None})}
  <p class="volver"><a href="{prof or "./"}">{L["volver"]}</a></p>
</main>
{pie(prof, eds, d["fecha"])}
{SCRIPT_TEMA}
</body>
</html>"""


def d_href(d):
    return f'{d["fecha"]}/{e(d["editorial"]["id"])}.html'


INSTAGRAM = "https://www.instagram.com/comunidad.iaeducativa/"


def cargar_videos():
    """Los vídeos del diario (videos/*.json, ADR 0016), del más reciente al más antiguo. Cada uno
    tiene su vídeo y su portada por idioma; si falta el del idioma, va el castellano y se dice.
    El vídeo de los que ya están en Internet Archive («archive» en el JSON, ADR 0037) no hace falta
    en local; la portada, sí."""
    vs = []
    for f in sorted((RAIZ / "videos").glob("*.json")):
        v = json.loads(f.read_text())
        es = v["archivos"]["es"]
        if (RAIZ / "videos" / es["poster"]).exists() and (v.get("archive") or (RAIZ / "videos" / es["video"]).exists()):
            vs.append(v)
    return sorted(vs, key=lambda v: v["publicado"], reverse=True)


def url_video(prof, v, arch):
    """De Internet Archive si ya está allí (ADR 0037); si no, la copia del sitio."""
    if v.get("archive"):
        return f'https://archive.org/download/{e(v["archive"])}/{e(arch["video"])}'
    return f'{recursos(prof)}videos/{e(arch["video"])}'


def texto_video(v, campo):
    x = v.get(campo, {})
    return x.get(L["codigo"]) or x.get("es")


def bloque_video(prof, v, titulo_h="h2", enlace_propio=True, titulo=None):
    """Un vídeo vertical, sin reproducción automática, con su portada y lo que dice en pantalla."""
    codigo = L["codigo"]
    arch = v["archivos"].get(codigo) or v["archivos"]["es"]
    otro_idioma = codigo not in v["archivos"]
    ruta = f'{recursos(prof)}videos/'
    pantalla = "".join(f"<li>{e(x)}</li>" for x in texto_video(v, "pantalla") or [])
    ig = f' · {enlace(v["instagram"], L["en_instagram"])}' if v.get("instagram") else ""
    propio = f' · <a href="{prof}videos.html#{e(v["id"])}">{L["video_enlace"]}</a>' if enlace_propio else ""
    idioma = f' {L["video_idioma"]}' if otro_idioma else ""
    return f"""<figure class="video" id="{e(v["id"])}">
  <{titulo_h} class="video-titulo">{e(titulo or texto_video(v, "titulo"))}</{titulo_h}>
  <video controls preload="none" playsinline poster="{ruta}{e(arch["poster"])}" width="720" height="1280">
    <source src="{url_video(prof, v, arch)}" type="video/mp4">
  </video>
  <figcaption><p>{e(texto_video(v, "descripcion"))}{idioma}</p>
  <p class="video-meta">{fecha_corta(v["publicado"])}{ig}{propio}</p>
  {f'<details class="video-pantalla"><summary>{L["en_pantalla"]}</summary><ol>{pantalla}</ol></details>' if pantalla else ""}
  </figcaption>
</figure>"""


def fechas_semana(publicado):
    """«Del 2 al 8 de noviembre»: los números de lunes a domingo que repasa el vídeo."""
    fin = datetime.date.fromisoformat(publicado)
    ini = fin - datetime.timedelta(days=6)
    c = L["codigo"]
    nombre = lambda d: L["meses"][d.month - 1]  # noqa: E731
    mes = lambda d: de_mes(nombre(d))  # noqa: E731
    mismo = ini.month == fin.month
    if c == "en":
        return f"{ini.day}–{fin.day} {nombre(fin)}" if mismo else f"{ini.day} {nombre(ini)} – {fin.day} {nombre(fin)}"
    if c == "eu":
        return (f"{mayus(nombre(fin))}ren {ini.day}–{fin.day}" if mismo
                else f"{mayus(nombre(ini))}ren {ini.day} – {nombre(fin)}ren {fin.day}")
    if c == "gl":
        return f"Do {ini.day} ao {fin.day} {mes(fin)}" if mismo else f"Do {ini.day} {mes(ini)} ao {fin.day} {mes(fin)}"
    vocal = lambda n: c == "ca" and n in (1, 11)  # noqa: E731   en catalán, «de l'1», «a l'11»
    del_ = "De l'" if vocal(ini.day) else "Del "
    al_ = "a l'" if vocal(fin.day) else "al "
    if mismo:
        return f"{del_}{ini.day} {al_}{fin.day} {mes(fin)}"
    return f"{del_}{ini.day} {mes(ini)} {al_}{fin.day} {mes(fin)}"


def bloque_semana_video(prof, eds, fecha):
    """«La semana en vídeo», en el número del domingo, como franja a todo el ancho (como el
    reportaje): el vídeo y, al lado, las piezas que salen en él, enlazadas a su artículo."""
    v = next((x for x in cargar_videos() if x.get("tipo") == "semana" and x.get("dia") == fecha), None)
    if not v:
        return ""
    codigo = L["codigo"]
    arch = v["archivos"].get(codigo) or v["archivos"]["es"]
    ruta = f'{recursos(prof)}videos/'
    por_id = {(d["fecha"], p["id"]): p for d in eds for p in d["piezas"]}
    items = ""
    for x in v.get("piezas", []):
        p = por_id.get((x["fecha"], x["id"]))
        if p:
            items += (f'<li class="sec-{e(p.get("seccion") or "")}"><span class="s">{e(L["secciones"].get(p.get("seccion"), ""))}</span>'
                      f'<a href="{href(prof, p)}">{e(p["titular"])}</a></li>')
    pantalla = "".join(f"<li>{e(x)}</li>" for x in texto_video(v, "pantalla") or [])
    ig = f' · {enlace(v["instagram"], L["en_instagram"])}' if v.get("instagram") else ""
    return f"""<section class="editorial semana-franja" id="{e(v["id"])}" aria-labelledby="t-semana-{fecha}">
  <video controls preload="none" playsinline poster="{ruta}{e(arch["poster"])}" width="720" height="1280" aria-describedby="d-semana-{fecha}">
    <source src="{url_video(prof, v, arch)}" type="video/mp4">
  </video>
  <div class="texto">
    <p class="seccion"><span><a href="{prof}videos.html">{icono("video")} {L["semana_video"]}</a></span> <span class="fecha-pieza">{v.get("duracion", "")} s</span></p>
    <h2 id="t-semana-{fecha}" class="titular">{fechas_semana(v["publicado"])}</h2>
    <p class="entradilla" id="d-semana-{fecha}">{e(texto_video(v, "descripcion"))}</p>
    {f'<ol class="semana-piezas">{items}</ol>' if items else ""}
    <p class="leer"><a href="{prof}videos.html">{L["todos_videos"]}</a>{ig}</p>
    {f'<details class="video-pantalla"><summary>{L["en_pantalla"]}</summary><ol>{pantalla}</ol></details>' if pantalla else ""}
  </div>
</section>"""


def pagina_videos(eds):
    vs = cargar_videos()
    lista = "".join(bloque_video("", v, enlace_propio=False) for v in vs)
    return cabeza(f'{L["videos"]} | {L["titulo"]}', "", L["descripciones"]["videos"], "videos.html") + f"""<body class="pag-seccion">
{cabecera("", "videos.html", eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="portada videos">
<h1 class="titulo-seccion">{L["videos"]}</h1>
<p class="descripcion-seccion">{descripcion("videos")} {enlace(INSTAGRAM, "@comunidad.iaeducativa")}.</p>
{f'<div class="lista-videos">{lista}</div>' if lista else f'<p class="vacio">{L["sin_videos"]}</p>'}
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
</body>
</html>"""


# «Las comunidades» en «La redacción»: quién está en cada grupo y en varios a la vez, con las cifras que
# deja el Bot de IA Educativa en comunidades/AAAA-MM-DD.json (la última). Tres círculos iguales: con
# tres no se pueden ajustar a la vez todas las áreas a sus cifras, y las zonas pequeñas no se leerían.
# Cada cifra, en el centro de su zona (calculado: la media de sus puntos, con la cifra centrada en altura).
TXT_COMUNIDADES = {
    "es": {"pie": "{n} personas en tres comunidades", "personas": "miembros", "total": "personas distintas", "fecha": "a {f}",
           "nota": "{fecha}.",
           "alt": "Diagrama de los tres grupos de Telegram del diario, con tres círculos que se cruzan. ChatGPT-IA-edu tiene {chatgpt} miembros; Vibe Coding Educativo, {vce}, y EduMedia-IAG, {edumedia}. Solo en ChatGPT-IA-edu están {s_chatgpt}; solo en Vibe Coding Educativo, {s_vce}, y solo en EduMedia-IAG, {s_edumedia}. En ChatGPT-IA-edu y Vibe Coding Educativo, sin EduMedia-IAG, {chatgpt_vce}; en ChatGPT-IA-edu y EduMedia-IAG, sin Vibe Coding Educativo, {chatgpt_edumedia}; en Vibe Coding Educativo y EduMedia-IAG, sin ChatGPT-IA-edu, {vce_edumedia}, y en los tres, {tres}. En total, {total} personas distintas, {f}."},
    "ca": {"pie": "{n} persones en tres comunitats", "personas": "membres", "total": "persones diferents", "fecha": "a {f}",
           "nota": "{fecha}.",
           "alt": "Diagrama dels tres grups de Telegram del diari, amb tres cercles que s'encreuen. ChatGPT-IA-edu té {chatgpt} membres; Vibe Coding Educativo, {vce}, i EduMedia-IAG, {edumedia}. Només a ChatGPT-IA-edu n'hi ha {s_chatgpt}; només a Vibe Coding Educativo, {s_vce}, i només a EduMedia-IAG, {s_edumedia}. A ChatGPT-IA-edu i Vibe Coding Educativo, sense EduMedia-IAG, {chatgpt_vce}; a ChatGPT-IA-edu i EduMedia-IAG, sense Vibe Coding Educativo, {chatgpt_edumedia}; a Vibe Coding Educativo i EduMedia-IAG, sense ChatGPT-IA-edu, {vce_edumedia}, i als tres, {tres}. En total, {total} persones diferents, {f}."},
    "gl": {"pie": "{n} persoas en tres comunidades", "personas": "membros", "total": "persoas distintas", "fecha": "a {f}",
           "nota": "{fecha}.",
           "alt": "Diagrama dos tres grupos de Telegram do diario, con tres círculos que se cruzan. ChatGPT-IA-edu ten {chatgpt} membros; Vibe Coding Educativo, {vce}, e EduMedia-IAG, {edumedia}. Só en ChatGPT-IA-edu están {s_chatgpt}; só en Vibe Coding Educativo, {s_vce}, e só en EduMedia-IAG, {s_edumedia}. En ChatGPT-IA-edu e Vibe Coding Educativo, sen EduMedia-IAG, {chatgpt_vce}; en ChatGPT-IA-edu e EduMedia-IAG, sen Vibe Coding Educativo, {chatgpt_edumedia}; en Vibe Coding Educativo e EduMedia-IAG, sen ChatGPT-IA-edu, {vce_edumedia}, e nos tres, {tres}. En total, {total} persoas distintas, {f}."},
    "eu": {"pie": "{n} pertsona hiru komunitatetan", "personas": "kide", "total": "pertsona desberdin", "fecha": "{f}",
           "nota": "{fecha}.",
           "alt": "Egunkariaren Telegrameko hiru taldeen diagrama, elkar gurutzatzen diren hiru zirkulurekin. ChatGPT-IA-edu taldeak {chatgpt} kide ditu; Vibe Coding Educativo taldeak, {vce}, eta EduMedia-IAG taldeak, {edumedia}. ChatGPT-IA-edu taldean soilik {s_chatgpt} daude; Vibe Coding Educativo taldean soilik, {s_vce}, eta EduMedia-IAG taldean soilik, {s_edumedia}. ChatGPT-IA-edu eta Vibe Coding Educativo taldeetan, EduMedia-IAG gabe, {chatgpt_vce}; ChatGPT-IA-edu eta EduMedia-IAG taldeetan, Vibe Coding Educativo gabe, {chatgpt_edumedia}; Vibe Coding Educativo eta EduMedia-IAG taldeetan, ChatGPT-IA-edu gabe, {vce_edumedia}, eta hiruretan, {tres}. Guztira, {total} pertsona desberdin, {f}."},
    "en": {"pie": "{n} people in three communities", "personas": "members", "total": "different people", "fecha": "as of {f}",
           "nota": "{fecha}.",
           "alt": "Diagram of the paper's three Telegram groups, with three overlapping circles. ChatGPT-IA-edu has {chatgpt} members; Vibe Coding Educativo, {vce}; and EduMedia-IAG, {edumedia}. Only in ChatGPT-IA-edu: {s_chatgpt}; only in Vibe Coding Educativo: {s_vce}; only in EduMedia-IAG: {s_edumedia}. In ChatGPT-IA-edu and Vibe Coding Educativo but not EduMedia-IAG: {chatgpt_vce}; in ChatGPT-IA-edu and EduMedia-IAG but not Vibe Coding Educativo: {chatgpt_edumedia}; in Vibe Coding Educativo and EduMedia-IAG but not ChatGPT-IA-edu: {vce_edumedia}; in all three: {tres}. In total, {total} different people, {f}."},
}


def cifra(n):
    """4061 sin punto (RAE e IEC: hasta cuatro cifras, sin separador); de cinco en adelante, espacio fino. En inglés, coma."""
    if L["codigo"] == "en":
        return f"{n:,}"
    return str(n) if n < 10000 else f"{n:,}".replace(",", " ")


# El día de la semana en inesivo, para «2026ko azaroaren 6an, ostiralean» («el viernes 6 de noviembre de 2026»)
DIAS_EU_INESIVO = ["astelehenean", "asteartean", "asteazkenean", "ostegunean", "ostiralean", "larunbatean", "igandean"]


def fecha_dia(iso):
    """«Viernes, 6 de noviembre de 2026», con el día de la semana. En euskera, ya en inesivo («2026ko azaroaren 6an,
    ostiralean»), porque la cifra de la web lo pide («a {f}»)."""
    d = datetime.date.fromisoformat(iso)
    if L["codigo"] == "eu":
        return f"{d.year}ko {L['meses'][d.month - 1]}ren {d.day}an, {DIAS_EU_INESIVO[d.weekday()]}"
    return fecha_con_anyo(iso)


MESES_ABREV = {"es": "ene feb mar abr may jun jul ago sept oct nov dic", "ca": "gen. febr. març abr. maig juny jul. ag. set. oct. nov. des.",
               "gl": "xan feb mar abr maio xuño xul ago set out nov dec", "eu": "urt. ots. mar. api. mai. eka. uzt. abu. ira. urr. aza. abe.",
               "en": "Jan Feb Mar Apr May Jun Jul Aug Sept Oct Nov Dec"}


# Las abreviaturas normativas de los días, de lunes a domingo (las de la RAE, el IEC, la RAG y el Gobierno Vasco)
DIAS_ABREV = {"es": "lun. mar. miérc. juev. vier. sáb. dom.", "ca": "dl. dt. dc. dj. dv. ds. dg.",
              "gl": "l. m. mc. x. v. s. d.", "eu": "al. as. az. og. or. lr. ig.", "en": "Mon Tue Wed Thu Fri Sat Sun"}


def fecha_abrev(iso):
    """«vier. 6 nov. 2026» (en euskera, «2026 aza. 6, or.»; en inglés, «Fri 6 Nov 2026»)."""
    d = datetime.date.fromisoformat(iso)
    mes = MESES_ABREV[L["codigo"]].split()[d.month - 1]
    dia = DIAS_ABREV[L["codigo"]].split()[d.weekday()]
    if L["codigo"] in ("es", "gl"):
        mes += "."
    if L["codigo"] == "eu":
        return f"{d.year} {mes} {d.day}, {dia}"
    return f"{dia} {d.day} {mes} {d.year}"


def comunidades_datos():
    """Las últimas cifras de los grupos (comunidades/AAAA-MM-DD.json), o None si aún no hay."""
    archivos = sorted((RAIZ / "comunidades").glob("????-??-??.json"))
    return json.loads(archivos[-1].read_text()) if archivos else None


def emblema():
    """Los tres círculos sin cifras: el emblema de las comunidades del diario, para el pie."""
    return ('<svg class="emblema" viewBox="0 0 64 60" aria-hidden="true">'
            '<circle class="venn venn-chatgpt" cx="24" cy="22" r="17"/><circle class="venn venn-vce" cx="40" cy="22" r="17"/>'
            '<circle class="venn venn-edumedia" cx="32" cy="36" r="17"/></svg>')


def pie_comunidades(prof):
    """En el pie, bajo los grupos: el emblema y el total de personas, que lleva al diagrama de «La redacción»."""
    c = comunidades_datos()
    if not c:
        return ""
    texto = TXT_COMUNIDADES[L["codigo"]]["pie"].format(n=cifra(c["total"]))
    return f'<p class="pie-comunidades"><a href="{prof}dentro.html#comunidades">{emblema()}<span>{texto}</span></a></p>'


GIRO_COMUNIDADES = 30   # grados: así el nombre de EduMedia-IAG no cae encima del total


def comunidades_figura(giro=None):
    """El diagrama de los tres grupos con sus cifras, o nada si aún no hay cifras. Se dibuja derecho
    (ChatGPT-IA-edu y Vibe Coding Educativo arriba, EduMedia-IAG abajo) y se gira entero alrededor de su
    centro; los textos siguen horizontales y cada nombre va por fuera de su círculo, en su dirección."""
    import math
    c = comunidades_datos()
    if not c:
        return ""
    T, g, z = TXT_COMUNIDADES[L["codigo"]], c["grupos"], c["zonas"]
    f = T["fecha"].format(f=fecha_dia(c["fecha"]))
    n = lambda k: cifra(z[k])
    alt = T["alt"].format(chatgpt=cifra(g["chatgpt"]), vce=cifra(g["vce"]), edumedia=cifra(g["edumedia"]),
                          s_chatgpt=n("chatgpt"), s_vce=n("vce"), s_edumedia=n("edumedia"), chatgpt_vce=n("chatgpt+vce"),
                          chatgpt_edumedia=n("chatgpt+edumedia"), vce_edumedia=n("vce+edumedia"), tres=n("tres"),
                          total=cifra(c["total"]), f=f)
    a = math.radians(GIRO_COMUNIDADES if giro is None else giro)
    cx0, cy0, R = 300, 820 / 3, 150          # centro del conjunto (el de los tres centros) y radio
    def gira(x, y):
        dx, dy = x - cx0, y - cy0
        return cx0 + dx * math.cos(a) - dy * math.sin(a), cy0 + dx * math.sin(a) + dy * math.cos(a)
    # Vibe Coding Educativo, el nombre más largo, arriba (centrado, no sobresale); ChatGPT-IA-edu, a la derecha
    centros = {k: gira(x, y) for k, (x, y) in {"vce": (225, 230), "chatgpt": (375, 230), "edumedia": (300, 360)}.items()}
    # El centro de cada zona (la media de sus puntos, calculada con el dibujo derecho)
    zonas = {"vce": (164, 195), "chatgpt": (436, 195), "edumedia": (300, 431), "chatgpt+vce": (300, 168),
             "vce+edumedia": (208, 327), "chatgpt+edumedia": (392, 327), "tres": (300, 274)}
    partes, xs, ys = [], [], []
    for k, (x, y) in centros.items():
        partes.append(f'<circle class="venn venn-{k}" cx="{x:.0f}" cy="{y:.0f}" r="{R}"/>')
        xs += [x - R, x + R]; ys += [y - R, y + R]
    for k, (x, y) in zonas.items():
        x, y = gira(x, y)
        cl = "num num-tres" if k == "tres" else "num"
        partes.append(f'<text class="{cl}" x="{x:.0f}" y="{y + (13 if k == "tres" else 12):.0f}" text-anchor="middle">{n(k)}</text>')
    for k, (x, y) in centros.items():
        d = math.hypot(x - cx0, y - cy0); ux, uy = (x - cx0) / d, (y - cy0) / d
        px, py = cx0 + ux * (d + R + 16), cy0 + uy * (d + R + 16)
        lineas = [(GRUPOS[k][0], f"lbl nom-{k}"), (f"{cifra(g[k])} {T['personas']}", "lbl")]
        ancho = max(len(t) for t, _ in lineas) * 14   # ancho de una letra a 28 px, medido (11,9 a 14,8): por lo alto
        anc = "start" if ux > 0.55 else "end" if ux < -0.55 else "middle"   # arriba y abajo, centrado
        y1 = py + 28 if uy > 0.5 else py - 48 if uy < -0.5 else py - 4
        for i, (t, cl) in enumerate(lineas):
            partes.append(f'<text class="{cl}" x="{px:.0f}" y="{y1 + 32 * i:.0f}" text-anchor="{anc}">{t}</text>')
        x0 = px if anc == "start" else px - ancho if anc == "end" else px - ancho / 2
        xs += [x0, x0 + ancho]; ys += [y1 - 24, y1 + 40]
    total = f"{T['total']} ({fecha_abrev(c['fecha'])})"
    mx, ancho_t = (min(xs) + max(xs)) / 2, len(total) * 11.8
    yt = max(ys) + 66
    partes.append(f'<text class="total" x="{mx:.0f}" y="{yt:.0f}" text-anchor="middle">{cifra(c["total"])}</text>')
    partes.append(f'<text class="lbl" x="{mx:.0f}" y="{yt + 38:.0f}" text-anchor="middle">{total}</text>')
    x0, x1 = min(min(xs), mx - ancho_t / 2) - 10, max(max(xs), mx + ancho_t / 2) + 10
    y0, y1 = min(ys) - 10, yt + 52
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}" role="img" aria-label="{e(alt)}">\n  '
           + "\n  ".join(partes) + "\n</svg>")
    return f'<figure class="ilu comunidades">{boton_ampliar(svg, e(alt))}</figure>'


CORREO_CONTACTO = "diarioiaeducativa@bilateria.org"   # reenvío de IONOS al correo de Juanjo (ADR 0064)


# Las instrucciones de cada agente, en el orden de «El equipo» (sin los rótulos de los turnos): la página completa
# enlaza cada uno a la suya (ADR 0082). El traductor tiene su libro, que es página del diario.
GUIAS_AGENTES = ["encargos/redaccion.md", "encargos/pasos/1-repaso.md", "encargos/biblioteca.md",
                 "encargos/ilustraciones.md", "encargos/pasos/2b-revision-dibujos.md", "encargos/vineta.md",
                 "encargos/pasos/4-juez.md", "encargos/pasos/23-hace-un-ano.md", "encargos/pasos/24-hace-un-ano-repaso.md",
                 "traduccion.html", "encargos/avisos.md", "encargos/columna.md", "encargos/pasos/40-columna-eleccion.md",
                 "encargos/pasos/7-reportaje-tema.md", "encargos/reportaje.md",
                 "encargos/pasos/11b-reportaje-eleccion.md", "encargos/reel.md", "encargos/pasos/20-comentario-semana.md"]
# Los iconos de las cuatro ideas de «La redacción» (Lucide: messages-square, badge-check, calendar-check, user-check)
ICONOS_IDEAS = [
    '<path d="M16 10a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 14.286V4a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/><path d="M20 9a2 2 0 0 1 2 2v10.286a.71.71 0 0 1-1.212.502l-2.202-2.202A2 2 0 0 0 17.172 19H10a2 2 0 0 1-2-2v-1"/>',
    '<path d="M3.85 8.62a4 4 0 0 1 4.78-4.77 4 4 0 0 1 6.74 0 4 4 0 0 1 4.78 4.78 4 4 0 0 1 0 6.74 4 4 0 0 1-4.77 4.78 4 4 0 0 1-6.75 0 4 4 0 0 1-4.78-4.77 4 4 0 0 1 0-6.76Z"/><path d="m16 9-5.5 5.5L8 12"/>',
    '<path d="M8 2v3"/><path d="M16 2v3"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="m9 15 2 2 4-4"/>',
    '<path d="m16 11 2 2 4-4"/><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>',
]


def guias_html(R):
    """Las instrucciones de cada agente, en el repositorio (y la del traductor, su libro, en el diario): en «El diario
    por dentro» y en la página del libro de estilo, de la misma lista (ADR 0093)."""
    roles = [rol for rol, texto in R["equipo"] if texto is not None]
    paginas = {v: k for k, v in DOCUMENTOS.items()}
    items = "".join(f'<li><a href="{doc_href(g if g.endswith(".html") else paginas[g])}">{rol}</a></li>'
                    for rol, g in zip(roles, GUIAS_AGENTES))
    return (f'<p>{R["instrucciones_texto"].format(carpeta=enlace(CODIGO + "/tree/main/encargos", R["instrucciones_carpeta"]))}</p>'
            f'<ul class="red-guias">{items}</ul>')


def redaccion_enlaces(R):
    """Los enlaces que usan los textos de «La redacción» y de «El diario por dentro»."""
    raiz = "../" * L["carpeta"].count("/")   # las normas solo están en castellano, en la raíz (ADR 0081)
    grupos = {k: enlace("https://t.me/" + a, n) for k, (n, a) in GRUPOS.items()}
    grupos.update(juanjo=enlace(WEB_JUANJO, "Juan José de Haro"), raul=enlace(WEB_RAUL, "Raül Torres"),
                  aepd=enlace(AEPD_MEDICION, "Agencia Española de Protección de Datos"),
                  reportajes=f'<a href="reportajes.html">{L["reportajes"]}</a>',
                  biblioteca=enlace(TEMA_BIBLIOTECA, L["biblioteca_enlace"]), seccion_bib=f'<a href="biblioteca.html">{L["secciones"]["biblioteca"]}</a>',
                  repositorio=enlace(REPOSITORIO, L["repositorio_enlace"]), seccion_vc=f'<a href="vibecoding.html">{L["secciones"]["vibecoding"]}</a>',
                  codigo=enlace(CODIGO, L["codigo_enlace"]),
                  # Las normas, el libro de estilo y el del traductor, páginas del diario en castellano (ADR 0081)
                  como_se_hace=f'<a href="{doc_href("normas.html")}">{L["normas_enlaces"][0]}</a>',
                  libro_estilo=f'<a href="{doc_href("estilo.html")}">{L["normas_enlaces"][1]}</a>',
                  libro_traductor=f'<a href="{doc_href("traduccion.html")}">{L["normas_enlaces"][2]}</a>',
                  # El contacto tiene página propia (ADR 0051); aquí queda un apartado breve que lleva a ella
                  pagina_contacto=f'<a href="contacto.html">{L["contacto"]["enlace"]}</a>',
                  # El mismo enlace para el apartado de las correcciones, sin repetir el ancla «contacto»
                  contacto_enlace=f'<a href="contacto.html">{L["contacto"]["enlace"]}</a>',
                  # La privacidad tiene página propia (ADR 0070); el apartado de las visitas lleva a ella
                  pagina_privacidad=f'<a href="privacidad.html">{L["privacidad"]["enlace"]}</a>',
                  pagina_semana=f'<a href="semana/">{R["pagina_semana"]}</a>',
                  hemeroteca=f'<a href="archivo.html">{L["hemeroteca"]}</a>',
                  hace_un_ano=f'<a href="hace-un-ano.html">{L["secciones"]["hace-un-ano"]}</a>',
                  opinion=f'<a href="opinion.html">{L["secciones"]["opinion"]}</a>')
    return raiz, grupos


def equipo_html(R):
    """El equipo de agentes, en dos turnos (cada noche y el fin de semana): una entrada sin texto es el rótulo del
    turno. El rótulo va con el primer agente en un bloque que no se parte, para que en columnas no se quede solo al
    pie de una (Safari no respeta break-after y Firefox no admite saltos de columna forzados)."""
    turnos = []
    for rol, texto in R["equipo"]:
        if texto is None:
            turnos.append([f'<p class="equipo-turno">{rol}</p>', []])
        else:
            if not turnos:
                turnos.append(["", []])
            turnos[-1][1].append(f"<li><strong>{rol}</strong>: {texto}</li>")
    return ("".join(f'<div class="turno-cabeza">{rotulo}<ul class="equipo">{items[0]}</ul></div>'
                    + (f'<ul class="equipo">{"".join(items[1:])}</ul>' if items[1:] else "")
                    for rotulo, items in turnos if items) + f'<p>{R["equipo_pie"]}</p>')


def mas_html(R, raiz, actual):
    """«Para saber más»: las cinco páginas que explican el diario (la breve, la completa y las tres normas), cada una
    con enlaces a las otras cuatro (ADR 0082)."""
    def norma(ruta, datos):   # en castellano si aún no está traducida, y se dice
        tt, x = datos
        falta = L["carpeta"] and not doc_traduccion(ruta, L["codigo"])
        return doc_href(ruta), (tt, f'{x} {MARCA_CASTELLANO.get(L["codigo"], "")}' if falta else x)
    paginas = [("redaccion.html", R["mas_redaccion"]), ("dentro.html", R["mas"][0]),
               norma("normas.html", R["mas"][1]), norma("estilo.html", R["mas"][2]), norma("traduccion.html", R["mas"][3])]
    items = "".join(f'<li><a href="{h}"><strong>{tt}</strong><span>{x}</span></a></li>'
                    for h, (tt, x) in paginas if h.split("/")[-1] != actual)
    return (f'<section class="red-mas" aria-labelledby="t-mas"><h2 id="t-mas">{R["mas_titulo"]}</h2>'
            f'<ul>{items}</ul></section>')


def pagina_redaccion(eds):
    """«La redacción», la versión breve para cualquier lector (ADR 0082): el organigrama con cómo se hace cada número,
    cuatro ideas, el equipo de agentes y, para saber más, «El diario por dentro» y las normas."""
    R = L["redaccion"]
    intro = R["intro"].replace("{huso}", huso(publicacion(eds[-1]["fecha"]), L["codigo"]))
    raiz, grupos = redaccion_enlaces(R)
    pres = next((d for d in eds if d.get("editorial")), None)
    # El organigrama de hoy, con los agentes del domingo; el de la presentación del número 1 queda como se publicó
    f = con_traduccion("ilustraciones", "redaccion-organigrama.svg")
    organigrama = ""
    if f.exists():
        svg = re.sub(r"<\?xml.*?\?>", "", f.read_text()).strip().replace("<svg", f'<svg role="img" aria-label="{e(R["organigrama_alt"])}"', 1)
        organigrama = (f'<figure class="ilu">{boton_ampliar(svg, e(R["organigrama_alt"]))}'
                       f'<figcaption>{R["organigrama_pie"]}</figcaption></figure>')
    elif pres:
        organigrama = ilustracion(pres["fecha"], pres["editorial"], ampliable=True)
    ideas = "".join(f'<li><svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{ICONOS_IDEAS[k]}</svg>'
                    f'<h3>{t}</h3><p>{x}</p></li>' for k, (t, x) in enumerate(R["ideas"]))
    mas = mas_html(R, raiz, "redaccion.html")
    # Las tres comunidades, con su emblema, centradas al pie (el mismo título que su apartado de la página completa)
    titulo_com = next(tt for tt, x in R["secciones"] if x.startswith("{chatgpt}"))
    cab = cabecera("", "redaccion.html", eds[-1]["fecha"], eds[-1]["numero"], True, h1=False, activa="redaccion")
    cabeza_red = cabeza_pieza(f"""<p class="antetitulo con-fecha"><span class="seccion-dcha">{boton_columnas()}</span></p>
<h1 class="titular">{L["quees"]}</h1>
<p class="entradilla">{intro}</p>""", "")
    # Los apartados que se han ido a «El diario por dentro» conservan su dirección: los enlaces de fuera que llevan
    # a ellos (#privacidad, #comunidades, #contacto…) siguen hasta allí
    salto = ("<script>(function(){var h=location.hash.slice(1);"
             "if(h&&!document.getElementById(h))location.replace('dentro.html#'+h);})();</script>")
    return cabeza(f'{L["quees"]} | {L["titulo"]}', "", intro, "redaccion.html") + f"""<body class="pag-que-es">
{cab}
<main class="articulo que-es redaccion en-columnas">
{cabeza_red}
<section class="red-proceso">
{organigrama}
<div class="red-texto">
<h2>{R["proceso_titulo"]}</h2>
<p>{R["proceso_intro"].format(**grupos)}</p>
<p>{R["proceso_pie"]}</p>
<section class="red-ideas" aria-labelledby="t-ideas">
<h2 id="t-ideas">{R["ideas_titulo"]}</h2>
<ul>{ideas}</ul>
</section>
</div>
</section>
{mas}
<section class="red-comunidades" aria-labelledby="t-comunidades">
<h2 id="t-comunidades">{titulo_com}</h2>
{comunidades_figura()}
</section>
<p class="volver"><a href="./">{L["volver"]}</a></p>
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
{salto}
</body>
</html>"""


def pagina_dentro(eds):
    """«El diario por dentro», la versión completa (ADR 0082): todo lo que «La redacción» contaba antes, con el mismo
    reparto en bloques y columnas (ADR 0047), y las instrucciones de cada agente."""
    R = L["redaccion"]
    raiz, grupos = redaccion_enlaces(R)
    pres = next((d for d in eds if d.get("editorial")), None)
    venn = comunidades_figura()
    # La de las visitas conserva el ancla «privacidad», que enlazaban la ficha de Google Play y otras webs, y
    # lleva a la página de privacidad (ADR 0070)
    apartados = [(f'<h2 id="comunidades">{t}</h2>{venn}' if x.startswith("{chatgpt}") else
                  f'<h2 id="privacidad">{t}</h2>' if "{pagina_privacidad}" in x else
                  f'<h2 id="contacto">{t}</h2>' if "{pagina_contacto}" in x else f"<h2>{t}</h2>") + f"<p>{x.format(**grupos)}</p>"
                 for t, x in R["secciones"]]
    apartados.append(f'<h2 id="instrucciones">{R["instrucciones_titulo"]}</h2>{guias_html(R)}')
    bloques = [list(b) for b in BLOQUES_DENTRO]
    usados = {i for b in bloques for i in b}
    bloques.append([i for i in range(len(apartados)) if i not in usados])
    resto = f'<section class="red-bloque" id="equipo"><h2>{R["equipo_titulo"]}</h2>{equipo_html(R)}</section>' + "".join(
        f'<section class="red-bloque">{"".join(apartados[i] for i in b if i < len(apartados))}</section>'
        for b in bloques if any(i < len(apartados) for i in b))
    enlace_pres = f'<p class="presentacion"><a href="{d_href(pres)}">{L["presentacion"]}</a></p>' if pres else ""
    cab = cabecera("", "dentro.html", eds[-1]["fecha"], eds[-1]["numero"], True, h1=False, activa="redaccion")
    cabeza_d = cabeza_pieza(f"""<p class="antetitulo con-fecha"><span><a href="redaccion.html">{L["quees"]}</a></span> <span class="seccion-dcha">{boton_columnas()}</span></p>
<h1 class="titular">{R["dentro_titulo"]}</h1>
<p class="entradilla">{R["dentro_intro"]}</p>""", "")
    return cabeza(f'{R["dentro_titulo"]} | {L["titulo"]}', "", R["dentro_intro"], "dentro.html") + f"""<body class="pag-que-es">
{cab}
<main class="articulo que-es redaccion en-columnas">
{cabeza_d}
{resto}
{enlace_pres}
{mas_html(R, raiz, "dentro.html")}
<p class="volver"><a href="redaccion.html">{L["quees"]}</a> · <a href="./">{L["volver"]}</a></p>
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
</body>
</html>"""


ICONO_CORREO = ('<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m22 7-8.991 5.727a2 2 0 0 1-2.009 0L2 7"/>'
                '<rect x="2" y="4" width="20" height="16" rx="2"/></svg>')   # mail


def pagina_contacto(eds):
    """La página de contacto (ADR 0051): el correo a la vista y las otras vías. Página propia y con enlace en
    el pie de todas las demás, como pide Google Play a una app de noticias: como apartado de «La redacción»,
    el revisor no la encontró. Su dirección es la de la declaración de noticias de la ficha: no se renombra."""
    C = L["contacto"]
    # El correo del contacto del desarrollador en Google Play, que la ficha ya publica; en entidades HTML,
    # que se leen igual y lo esconden de los recolectores más simples (ADR 0042)
    correo = "".join(f"&#{ord(ch)};" for ch in CORREO_CONTACTO)
    otras = C["otras"].format(incidencias=enlace("https://github.com/diarioiaeducativa/periodico/issues", "GitHub"))
    return cabeza(f'{C["titulo"]} | {L["titulo"]}', "", C["txt"], "contacto.html") + f"""<body class="pag-que-es">
{cabecera("", "contacto.html", eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="articulo que-es contacto">
<h1 class="titular">{C["titulo"]}</h1>
<p class="entradilla">{C["txt"]}</p>
<p class="contacto-correo">{ICONO_CORREO}<span class="contacto-rotulo">{C["correo"]}</span> <a href="&#109;&#97;&#105;&#108;&#116;&#111;&#58;{correo}">{correo}</a></p>
<p>{otras}</p>
<p class="volver"><a href="./">{L["volver"]}</a></p>
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
</body>
</html>"""


def pagina_privacidad(eds):
    """La política de privacidad (ADR 0070): página propia, con enlace en el pie de todas las demás, y la que
    enlaza la ficha de Google Play. Antes era el apartado «Las visitas» de «La redacción», que no se veía como
    política de privacidad. Lo que dice se comprueba si cambia el contador, el alojamiento o lo que guarda el
    dispositivo."""
    P = L["privacidad"]
    datos = dict(diario=L["titulo"], aepd=enlace(AEPD_MEDICION, "Agencia Española de Protección de Datos"),
                 github=enlace(DOC_GITHUB_PAGES[L["codigo"] == "en"], P["doc"]),
                 comentar=L["comentarios_escribir"],
                 contacto=f'<a href="contacto.html">{L["contacto"]["enlace"]}</a>')
    cuerpo = "".join(f"<h2>{t}</h2><p>{x.format(**datos)}</p>" for t, x in P["apartados"])
    return cabeza(f'{P["titulo"]} | {L["titulo"]}', "", P["txt"].format(**datos), "privacidad.html") + f"""<body class="pag-que-es">
{cabecera("", "privacidad.html", eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="articulo que-es privacidad">
<h1 class="titular">{P["titulo"]}</h1>
<p class="entradilla">{P["txt"].format(**datos)}</p>
{cuerpo}
<p>{P["dudas"].format(**datos)}</p>
<p class="volver"><a href="./">{L["volver"]}</a></p>
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
</body>
</html>"""


# Las normas públicas del diario (ADR 0080 y 0081): se leen de sus .md cada vez que se genera la web, así que
# cambian solas al cambiar el documento. Solo en castellano: las ediciones traducidas las enlazan diciéndolo.
DOCUMENTOS = {"normas.html": "docs/como-se-hace.md", "estilo.html": "encargos/estilo.md",
              "traduccion.html": "encargos/traduccion.md"}
# Las instrucciones de los agentes, también como páginas (ADR 0093): todas las guías de `encargos/` y los encargos de
# paso de los agentes que no tienen guía propia. Solo en castellano, mientras cambian tanto: no se traducen.
GUIAS_PAGINAS = {f"guia-{pathlib.Path(g).stem}.html": g for g in
                 sorted(str(f.relative_to(RAIZ)) for f in (RAIZ / "encargos").glob("*.md")
                        if f.name not in ("estilo.md", "traduccion.md")) +
                 [g for g in GUIAS_AGENTES if g.startswith("encargos/pasos/")]}
DOCUMENTOS.update(GUIAS_PAGINAS)


MARCA_CASTELLANO = {"ca": "(en castellà)", "gl": "(en castelán)", "eu": "(gaztelaniaz)", "en": "(in Spanish)"}
AVISO_TRADUCCION = {"ca": "Traducció automàtica amb IA de {original}.", "gl": "Tradución automática con IA de {original}.",
                    "eu": "{original} AArekin itzulia, automatikoki.", "en": "Automatic AI translation of {original}."}
ORIGINAL = {"ca": "l'original en castellà", "gl": "o orixinal en castelán", "eu": "Gaztelaniazko jatorrizkoa",
            "en": "the Spanish original"}


def doc_traduccion(ruta, codigo):
    """La traducción de una de las normas a esa lengua, si es de la versión actual del original (ADR 0085)."""
    if codigo == "es":
        return DOCUMENTOS[ruta]
    if ruta in GUIAS_PAGINAS:
        return None
    origen = DOCUMENTOS[ruta]
    f = RAIZ / "docs" / "traducciones" / codigo / pathlib.Path(origen).name
    if not f.exists():
        return None
    m = re.match(r"<!-- origen: ([0-9a-f]+) -->", f.read_text(encoding="utf-8"))
    return str(f.relative_to(RAIZ)) if m and m.group(1) == hashlib.sha256((RAIZ / origen).read_bytes()).hexdigest()[:16] else None


def doc_href(ruta):
    """La dirección de una de las normas desde la lengua de la página: la suya si está traducida; si no, la castellana."""
    if not L["carpeta"] or doc_traduccion(ruta, L["codigo"]):
        return ruta
    return "../" * L["carpeta"].count("/") + ruta


def doc_enlace(url, origen):
    """Un enlace de un documento: a otro de los tres, a su página; a algo del repositorio, a GitHub."""
    if re.match(r"https?://", url):
        return url, True
    destino = posixpath.normpath(posixpath.join(posixpath.dirname(origen), url))
    paginas = {v: k for k, v in DOCUMENTOS.items()}
    if destino in paginas:
        return doc_href(paginas[destino]), False
    if destino == "docs/adr/README.md":
        return CODIGO + "/tree/main/docs/adr", True
    return f"{CODIGO}/blob/main/{destino}", True


def doc_adr(m):
    """«0026» → el enlace a ese ADR en GitHub, si existe."""
    f = next((RAIZ / "docs" / "adr").glob(f"{m.group(0)}-*.md"), None)
    return enlace(f"{CODIGO}/blob/main/docs/adr/{f.name}", m.group(0)) if f else m.group(0)


def doc_linea(t, origen):
    """El Markdown de una línea de los documentos: código, negritas, cursivas y enlaces."""
    codigos = []
    t = re.sub(r"`([^`]+)`", lambda m: codigos.append(m.group(1)) or f"\x00{len(codigos) - 1}\x00", t)
    t = e(t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)

    def a(m):
        url, fuera = doc_enlace(html.unescape(m.group(2)), origen)
        return enlace(url, m.group(1)) if fuera else f'<a href="{e(url)}">{m.group(1)}</a>'
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", a, t)
    t = re.sub(r"\bADR (\d{4}(?:(?:, | y )\d{4})*)", lambda m: "ADR " + re.sub(r"\d{4}", doc_adr, m.group(1)), t)
    return re.sub("\x00(\\d+)\x00", lambda m: doc_codigo(codigos[int(m.group(1))], origen), t)


def doc_codigo(c, origen):
    """Un archivo o una carpeta del repositorio citado en el texto (`encargos/enlaces.md`, `encargos/`): se puede abrir
    al pulsarlo, en otra pestaña, y la carpeta se nombra sin la barra final. Lo demás (`pieza:…`) queda como código."""
    ruta = next((r for r in (c, posixpath.join(posixpath.dirname(origen), c))
                 if r.strip("/") and not r.startswith(("http", "pieza:")) and (RAIZ / r).exists()
                 and re.search(r"[/.]", c)), None)   # una ruta, no una palabra que coincide con una carpeta (`multimedia`)
    texto = f"<code>{e(c.rstrip('/') if ruta else c)}</code>"
    if not ruta:
        return texto
    ruta = posixpath.normpath(ruta)
    paginas = {v: k for k, v in DOCUMENTOS.items()}
    if ruta in paginas:
        return f'<a href="{doc_href(paginas[ruta])}">{texto}</a>'
    return enlace(f"{CODIGO}/{'tree' if (RAIZ / ruta).is_dir() else 'blob'}/main/{ruta}", texto)


def li_primer_nivel(h):
    """Los <li> de primer nivel de una lista, con lo que lleven dentro."""
    items, nivel, ini = [], 0, 0
    for m in re.finditer(r"<(/?)li>", h):
        if not m.group(1):
            nivel += 1
            if nivel == 1:
                ini = m.start()
        else:
            nivel -= 1
            if nivel == 0:
                items.append(h[ini:m.end()])
    return items


def doc_html(texto, origen):
    """Los bloques de un documento: títulos, párrafos, listas, tablas y citas. Devuelve el título y el cuerpo."""
    lineas, titulo, out, i = texto.splitlines(), "", [], 0
    while i < len(lineas):
        ln = lineas[i]
        if not ln.strip() or ln.startswith("<!--"):
            i += 1
        elif ln.startswith("# ") and not titulo:
            titulo, i = ln[2:].strip(), i + 1
        elif m := re.match(r"(#{2,4}) (.*)", ln):
            n = len(m.group(1))
            clase = ' class="doc-apartado"' if n == 2 else ""   # dentro de las columnas, como en «La redacción»
            # Los apartados numerados, con un ancla por su número, la misma en todas las lenguas (`#apartado-10`)
            num = re.match(r"(\d+)\. ", m.group(2)) if n == 2 else None
            ancla = f' id="apartado-{num.group(1)}"' if num else ""
            out.append(f"<h{n}{clase}{ancla}>{doc_linea(m.group(2), origen)}</h{n}>")
            i += 1
        elif ln.startswith("```"):   # un ejemplo de formato (el JSON que se pide), tal cual y a lo ancho
            i += 1
            bloque = []
            while i < len(lineas) and not lineas[i].startswith("```"):
                bloque.append(lineas[i])
                i += 1
            i += 1
            out.append(f'<figure class="tabla doc-codigo"><pre><code>{e(chr(10).join(bloque))}</code></pre></figure>')
        elif ln.startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].startswith("|"):
                if not re.match(r"^\|[\s:|-]+\|$", lineas[i]):
                    filas.append([c.strip() for c in lineas[i].strip().strip("|").split("|")])
                i += 1
            cab, cuerpo = filas[0], filas[1:]
            th = "".join(f"<th>{doc_linea(c, origen)}</th>" for c in cab)
            trs = "".join("<tr>" + "".join(f'<td data-col="{e(re.sub(r"[*`]", "", cab[j]))}">{doc_linea(c, origen)}</td>'
                                            for j, c in enumerate(f)) + "</tr>" for f in cuerpo)
            out.append(f'<figure class="tabla"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></figure>')
        elif re.match(r"(- |\d+\. )", ln):
            orden = bool(re.match(r"\d+\. ", ln))
            items = []   # [texto, [subpuntos]]: los puntos sangrados son de un segundo nivel
            while i < len(lineas) and (re.match(r"(- |\d+\. )", lineas[i]) or (lineas[i].startswith("  ") and items)):
                if re.match(r"(- |\d+\. )", lineas[i]):
                    items.append([re.sub(r"^(- |\d+\. )", "", lineas[i]), []])
                elif re.match(r" +(- |\d+\. )", lineas[i]):
                    items[-1][1].append(re.sub(r"^ +(- |\d+\. )", "", lineas[i]))
                elif items[-1][1]:
                    items[-1][1][-1] += " " + lineas[i].strip()
                else:
                    items[-1][0] += " " + lineas[i].strip()
                i += 1
            tag = "ol" if orden else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{doc_linea(x, origen)}" + (
                "<ul>" + "".join(f"<li>{doc_linea(s, origen)}</li>" for s in sub) + "</ul>" if sub else "") + "</li>"
                for x, sub in items) + f"</{tag}>")
        elif ln.startswith(">"):
            bloque = []
            while i < len(lineas) and lineas[i].startswith(">"):
                bloque.append(lineas[i].lstrip("> ").strip())
                i += 1
            out.append(f"<blockquote><p>{doc_linea(' '.join(bloque), origen)}</p></blockquote>")
        else:
            bloque = []
            while i < len(lineas) and lineas[i].strip() and not re.match(r"(#{1,4} |\||- |\d+\. |>)", lineas[i]):
                bloque.append(lineas[i].strip())
                i += 1
            out.append(f"<p>{doc_linea(' '.join(bloque), origen)}</p>")
    # Cada título va con lo primero que le sigue (su primer párrafo o el primer punto de su lista), en un trozo que no
    # se parte: Firefox no respeta break-after y el título se quedaba solo al pie de una columna (como en «La redacción»)
    unido, k = [], 0
    while k < len(out):
        x = out[k]
        sig = out[k + 1] if k + 1 < len(out) else ""
        if x.startswith('<h2 class="doc-apartado"') and sig.startswith("<p>"):
            unido.append(f'<div class="doc-cabeza">{x}{sig}</div>')
            k += 2
        elif x.startswith('<h2 class="doc-apartado"') and sig[:4] in ("<ul>", "<ol>"):
            tag = sig[1:3]
            items = li_primer_nivel(sig[4:-5])
            unido.append(f'<div class="doc-cabeza">{x}<{tag}>{items[0]}</{tag}></div>')
            if items[1:]:
                unido.append(f'<{tag} class="doc-sigue">{"".join(items[1:])}</{tag}>')
            k += 2
        else:
            unido.append(x)
            k += 1
    out = unido
    # El primer párrafo es la entradilla; se aparta antes de agrupar
    entradilla = ""
    if out and out[0].startswith("<p>"):
        entradilla = out.pop(0)[3:-4]
    # Solo las tablas cortan las columnas; un texto corto entre dos tablas no se reparte en columnas de una línea
    agrupado, tramo = [], []

    def cierra():
        if tramo:
            largo = len(re.sub(r"<[^>]+>", "", "".join(tramo)))
            agrupado.append(f'<div class="corto">{"".join(tramo)}</div>' if largo < DOC_CORTO else "".join(tramo))
            tramo.clear()
    for bloque in out:
        if bloque.startswith('<figure class="tabla'):
            cierra()
            agrupado.append(bloque)
        else:
            tramo.append(bloque)
    cierra()
    # En el ordenador, por tramos de unos pocos apartados, cada uno en sus tres columnas (como «La redacción», ADR
    # 0047): todo el documento en tres columnas obligaba a subir y bajar varias pantallas al acabar cada una
    tramos, tramo, largo = [], [], 0

    def corta():
        nonlocal largo
        if tramo:
            tramos.append(f'<div class="doc-bloque">{"".join(tramo)}</div>')
            tramo.clear()
        largo = 0
    for bloque in [x for b in agrupado for x in ([b] if b.startswith(('<figure', '<div class="corto">'))
                                                 else re.split(r'(?=<div class="doc-cabeza">|<h2 class="doc-apartado")', b)) if x]:
        if bloque.startswith(('<figure class="tabla', '<div class="corto">')):
            corta()
            tramos.append(bloque)
            continue
        if bloque.startswith(('<div class="doc-cabeza">', '<h2 class="doc-apartado"')) and largo >= DOC_TRAMO:
            corta()
        tramo.append(bloque)
        largo += len(re.sub(r"<[^>]+>", "", bloque))
    corta()
    return titulo, entradilla, "\n".join(tramos)


DOC_TRAMO = 2400   # caracteres de texto a partir de los cuales el siguiente apartado empieza un tramo nuevo
DOC_CORTO = 400   # caracteres por debajo de los cuales un tramo de texto entre tablas no va en columnas


def pagina_documento(eds, ruta):
    """Una de las normas públicas, con la maqueta de un artículo largo: el primer párrafo de entradilla, el
    texto en columnas en el ordenador (con «Una columna») y el botón «Escuchar» (ADR 0044 y 0073)."""
    origen = DOCUMENTOS[ruta]   # los enlaces se resuelven desde el original, también en las traducciones
    texto = (RAIZ / doc_traduccion(ruta, L["codigo"])).read_text(encoding="utf-8")
    titulo, entradilla, cuerpo = doc_html(texto, origen)
    if ruta in GUIAS_PAGINAS:   # las instrucciones de un agente (ADR 0093): qué son, y el original con su historial
        if not titulo:   # los encargos de paso no tienen título: el del agente que los sigue
            rol = next(r for r, g in zip([r for r, x in L["redaccion"]["equipo"] if x is not None], GUIAS_AGENTES)
                       if g == origen)
            titulo = f"Instrucciones del {rol[0].lower()}{rol[1:]}"
        llaves = " Lo que va entre llaves, como {FECHA}, lo pone el programa cada vez." if re.search(r"\{[A-Z_]+\}", texto) else ""
        guia_aviso = (f'<p class="doc-aviso">Las instrucciones con las que trabaja este agente, tal como las lee.{llaves} '
                      f'El original, con sus cambios, está en {enlace(f"{CODIGO}/blob/main/{origen}", "el repositorio")}.</p>')
    if ruta == "estilo.html":   # las guías de cada agente, tras el párrafo que las nombra; no van en el .md (ADR 0093)
        cuerpo = re.sub(r'(<p>(?:(?!</p>).)*?/tree/main/encargos".*?</p>)', lambda m: m.group(1) + guias_html(L["redaccion"]),
                        cuerpo, count=1, flags=re.S)
    aviso = guia_aviso if ruta in GUIAS_PAGINAS else ""
    if L["carpeta"]:   # traducción automática (ADR 0085): se dice, con el enlace al original
        original = f'<a href="{"../" * L["carpeta"].count("/")}{ruta}">{ORIGINAL[L["codigo"]]}</a>'
        aviso = f'<p class="doc-aviso">{AVISO_TRADUCCION[L["codigo"]].format(original=original)}</p>'
    desc = re.sub(r"<[^>]+>", "", entradilla)[:200] or titulo
    pagina = cabeza(f"{titulo} | {L['titulo']}", "", desc, ruta) + f"""<body class="pag-articulo">
{cabecera("", ruta, eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="articulo documento en-columnas">
  <article>
    <p class="seccion"><span><a href="redaccion.html">{L["quees"]}</a></span> <span class="seccion-dcha">{boton_escuchar()}{boton_columnas()}</span></p>
    <h1 class="titular">{e(titulo)}</h1>
    {f'<p class="entradilla">{entradilla}</p>' if entradilla else ""}
    {aviso}
    <div class="cuerpo">{cuerpo}</div>
  </article>
  {mas_html(L["redaccion"], "", ruta)}
  <p class="volver"><a href="redaccion.html">{L["quees"]}</a> · <a href="./">{L["volver"]}</a></p>
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
{SCRIPT_LECTOR}
</body>
</html>"""
    # En las lenguas en que aún no está traducida: sin esa versión anunciada, y el selector de idioma lleva a «La
    # redacción» de esa lengua
    for c in IDIOMAS:
        if IDIOMAS[c]["carpeta"] and not doc_traduccion(ruta, c):
            carpeta = IDIOMAS[c]["carpeta"]
            pagina = re.sub(rf'<link rel="alternate" hreflang="{c}" href="[^"]*/{carpeta}{re.escape(ruta)}">\n?', "", pagina)
            pagina = re.sub(rf'href="((?:\.\./)*){carpeta}{re.escape(ruta)}"', rf'href="\g<1>{carpeta}redaccion.html"', pagina)
    return pagina


def redireccion(destino):
    """La dirección antigua sigue funcionando: lo publicado no se rompe."""
    return (f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url={destino}">'
            f'<link rel="canonical" href="{destino}"><title>{L["quees"]}</title><a href="{destino}">{L["quees"]}</a>')


def descripcion(clave):
    """Qué es cada sección, bajo su título: con tantas secciones, el nombre solo no basta."""
    return L["descripciones"][clave].format(enlace=enlace(TEMA_BIBLIOTECA, L["biblioteca_enlace"]), repositorio=enlace(REPOSITORIO, L["repositorio_enlace"]))


def pagina_seccion(eds, clave, mes=None):
    return pagina_lista(eds, lista_seccion(eds, clave), mes)


# --- La semana y el mes (ADR 0034) -------------------------------------------------------------------
# La hemeroteca se agrupa por semanas ISO, de lunes a domingo, según el día de los mensajes (d["fecha"]):
# es la misma semana que cubren el pódcast y el vídeo de Gemini Notebook de cada grupo, que deja el proceso del
# boletín en multimedia/AAAA-WW.json. Una semana es del mes en que cae su jueves, como manda la ISO 8601,
# así ninguna sale en dos meses.
BOLETINES = {   # los boletines semanales que el diario sustituye, en su web de siempre (ADR 0034)
    "chatgpt": "https://chatgpt-ia-edu.github.io/boletin/",
    "vce": "https://vibe-coding-educativo.github.io/boletin/",
    "edumedia": "https://edumedia-iag.github.io/boletin_semanal/",   # el que hacía Raül Torres
}
ICONOS["hemeroteca"] = ('<rect width="8" height="18" x="3" y="3" rx="1"/><path d="M7 3v18"/>'
                        '<path d="M20.4 18.9c.2.5-.1 1.1-.6 1.3l-1.9.7c-.5.2-1.1-.1-1.3-.6L11.1 5.1c-.2-.5.1-1.1.6-1.3l1.9-.7c.5-.2 1.1.1 1.3.6Z"/>')   # library-big (ADR 0053)
ICONOS["semana"] = ('<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>'
                    '<path d="M8 14h.01"/><path d="M12 14h.01"/><path d="M16 14h.01"/><path d="M8 18h.01"/><path d="M12 18h.01"/><path d="M16 18h.01"/>')   # calendar-days


def semana_de(fecha):
    y, w, _ = datetime.date.fromisoformat(fecha).isocalendar()
    return f"{y}-{w:02d}"


def lunes_de(sem):
    y, w = map(int, sem.split("-"))
    return datetime.date.fromisocalendar(y, w, 1)


def mes_de(sem):
    return (lunes_de(sem) + datetime.timedelta(days=3)).isoformat()[:7]


def por_semanas(eds):
    """{semana: [días]}, de la más antigua a la más reciente."""
    sems = {}
    for d in eds:
        sems.setdefault(semana_de(d["fecha"]), []).append(d)
    return sems


def titulo_semana(sem):
    """«Semana 45: del 2 al 8 de noviembre»: el número ISO de la semana, el mismo que llevan los vídeos y
    los pódcast de Gemini Notebook y los boletines de antes, y sus días."""
    r = rango_semana(sem)
    if L["codigo"] in ("es", "ca", "gl", "eu"):
        r = r[0].lower() + r[1:]
    return f'{L["semana_n"].format(n=int(sem.split("-")[1]))}: {r}'


def rango_semana(sem):
    """«Del 2 al 8 de noviembre»: los días de los mensajes."""
    return fechas_semana((lunes_de(sem) + datetime.timedelta(days=6)).isoformat())


def numeros(ds):
    ns = [d["numero"] for d in ds if d.get("numero")]
    if not ns:
        return ""
    return f'{L["num"]}&nbsp;{ns[0]}' + (f"–{ns[-1]}" if len(ns) > 1 else "")


def cargar_multimedia(sem):
    """El pódcast y el vídeo de Gemini Notebook de cada grupo, si el boletín ya los ha dejado."""
    f = RAIZ / "multimedia" / f"{sem}.json"
    try:
        return json.loads(f.read_text()).get("grupos") or {}
    except (OSError, ValueError):
        return {}


def resumen_traducido(sem, g, original, campo="resumen"):
    """El resumen del vídeo (o, con `campo="resumen_podcast"`, del pódcast, ADR 0101) de un grupo en la lengua de la
    edición (ADR 0057), si está traducido y la traducción salió del texto de ahora: el boletín puede cambiar el
    resumen después, y la anterior ya no vale."""
    if not L["sufijo"]:
        return None
    try:
        x = json.loads((RAIZ / f"multimedia{L['sufijo']}" / f"{sem}.json").read_text())["grupos"][g]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    origen = "origen" if campo == "resumen" else "origen_podcast"
    return (x.get(campo) or None) if isinstance(x, dict) and x.get(origen) == original.strip() else None


def resumen_plegado(sem, g, texto, campo="resumen"):
    """Un resumen del vídeo o del pódcast, plegado: se abre al pulsarlo (Juanjo, 23-11-2026). El boletín
    lo escribe en castellano, como el vídeo y el pódcast, y se traduce aparte (ADR 0057). Mientras falta la
    traducción, en las otras ediciones se marca como castellano (para los lectores de pantalla) y se dice, en vez
    de pasar por traducido."""
    trad = resumen_traducido(sem, g, texto, campo)
    ajeno = L["codigo"] != "es" and not trad
    lang = ' lang="es"' if ajeno else ""
    # Cerrado, sus dos primeras líneas, cortadas con «…», y una flecha; al pulsarlo, entero. Sin un rótulo
    # «Resumen», que se repetía en cada ficha (Juanjo, 23-11-2026)
    return (f'<details class="nb-plegable"><summary><span class="nb-resumen"{lang}>{e(trad or texto)}</span>'
            f'<svg class="nb-flecha" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></summary></details>'
            + (f'<p class="nb-idioma">{L["nb_castellano"]}</p>' if ajeno else ""))


def id_youtube(url):
    m = re.search(r"(?:youtu\.be/|[?&]v=|/embed/|/shorts/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def grupo_pieza(x):
    return x.get("grupo") or (x.get("mensaje") or {}).get("grupo") or ""


def bloque_notebook(sem, m):
    """Pódcast y vídeo de Gemini Notebook de cada grupo. El vídeo no se carga hasta que se pulsa (youtube-nocookie):
    abrir la página no avisa a YouTube. El audio, sin precarga."""
    # Los boletines semanales de antes (ADR 0034): cada grupo, el suyo; el filtro deja solo el elegido
    anteriores = (f'<p class="nb-anteriores">{L["nb_anteriores"]}: '
                  + "".join(f'<span data-grupo="{g}">{enlace(u, GRUPOS[g][0])}</span>' for g, u in BOLETINES.items())
                  + "</p>")
    if not m:
        domingo = lunes_de(sem) + datetime.timedelta(days=6)
        if datetime.date.today() <= domingo + datetime.timedelta(days=2):
            return f'<p class="nb-pendiente">{icono("video")} {L["nb_pendiente"]}</p>{anteriores.replace("nb-anteriores", "nb-anteriores suelta", 1)}'
        return anteriores.replace("nb-anteriores", "nb-anteriores suelta", 1)
    fichas = []
    for g, (nombre, _) in GRUPOS.items():
        x = m.get(g) or {}
        if not (x.get("video") or x.get("podcast") or x.get("podcast_mp3")):
            continue
        vid = id_youtube(x.get("video"))
        video = ""
        if vid:
            video = (f'<div class="nb-video"><button type="button" class="nb-play" data-yt="{e(vid)}" '
                     f'aria-label="{e(L["nb_ver"].format(g=nombre))}">{PLAY}<span>{L["nb_video"]}</span></button></div>')
        # Cada uno, plegado bajo lo suyo: el del vídeo bajo el vídeo y el del pódcast bajo el audio (ADR 0101)
        resumen = resumen_plegado(sem, g, x["resumen"]) if x.get("resumen") else ""
        audio = ""
        if x.get("podcast_mp3"):
            audio = (f'<p class="nb-rotulo">{L["nb_podcast"]}</p>'
                     f'<audio controls preload="none" src="{e(x["podcast_mp3"])}"></audio>'
                     + (resumen_plegado(sem, g, x["resumen_podcast"], "resumen_podcast") if x.get("resumen_podcast") else ""))
        enlaces = []
        if x.get("video"):
            enlaces.append(enlace(x["video"], L["nb_youtube"]))
        if x.get("podcast"):
            enlaces.append(enlace(x["podcast"], L["nb_archive"]))
        fichas.append(f"""<article class="nb-grupo" data-grupo="{g}">
  <h3>{e(nombre)}</h3>
  {video}{resumen}{audio}
  <p class="nb-enlaces">{" · ".join(enlaces)}</p>
</article>""")
    if not fichas:
        return anteriores.replace("nb-anteriores", "nb-anteriores suelta", 1)
    es = f' {L["nb_es"]}' if L["nb_es"] else ""
    return f"""<section class="notebook" aria-labelledby="t-nb">
  <h2 id="t-nb">{icono("video")} {L["nb_h"]}</h2>
  <p class="nb-txt">{L["nb_txt"]}{es}</p>
  <div class="nb-grupos">{"".join(fichas)}</div>
  {anteriores}
</section>"""


ICONOS["opinion"] = ('<path d="M16 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z"/>'
                     '<path d="M5 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z"/>')   # quote (ADR 0092)
ICONOS["hace-un-ano"] = ('<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>')   # rotate-ccw-clock (ADR 0040)
ICONOS["comentario"] = ('<path d="M14 14a2 2 0 0 0 2-2V8h-2"/><path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/>'
                        '<path d="M8 14a2 2 0 0 0 2-2V8H8"/>')   # message-square-quote


def bloque_comentario(sem):
    """Los comentarios de la semana (ADR 0038): lo más importante de lo que contó el diario, debajo del pódcast
    y el vídeo. El general se ve con «Todos»; el de cada grupo, al elegir ese grupo (SCRIPT_SEMANA). Sin
    comentario, no sale nada."""
    f = con_traduccion("comentario-semana", f"{sem}.json")
    try:
        c = json.loads(f.read_text())
    except (OSError, ValueError):
        return ""
    if not c.get("hay_comentario"):
        return ""

    def uno(b, rotulo, atributos):
        if not (b and b.get("parrafos")):
            return ""
        pars = "".join(f"<p>{md(x)}</p>" for x in b["parrafos"])
        return (f'<article{atributos}><h2>{icono("comentario")} {e(rotulo)}</h2>'
                f'<h3>{e(b.get("titulo", ""))}</h3>{pars}</article>')

    # El rótulo dice de quién es: «Lo más importante de la semana» con todos, «… en ChatGPT-IA-edu» con un grupo
    articulos = uno(c.get("general"), L["cs_h"], ' class="cs-general"') + "".join(
        uno((c.get("grupos") or {}).get(g), L["cs_h_g"].format(g=nombre), f' class="cs-grupo" data-cs="{g}" hidden')
        for g, (nombre, _) in GRUPOS.items())
    if not articulos:
        return ""
    return f"""<section class="comentario-semana">
  {articulos}
  <p class="cs-nota">{L["cs_nota"]}</p>
</section>"""


SCRIPT_SEMANA = """<script>
(function(){
  var bs=document.querySelectorAll('.filtro-grupo button'),vacio=document.querySelector('.sin-grupo'),G=['chatgpt','vce','edumedia'];
  function poner(v,guardar){
    if(G.indexOf(v)<0)v='';
    bs.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.g===v?'true':'false');});
    document.querySelectorAll('[data-grupo]').forEach(function(x){x.hidden=!!v&&x.dataset.grupo!==v;});
    document.querySelectorAll('.semana-seccion,.notebook').forEach(function(s){s.hidden=!s.querySelector('[data-grupo]:not([hidden])');});
    if(vacio)vacio.hidden=!v||!!document.querySelector('.semana-seccion:not([hidden])');
    document.querySelectorAll('.cs-general').forEach(function(x){x.hidden=!!v;});
    document.querySelectorAll('.cs-grupo').forEach(function(x){x.hidden=x.dataset.cs!==v;});
    document.querySelectorAll('.comentario-semana').forEach(function(s){s.hidden=!s.querySelector('article:not([hidden])');});
    if(guardar){try{var u=new URL(location.href);if(v)u.searchParams.set('grupo',v);else u.searchParams.delete('grupo');history.replaceState(null,'',u);}catch(_){}}
  }
  bs.forEach(function(b){b.addEventListener('click',function(){poner(b.dataset.g,true);});});
  var g='';try{g=new URLSearchParams(location.search).get('grupo')||'';}catch(_){}
  poner(g,false);
  document.querySelectorAll('.nb-play').forEach(function(b){b.addEventListener('click',function(){
    var f=document.createElement('iframe');
    f.src='https://www.youtube-nocookie.com/embed/'+b.dataset.yt+'?autoplay=1&rel=0';
    f.title=b.getAttribute('aria-label');f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;
    b.parentNode.replaceChild(f,b);
  });});
})();
</script>"""


def item_semana(prof, x, sale):
    return (f'<li data-grupo="{grupo_pieza(x)}"><span class="fecha-pieza">{fecha_corta(sale)}</span> '
            f'<a href="{prof}{x["fecha"]}/{e(x["id"])}.html">{e(x["titular"])}</a></li>')


def dias_lista(prof, ds):
    items = []
    for d in reversed(ds):
        sale = publicacion(d["fecha"])
        num = f' <span class="num">· {L["num"]}&nbsp;{d["numero"]}</span>' if d["numero"] else ""
        abre = d["reportaje"] if d.get("reportaje") else d["piezas"][0]
        marca = f'<span class="rep">{rotulo_reportaje(d["reportaje"])}</span>' if d.get("reportaje") else ""
        items.append(f'<li><a href="{prof}{d["fecha"]}/">{mayus(fecha_larga(sale))}</a>{num}'
                     f'<span class="abre">{marca}<a href="{prof}{d["fecha"]}/{e(abre["id"])}.html">{e(abre["titular"])}</a></span></li>')
    return f'<ul class="dias">{"".join(items)}</ul>'


def pagina_semana(eds, sem, anterior, siguiente):
    prof = "../../"
    ruta = f"semana/{sem}/"
    ds = por_semanas(eds)[sem]
    rango = titulo_semana(sem)
    m = cargar_multimedia(sem)
    secciones = []
    for c in ORDEN_SECCIONES:
        xs = [x for d in ds for x in d["piezas"] if x.get("seccion") == c]
        if xs:
            items = "".join(item_semana(prof, x, publicacion(x["fecha"])) for x in xs)
            secciones.append(f'<section class="semana-seccion sec-{c}"><h2><a href="{prof}{c}.html">{icono(c)} {L["secciones"][c]}</a></h2>'
                             f'<ul class="semana-lista">{items}</ul></section>')
    breves = [b for d in ds for b in d.get("breves", [])]
    if breves:
        items = "".join(f'<li data-grupo="{grupo_pieza(b)}"><span class="fecha-pieza">{fecha_corta(publicacion(b["fecha"]))}</span> '
                        f'<a href="{prof}{ruta_breve(b)}">{e(titulo_breve(b))}</a></li>' for b in breves)
        secciones.append(f'<section class="semana-seccion sec-breves"><h2><a href="{prof}breves.html">{icono("breves")} {L["breves"]}</a></h2>'
                         f'<ul class="semana-lista">{items}</ul></section>')
    # El reportaje, como una línea más, delante de las secciones. «La semana en vídeo» no va aquí: repasa los
    # números de lunes a domingo, no los mensajes, y está en el número del domingo y en Vídeos.
    reps = [d["reportaje"] for d in ds if d.get("reportaje")]
    if reps:
        items = "".join(item_semana(prof, r, publicacion(r["fecha"])) for r in reps)
        secciones.insert(0, f'<section class="semana-seccion sec-reportaje"><h2><a href="{prof}reportajes.html">{icono("reportaje")} {L["reportajes"]}</a></h2>'
                            f'<ul class="semana-lista">{items}</ul></section>')
    botones = [("", L["grupo_todos"])] + [(g, n) for g, (n, _) in GRUPOS.items()]
    filtro = "".join(f'<button type="button" data-g="{g}" aria-pressed="{"true" if not g else "false"}">{e(n)}</button>' for g, n in botones)
    nav = []
    if anterior:
        nav.append(f'<a href="{prof}semana/{anterior}/">← {L["sem_ant"]}</a>')
    nav.append(f'<a href="{prof}mes/{mes_de(sem)}/">{L["todo_mes"]}</a>')
    if siguiente:
        nav.append(f'<a href="{prof}semana/{siguiente}/">{L["sem_sig"]} →</a>')
    nums = numeros(ds)
    titulo = f'{rango} | {L["titulo"]}'
    return cabeza(titulo, prof, L["semana_txt"], ruta) + f"""<body class="pag-seccion">
{cabecera(prof, ruta, eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="portada semana-pag">
<p class="seccion semana-rotulo"><span>{icono("semana")} {L["semana"]}</span> <span class="fecha-pieza">{lunes_de(sem).year}{" · " + nums if nums else ""}</span></p>
<h1 class="titulo-seccion">{rango}</h1>
<p class="descripcion-seccion">{L["semana_txt"]}</p>
<nav class="semana-nav" aria-label="{L["navegacion"]}">{" · ".join(nav)}</nav>
<div class="filtro-grupo" role="group" aria-label="{e(L["grupo_filtro"])}">{filtro}</div>
{bloque_notebook(sem, m)}
{bloque_comentario(sem)}
{"".join(secciones)}
<p class="sin-grupo vacio" hidden>{L["sin_grupo"]}</p>
<section class="semana-dias"><h2>{L["numeros_semana"]}</h2>{dias_lista(prof, ds)}</section>
</main>
{pie(prof, eds, None)}
{SCRIPT_TEMA}
{SCRIPT_SEMANA}
{SCRIPT_FILAS}
</body>
</html>"""


def pagina_mes(eds, mes, sems, anterior, siguiente):
    prof = "../../"
    ruta = f"mes/{mes}/"
    porsem = por_semanas(eds)
    bloques = []
    for sem in reversed(sems):
        ds = porsem[sem]
        nb = f'<p class="con-nb">{icono("video")} {L["con_nb"]}</p>' if cargar_multimedia(sem) else ""
        nums = numeros(ds)
        bloques.append(f'<section class="mes-semana"><h2><a href="{prof}semana/{sem}/">{titulo_semana(sem)}</a>'
                       f'{f" <span class=num>· {nums}</span>" if nums else ""}</h2>{nb}{dias_lista(prof, ds)}'
                       f'<p class="leer"><a href="{prof}semana/{sem}/">{L["ver_semana"]}</a></p></section>')
    nav = []
    if anterior:
        nav.append(f'<a href="{prof}mes/{anterior}/">← {L["mes_ant"]}</a>')
    nav.append(f'<a href="{prof}archivo.html">{L["hemeroteca"]}</a>')
    if siguiente:
        nav.append(f'<a href="{prof}mes/{siguiente}/">{L["mes_sig"]} →</a>')
    nombre = mes_largo(mes + "-01")
    return cabeza(f'{nombre} | {L["titulo"]}', prof, L["mes_txt"], ruta) + f"""<body class="pag-seccion">
{cabecera(prof, ruta, eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="portada hemeroteca mes-pag">
<p class="seccion semana-rotulo"><span>{icono("semana")} {L["mes"]}</span></p>
<h1 class="titulo-seccion">{nombre}</h1>
<p class="descripcion-seccion">{L["mes_txt"]}</p>
<nav class="semana-nav" aria-label="{L["navegacion"]}">{" · ".join(nav)}</nav>
{"".join(bloques)}
</main>
{pie(prof, eds, None)}
{SCRIPT_TEMA}
</body>
</html>"""


def meses_y_semanas(eds):
    """{mes: [semanas]}, en orden."""
    meses = {}
    for sem in por_semanas(eds):
        meses.setdefault(mes_de(sem), []).append(sem)
    return meses


CHEVRON_IZQ = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg>'   # chevron-left
CHEVRON_DER = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>'    # chevron-right


def medidas_portadas():
    """Ancho y alto de cada miniatura de portada (scripts/portadas.py), para reservarle el sitio."""
    try:
        return json.loads((RAIZ / "portadas" / "medidas.json").read_text())
    except (OSError, ValueError):
        return {}


def datos_dia(d, medidas):
    """Lo que el calendario cuenta de un número: su fecha de cabecera, el número y su portada en miniatura."""
    foto = f'{d["fecha"]}-{L["codigo"]}.jpg'
    ancho, alto = medidas.get(foto, [0, 0])
    return {"fecha": mayus(fecha_larga(publicacion(d["fecha"]))), "num": f'{L["num"]} {d["numero"]}' if d.get("numero") else L["num_prueba"],
            "numero": f'{d["fecha"]}/', "portada": f'{recursos("")}portadas/{foto}' if alto else "", "ancho": str(ancho), "alto": str(alto),
            "papel": f'{d["fecha"]}/papel.html?imprimir=1'}


def piezas_dia(d):
    """Las piezas del número por secciones, en el orden en que salen, sin los breves ni «Hace un año», que no
    están en la parte de arriba del número. Es lo mismo que el script saca de datos/AAAA-MM.json."""
    grupos = {}
    for p in ([d["reportaje"]] if d.get("reportaje") else []) + d["piezas"]:
        c = p.get("seccion") or "reportajes"
        if c not in SECCIONES_FUERA:
            grupos.setdefault(c, []).append((p["titular"], f'{d["fecha"]}/{p["id"]}.html'))
    return grupos


def detalle_dia(x, grupos):
    """El recuadro bajo el calendario con el día elegido: la portada a la izquierda y sus titulares por secciones
    a la derecha. El script lo rehace con los mismos elementos."""
    num = f' <span class="num">· {e(x["num"])}</span>' if x["num"] else ""
    alt = e(L["cal_portada"].format(fecha=x["fecha"]))
    foto = (f'<div class="cal-portada">' + boton_ampliar(f'<img src="{e(x["portada"])}" width="{x["ancho"]}" height="{x["alto"]}" alt="{alt}">', alt)
            + '</div>') if x["portada"] else ""
    secs = "".join(f'<p class="cal-sec sec-{c}">{e(L["secciones"].get(c, c))}</p><ul>'
                   + "".join(f'<li><a href="{e(u)}">{e(tit)}</a></li>' for tit, u in xs) + "</ul>" for c, xs in grupos.items())
    # La fecha y el número, enlazados al número: es su título (Juanjo, 13-11-2026, en lugar de «Leer el número»)
    papel = f'<a class="cal-papel" href="{e(x["papel"])}" title="{e(L["papel"])}">{IMPRESORA}<span>{L["papel"]}</span></a>'
    return f'{foto}<div class="cal-texto"><p class="cal-fecha"><a href="{e(x["numero"])}">{e(x["fecha"])}{num}</a>{papel}</p>{secs}</div>'


def calendario(eds, cabeza=""):
    """Un calendario por mes, por la fecha de cabecera de cada número, que es la que recuerda quien lo leyó
    (ADR 0053): cada día con número enlaza a él. Sale visible el último mes; el script cambia de mes."""
    por_dia = {publicacion(d["fecha"]): d for d in eds}
    medidas = medidas_portadas()
    meses = sorted({k[:7] for k in por_dia})
    ultimo = max(por_dia)
    cabeza_tabla = "".join(f'<th scope="col"><abbr title="{L["dias"][i]}">{L["dias_cortos"][i]}</abbr></th>' for i in range(7)) \
        + f'<th scope="col" class="cal-sem-h" title="{L["cal_resumenes"]}"><span class="solo-lector">{L["cal_resumenes"]}</span>{icono("semana")}</th>'
    porsem = por_semanas(eds)
    tablas = []
    for m in meses:
        y, mo = map(int, m.split("-"))
        dia = datetime.date(y, mo, 1)
        celdas = ['<td class="vacio"></td>'] * dia.weekday()
        while dia.month == mo:
            iso = dia.isoformat()
            d = por_dia.get(iso)
            if d:
                x = datos_dia(d, medidas)
                etiqueta = f'{x["fecha"]}' + (f', {x["num"]}' if x["num"] else "")
                datos = " ".join(f'data-{k}="{e(v)}"' for k, v in x.items())
                celdas.append(f'<td><a href="{x["numero"]}" data-dia="{iso}" {datos} aria-label="{e(etiqueta)}"'
                              f'{" class=elegido" if iso == ultimo else ""}>{dia.day}</a></td>')
            else:
                celdas.append(f'<td><span data-dia="{iso}">{dia.day}</span></td>')
            dia += datetime.timedelta(days=1)
        celdas += ['<td class="vacio"></td>'] * (-len(celdas) % 7)
        # Cada fila, con el resumen de la semana que cuentan sus números: los de martes a domingo cuentan los días
        # de lunes a sábado de la semana de esa fila (el del lunes es el último de la anterior)
        lunes = datetime.date(y, mo, 1) - datetime.timedelta(days=datetime.date(y, mo, 1).weekday())
        filas = ""
        for i in range(0, len(celdas), 7):
            sem = semana_de((lunes + datetime.timedelta(days=i)).isoformat())
            if sem in porsem:
                n = int(sem.split("-")[1])
                titulo = L["cal_resumen"].format(n=n)
                resumen = f'<td class="cal-sem"><a href="semana/{sem}/" title="{e(titulo)}" aria-label="{e(titulo)}">{n}</a></td>'
            else:
                resumen = '<td class="cal-sem"></td>'
            filas += f'<tr>{"".join(celdas[i:i + 7])}{resumen}</tr>'
        tablas.append(f'<table class="cal-mes" data-mes="{m}"{"" if m == meses[-1] else " hidden"}>'
                      f'<caption class="solo-lector">{L["calendario"]}: {mes_largo(m + "-01")}</caption>'
                      f'<thead><tr>{cabeza_tabla}</tr></thead><tbody>{filas}</tbody></table>')
    opciones = "".join(f'<option value="{m}"{" selected" if m == meses[-1] else ""}>{mes_largo(m + "-01")}</option>' for m in reversed(meses))
    textos = json.dumps({"portada": L["cal_portada"], "ampliar": L["ampliar"], "cerrar": L["cerrar"], "papel": L["papel"], "impresora": IMPRESORA},
                        ensure_ascii=False)
    # A la izquierda, el título, el buscador y el calendario; a la derecha, desde arriba, el número elegido
    return (f'<div class="calendario" data-textos="{e(textos)}"><div class="hem-col">{cabeza}'
            f'<div class="cal-izq" role="group" aria-label="{L["calendario"]}"><div class="cal-nav"><button type="button" class="cal-ant" title="{L["cal_anterior"]}" aria-label="{L["cal_anterior"]}">{CHEVRON_IZQ}</button>'
            f'<select class="cal-elegir" aria-label="{L["cal_elegir"]}">{opciones}</select>'
            f'<button type="button" class="cal-sig" title="{L["cal_siguiente"]}" aria-label="{L["cal_siguiente"]}">{CHEVRON_DER}</button></div>'
            f'{"".join(tablas)}</div></div><div class="cal-detalle" aria-live="polite">{detalle_dia(datos_dia(por_dia[ultimo], medidas), piezas_dia(por_dia[ultimo]))}</div></div>')


SCRIPT_CALENDARIO = """<script>
(() => {
  const cal = document.querySelector('.calendario'); if (!cal) return;
  const tablas = [...cal.querySelectorAll('.cal-mes')], meses = tablas.map(t => t.dataset.mes);
  const elegir = cal.querySelector('.cal-elegir'), ant = cal.querySelector('.cal-ant'), sig = cal.querySelector('.cal-sig');
  const detalle = cal.querySelector('.cal-detalle');
  const T = JSON.parse(cal.dataset.textos);
  function p(clase, ...hijos) { const x = document.createElement('p'); x.className = clase; x.append(...hijos); return x; }
  function enlace(href, texto) { const a = document.createElement('a'); a.href = href; a.textContent = texto; return a; }
  const meses_datos = {};   // datos/AAAA-MM.json, el mes de las conversaciones, que es la carpeta de cada número
  let vuelta = 0;
  function piezas(numero) {
    const mes = numero.slice(0, 7);
    if (!(mes in meses_datos)) meses_datos[mes] = fetch(`datos/${mes}.json`).then(r => r.ok ? r.json() : null).catch(() => null);
    return meses_datos[mes].then(d => d ? d.noticias.filter(n => n.tipo !== 'breve' && n.seccion !== 'hace-un-ano' && n.id.startsWith(numero)) : null);
  }
  async function marca(a) {   // el día elegido: su portada, su fecha y número y sus titulares por secciones
    cal.querySelectorAll('.cal-mes a.elegido').forEach(x => { x.classList.remove('elegido'); x.setAttribute('aria-pressed', 'false'); });
    a.classList.add('elegido'); a.setAttribute('aria-pressed', 'true');
    const d = a.dataset, esta = ++vuelta;
    const ns = await piezas(d.numero);
    if (esta !== vuelta) return;   // ya se ha elegido otro día
    const hijos = [];
    if (d.portada) {
      const img = document.createElement('img'); img.src = d.portada; img.width = +d.ancho; img.height = +d.alto;
      img.alt = T.portada.replace('{fecha}', d.fecha);
      const b = document.createElement('button'); b.type = 'button'; b.className = 'ampliar';
      b.title = T.ampliar; b.setAttribute('aria-label', T.ampliar + ': ' + img.alt); b.dataset.cerrar = T.cerrar; b.append(img);
      const f = document.createElement('div'); f.className = 'cal-portada'; f.append(b); hijos.push(f);
    }
    const texto = document.createElement('div'); texto.className = 'cal-texto';
    const titulo = enlace(d.numero, d.fecha);
    if (d.num) { const n = document.createElement('span'); n.className = 'num'; n.textContent = ' · ' + d.num; titulo.append(n); }
    const papel = enlace(d.papel, ''); papel.className = 'cal-papel'; papel.title = T.papel; papel.innerHTML = T.impresora;
    const rot = document.createElement('span'); rot.textContent = T.papel; papel.append(rot);
    texto.append(p('cal-fecha', titulo, papel));
    const secs = new Map();
    for (const n of ns || []) {
      if (!secs.has(n.seccion)) secs.set(n.seccion, { nombre: n.seccion_nombre, xs: [] });
      secs.get(n.seccion).xs.push(n);
    }
    for (const [c, s] of secs) {
      const ul = document.createElement('ul');
      for (const n of s.xs) { const li = document.createElement('li'); li.append(enlace(n.id + '.html', n.titular)); ul.append(li); }
      texto.append(p('cal-sec sec-' + c, s.nombre), ul);
    }
    hijos.push(texto);
    detalle.replaceChildren(...hijos);
    ajusta();
  }
  // Sin huecos (ADR 0041) y sin cortar la portada (Juanjo, 13-11-2026): si los titulares son más altos que ella,
  // siguen por debajo; si son más bajos, la portada se hace más pequeña, entera, hasta acabar con ellos, sin bajar
  // de MINIMO para que se siga viendo (un día de uno o dos titulares deja algo de aire bajo el texto).
  // En pantalla ancha, un número corto ocupa lo mismo que la columna del calendario: el marco acaba con ella y la
  // portada crece hasta llenarlo (Juanjo, 13-11-2026).
  const estrecho = matchMedia('(max-width: 36rem)'), ancho = matchMedia('(min-width: 64rem)'), MINIMO = 14;   // rem
  function alto_columna() {
    const col = cal.querySelector('.hem-col'), cs = getComputedStyle(detalle);
    const suma = [...col.children].reduce((s, x) => { const c = getComputedStyle(x); return s + x.offsetHeight + parseFloat(c.marginTop) + parseFloat(c.marginBottom); }, 0);
    return suma - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom) - parseFloat(cs.borderTopWidth) - parseFloat(cs.borderBottomWidth);
  }
  function ajusta() {
    detalle.classList.remove('envuelve'); detalle.style.gridTemplateColumns = '';
    const img = detalle.querySelector('.cal-portada img'), tx = detalle.querySelector('.cal-texto');
    if (!img || !tx || estrecho.matches) return;
    const r = img.getAttribute('height') / img.getAttribute('width');
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
    const natural = detalle.querySelector('.cal-portada').getBoundingClientRect().width * r;
    // En pantalla ancha, la portada puede crecer hasta casi la mitad del ancho del marco (los titulares necesitan sitio)
    const tope = ancho.matches ? 0.45 * detalle.clientWidth * r : natural;
    if (tx.offsetHeight > tope + 24) { detalle.classList.add('envuelve'); return; }
    for (let i = 0; i < 4; i++) {   // al cambiar el ancho de la portada, el de los titulares cambia su alto
      const alto = Math.min(tope, Math.max(tx.offsetHeight, MINIMO * rem, ancho.matches ? alto_columna() : 0));
      detalle.style.gridTemplateColumns = `${Math.round(alto / r)}px minmax(0, 1fr)`;
    }
    // Al ensanchar la portada, los titulares se estrechan y pueden acabar más largos que ella: entonces, por debajo
    if (tx.offsetHeight > img.getBoundingClientRect().height + 24) { detalle.style.gridTemplateColumns = ''; detalle.classList.add('envuelve'); }
  }
  let espera; addEventListener('resize', () => { clearTimeout(espera); espera = setTimeout(ajusta, 150); });
  if (document.fonts) document.fonts.ready.then(ajusta);   // con la letra del diario, los titulares cambian de alto
  function ver(m, guardar) {
    if (!meses.includes(m)) m = meses[meses.length - 1];
    tablas.forEach(t => { t.hidden = t.dataset.mes !== m; });
    elegir.value = m;
    const i = meses.indexOf(m); ant.disabled = i === 0; sig.disabled = i === meses.length - 1;
    const dias = cal.querySelectorAll(`.cal-mes[data-mes="${m}"] a[data-dia]`);
    if (dias.length) marca(dias[dias.length - 1]);
    if (guardar) {   // el mes queda en la dirección, para compartirlo tal cual
      const u = new URL(location.href);
      i === meses.length - 1 ? u.searchParams.delete('mes') : u.searchParams.set('mes', m);
      history.replaceState(null, '', u);
    }
  }
  elegir.addEventListener('change', () => ver(elegir.value, true));
  ant.addEventListener('click', () => ver(meses[meses.indexOf(elegir.value) - 1], true));
  sig.addEventListener('click', () => ver(meses[meses.indexOf(elegir.value) + 1], true));
  // Un clic (o un toque) elige el día y lo enseña debajo, sin abrirlo: el número se abre desde su portada o desde
  // «Leer el número» (Juanjo, 13-11-2026: pasar el ratón no puede cambiarlo). Sin script, el enlace abre el número.
  cal.querySelectorAll('.cal-mes a[data-dia]').forEach(a => {
    a.setAttribute('role', 'button'); a.setAttribute('aria-pressed', String(a.classList.contains('elegido')));
    a.addEventListener('click', ev => { ev.preventDefault(); marca(a); });
    a.addEventListener('keydown', ev => { if (ev.key === ' ') { ev.preventDefault(); marca(a); } });
  });
  const h = new Date(), hoy = `${h.getFullYear()}-${String(h.getMonth() + 1).padStart(2, '0')}-${String(h.getDate()).padStart(2, '0')}`;
  const celda = cal.querySelector(`[data-dia="${hoy}"]`);
  if (celda) { celda.closest('td').classList.add('hoy'); celda.setAttribute('aria-current', 'date'); }
  ver(new URLSearchParams(location.search).get('mes'), false);
})();
</script>"""


def pagina_hemeroteca(eds):
    """Todos los números (ADR 0034 y 0053): el buscador y el calendario, con el número del día elegido y el resumen
    de cada semana. La lista de semanas y los boletines anteriores que había debajo se quitaron (Juanjo, 13-11-2026):
    lo da el calendario, y las páginas de cada semana enlazan su mes y los boletines."""
    buscador = (f'<form class="buscador hem-buscar" role="search" action="buscar.html">'
                f'<label class="solo-lector" for="q">{L["buscar_etiqueta"]}</label>'
                f'<span class="campo">{LUPA}<input id="q" name="q" type="search" autocomplete="off" placeholder="{e(L["buscar_numeros"])}"></span></form>')
    bloques = [calendario(eds, f'<h1 class="titulo-seccion">{icono("hemeroteca")} {L["hemeroteca"]}</h1>{buscador}')]
    return cabeza(f'{L["hemeroteca"]} | {L["titulo"]}', "", L["hemeroteca_txt"], "archivo.html") + f"""<body class="pag-seccion">
{cabecera("", "archivo.html", eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="portada hemeroteca hem-ancha">
{"".join(bloques)}
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
{SCRIPT_CALENDARIO}
</body>
</html>"""


def pagina_404(eds):
    """La página de GitHub Pages para lo que no existe, con rutas absolutas porque se sirve en cualquier nivel.
    En castellano, con una línea en cada otro idioma debajo: GitHub solo admite una."""
    otros = "".join(f'<p class="{c}" lang="{c}">{d["no_existe"]}. <a href="/{d["carpeta"]}">{d["portada"]}</a> · '
                    f'<a href="/{d["carpeta"]}archivo.html">{d["hemeroteca"]}</a></p>\n' for c, d in IDIOMAS.items() if c != "es")
    html_ = cabeza(f'{L["no_existe"]} | {L["titulo"]}', "/", L["no_existe_txt"], "404.html")
    return html_ + f"""<body class="pag-que-es">
{cabecera("/", "404.html", eds[-1]["fecha"], eds[-1]["numero"], False, h1=False)}
<main class="articulo no-existe">
<h1 class="titular">{L["no_existe"]}</h1>
<p>{L["no_existe_txt"]}</p>
<p><a href="/">{L["portada"]}</a> · <a href="/archivo.html">{L["hemeroteca"]}</a></p>
{otros}</main>
{pie("/", eds, None)}
{SCRIPT_TEMA}
</body>
</html>"""


def pagina_sin_conexion():
    """Lo que enseña el service worker sin conexión cuando la página pedida no está guardada (ADR 0042), una
    por idioma. Rutas absolutas, porque sale en lugar de cualquier página; sin fecha ni número, porque se
    guarda al instalar y puede tener semanas. No cuenta visitas ni se indexa."""
    portada = "/" + L["carpeta"]
    html_ = cabeza(f'{L["sin_conexion"]} | {L["titulo"]}', portada, L["sin_conexion_txt"], "sin-conexion.html")
    html_ = html_.replace("<head>\n", '<head>\n<meta name="robots" content="noindex">\n', 1)
    return html_ + f"""<body class="pag-que-es">
<header class="cabecera">
  <div class="cabecera-fila"><span></span><span></span><span class="controles">{boton_tema()}</span></div>
  <p class="mancheta"><a href="{portada}">{L["titulo"]}</a></p>
  <p class="lema">{L["lema"]}</p>
</header>
<main class="articulo no-existe">
<h1 class="titular">{L["sin_conexion"]}</h1>
<p>{L["sin_conexion_txt"]}</p>
<p><a href="{portada}">{L["portada"]}</a></p>
</main>
{SCRIPT_TEMA}
</body>
</html>"""


def sitemap(eds):
    """Todas las páginas de todos los idiomas, con la fecha de su último cambio y, en cada una, sus
    versiones en los otros idiomas (xhtml:link), como pide Google para un sitio multilingüe (ADR 0026)."""
    rutas = []
    ultima = publicacion(eds[-1]["fecha"])
    for ruta in ["", "redaccion.html", "dentro.html", "contacto.html", "privacidad.html", "vineta.html", "reportajes.html", "breves.html", "archivo.html", "videos.html", "para-tu-web.html"] + [f"{c}.html" for c in TODAS_SECCIONES]:
        rutas.append((ruta, ultima))
    for sem, ds in por_semanas(eds).items():   # la semana y el mes (ADR 0034)
        rutas.append((f"semana/{sem}/", publicacion(ds[-1]["fecha"])))
    for mes, sems in meses_y_semanas(eds).items():
        rutas.append((f"mes/{mes}/", publicacion(por_semanas(eds)[sems[-1]][-1]["fecha"])))
    for cfg in listas(eds):   # los meses de las páginas que acumulan (ADR 0050)
        if len(cfg["items"]) > cfg["n"]:
            for m in meses_lista(cfg):
                ult = max(publicacion(cfg["fecha"](x)) for x in cfg["items"] if mes_pub(cfg["fecha"](x)) == m)
                rutas.append((f'{cfg["carpeta"]}/{m}.html', ult))
    for d in eds:
        sale = publicacion(d["fecha"])
        rutas.append((f'{d["fecha"]}/', sale))
        for p in d["piezas"] + [d[k] for k in ("editorial", "reportaje") if d.get(k)]:
            rutas.append((f'{d["fecha"]}/{p["id"]}.html', sale))
        for b in d.get("breves", []):
            rutas.append((ruta_breve(b), sale))
    cuerpo = []
    for ruta, f in rutas:
        alternas = "".join(f'<xhtml:link rel="alternate" hreflang="{c}" href="{e(BASE + x["carpeta"] + ruta)}"/>'
                           for c, x in IDIOMAS.items()) + f'<xhtml:link rel="alternate" hreflang="x-default" href="{e(BASE + ruta)}"/>'
        for x in IDIOMAS.values():
            cuerpo.append(f"  <url><loc>{e(BASE + x['carpeta'] + ruta)}</loc><lastmod>{f}</lastmod>{alternas}</url>\n")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            f'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n{"".join(cuerpo)}</urlset>\n')


# Mapa del sitio de noticias (ADR 0063): las piezas de los dos últimos días, en los cinco idiomas. Lo
# llena generar_idioma() con cada idioma y lo escribe main() al final.
NOTICIAS = []
HORAS_NOTICIAS = 48   # Google pide solo lo publicado en los dos últimos días


def noticias_recientes(eds, ahora=None):
    """Las piezas, reportajes, presentaciones y breves que salieron en las últimas 48 horas, o que salen
    en la publicación en curso (la web se genera a las 6:50 para salir a las 7:00), en el idioma de `L`."""
    ahora = ahora or datetime.datetime.now(datetime.timezone.utc)
    desde = ahora - datetime.timedelta(hours=HORAS_NOTICIAS)
    salen = []
    for d in eds:
        sale = hora_de_salida(publicacion(d["fecha"]))
        if sale <= desde or sale > ahora + datetime.timedelta(hours=24):
            continue
        for p in d["piezas"] + [d[k] for k in ("editorial", "reportaje") if d.get(k)]:
            if p.get("titular"):
                salen.append((f'{d["fecha"]}/{p["id"]}.html', sale, texto_plano(p["titular"])))
        for b in d.get("breves", []):
            salen.append((ruta_breve(b), sale, titulo_breve(b)))
    return [(BASE + L["carpeta"] + ruta, L["codigo"], L["titulo"], sale.isoformat(), titular)
            for ruta, sale, titular in salen]


def sitemap_noticias(noticias):
    """El formato de Google para los mapas de noticias: nombre del diario tal como firma sus piezas,
    idioma, hora de salida y titular (como mucho 1000 entradas por mapa)."""
    cuerpo = "".join(
        f"  <url><loc>{e(loc)}</loc><news:news><news:publication><news:name>{e(nombre)}</news:name>"
        f"<news:language>{idioma}</news:language></news:publication>"
        f"<news:publication_date>{sale}</news:publication_date><news:title>{e(titular)}</news:title>"
        f"</news:news></url>\n" for loc, idioma, nombre, sale, titular in noticias[:1000])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            f'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n{cuerpo}</urlset>\n')


SCRIPT_BUSCAR = """<script type="module">
const T = __TEXTOS__, ICONOS = __ICONOS__, POR_PAGINA = 10;
const campo = document.getElementById('q'), estado = document.getElementById('estado'), lista = document.getElementById('resultados'),
      filtros = document.getElementById('filtros'), mas = document.getElementById('mas');
let pf = null, seccion = null, actuales = [], mostrados = 0, vuelta = 0;
const params = new URLSearchParams(location.search);
campo.value = params.get('q') || ''; seccion = params.get('seccion');
try { pf = await import('__RUTA__pagefind/pagefind.js'); await pf.options({ excerptLength: 28 }); await pf.filters(); }
catch (_) { estado.textContent = T.sin_buscador; }
function direccion(q) {   // la búsqueda queda en la dirección, para compartirla tal cual
  const u = new URL(location.href);
  q ? u.searchParams.set('q', q) : u.searchParams.delete('q');
  seccion ? u.searchParams.set('seccion', seccion) : u.searchParams.delete('seccion');
  history.replaceState(null, '', u);
}
function boton(nombre, valor, n) {
  const b = document.createElement('button'); b.type = 'button'; b.className = 'filtro';
  b.textContent = n == null ? nombre : `${nombre} (${n})`;
  b.setAttribute('aria-pressed', String(seccion === valor));
  b.addEventListener('click', () => { seccion = valor; buscar(); });
  return b;
}
function pintaFiltros(r) {
  const cuenta = ((seccion ? r.totalFilters : r.filters) || {}).seccion || {};   // sin sección elegida, el recuento de esta búsqueda
  const nombres = Object.keys(cuenta).filter(k => cuenta[k] > 0).sort((a, b) => cuenta[b] - cuenta[a]);
  filtros.replaceChildren(boton(T.todas, null), ...nombres.map(k => boton(k, k, cuenta[k])));
  filtros.hidden = nombres.length < 2 && !seccion;
}
async function siguientes() {
  const tanda = await Promise.all(actuales.slice(mostrados, mostrados + POR_PAGINA).map(r => r.data()));
  for (const d of tanda) {
    const li = document.createElement('li'); li.className = 'resultado sec-' + ((d.meta && d.meta.clave) || '');
    const rot = document.createElement('p'); rot.className = 'seccion';
    const s = document.createElement('span'); s.textContent = (d.filters && d.filters.seccion && d.filters.seccion[0]) || '';
    const f = document.createElement('span'); f.className = 'fecha-pieza'; f.textContent = (d.meta && d.meta.fecha) || '';
    rot.append(s, f);
    const h = document.createElement('h2'); h.className = 'titular';
    const a = document.createElement('a'); a.href = d.url; a.textContent = (d.meta && d.meta.title) || d.url; h.append(a);
    const x = document.createElement('p'); x.className = 'extracto'; x.innerHTML = d.excerpt;   // Pagefind lo da escapado, con <mark>
    // Puntos suspensivos donde el fragmento corta el texto: delante si no empieza al principio, detrás si no
    // llega al final (Juanjo, 14-11-2026, ADR 0062)
    const plano = s => (s || '').replace(/\\s+/g, ' ').trim(), todo = plano(d.content), trozo = plano(x.textContent);
    if (trozo && !todo.startsWith(trozo)) x.prepend('…\\u00a0');   // sin partir: los puntos no quedan solos en su línea
    if (trozo && !todo.endsWith(trozo)) x.append('\\u00a0…');
    // Una miniatura pequeña bajo el titular, con el texto alrededor y el titular entero (ADR 0062): el dibujo de la
    // pieza o la captura de su recurso; sin ella (los breves), el icono de la sección sobre su color
    const fig = document.createElement('a'); fig.className = 'miniatura'; fig.href = d.url; fig.tabIndex = -1; fig.setAttribute('aria-hidden', 'true');
    const img = d.meta && d.meta.imagen;
    if (img) { const im = document.createElement('img'); im.src = img; im.alt = ''; im.loading = 'lazy'; im.decoding = 'async'; fig.append(im); }
    else { fig.classList.add('sin-imagen'); fig.innerHTML = ICONOS[(d.meta && d.meta.clave) || ''] || ''; }
    li.append(rot, h, fig, x); lista.append(li);
  }
  mostrados += tanda.length; mas.hidden = mostrados >= actuales.length;
}
async function buscar() {
  const q = campo.value.trim(), esta = ++vuelta;
  direccion(q);
  if (!q || !pf) { lista.replaceChildren(); filtros.hidden = true; mas.hidden = true; if (pf) estado.textContent = ''; return; }
  estado.textContent = T.buscando;
  const r = await pf.debouncedSearch(q, seccion ? { filters: { seccion } } : {}, 250);
  if (r === null || esta !== vuelta) return;
  actuales = r.results; mostrados = 0; lista.replaceChildren();
  const n = actuales.length;
  estado.textContent = n === 0 ? T.sin_resultados : n === 1 ? T.resultados_1 : T.resultados_n.replace('{n}', n);
  pintaFiltros(r); await siguientes();
}
// La sección elegida se mantiene al escribir otra búsqueda, hasta pulsar «Todas»: quien llega desde el buscador de una
// sección sigue buscando en ella (ADR 0062)
campo.addEventListener('input', () => buscar());
document.getElementById('buscador').addEventListener('submit', ev => { ev.preventDefault(); buscar(); });
mas.addEventListener('click', siguientes);
if (campo.value) buscar(); else campo.focus();
</script>"""


def pagina_buscar(eds):
    """El buscador (ADR 0007): Pagefind en el navegador, sin servidor; busca en la lengua de la página."""
    textos = {k: L[k] for k in ("resultados_1", "resultados_n", "sin_resultados", "todas", "mas_resultados", "buscando", "sin_buscador")}
    iconos = {c: icono(c) for c in TODAS_SECCIONES + ["reportaje", "breves"]}
    script = (SCRIPT_BUSCAR.replace("__TEXTOS__", json.dumps(textos, ensure_ascii=False)).replace("__RUTA__", recursos("") or "./")
              .replace("__ICONOS__", json.dumps(iconos, ensure_ascii=False)))
    return cabeza(f'{L["buscar"]} | {L["titulo"]}', "", L["buscar_txt"], "buscar.html") + f"""<body class="pag-seccion">
{cabecera("", "buscar.html", eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="portada pagina-buscar">
<h1 class="titulo-seccion">{L["buscar"]}</h1>
<p class="descripcion-seccion">{L["buscar_txt"]}</p>
<form id="buscador" role="search" class="buscador">
  <label class="solo-lector" for="q">{L["buscar_etiqueta"]}</label>
  <span class="campo">{LUPA}<input id="q" name="q" type="search" autocomplete="off" placeholder="{e(L["buscar_campo"])}"></span>
</form>
<div id="filtros" class="filtros" hidden></div>
<p id="estado" class="estado" role="status" aria-live="polite"></p>
<ol id="resultados" class="resultados"></ol>
<p><button type="button" id="mas" class="mas-resultados" hidden>{L["mas_resultados"]}</button></p>
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
{script}
</body>
</html>"""


# --- Las páginas que acumulan (ADR 0050) ---------------------------------------------------------------
# Las secciones, «Breves», «Reportajes» y «La viñeta» enseñan lo más reciente y, al pie, los meses anteriores;
# cada mes, en su página (`<carpeta>/AAAA-MM.html`), con todo lo que salió ese mes. El mes es el de la fecha
# de publicación, la que ve el lector junto a cada pieza. Así ninguna página crece sin fin.
RECIENTES = {"seccion": 12, "reportajes": 4, "breves": 7, "vineta": 7}


def mes_pub(fecha):
    return publicacion(fecha)[:7]


def ficha_columnista(prof, c):
    """Arriba de la página «Opinión», una vez por columnista (ADR 0092): su dibujo, su nombre, quién es y su biografía,
    como la página de un columnista en un diario."""
    bio = c.get("bio", {}).get(L["codigo"]) or c.get("bio", {}).get("es", "")
    return f"""<section class="columnista" aria-label="{e(c["nombre"])}">
  {avatar_columnista(c)}
  <div class="columnista-texto">
    <p class="columnista-nombre">{e(c["nombre"])}</p>
    <p class="firma-quien">{quien_columnista(c)}</p>
    <p class="columnista-bio">{e(bio).replace("{principios}", enlace_principios(prof))}</p>
  </div>
</section>"""


def lista_opinion(prof, ps):
    """La página de «Opinión» (ADR 0092): arriba, la ficha de cada columnista; debajo, las columnas, que no llevan dibujo,
    una debajo de otra, solo texto, en recuadros como el del número (en una rejilla, cada una ocupaba la casilla de un
    dibujo con un icono). La firma no se repite en cada columna; si hay más de un columnista, sí, para saber de quién es."""
    autores = list(dict.fromkeys(p.get("autor") for p in ps if p.get("autor")))
    # Una ficha por columnista: si cambia el modelo y no el nombre (Astra), la del más reciente (ps va de la última a la primera)
    vistos = set()
    fichas = "".join(ficha_columnista(prof, COLUMNISTAS[a]) for a in autores
                     if a in COLUMNISTAS and not (COLUMNISTAS[a]["nombre"] in vistos or vistos.add(COLUMNISTAS[a]["nombre"])))
    varios = len(autores) > 1 or any(a not in COLUMNISTAS for a in autores)
    return fichas + '<div class="lista-opinion">' + "".join(f"""<article class="pieza opinion-item sec-opinion">
  {rotulos(p, True, prof, True)}
  {firma_opinion(p) if varios else ""}
  <h2 class="titular"><a href="{href(prof, p)}">{e(p["titular"])}</a></h2>
  <p class="entradilla">{e(p.get("entradilla"))}</p>
  <p class="leer"><a href="{href(prof, p)}">{L["leer_opinion"]}</a></p>
</article>""" for p in ps) + "</div>"


def lista_seccion(eds, clave):
    todas = [p for d in reversed(eds) for p in ([d["reportaje"]] if d.get("reportaje") else []) + d["piezas"]
             if p.get("seccion") == clave or (clave == "biblioteca" and p.get("biblioteca"))]
    nombre = L["secciones"][clave]
    return {"carpeta": clave, "pagina": f"{clave}.html", "nombre": nombre, "icono": icono(clave), "clase": f"sec-{clave}",
            "activa": clave, "meta": L["descripciones"][clave].format(enlace=L["biblioteca_enlace"], repositorio=L["repositorio_enlace"]),
            "descripcion": descripcion(clave), "items": todas, "fecha": lambda p: p["fecha"], "n": RECIENTES["seccion"],
            "pintar": lista_opinion if clave == "opinion" else
                      lambda prof, ps: en_filas([pieza(prof, p, "destacada", 2, True, True, sin_seccion=True, relleno=True) for p in ps], "fila-seccion"),
            "indice": indice_mes, "filtro": nombre,
            "vacio": L["sin_piezas"], "main": "portada", "scripts": SCRIPT_FILAS}


def lista_reportajes(eds):
    reps = [d["reportaje"] for d in reversed(eds) if d.get("reportaje")]
    return {"carpeta": "reportajes", "pagina": "reportajes.html", "nombre": L["reportajes"], "icono": icono("reportaje"),
            "clase": "sec-reportaje", "activa": "reportajes", "meta": L["descripciones"]["reportajes"],
            "descripcion": descripcion("reportajes"), "items": reps, "fecha": lambda r: r["fecha"], "n": RECIENTES["reportajes"],
            "pintar": lambda prof, rs: "".join(franja_reportaje(prof, r) for r in rs),
            "indice": indice_mes, "filtro": L["reportajes"],
            "vacio": L["sin_reportajes"], "main": "portada", "scripts": ""}


def lista_breves(eds):
    """Todos los breves, del más reciente al más antiguo, agrupados por el día en que salieron."""
    def pintar(prof, ds):
        return "".join(f'<h2><a href="{prof}{d["fecha"]}/">{mayus(fecha_larga(publicacion(d["fecha"])))}</a></h2>'
                       f'<div class="lista-breves">{bloque_breves(d["breves"], False, en_bloque=True)}</div>' for d in ds)
    return {"carpeta": "breves", "pagina": "breves.html", "nombre": L["breves"], "icono": icono("breves"), "clase": "sec-breves",
            "activa": None, "meta": L["descripciones"]["breves"], "descripcion": descripcion("breves"),
            "items": [d for d in reversed(eds) if d.get("breves")], "fecha": lambda d: d["fecha"], "n": RECIENTES["breves"],
            "pintar": pintar, "filtro": L["breves"], "vacio": "", "main": "portada pagina-breves", "scripts": ""}


def lista_vinetas(eds):
    """Las viñetas, de la más reciente a la más antigua; solo los días que la tienen."""
    dias = [d["fecha"] for d in reversed(eds) if bloque_vineta("", eds, d["fecha"], en_archivo=True)]
    return {"carpeta": "vineta", "pagina": "vineta.html", "nombre": L["vineta_titulo"], "icono": icono("vineta"), "clase": "sec-vineta",
            "activa": "vineta", "meta": L["lema"], "descripcion": descripcion("vineta"), "items": dias, "fecha": lambda f: f,
            "n": RECIENTES["vineta"], "pintar": lambda prof, fs: "".join(bloque_vineta(prof, eds, f, en_archivo=True) for f in fs),
            "vacio": L["sin_vinetas"], "main": "portada", "scripts": ""}


def listas(eds):
    """Todas las páginas que acumulan, para escribirlas con sus meses y ponerlas en el mapa del sitio."""
    return [lista_seccion(eds, c) for c in TODAS_SECCIONES] + [lista_reportajes(eds), lista_breves(eds), lista_vinetas(eds)]


def meses_lista(cfg):
    """Los meses con algo, del más reciente al más antiguo."""
    return sorted({mes_pub(cfg["fecha"](x)) for x in cfg["items"]}, reverse=True)


def indice_mes(prof, ps):
    """La página de un mes como índice (ADR 0062): los titulares por días, del más reciente al más antiguo, con su
    entradilla y sin dibujos, para recorrer un mes entero de un vistazo. El día es el de publicación, el que ve el
    lector, y enlaza a su número."""
    dias = {}
    for p in ps:
        dias.setdefault(publicacion(p["fecha"]), []).append(p)
    bloques = []
    for dia, xs in dias.items():
        items = "".join(f'<li><h3 class="titular"><a href="{href(prof, p)}">{e(p["titular"])}</a></h3>'
                        f'<p class="entradilla">{e(p.get("entradilla"))}</p></li>' for p in xs)
        bloques.append(f'<section class="indice-dia"><h2><a href="{prof}{xs[0]["fecha"]}/">{mayus(fecha_larga(dia))}</a></h2>'
                       f'<ul class="indice-mes">{items}</ul></section>')
    return "".join(bloques)


def buscador_lista(cfg, prof):
    """Un buscador que busca solo en esta sección (ADR 0062): lleva al buscador del diario con la sección ya
    elegida, que es el filtro que Pagefind tiene de cada pieza. Es un formulario corriente: va también sin script."""
    if not cfg.get("filtro"):
        return ""
    rotulo = e(L["buscar_en"].format(s=cfg["filtro"]))
    return (f'<form class="buscador lista-buscar" role="search" action="{prof}buscar.html">'
            f'<label class="solo-lector" for="q">{rotulo}</label>'
            f'<span class="campo">{LUPA}<input id="q" name="q" type="search" autocomplete="off" placeholder="{rotulo}"></span>'
            f'<input type="hidden" name="seccion" value="{e(cfg["filtro"])}"></form>')


def selector_meses(cfg, prof, actual=None):
    """«Por meses» como el calendario de la hemeroteca (ADR 0062): un año cada vez, con flechas, y sus doce meses en
    rejilla; los que tienen algo enlazan a su página y los demás van en gris. El que se está viendo, en azul; el
    mes en curso, rodeado con el bolígrafo rojo (lo pone SCRIPT_MESES, con la fecha de quien lo mira). Sin script,
    todos los años, uno debajo de otro."""
    meses = set(meses_lista(cfg))
    anyos = sorted({int(m[:4]) for m in meses})
    anyos = list(range(anyos[0], anyos[-1] + 1))
    visible = int(actual[:4]) if actual else anyos[-1]
    abrev = [m + ("." if L["codigo"] in ("es", "gl") else "") for m in MESES_ABREV[L["codigo"]].split()]
    bloques = []
    for y in anyos:
        celdas = []
        for i in range(12):
            m = f"{y}-{i + 1:02d}"
            nombre = e(mes_largo(m + "-01"))
            if m in meses:
                elegido = ' class="elegido" aria-current="page"' if m == actual else ""
                celdas.append(f'<li data-mes="{m}"><a href="{prof}{cfg["carpeta"]}/{m}.html" title="{nombre}" '
                              f'aria-label="{nombre}"{elegido}>{e(abrev[i])}</a></li>')
            else:
                celdas.append(f'<li data-mes="{m}"><span><abbr title="{nombre}">{e(abrev[i])}</abbr></span></li>')
        bloques.append(
            f'<div class="meses-anyo" data-anyo="{y}"{"" if y == visible else " hidden"}><div class="cal-nav">'
            f'<button type="button" class="cal-ant" title="{L["anyo_ant"]}" aria-label="{L["anyo_ant"]}" hidden>{CHEVRON_IZQ}</button>'
            f'<p class="meses-titulo">{y}</p>'
            f'<button type="button" class="cal-sig" title="{L["anyo_sig"]}" aria-label="{L["anyo_sig"]}" hidden>{CHEVRON_DER}</button></div>'
            f'<ol class="meses-rejilla">{"".join(celdas)}</ol></div>')
    return (f'<div class="selector-meses">{"".join(bloques)}</div>'
            '<noscript><style>.meses-anyo[hidden]{display:block}</style></noscript>')


SCRIPT_MESES = """<script>
(() => {
  // Un año cada vez, con flechas, como el mes en la hemeroteca (ADR 0062); el mes en curso, con el bolígrafo rojo
  const h = new Date(), hoy = `${h.getFullYear()}-${String(h.getMonth() + 1).padStart(2, '0')}`;
  document.querySelectorAll('.selector-meses').forEach(s => {
    const bloques = [...s.querySelectorAll('.meses-anyo')];
    function ver(i, foco) {
      bloques.forEach((b, j) => { b.hidden = j !== i; });
      const b = bloques[i].querySelector(foco);
      (b.disabled ? bloques[i].querySelector(foco === '.cal-ant' ? '.cal-sig' : '.cal-ant') : b).focus();
    }
    bloques.forEach((b, i) => {
      const ant = b.querySelector('.cal-ant'), sig = b.querySelector('.cal-sig');
      ant.hidden = sig.hidden = false;
      ant.disabled = i === 0; sig.disabled = i === bloques.length - 1;
      ant.addEventListener('click', () => ver(i - 1, '.cal-ant'));
      sig.addEventListener('click', () => ver(i + 1, '.cal-sig'));
    });
    const li = s.querySelector(`li[data-mes="${hoy}"]`);
    if (li) li.classList.add('hoy');
  });
})();
</script>"""


def pagina_lista(eds, cfg, mes=None):
    """La página de una sección (o de los breves, los reportajes o las viñetas) o, con `mes`, la de uno de sus meses."""
    hay_meses = len(cfg["items"]) > cfg["n"]
    buscador = buscador_lista(cfg, "" if mes is None else "../")
    if mes is None:
        prof, ruta = "", cfg["pagina"]
        items = cfg["items"][:cfg["n"]]
        cuerpo = cfg["pintar"](prof, items) if items else (f'<p class="vacio">{cfg["vacio"]}</p>' if cfg["vacio"] else "")
        if hay_meses:
            cuerpo += (f'<nav class="archivo-meses" aria-labelledby="t-meses"><h2 id="t-meses">{L["por_meses"]}</h2>'
                       f'{selector_meses(cfg, prof)}</nav>')
        titulo, encabezado = f'{cfg["nombre"]} | {L["titulo"]}', (
            f'<h1 class="titulo-seccion {cfg["clase"]}">{cfg["icono"]} {cfg["nombre"]}</h1>\n'
            f'<p class="descripcion-seccion">{cfg["descripcion"]}</p>\n{buscador}')
        main = cfg["main"]
    else:
        # Como la hemeroteca: a la izquierda, el título, el buscador y los meses; a la derecha, el mes
        prof, ruta = "../", f'{cfg["carpeta"]}/{mes}.html'
        del_mes = [x for x in cfg["items"] if mes_pub(cfg["fecha"](x)) == mes]
        nombre_mes = mes_largo(mes + "-01")
        titulo = f'{cfg["nombre"]} · {nombre_mes} | {L["titulo"]}'
        izquierda = (f'<p class="seccion semana-rotulo {cfg["clase"]}"><a href="../{cfg["pagina"]}">{cfg["icono"]} {cfg["nombre"]}</a></p>\n'
                     f'<h1 class="titulo-seccion">{nombre_mes}</h1>\n{buscador}'
                     f'<nav class="mes-meses" aria-label="{L["por_meses"]}">{selector_meses(cfg, prof, mes)}</nav>')
        if cfg.get("indice"):
            encabezado, cuerpo = "", (f'<div class="mes-lista"><div class="mes-izq">{izquierda}</div>'
                                      f'<div class="mes-indice">{cfg["indice"](prof, del_mes)}</div></div>')
            main = f'{cfg["main"]} mes-ancha'
        else:
            encabezado, cuerpo, main = izquierda, cfg["pintar"](prof, del_mes), cfg["main"]
    return cabeza(titulo, prof, cfg["meta"], ruta) + f"""<body class="pag-seccion">
{cabecera(prof, ruta, eds[-1]["fecha"], eds[-1]["numero"], True, h1=False, activa=cfg["activa"])}
<main class="{main}">
{encabezado}
{cuerpo}
</main>
{pie(prof, eds, None)}
{SCRIPT_TEMA}
{cfg["scripts"]}
{SCRIPT_MESES if hay_meses else ""}
</body>
</html>"""


def pagina_breves(eds, mes=None):
    return pagina_lista(eds, lista_breves(eds), mes)


def pagina_vinetas(eds, mes=None):
    return pagina_lista(eds, lista_vinetas(eds), mes)


# ---------------------------------------------------------------------------------------------------
# Para tu web (ADR 0032): canales RSS, datos abiertos, el widget que se incrusta en otra web, su
# configurador y el botón de cada pieza, que copia su tarjeta o la pieza entera para republicarla.
# ---------------------------------------------------------------------------------------------------

LICENCIA_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
IMPRESORA = ('<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/>'
             '<path d="M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6"/><rect x="6" y="14" width="12" height="8" rx="1"/></svg>')   # printer (Lucide)


def qr_svg(url):
    """El QR de una dirección, en SVG, para el papel (ADR 0054). Con segno (BSD-3-Clause, en el Dockerfile); sin él, nada."""
    try:
        import segno
    except ImportError:
        return ""
    # Sin medidas fijas y con viewBox, para que el dibujo llene la caja que le da la hoja de estilos
    return segno.make(url, error="m").svg_inline(border=0, dark="#000", omitsize=True, svgclass="qr").replace("<svg ", '<svg aria-hidden="true" ', 1)


def cola_papel(ruta, origen_html, comprobado_html):
    """Solo en papel, al final del texto y dentro de sus columnas: el enlace a la conversación, las fuentes con su
    dirección y el QR de la pieza, porque en el papel no se pueden pulsar los enlaces. Fuera de las columnas, las
    fuentes se quedaban solas en una página casi vacía."""
    comprobado_html = comprobado_html.replace('id="comp-', 'id="papel-comp-').replace('aria-labelledby="comp-', 'aria-labelledby="papel-comp-')
    return f'<div class="solo-papel cola-papel" data-pagefind-ignore>{origen_html}{comprobado_html}<p class="papel-creditos">{creditos_papel(ruta)}</p></div>'


def creditos_papel(ruta):
    """Lo que dice el pie de la web y en el papel no se imprime: que lo redacta una IA y lo revisa una persona,
    que la edición es una traducción automática, de quién es y con qué licencia (ADR 0054 y 0055)."""
    anyo = ruta[:4] if ruta[:4].isdigit() else str(datetime.date.today().year)
    trad = f' {L["traduccion"]}' if L["traduccion"] else ""
    return f'{L["redactado"]}{trad} © {anyo} Juan José de Haro {L["y"]} Raül Torres. {L["licencia"]} CC BY-SA 4.0.'


def qr_papel(ruta):
    """Solo en papel, arriba a la derecha de cada pieza, junto al título: su QR y su dirección. Al final del texto,
    el reparto de las columnas lo mandaba a veces solo a una página nueva."""
    url = BASE + L["carpeta"] + ruta
    return f'<div class="solo-papel papel-qr" data-pagefind-ignore>{qr_svg(url)}<p><span>{e(url)}</span></p></div>'


ICONO_LLEVAR = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/></svg>'   # code-xml
ICONO_LISTA = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h.01"/><path d="M3 12h.01"/><path d="M3 19h.01"/><path d="M8 5h13"/><path d="M8 12h13"/><path d="M8 19h13"/></svg>'   # list
ICONO_TARJETAS = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/></svg>'   # layout-grid
ICONO_RSS = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11a9 9 0 0 1 9 9"/><path d="M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1"/></svg>'   # rss
ICONO_COPIAR = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>'   # copy
TOPE_FEED = 100        # piezas del canal general; los de sección y grupo, TOPE_FILTRO
TOPE_FILTRO = 50
TOPE_NOTICIAS = 50     # piezas de cada noticias*.json que lee el widget (enseña 20 como mucho)
ALTO_TARJETA = 500     # alto del iframe de la tarjeta de una pieza; el dibujo se encoge si falta sitio
# Filtros del widget y de los canales: las secciones, el reportaje y los breves; y los tres grupos
CLAVES_FILTRO = TODAS_SECCIONES + ["reportaje", "breves"]

# Los colores del tema claro de cada sección (comun.css), para el dibujo suelto que se ve fuera del
# diario: con <img> no le llegan las variables de la página. Dentro del widget, mandan las variables.
COLOR_SUELTO = {
    "herramientas": ("#1c3faa", "#e6ebf8", "#c9d4f2"), "debates": ("#b04f0c", "#fbeadb", "#f3cdaa"),
    "vibecoding": ("#1d7547", "#e2f1e8", "#bfe0cc"), "novedades": ("#6a3d9e", "#eee6f7", "#d8c6ee"),
    "multimedia": ("#a8206f", "#fae4f0", "#f2bedb"), "reportaje": ("#1c3faa", "#eef1fa", "#dfe5f7"),
    "biblioteca": ("#0b6e79", "#e0f2f3", "#b7e1e5"), "hace-un-ano": ("#7a4f2a", "#f6ede3", "#e8d3bd"),
    "opinion": ("#4a3f6b", "#efedf5", "#dcd7ea"),
}
SUELTO_BASE = {"--ilu-tinta": "#16181d", "--ilu-rojo": "#c8202c", "--c-herramientas": "#1c3faa",
               "--c-comunidad": "#1d7547", "--c-multimedia": "#a8206f"}


def estilo_suelto(seccion):
    """Las reglas de los dibujos de comun.css (.ilu .t, .ilu .fa…), para el <style> del dibujo suelto:
    con la clase propia del dibujo y cada variable con el color claro de su sección como reserva."""
    c, tinte, medio = COLOR_SUELTO.get(seccion, ("#1c3faa", "#f1f2f4", "#dfe5f7"))
    reserva = dict(SUELTO_BASE, **{"--ilu-azul": c, "--ilu-relleno": medio})
    reglas = re.findall(r"^\.ilu ((?:g)?\.[\w-]+) \{([^}]*)\}", (RAIZ / "estaticos" / "comun.css").read_text(), re.M)
    css = "".join(f".ilu-d {sel}{{{cuerpo.strip()}}}" for sel, cuerpo in reglas)
    css = re.sub(r"var\((--[\w-]+)\)", lambda m: f"var({m.group(1)},{reserva[m.group(1)]})" if m.group(1) in reserva else m.group(0), css)
    return f"svg.ilu-d{{background:var(--sec-tinte,{tinte})}}" + css


def dibujo_suelto(fecha, x, seccion):
    """El dibujo de una pieza como archivo propio (ilustraciones/AAAA-MM-DD-id.svg en cada idioma), con
    sus colores dentro: lo usan el RSS, la pieza republicada y el widget."""
    f = con_traduccion("ilustraciones", f"{fecha}-{x['id']}.svg")
    if not f.exists():
        return
    svg = re.sub(r"<\?xml.*?\?>", "", f.read_text()).strip()
    svg = re.sub(r"<svg\b", '<svg class="ilu-d"', svg, count=1)
    svg = re.sub(r"(<svg\b[^>]*>)", lambda m: m.group(1) + f"<style>{estilo_suelto(seccion)}</style>", svg, count=1)
    escribir(SITIO / L["carpeta"] / "ilustraciones" / f.name, svg + "\n")


def imagen_pieza(fecha, x):
    """La dirección pública del dibujo de una pieza (o de la captura de su recurso) y su descripción."""
    if con_traduccion("ilustraciones", f"{fecha}-{x['id']}.svg").exists():
        return f'{BASE}{L["carpeta"]}ilustraciones/{fecha}-{x["id"]}.svg', x.get("ilustracion_alt") or x["titular"]
    r = next((r for r in x.get("recursos", []) if r.get("captura")), None)
    if r:
        return f'{BASE}capturas/{pathlib.Path(r["captura"]).name}', r.get("captura_alt") or r.get("titulo", "")
    return None, None


def fecha_con_anyo(iso, dia=True):
    """«Domingo, 8 de noviembre de 2026», en el idioma de la página; con `dia=False`, sin el día de la semana."""
    d = datetime.date.fromisoformat(iso)
    mes = L["meses"][d.month - 1]
    if L["codigo"] == "en":
        t = f"{d.day} {mes} {d.year}"
    elif L["codigo"] == "eu":
        t = f"{d.year}ko {mes}ren {d.day}a"
    else:
        t = f"{d.day} {de_mes(mes)} de {d.year}"
    return con_dia(t, L["dias"][d.weekday()]) if dia else t


def grupo_de(x):
    g = (x.get("mensaje") or {}).get("grupo") or x.get("grupo")
    return g if g in GRUPOS else None


def ficha_datos(d, x, tipo):
    """Una pieza, un reportaje o un breve, tal como lo leen los canales RSS y el widget."""
    sale = publicacion(d["fecha"])
    if tipo == "breve":
        ruta, pid, sec = ruta_breve(x), f'{d["fecha"]}/breve-{x["n"]}', "breves"
        titular, entradilla, img, alt = titulo_breve(x), texto_plano(x.get("texto", "")), None, None
        nombre = L["breves"]
    else:
        ruta, pid = f'{d["fecha"]}/{x["id"]}.html', f'{d["fecha"]}/{x["id"]}'
        sec = "reportaje" if tipo == "reportaje" else x.get("seccion", "")
        titular, entradilla = texto_plano(x["titular"]), texto_plano(x.get("entradilla", ""))
        img, alt = imagen_pieza(d["fecha"], x)
        nombre = rotulo_reportaje(x) if tipo == "reportaje" else L["secciones"].get(sec, "")
    return {"id": pid, "tipo": tipo, "seccion": sec, "seccion_nombre": nombre,
            "biblioteca": sec == "biblioteca" or bool(x.get("biblioteca")), "grupo": grupo_de(x),
            "antetitulo": texto_plano(x.get("antetitulo", "")), "titular": titular, "entradilla": entradilla,
            "sale": sale, "sale_texto": fecha_corta(sale), "url": BASE + L["carpeta"] + ruta,
            "imagen": img, "imagen_alt": alt}


def todas_las_fichas(eds):
    """De la más reciente a la más antigua; dentro de cada número, el reportaje, las piezas y los breves."""
    fichas = []
    for d in reversed(eds):
        if d.get("reportaje"):
            fichas.append(ficha_datos(d, d["reportaje"], "reportaje"))
        fichas += [ficha_datos(d, p, "pieza") for p in d["piezas"]]
        fichas += [ficha_datos(d, b, "breve") for b in d.get("breves", [])]
    return fichas


def filtrar(fichas, clave):
    """Las de una sección (la Biblioteca incluye las noticias sobre sus documentos), del reportaje, de
    los breves o de un grupo."""
    if clave in GRUPOS:
        return [f for f in fichas if f["grupo"] == clave]
    if clave == "biblioteca":
        return [f for f in fichas if f["biblioteca"]]
    return [f for f in fichas if f["seccion"] == clave]


def nombre_filtro(clave):
    if clave in GRUPOS:
        return GRUPOS[clave][0]
    return {"reportaje": L["reportajes"], "breves": L["breves"]}.get(clave) or L["secciones"][clave]


def archivo_feed(clave=None):
    """feed.xml para todo el diario; feed-<sección>.xml, feed-reportajes.xml, feed-breves.xml y
    feed-<grupo>.xml para cada parte."""
    return "feed.xml" if not clave else f'feed-{"reportajes" if clave == "reportaje" else clave}.xml'


def rss(fichas, clave=None):
    """RSS 2.0, de lo más reciente a lo más antiguo, con el dibujo de cada pieza. Fechas en UTC."""
    base = BASE + L["carpeta"]
    items = []
    for f in fichas:
        cuando = hora_de_salida(f["sale"])
        media = ""
        if f["imagen"]:
            tipo = "image/svg+xml" if f["imagen"].endswith(".svg") else "image/png"
            media = (f'\n    <media:content url="{e(f["imagen"])}" medium="image" type="{tipo}">'
                     f'<media:description>{e(f["imagen_alt"])}</media:description></media:content>')
        items.append(f"""  <item>
    <title>{e(f["titular"])}</title>
    <link>{e(f["url"])}</link>
    <guid isPermaLink="true">{e(f["url"])}</guid>
    <pubDate>{format_datetime(cuando)}</pubDate>
    <category>{e(f["seccion_nombre"])}</category>
    <description>{e(f["entradilla"])}</description>{media}
  </item>""")
    titulo = L["titulo"] + (f" · {nombre_filtro(clave)}" if clave else "")
    anyo = datetime.date.today().year
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">
<channel>
  <title>{e(titulo)}</title>
  <link>{e(base)}</link>
  <atom:link href="{e(base + archivo_feed(clave))}" rel="self" type="application/rss+xml"/>
  <description>{e(L["lema"])}</description>
  <language>{L["codigo"]}</language>
  <copyright>© {anyo} Juan José de Haro, Raül Torres. CC BY-SA 4.0 ({LICENCIA_URL})</copyright>
  <image><url>{BASE}icono-192.png</url><title>{e(titulo)}</title><link>{e(base)}</link></image>
{chr(10).join(items)}
</channel>
</rss>
"""


def datos_json(fichas, que):
    return json.dumps({"diario": L["titulo"], "url": BASE + L["carpeta"], "idioma": L["codigo"],
                       "licencia": "CC BY-SA 4.0", "licencia_url": LICENCIA_URL, "que": que,
                       "noticias": fichas}, ensure_ascii=False, separators=(",", ":")) + "\n"


def publicar_canales(base, eds):
    """Los canales RSS y los datos que lee el widget: noticias.json (todo), noticias-<filtro>.json y
    datos/AAAA-MM.json con todo lo de un mes, para la tarjeta de una pieza concreta."""
    fichas = todas_las_fichas(eds)
    escribir(base / "feed.xml", rss(fichas[:TOPE_FEED]))
    escribir(base / "noticias.json", datos_json(fichas[:TOPE_NOTICIAS], "todo"))
    for clave in CLAVES_FILTRO + list(GRUPOS):
        parte = filtrar(fichas, clave)
        escribir(base / archivo_feed(clave), rss(parte[:TOPE_FILTRO], clave))
        escribir(base / f"noticias-{clave}.json", datos_json(parte[:TOPE_NOTICIAS], clave))
    shutil.rmtree(base / "datos", ignore_errors=True)
    meses = {}
    for f in fichas:
        meses.setdefault(f["id"][:7], []).append(f)
    for mes, lista in meses.items():
        escribir(base / "datos" / f"{mes}.json", datos_json(lista, mes))


def url_widget(**params):
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v}, safe="/")
    return f'{BASE}{L["carpeta"]}insertar.html' + (f"?{q}" if q else "")


def codigo_tarjeta(fecha, x):
    """El código que pega quien quiere la tarjeta de una pieza en su web."""
    src = url_widget(pieza=fecha + "/" + x["id"])
    return (f'<iframe src="{e(src)}" title="{e(L["titulo"])}: {e(texto_plano(x["titular"]))}" '
            f'width="100%" height="{ALTO_TARJETA}" style="border:0;max-width:640px" loading="lazy"></iframe>')


def absoluto(html_, url):
    """Los enlaces y las imágenes, con la dirección completa: el texto se pega en otra web."""
    return re.sub(r'\b(href|src)="([^"]*)"', lambda m: f'{m.group(1)}="{e(urllib.parse.urljoin(url, html.unescape(m.group(2))))}"', html_)


def republicable(d, x, ruta, eds, reportaje=False):
    """La pieza entera, lista para pegar en otra web, con los créditos y la licencia al final (CC BY-SA)."""
    url = BASE + L["carpeta"] + ruta
    partes = [f'<p><em>{e(x["antetitulo"])}</em></p>'] if x.get("antetitulo") else []
    partes.append(f'<h2>{e(x["titular"])}</h2>')
    if x.get("entradilla"):
        partes.append(f'<p><strong>{e(x["entradilla"])}</strong></p>')
    img, alt = imagen_pieza(d["fecha"], x)
    if img:
        partes.append(f'<figure><img src="{e(img)}" alt="{e(alt)}" width="600" style="max-width:100%;height:auto"></figure>')
    if reportaje:
        for a in x.get("apartados", []):
            if a.get("ladillo"):
                partes.append(f'<h3>{e(a["ladillo"])}</h3>')
            partes += [f"<p>{md(t)}</p>" for t in a.get("parrafos", [])]
            # La tabla se desplaza dentro de su marco: en un móvil no ensancha la página ajena
            partes.append(tabla(a.get("tabla")).replace('<figure class="tabla">', '<figure style="overflow-x:auto;margin:1em 0">'))
            partes.append(grafico(a.get("grafico")))
        if x.get("claves"):
            partes.append(f'<h3>{L["claves"]}</h3><ul>{"".join(f"<li>{md(c)}</li>" for c in x["claves"])}</ul>')
    else:
        partes += [f"<p>{md(enlaces_biblioteca('../', t, eds, x))}</p>" for t in x.get("cuerpo", [])]
        partes.append(grafico(x.get("grafico")))
        for r in x.get("recursos") or []:   # los recursos del repositorio, sin su captura ampliable
            titulo = enlace(r["url"], e(r["titulo"])) if r.get("url") else e(r["titulo"])
            datos = " · ".join(e(v) for v in (r.get("autoria"), r.get("licencia")) if v)
            partes.append(f'<h3>{titulo}</h3>' + (f"<p><em>{datos}</em></p>" if datos else "")
                          + "".join(f"<p>{md(t)}</p>" for t in r.get("texto", [])))
    if x.get("correccion"):
        partes.append(f'<p><em>{md(x["correccion"])}</em></p>')
    fuentes = [f for f in x.get("fuentes", []) if f.get("url")]
    if fuentes:
        partes.append(f'<p>{L["rep_fuentes"]}: ' + ", ".join(enlace(f["url"], e(f["titulo"] or f["url"])) for f in fuentes) + ".</p>")
    partes.append(origen(dict(x, grupo=grupo_de(x))))
    diario = enlace(url, L["titulo"])
    creditos = [L["rep_original"].format(diario=diario, fecha=fecha_con_anyo(publicacion(d["fecha"]))),
                L["rep_derechos"].format(anyo=publicacion(d["fecha"])[:4], licencia=enlace(LICENCIA_URL + L["deed"], "CC BY-SA 4.0")),
                L["rep_redactado"]] + ([L["traduccion"]] if L["traduccion"] else [])
    partes.append(f'<p><small>{" ".join(creditos)}</small></p>')
    return absoluto("\n".join(p for p in partes if p), url)


def menu_compartir(ident, enlace_d, imagen_d, datos=""):
    """El botón «Compartir» y su menú (ADR 0090): el enlace (compartirlo o copiarlo) y la imagen que dibuja el
    navegador (compartirla, copiarla o guardarla). Qué opciones salen lo decide compartir.js según el navegador."""
    def op(accion, rotulo, desc, extra="", oculto=" hidden"):
        return (f'<button type="button" class="llevar-op compartir-op" data-accion="{accion}"{extra}{oculto}>'
                f'<b>{L[rotulo]}</b><span>{e(desc)}</span></button>')
    return (f'<span class="llevar"><button type="button" class="compartir abre-compartir" aria-expanded="false" '
            f'aria-controls="{ident}"{datos}>{COMPARTIR}<span>{L["compartir"]}</span></button>'
            f'<span class="llevar-menu" id="{ident}" hidden>'
            + op("enlace", "compartir_enlace", enlace_d)
            + op("copiar-enlace", "copiar_enlace", L["copiar_enlace_d"], f' data-hecho="{e(L["copiado"])}"', "")
            + op("imagen", "imagen_compartir", imagen_d)
            + op("copiar-imagen", "imagen_copiar", L["imagen_copiar_d"], f' data-hecho="{e(L["imagen_copiada"])}"', "")
            + op("guardar-imagen", "imagen_guardar", L["imagen_guardar_d"], "", "")
            + '</span></span>')


def script_compartir(prof):
    """El código del botón «Compartir». Puede salir más de una vez en una página (un artículo y su viñeta):
    el navegador lo descarga una vez y el propio código no se ejecuta dos."""
    return f'<script src="{recursos(prof)}compartir.js?v={version_estatico("compartir.js")}" defer></script>'


def acciones(fecha, x, ruta, d, eds, reportaje=False, llevar=True):
    """Compartir y «Para tu web»: un botón que despliega la tarjeta para incrustar, la pieza entera para
    republicarla y la página con el resto de opciones. El texto republicable va en un <template>, fuera
    del <article>, para que el buscador no lo cuente dos veces."""
    prof = "../"
    llevar = llevar and (f'<span class="llevar"><button type="button" class="compartir llevar-boton" aria-expanded="false" aria-controls="menu-llevar" '
              f'title="{e(L["llevar"])}">{ICONO_LLEVAR}<span>{L["llevar"]}</span></button>'
              f'<span class="llevar-menu" id="menu-llevar" hidden>'
              f'<button type="button" class="llevar-op" data-copiar="{e(codigo_tarjeta(fecha, x))}" data-hecho="{e(L["llevar_copiado"])}">'
              f'<b>{L["llevar_tarjeta"]}</b><span>{L["llevar_tarjeta_desc"]}</span></button>'
              f'<button type="button" class="llevar-op" data-plantilla="republicar" data-hecho="{e(L["llevar_copiado"])}">'
              f'<b>{L["llevar_completa"]}</b><span>{L["llevar_completa_desc"]}</span></button>'
              f'<a class="llevar-op llevar-mas" href="{prof}para-tu-web.html">{L["llevar_mas"]}</a></span></span>')
    if not llevar:   # el editorial no entra en el widget ni en los canales: solo se comparte
        llevar = ""
    botones = (f'<div class="acciones" data-pagefind-ignore>{menu_compartir("menu-compartir", L["compartir_enlace_d"], L["imagen_compartir_d"])}{boton_comentar()}'
               f'<button type="button" class="compartir imprimir">{IMPRESORA}<span>{L["imprimir"]}</span></button>{llevar}</div>{script_compartir(prof)}')
    if not llevar:
        return botones, ""
    plantilla = f'<template id="republicar">{republicable(d, x, ruta, eds, reportaje)}</template>'
    return botones, plantilla


SCRIPT_WIDGET = """<script>
(function(){
  var T=__TEXTOS__, CLAVES=__CLAVES__, GR=__GRUPOS__;
  var q=new URLSearchParams(location.search), sec=q.get('seccion')||'', gr=q.get('grupo')||'', pieza=q.get('pieza')||'';
  if(CLAVES.indexOf(sec)<0) sec=''; if(!GR[gr]) gr='';
  if(!/^\\d{4}-\\d{2}-\\d{2}\\/[\\w-]+$/.test(pieza)) pieza='';
  var n=Math.min(20,Math.max(1,parseInt(q.get('n'),10)||5)), estilo=q.get('estilo')==='lista'?'lista':'tarjetas';   // por defecto, tarjetas con dibujo
  var caja=document.getElementById('contenido'), mas=document.getElementById('mas'), filtro=document.getElementById('filtro');
  function el(t,c,x){var e=document.createElement(t); if(c)e.className=c; if(x!=null)e.textContent=x; return e;}
  function enlace(it,c){var a=el('a',c,it.titular); a.href=it.url; a.target='_blank'; a.rel='noopener'; return a;}
  function rotulo(it){var p=el('p','seccion'); p.append(el('span','',it.seccion_nombre),' ',el('span','fecha-pieza',it.sale_texto)); return p;}
  function dibujo(it){
    var f=el('figure','ilu'); if(!it.imagen){f.hidden=true; return f;}
    if(!/\\.svg$/.test(it.imagen)){var i=el('img'); i.src=it.imagen; i.alt=it.imagen_alt||''; f.append(i); return f;}
    // El dibujo, dentro de la página: así toma los colores del tema, también en oscuro
    fetch(it.imagen).then(function(r){if(!r.ok)throw 0; return r.text();}).then(function(t){
      var s=new DOMParser().parseFromString(t,'image/svg+xml').documentElement;
      if(s.nodeName!=='svg')throw 0;
      s.querySelectorAll('script,foreignObject').forEach(function(x){x.remove();});
      s.setAttribute('role','img'); s.setAttribute('aria-label',it.imagen_alt||it.titular);
      f.append(document.importNode(s,true));
    }).catch(function(){f.hidden=true;});
    return f;
  }
  function pinta(lista){
    caja.replaceChildren();
    if(pieza){
      var it=lista.find(function(x){return x.id===pieza;});
      if(!it){caja.append(el('p','w-aviso',T.w_sin)); return;}
      document.title=T.titulo+': '+it.titular;
      var a=el('article','w-pieza sec-'+it.seccion); a.append(dibujo(it),rotulo(it));
      if(it.antetitulo) a.append(el('p','antetitulo',it.antetitulo));
      var h=el('h2','w-titular'); h.append(enlace(it)); a.append(h);
      if(it.entradilla) a.append(el('p','w-entradilla',it.entradilla));
      caja.append(a); mas.href=it.url; mas.textContent=T.w_leer+' →'; return;
    }
    if(sec) lista=lista.filter(function(x){return sec==='biblioteca'?x.biblioteca:x.seccion===sec;});
    if(gr) lista=lista.filter(function(x){return x.grupo===gr;});
    lista=lista.slice(0,n);
    if(!lista.length){caja.append(el('p','w-aviso',T.w_sin)); return;}
    var ol=el('ol',estilo==='tarjetas'?'w-tarjetas':'w-lista');
    lista.forEach(function(it){
      var li=el('li','sec-'+it.seccion);
      if(estilo==='tarjetas') li.append(dibujo(it));
      var tx=el('div','w-texto'); tx.append(rotulo(it)); var h=el('h2','w-titular'); h.append(enlace(it)); tx.append(h);
      if(estilo==='tarjetas'&&it.entradilla) tx.append(el('p','w-entradilla',it.entradilla));
      li.append(tx); ol.append(li);
    });
    caja.append(ol);
  }
  var nombres=[]; if(sec) nombres.push(T.filtros[sec]); if(gr) nombres.push(GR[gr]);
  filtro.textContent=pieza?'':nombres.join(' · ');
  var origen=pieza?'datos/'+pieza.slice(0,7)+'.json':sec?'noticias-'+sec+'.json':gr?'noticias-'+gr+'.json':'noticias.json';
  fetch(origen).then(function(r){if(!r.ok)throw 0; return r.json();}).then(function(d){pinta(d.noticias||[]);})
    .catch(function(){caja.replaceChildren(el('p','w-aviso',T.w_error));});
})();
</script>"""

CSS_WIDGET = """
html, body { height: 100%; }
body.w { margin: 0; background: transparent; font-size: 1rem; line-height: 1.4; }
.w-caja { box-sizing: border-box; height: 100%; display: flex; flex-direction: column; background: var(--papel);
  border: 1px solid var(--filete); border-radius: 8px; overflow: hidden; }
.w-cab { display: flex; align-items: baseline; justify-content: space-between; gap: .6rem; flex-wrap: wrap;
  padding: .55rem .9rem .45rem; border-bottom: 3px double var(--tinta); }
.w-h1 { margin: 0; font-size: 1rem; line-height: 1.3; }
.w-marca { font-weight: 700; font-size: 1.15rem; color: var(--tinta); text-decoration: none; font-variation-settings: "opsz" 48; }
.w-filtro { font-style: italic; color: var(--tinta-2); font-size: .9rem; }
.w-contenido { flex: 1; min-height: 0; overflow: auto; padding: 0 .9rem; display: flex; flex-direction: column; }
.w-pie { padding: .45rem .9rem .55rem; border-top: 1px solid var(--filete); font-size: .92rem; }
.w-pie a, .w-titular a { color: var(--tinta); }
.w-titular { font-size: 1.05rem; line-height: 1.3; margin: .1rem 0 0; font-weight: 600; }
.w-titular a { text-decoration: none; }
.w-titular a:hover, .w-titular a:focus-visible { text-decoration: underline; }
.seccion { margin: 0; font-size: .82rem; font-weight: 600; display: flex; gap: .4rem; flex-wrap: wrap; }
.fecha-pieza { color: var(--tinta-2); font-weight: 400; font-style: italic; }
.w-lista, .w-tarjetas { list-style: none; margin: 0; padding: 0; }
.w-lista li { padding: .6rem 0 .6rem .7rem; border-left: 3px solid var(--sec, var(--tinta)); margin: .55rem 0; }
.w-tarjetas li { display: grid; grid-template-columns: minmax(6rem, 34%) 1fr; gap: .8rem; align-items: start;
  padding: .7rem 0; border-bottom: 1px solid var(--filete); }
.w-tarjetas li:last-child { border-bottom: 0; }
.w-tarjetas .ilu { margin: 0; padding: .3rem; border-radius: 4px; }
.w-tarjetas .ilu[hidden] + .w-texto { grid-column: 1 / -1; }
.w-entradilla { margin: .3rem 0 0; color: var(--tinta-2); font-size: .92rem;
  display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.w-pieza { flex: 1; min-height: 0; display: flex; flex-direction: column; padding: .8rem 0; }
.w-pieza .ilu { position: relative; flex: 1 1 0; min-height: 7rem; margin: 0 0 .7rem; border-radius: 4px; }
/* El dibujo llena el sitio que deja el texto, sin deformarse: con poco alto, se encoge */
.w-pieza .ilu svg, .w-pieza .ilu img { position: absolute; inset: .5rem; width: calc(100% - 1rem); height: calc(100% - 1rem); object-fit: contain; }
.w-pieza .antetitulo { margin: .3rem 0 0; font-style: italic; color: var(--tinta-2); font-size: .95rem; }
.w-pieza .w-titular { font-size: 1.3rem; }
.w-pieza .w-entradilla { -webkit-line-clamp: 4; font-size: 1rem; }
.w-aviso { color: var(--tinta-2); font-style: italic; }
.ilu img { display: block; width: 100%; height: auto; }
@media (max-width: 22rem) { .w-tarjetas li { grid-template-columns: 1fr; } }
"""


def pagina_insertar():
    """El widget (ADR 0032): una página sin cabecera ni pie del diario, para un iframe en otra web. Lee
    noticias*.json o datos/AAAA-MM.json del mismo idioma; sin cookies ni contadores."""
    textos = {k: L[k] for k in ("w_sin", "w_error", "w_leer", "w_mas", "titulo")}
    textos["filtros"] = {c: nombre_filtro(c) for c in CLAVES_FILTRO}
    script = (SCRIPT_WIDGET.replace("__TEXTOS__", json.dumps(textos, ensure_ascii=False))
              .replace("__CLAVES__", json.dumps(CLAVES_FILTRO)).replace("__GRUPOS__", json.dumps({k: v[0] for k, v in GRUPOS.items()}, ensure_ascii=False)))
    r = recursos("")
    return f"""<!doctype html>
<html lang="{L["codigo"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(L["titulo"])}</title>
<meta name="robots" content="noindex">
<script>try{{var t=new URLSearchParams(location.search).get('tema');if(t==='claro')document.documentElement.dataset.theme='light';else if(t==='oscuro')document.documentElement.dataset.theme='dark';}}catch(_){{}}</script>
<link rel="stylesheet" href="{r}fuentes.css?v={version_estatico("fuentes.css")}">
<link rel="stylesheet" href="{r}comun.css?v={version_estatico("comun.css")}">
<style>{CSS_WIDGET}</style>
</head>
<body class="w">
<div class="w-caja">
<header class="w-cab"><h1 class="w-h1"><a class="w-marca" href="{BASE}{L["carpeta"]}" target="_blank" rel="noopener">{L["titulo"]}</a></h1><span class="w-filtro" id="filtro"></span></header>
<main class="w-contenido" id="contenido" aria-live="polite"></main>
<footer class="w-pie"><a id="mas" href="{BASE}{L["carpeta"]}" target="_blank" rel="noopener">{L["w_mas"]} →</a></footer>
</div>
{script}
</body>
</html>"""


SCRIPT_PTW = """<script>
(function(){
  var B=__BASES__, f=document.getElementById('ptw-form'), vista=document.getElementById('ptw-iframe'), cod=document.getElementById('ptw-codigo'),
      alto=document.getElementById('ptw-alto'), tocado=false, espera=null, TITULO=__TITULO__;
  function v(n){var x=f.elements[n]; return x?x.value:'';}
  function altoSolo(){var n=Math.min(20,Math.max(1,parseInt(v('n'),10)||5)); return v('estilo')==='tarjetas'? 100+n*175 : 100+n*105;}
  function url(){
    var p=new URLSearchParams();
    ['seccion','grupo'].forEach(function(k){if(v(k))p.set(k,v(k));});
    if(v('n')&&v('n')!=='5')p.set('n',v('n')); if(v('estilo')==='lista')p.set('estilo','lista');
    if(v('tema')!=='auto')p.set('tema',v('tema'));
    var s=p.toString(); return B[v('idioma')]+'insertar.html'+(s?'?'+s:'');
  }
  function pinta(){
    if(!tocado) alto.value=altoSolo();
    var u=url(), h=Math.max(150,parseInt(alto.value,10)||400);
    cod.value='<iframe src="'+u.replace(/&/g,'&amp;')+'" title="'+TITULO[v('idioma')]+'" width="100%" height="'+h+'" style="border:0;max-width:640px" loading="lazy"></iframe>';
    clearTimeout(espera); espera=setTimeout(function(){ if(vista.getAttribute('src')!==u) vista.src=u; vista.height=h; },250);
  }
  alto.addEventListener('input',function(){tocado=true;});
  f.addEventListener('input',pinta); f.addEventListener('change',pinta);
  f.addEventListener('submit',function(ev){ev.preventDefault();});
  pinta();
})();
</script>"""


def pagina_para_tu_web(eds):
    """Cómo llevarse el diario a otra web (ADR 0032): el configurador del widget, con su vista previa y el
    código; y, plegados, la tarjeta de una pieza, los canales RSS y las condiciones para republicar."""
    opciones = f'<option value="">{L["ptw_todas"]}</option>' + "".join(f'<option value="{c}">{e(nombre_filtro(c))}</option>' for c in CLAVES_FILTRO)
    grupos = f'<option value="">{L["ptw_todos"]}</option>' + "".join(f'<option value="{k}">{e(n)}</option>' for k, (n, _) in GRUPOS.items())
    idiomas = "".join(f'<option value="{c}"{" selected" if c == L["codigo"] else ""} lang="{c}">{d["nombre"]}</option>' for c, d in IDIOMAS.items())

    def radios(nombre, valores):
        return "".join(f'<label><input type="radio" name="{nombre}" value="{val}"{" checked" if i == 0 else ""}> {rot}</label>'
                       for i, (val, rot) in enumerate(valores))
    copiar = lambda texto, rot, hecho: (f'<button type="button" class="compartir copiar" data-copiar="{e(texto)}" data-hecho="{e(hecho)}">'
                                        f'{ICONO_COPIAR}<span>{rot}</span></button>')
    canal = lambda clave: (f'<li><span class="nombre">{ICONO_RSS} {e(nombre_filtro(clave) if clave else L["ptw_rss_todo"])}</span>'
                           f'<code>{BASE}{L["carpeta"]}{archivo_feed(clave)}</code>'
                           f'{copiar(BASE + L["carpeta"] + archivo_feed(clave), L["ptw_copiar_dir"], L["ptw_dir_copiada"])}</li>')
    canales = (f'<ul class="ptw-canales">{canal(None)}</ul><h3>{L["ptw_secciones"]}</h3><ul class="ptw-canales">{"".join(canal(c) for c in CLAVES_FILTRO)}</ul>'
               f'<h3>{L["ptw_grupos"]}</h3><ul class="ptw-canales">{"".join(canal(g) for g in GRUPOS)}</ul>')
    condiciones = "".join(f"<li>{t}</li>" for t in L["ptw_repub_lista"])
    licencia = enlace(LICENCIA_URL + L["deed"], "CC BY-SA 4.0")
    bases = json.dumps({c: BASE + d["carpeta"] for c, d in IDIOMAS.items()})
    titulos = json.dumps({c: d["titulo"] for c, d in IDIOMAS.items()}, ensure_ascii=False)
    script = SCRIPT_PTW.replace("__BASES__", bases).replace("__TITULO__", titulos)
    return cabeza(L["ptw_titulo"], "", L["ptw_txt"], "para-tu-web.html") + f"""<body class="pag-seccion">
{cabecera("", "para-tu-web.html", eds[-1]["fecha"], eds[-1]["numero"], True, h1=False)}
<main class="portada pagina-ptw">
<h1 class="titulo-seccion">{ICONO_LLEVAR} {L["ptw_titulo"]}</h1>
<p class="descripcion-seccion">{L["ptw_txt"]}</p>
<section class="ptw-widget" aria-labelledby="ptw-w">
<h2 id="ptw-w">{L["ptw_widget_h"]}</h2>
<p>{L["ptw_widget_txt"]}</p>
<div class="ptw-rejilla">
<form id="ptw-form" class="ptw-form">
  <div class="ptw-campo"><label for="ptw-seccion">{L["ptw_noticias"]}</label><select id="ptw-seccion" name="seccion">{opciones}</select></div>
  <div class="ptw-campo"><label for="ptw-grupo">{L["ptw_grupo"]}</label><select id="ptw-grupo" name="grupo">{grupos}</select></div>
  <div class="ptw-campo"><label for="ptw-n">{L["ptw_cuantas"]}</label><input id="ptw-n" name="n" type="number" min="1" max="20" value="5" inputmode="numeric"></div>
  <div class="ptw-campo"><label for="ptw-idioma">{L["idioma"]}</label><select id="ptw-idioma" name="idioma">{idiomas}</select></div>
  <fieldset class="ptw-campo"><legend>{L["ptw_aspecto"]}</legend><div class="ptw-opciones">{radios("estilo", [("tarjetas", ICONO_TARJETAS + " " + L["ptw_tarjetas"]), ("lista", ICONO_LISTA + " " + L["ptw_lista"])])}</div></fieldset>
  <fieldset class="ptw-campo"><legend>{L["ptw_tema"]}</legend><div class="ptw-opciones">{radios("tema", [("auto", L["ptw_tema_auto"]), ("claro", L["ptw_claro"]), ("oscuro", L["ptw_oscuro"])])}</div></fieldset>
  <div class="ptw-campo"><label for="ptw-alto">{L["ptw_alto"]}</label><input id="ptw-alto" name="alto" type="number" min="150" max="3000" step="10" value="975" inputmode="numeric"></div>
</form>
<div class="ptw-resultado">
  <h3>{L["ptw_vista"]}</h3>
  <div class="ptw-vista"><iframe id="ptw-iframe" title="{e(L["ptw_vista"])}" width="100%" height="975"></iframe></div>
</div>
</div>
<div class="ptw-codigo">
  <label for="ptw-codigo"><b>{L["ptw_codigo"]}</b></label>
  <textarea id="ptw-codigo" rows="3" readonly spellcheck="false"></textarea>
  <p><button type="button" class="compartir copiar" data-desde="ptw-codigo" data-hecho="{e(L["ptw_copiado"])}">{ICONO_COPIAR}<span>{L["ptw_copiar"]}</span></button></p>
  <p class="ptw-nota">{L["ptw_donde"]}</p>
</div>
</section>
<details class="ptw-mas" id="noticia"><summary>{L["ptw_pieza_h"]}</summary><p>{L["ptw_pieza_txt"]}</p></details>
<details class="ptw-mas" id="rss"><summary>{L["ptw_rss_h"]}</summary><p>{L["ptw_rss_txt"]}</p>{canales}</details>
<details class="ptw-mas" id="republicar"><summary>{L["ptw_repub_h"]}</summary><p>{L["ptw_repub_txt"].format(licencia=licencia)}</p><ul>{condiciones}</ul><p>{L["ptw_repub_retirar"]}</p></details>
</main>
{pie("", eds, None)}
{SCRIPT_TEMA}
{script}
</body>
</html>"""


def manifiesto():
    """La ficha que permite instalar el diario como app desde el navegador (ADR 0013), una por idioma:
    la instalada desde /ca/ se abre en catalán. Sin avisos; el service worker (estaticos/sw.js, ADR 0042) solo
    sirve lo guardado cuando no hay conexión, así que con conexión siempre se lee lo publicado."""
    raiz = "/" + L["carpeta"]
    return json.dumps({
        "id": raiz, "start_url": raiz, "scope": raiz,
        "name": L["titulo"], "short_name": L["nombre_corto"], "description": L["lema"],
        "lang": L["codigo"], "dir": "ltr",
        "display": "standalone", "background_color": "#16181d", "theme_color": "#16181d",
        "icons": [
            {"src": "/icono-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "/icono-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "/icono-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }, ensure_ascii=False, indent=2) + "\n"


def indice_bot(eds):
    """Lo publicado, para que el Bot de IA Educativa busque en el diario (ADR 0017). Una entrada por pieza,
    breve, reportaje o editorial, con su número, su enlace en las dos ediciones y el mensaje original, que
    es lo que el bot cita primero. Sin las notas internas de la redacción («comprobado», «repaso»)."""
    entradas = []

    def poner(d, tipo, ruta, x, texto, seccion=None):
        entradas.append({
            "tipo": tipo, "numero": d["numero"], "fecha": d["fecha"], "sale": publicacion(d["fecha"]),
            "seccion": L["secciones"].get(seccion, "") if seccion else "",
            "antetitulo": x.get("antetitulo", ""), "titular": texto_plano(x.get("titular", "")),
            "entradilla": texto_plano(x.get("entradilla", "")),
            "texto": " ".join(texto_plano(t) for t in texto if t).strip(),
            "grupo": GRUPOS.get((x.get("mensaje") or {}).get("grupo") or x.get("grupo"), ("",))[0],
            "mensaje": url_mensaje(x.get("mensaje")),
            "mensaje_id": f'{x["mensaje"]["grupo"]}:{int(x["mensaje"]["id"])}' if url_mensaje(x.get("mensaje")) else None,
            "fuentes": [{"titulo": f.get("titulo", ""), "url": f["url"]} for f in x.get("fuentes") or [] if f.get("url")],
            "url": BASE + ruta, "url_ca": BASE + IDIOMAS["ca"]["carpeta"] + ruta})

    for d in eds:
        for p in d["piezas"]:
            poner(d, "pieza", f'{d["fecha"]}/{p["id"]}.html', p, p.get("cuerpo") or [], p.get("seccion"))
        for b in d.get("breves", []):
            poner(d, "breve", ruta_breve(b), dict(b, titular=titulo_breve(b),
                  fuentes=[{"titulo": "", "url": b["url"]}] if b.get("url") else []), [b.get("texto", "")])
        if d.get("reportaje"):
            r = d["reportaje"]
            parrafos = [t for a in r.get("apartados", []) for t in [a.get("ladillo", "")] + a.get("parrafos", []) + texto_tabla(a.get("tabla"))]
            poner(d, "reportaje", f'{d["fecha"]}/{r["id"]}.html', r, parrafos + r.get("claves", []))
        if d.get("editorial"):
            ed = d["editorial"]
            poner(d, "editorial", f'{d["fecha"]}/{ed["id"]}.html', ed, ed.get("cuerpo") or [])
    return json.dumps({"generado": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                       "ultimo_numero": eds[-1]["numero"], "hemeroteca": BASE + "archivo.html",
                       "entradas": entradas}, ensure_ascii=False, indent=1) + "\n"


def escribir(ruta, texto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    # El destino de «Saltar al contenido» (ADR 0059): el <main> de la página, que puede recibir el foco
    if 'class="saltar"' in texto and 'id="contenido"' not in texto:
        texto = texto.replace('<main class="', '<main id="contenido" tabindex="-1" class="', 1)
    ruta.write_text(texto)


# Lo que mira cada mañana la app de Android para avisar del número (ADR 0043): el último, el día en que
# sale (hora de Madrid) y, en cada idioma, su portada y el titular de la primera pieza
ULTIMO = {}


def generar_idioma(codigo):
    global L, ULTIMA
    L = IDIOMAS[codigo]
    base = SITIO / L["carpeta"]
    eds = cargar()
    ULTIMA = eds[-1]["fecha"]
    PIEZAS.clear()
    for d in eds:
        PIEZAS.update((d["fecha"], x["id"]) for x in d["piezas"] + [d[k] for k in ("reportaje", "editorial") if d.get(k)])
    piezas, breves = seleccion_portada(eds)
    escribir(base / "index.html",
             pagina_portada("", "", eds, piezas, breves, eds[-1]["fecha"], eds[-1]["numero"], True,
                            ant=f'{eds[-2]["fecha"]}/' if len(eds) > 1 else ""))   # «Día anterior», flecha ante «Portada»
    escribir(base / "redaccion.html", pagina_redaccion(eds))
    escribir(base / "dentro.html", pagina_dentro(eds))
    escribir(base / "contacto.html", pagina_contacto(eds))
    escribir(base / "privacidad.html", pagina_privacidad(eds))
    for ruta in DOCUMENTOS:   # las normas públicas, en las lenguas en que están traducidas al día (ADR 0081 y 0085)
        if doc_traduccion(ruta, L["codigo"]):
            escribir(base / ruta, pagina_documento(eds, ruta))
        else:
            (base / ruta).unlink(missing_ok=True)
    escribir(base / "que-es.html", redireccion("redaccion.html"))
    escribir(base / "comunidad.html", redireccion("vibecoding.html"))   # la sección retirada el 01-11-2026
    for clave in TODAS_SECCIONES:
        escribir(base / f"{clave}.html", pagina_seccion(eds, clave))
    escribir(base / "vineta.html", pagina_vinetas(eds))
    escribir(base / "videos.html", pagina_videos(eds))
    escribir(base / "reportajes.html", pagina_reportajes(eds))
    escribir(base / "breves.html", pagina_breves(eds))
    for cfg in listas(eds):   # cada mes de las páginas que acumulan (ADR 0050)
        if len(cfg["items"]) > cfg["n"]:
            for m in meses_lista(cfg):
                escribir(base / cfg["carpeta"] / f"{m}.html", pagina_lista(eds, cfg, m))
    escribir(base / "buscar.html", pagina_buscar(eds))
    escribir(base / "archivo.html", pagina_hemeroteca(eds))
    shutil.rmtree(base / "semana", ignore_errors=True)
    shutil.rmtree(base / "mes", ignore_errors=True)
    sems = list(por_semanas(eds))
    for i, sem in enumerate(sems):   # la semana y el mes (ADR 0034)
        escribir(base / "semana" / sem / "index.html",
                 pagina_semana(eds, sem, sems[i - 1] if i else None, sems[i + 1] if i + 1 < len(sems) else None))
    # /semana/ a secas lleva a la última semana con el pódcast y el vídeo de los grupos (o a la más
    # reciente, si aún no hay ninguna), con el grupo que se pida: es el enlace fijo que dan las webs de
    # los boletines antiguos (ADR 0034).
    if sems:
        destino = next((s for s in reversed(sems) if cargar_multimedia(s)), sems[-1])
        escribir(base / "semana" / "index.html", f"""<!doctype html>
<html lang="{L["codigo"]}"><head><meta charset="utf-8"><title>{L["hemeroteca"]} | {L["titulo"]}</title>
<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={destino}/">
<link rel="canonical" href="{BASE}{L["carpeta"]}semana/{destino}/">
<script>location.replace("{destino}/" + location.search + location.hash);</script></head>
<body><p><a href="{destino}/">{titulo_semana(destino)}</a></p></body></html>
""")
    meses = meses_y_semanas(eds)
    claves = list(meses)
    for i, mes in enumerate(claves):
        escribir(base / "mes" / mes / "index.html",
                 pagina_mes(eds, mes, meses[mes], claves[i - 1] if i else None, claves[i + 1] if i + 1 < len(claves) else None))
    publicar_canales(base, eds)   # RSS y datos para el widget (ADR 0032)
    escribir(base / "insertar.html", pagina_insertar())
    escribir(base / "para-tu-web.html", pagina_para_tu_web(eds))
    shutil.rmtree(base / "ilustraciones", ignore_errors=True)   # los dibujos sueltos, sin restos de piezas retiradas
    for d in eds:
        for x in d["piezas"]:
            dibujo_suelto(d["fecha"], x, x.get("seccion", ""))
        if d.get("reportaje"):
            dibujo_suelto(d["fecha"], d["reportaje"], "reportaje")
        if d.get("editorial"):   # la presentación: su página y el buscador apuntan a este dibujo (ADR 0062)
            dibujo_suelto(d["fecha"], d["editorial"], "")
    escribir(base / "manifest.webmanifest", manifiesto())
    escribir(base / "sin-conexion.html", pagina_sin_conexion())
    ultimo = eds[-1]
    ULTIMO[codigo] = {"url": BASE + L["carpeta"], "titulo": L["titulo"],
                      "titular": texto_plano(ultimo["piezas"][0].get("titular", "")) if ultimo["piezas"] else ""}
    if codigo == "es":
        ULTIMO.update(numero=ultimo["numero"], sale=publicacion(ultimo["fecha"]))
    if codigo == "es":
        escribir(RAIZ / "indice" / "diario.json", indice_bot(eds))   # para el bot, no se publica (ADR 0017)
        escribir(SITIO / "404.html", pagina_404(eds))
        escribir(SITIO / "sitemap.xml", sitemap(eds))
        # Sin vetos: solo dice a los buscadores dónde están los mapas del sitio (ADR 0039 y 0063)
        escribir(SITIO / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n"
                                       f"Sitemap: {BASE}sitemap-news.xml\n")
    NOTICIAS.extend(noticias_recientes(eds))
    for i, d in enumerate(eds):
        dia = base / d["fecha"]
        escribir(dia / "index.html",
                 pagina_portada("../", f'{d["fecha"]}/', eds, d["piezas"], d.get("breves", []), d["fecha"],
                                d["numero"], False, ant=f'../{eds[i - 1]["fecha"]}/' if i else "",
                                sig=f'../{eds[i + 1]["fecha"]}/' if i + 1 < len(eds) else ""))
        for p in d["piezas"]:
            escribir(dia / f'{p["id"]}.html', articulo("../", f'{d["fecha"]}/{p["id"]}.html', d, p, eds))
        for b in d.get("breves", []):
            escribir(base / ruta_breve(b), pagina_breve("../", d, b, eds))
        if d.get("reportaje"):
            r = d["reportaje"]
            escribir(dia / f'{r["id"]}.html', articulo_reportaje("../", f'{d["fecha"]}/{r["id"]}.html', d, r, eds))
        if d.get("editorial"):
            ed = dict(d["editorial"], fecha=d["fecha"])
            escribir(dia / f'{ed["id"]}.html', articulo("../", f'{d["fecha"]}/{ed["id"]}.html', d, ed, eds))
        if inocentada(d):
            escribir(dia / f'{inocentada(d)["id"]}.html', pagina_inocentada("../", d, eds))
        if d["piezas"]:
            escribir(dia / "papel.html", pagina_papel(d, eds))
    print(f"{codigo}: {len(eds)} días, {sum(len(d['piezas']) for d in eds)} piezas; portada con {len(piezas)} piezas y {len(breves)} breves")


def main():
    # Los archivos fijos (estilos, fuentes, iconos, imágenes para redes) viven en estaticos/;
    # sitio/ no está en el repositorio y se rehace entero cada vez.
    SITIO.mkdir(parents=True, exist_ok=True)
    shutil.copytree(RAIZ / "estaticos", SITIO, dirs_exist_ok=True)
    # En las vacaciones de Navidad, Tiza y Algoritmo con gorro también en el icono (el número sale el día que se genera)
    if vineta.navidad(datetime.date.today().isoformat()):
        shutil.copy(RAIZ / "estaticos" / "favicon-navidad.svg", SITIO / "favicon.svg")
        shutil.copy(RAIZ / "estaticos" / "favicon-navidad-32.png", SITIO / "favicon-32.png")
    shutil.rmtree(SITIO / "capturas", ignore_errors=True)
    if (RAIZ / "repositorio" / "capturas").exists():   # las capturas de los recursos, para los dos idiomas (ADR 0008)
        shutil.copytree(RAIZ / "repositorio" / "capturas", SITIO / "capturas", dirs_exist_ok=True)
    # Sin restos de piezas retiradas ni de la maqueta descartada
    for viejo in [SITIO / "diario", SITIO / "revista", SITIO / "revista.css"] + \
            [SITIO / d["carpeta"] for d in IDIOMAS.values() if d["carpeta"]] + \
            [p for p in SITIO.iterdir() if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.name)]:
        if viejo.is_dir():
            shutil.rmtree(viejo)
        elif viejo.exists():
            viejo.unlink()
    shutil.rmtree(SITIO / "videos", ignore_errors=True)
    if (RAIZ / "videos").exists():   # las portadas y los vídeos que aún no están en Internet Archive (ADR 0016 y 0037)
        (SITIO / "videos").mkdir()
        en_archive = {a["video"] for v in cargar_videos() if v.get("archive") for a in v["archivos"].values()}
        for f in (RAIZ / "videos").iterdir():
            if f.suffix == ".jpg" or (f.suffix == ".mp4" and f.name not in en_archive):
                shutil.copy(f, SITIO / "videos" / f.name)
    if (RAIZ / "og" / "numeros").exists():   # la imagen de vista previa de cada número (ADR 0010)
        shutil.copytree(RAIZ / "og" / "numeros", SITIO / "og", dirs_exist_ok=True)
    if (RAIZ / "og" / "piezas").exists():    # y la de cada pieza
        shutil.copytree(RAIZ / "og" / "piezas", SITIO / "og" / "piezas", dirs_exist_ok=True)
    if (RAIZ / "portadas").exists():   # la portada de cada número para la hemeroteca (ADR 0053)
        shutil.copytree(RAIZ / "portadas", SITIO / "portadas", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.json"))
    entradas_grupos()
    NOTICIAS.clear()
    for codigo in IDIOMAS:
        generar_idioma(codigo)
    escribir(SITIO / "sitemap-news.xml", sitemap_noticias(NOTICIAS))   # ADR 0063
    escribir(SITIO / "ultimo.json", json.dumps({"numero": ULTIMO.pop("numero"), "sale": ULTIMO.pop("sale"),
                                                "idiomas": ULTIMO}, ensure_ascii=False, indent=1) + "\n")


def pieza_de_grupo(d, grupo):
    """La pieza que da imagen al aviso de un grupo: la primera de sus conversaciones que no es de la
    Biblioteca (ADR 0010). Si ese día el grupo no tiene ninguna, None: el aviso lleva la del número."""
    return next((p for p in d["piezas"] if p.get("grupo") == grupo and p.get("seccion") not in ["biblioteca"] + SECCIONES_FUERA), None)


def entradas_grupos():
    """Una página de entrada por número y grupo (n/<número>-<grupo>.html): solo lleva la imagen de
    vista previa de ese grupo y lleva al lector a la portada del número. Así Telegram enseña en cada
    grupo una imagen distinta, aunque los tres avisos abran la misma portada (ADR 0010)."""
    global L
    L = IDIOMAS["es"]   # los avisos van en castellano en los tres grupos
    shutil.rmtree(SITIO / "n", ignore_errors=True)
    for d in cargar():
        if not d.get("numero"):
            continue
        for g in GRUPOS:
            p = pieza_de_grupo(d, g)
            if not p or not (RAIZ / "og" / "numeros" / f'{d["fecha"]}-es-{g}.png').exists():
                continue
            (SITIO / "n").mkdir(exist_ok=True)
            destino = f'../?n={d["numero"]}'
            titulo = f'{L["titulo"]} · {L["num"]} {d["numero"]}'
            (SITIO / "n" / f'{d["numero"]}-{g}.html').write_text(f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>{e(titulo)}</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{BASE}?n={d["numero"]}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{e(L["titulo"])}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(p["titular"])}">
<meta property="og:url" content="{BASE}n/{d["numero"]}-{g}.html">
<meta property="og:image" content="{BASE}og/{d["fecha"]}-es-{g}.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta http-equiv="refresh" content="0; url={destino}">
<script>location.replace("{destino}")</script>
</head><body><p><a href="{destino}">{e(titulo)}</a></p></body></html>
""")


if __name__ == "__main__":
    main()
