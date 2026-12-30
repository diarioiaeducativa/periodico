#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# La redacción nocturna: prepara el número con las conversaciones del día FECHA, que sale a
# las 7:00 del día siguiente. Lo lanza reloj.sh a la 1:00; también se puede lanzar a mano:
#
#   scripts/noche.sh [AAAA-MM-DD]        (por defecto, ayer)
#
# Ocho agentes, en este orden (los que no dependen entre sí, a la vez):
#   1. redactor (Sonnet) → ediciones-borrador/FECHA.json, que él mismo repasa después con las sospechas de
#      scripts/marcas-estilo.py (ADR 0125); revisor (Sonnet, otro agente que no ha
#      escrito nada), con lo ya contado que reúne scripts/antecedentes.py → ediciones/FECHA.json; si su
#      repaso queda incompleto, una segunda vuelta con lo que falta (ADR 0103)
#   2. ilustrador (Sonnet)  ‖  guionista (Opus, cinco guiones); después, el revisor de dibujos
#      (un programa que los mira en la página y Sonnet), con una vuelta al ilustrador (ADR 0005)
#   3. juez de humor (Opus) → vinetas/FECHA.json
#   4. traductor (Sonnet, una vez por idioma: catalán, gallego, euskera e inglés, ADR 0026)  ‖  avisos
#      (Sonnet) → avisos/PUBLICA.json
# El sábado, después, el guionista del reel de la semana (Sonnet) y el vídeo (scripts/reel-semana.sh, ADR 0016).
# Cada noche, entre el 3 y el 4, «Hace un año» (scripts/hace-un-ano.sh, tres agentes más, ADR 0040).
# Si FECHA es domingo, entre el 3 y el 4 va el comentario de la semana (scripts/comentario-semana.sh, tres
# agentes más, ADR 0038), para la página semana/AAAA-WW/.
# Si FECHA es sábado, entre el 3 y el 4 va el reportaje del domingo (scripts/reportaje.sh, cinco
# agentes más, ADR 0004): los avisos del domingo ya lo pueden anunciar. Si no sale, el número sale igual.
# Si ese día entró algún documento en la Biblioteca digital de ChatGPT-IA-edu, después va su artículo
# (scripts/biblioteca.sh, documentalista y revisor, ADR 0006); un día sin más que eso también es número.
# Después, los recursos del Repositorio de Vibe Coding Educativo (scripts/repositorio.sh, ADR 0008):
# cada día, hasta dos de la cola; el viernes, la semana; un día con menos de cuatro piezas y la
# cola vacía, uno del fondo. Así un día sin apenas mensajes también tiene número.
# Los agentes solo pueden escribir en esta carpeta y no tienen terminal: los mensajes de los
# grupos son texto de terceros y no deben poder llevarlos a otra parte (ADR 0002).
# Deja estado/FECHA.listo si hay número (o estado/FECHA.sin-numero) y sale con 0; si falla
# algo imprescindible, sale con 1 y reloj.sh avisa a Juanjo.
set -uo pipefail

RAIZ="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
cd "$RAIZ"
FECHA="${1:-$(date -d yesterday +%F)}"
PUBLICA=$(date -d "$FECHA + 1 day" +%F)
DATOS="${DATOS_BOT:-/bot-datos}"
SONNET="${MODELO_SONNET:-claude-sonnet-5-5}"
OPUS="${MODELO_OPUS:-claude-opus-5-5}"
FABLE="${MODELO_FABLE:-claude-fable-5-2}"   # la viñeta: guionista y juez (ADR 0086)
mkdir -p registro estado ediciones-borrador vinetas/candidatas avisos
REG="registro/$FECHA.log"

log() { printf '%s  %s\n' "$(date '+%F %T')" "$*" | tee -a "$REG"; }

# Lo que falla va al reparador (scripts/reparador.py, ADR 0087), que lanza un agente que lo arregla y avisa después;
# si el reparador no responde, el aviso de siempre. Al acabar se le pasan también los AVISO y ERROR que esta noche
# deje en el registro, desde la línea en que empieza.
# `incidencia --tipo revisar "…"` para lo que es algo que mirar y no un fallo (el rótulo del aviso, ADR 0109).
incidencia() {
  local tipo=fallo; [ "${1:-}" = --tipo ] && tipo=$2
  python3 scripts/reparador.py incidencia --fecha "$FECHA" "$@" >/dev/null 2>&1 \
    || avisar-juanjo --de "Diario de IA Educativa" --tipo "$tipo" "${!#}" >/dev/null 2>&1 || true
}
INICIO_REG=$(wc -l < "$REG" 2>/dev/null || echo 0)

# Qué documentos tiene la Sala de lectura, para que la ficha de cada artículo de la Biblioteca enlace allí (ADR 0124)
python3 scripts/sala-lectura.py >> "$REG" 2>&1
# Y qué sitio tiene cada recurso del repositorio en el campus de VCE, para enlazarlo junto a su ficha (ADR 0126)
python3 scripts/campus-vce.py >> "$REG" 2>&1

# Los JSON del número (edición, traducciones, viñetas, avisos…) que un agente puede tocar.
json_del_dia() { ls -1 */"$FECHA".json */*/"$FECHA".json */"$FECHA"-*.json "avisos/$PUBLICA.json" 2>/dev/null | sort -u; }

# agente <modelo> <paso> <minutos>: lanza un agente con el encargo encargos/pasos/<paso>.md.
# Cada agente lleva un número de sesión propio, que se suma a SESIONES: con él, scripts/antecedentes.py lee en su
# conversación qué fuentes abrió de verdad (ADR 0103). Quien quiera las de un paso vacía SESIONES antes.
# Antes, copia los JSON del número que son válidos; si al acabar alguno ha quedado roto, vuelve a la copia y
# repite el agente una vez (ADR 0076: el 16-11-2026 el ilustrador rompió la edición al añadir las descripciones
# de los dibujos y el número salió solo con la reserva). Un JSON que el agente crea y deja roto se borra, que es
# como estaba antes, y también se repite (ADR 0120: el 10-12-2026 los avisos, nuevos cada noche, salieron rotos
# dos veces y el bot no anunció el número).
# Lo que el agente tiene que mejorar (experiencia.py hoja PASO antes) va delante del encargo, para que lo lea antes de
# empezar, y cómo dejar apuntes, al final (ADR 0125). Con AGENTE_REANUDA=SESIÓN, sigue esa conversación en vez de
# empezar otra: el repaso del redactor tiene así delante sus fuentes y su hoja, que no se repite.
agente() {
  local modelo=$1 paso=$2 minutos=$3 salida copia f rotos="" sesion antes nuevos ses
  sesion=${AGENTE_REANUDA:-$(cat /proc/sys/kernel/random/uuid)}
  ses=(--session-id "$sesion")
  [ -n "${AGENTE_REANUDA:-}" ] && ses=(--resume "$sesion")
  SESIONES="${SESIONES:-} $sesion"
  copia=$(mktemp -d)
  antes=" $(json_del_dia | tr '\n' ' ') "
  for f in $(json_del_dia); do
    json_ok "$f" && { mkdir -p "$copia/$(dirname "$f")"; cp -p "$f" "$copia/$f"; }
  done
  log "empieza $paso ($modelo)"
  # Un añadido al encargo de un paso para esta noche, si lo hay (estado/FECHA.PASO.extra): la viñeta del especial
  # de fin de año (ADR 0116)
  salida=$({ [ -n "${AGENTE_REANUDA:-}" ] || python3 scripts/experiencia.py hoja "$paso" antes 2>>"$REG"
             sed -e "s/{FECHA}/$FECHA/g" -e "s/{PUBLICA}/$PUBLICA/g" "encargos/pasos/$paso.md"
             if [ -s "estado/$FECHA.$paso.extra" ]; then printf '\n%s\n' "$(cat "estado/$FECHA.$paso.extra")"; fi; python3 scripts/experiencia.py hoja "$paso" despues 2>>"$REG"; } \
    | timeout "$((minutos * 60))" claude -p --model "$modelo" "${ses[@]}" \
        --permission-mode acceptEdits --mcp-config scripts/buscar-mcp.json --allowedTools WebFetch WebSearch mcp__diario \
        --disallowedTools "Bash" "Read(//home/**)" "Read(//proc/**)" "Read(//sitio/**)" "Read(//etc/**)" "Edit(//proyecto/experiencia/**)" "Edit(//proyecto/pendientes/**)" "Read(//proyecto/experiencia/apuntes/**)" \
        --output-format text 2>>"$REG")
  local codigo=$?
  printf '%s\n' "$salida" >> "$REG"
  printf '%s\n' "$salida" | python3 scripts/experiencia.py recoge "$paso" "$FECHA" 2>>"$REG"   # ADR 0119
  log "acaba $paso (código $codigo)"
  for f in $(cd "$copia" && find . -name '*.json' | sed 's|^\./||'); do
    json_ok "$f" || { cp -p "$copia/$f" "$f"; rotos="$rotos $f"; }
  done
  # Los nuevos se miran dos veces, con unos segundos entre medias: otro agente que va a la vez (la traducción va junto
  # a los avisos) puede estar escribiendo el suyo justo entonces.
  nuevos=""
  for f in $(json_del_dia); do
    case "$antes" in *" $f "*) continue ;; esac
    json_ok "$f" || nuevos="$nuevos $f"
  done
  if [ -n "$nuevos" ]; then
    sleep 10
    for f in $nuevos; do
      json_ok "$f" || { rm -f "$f"; rotos="$rotos $f"; }
    done
  fi
  rm -rf "$copia"
  if [ -n "$rotos" ]; then
    log "AVISO: $paso dejó JSON roto:$rotos; vuelven a como estaban antes del agente"
    python3 scripts/experiencia.py fallo "$paso" json-roto "Dejó un JSON que no se puede leer:$rotos" 2>>"$REG"
    if [ -z "${AGENTE_REPITE:-}" ]; then
      AGENTE_REPITE=1 agente "$@"
      return $?
    fi
    log "AVISO: $paso los ha vuelto a romper: sigue sin sus cambios en ellos"
  fi
  return $codigo
}

# Las viñetas en que habla primero el de la derecha van con los globos en escalera (vineta.py). Si con
# esos textos no caben, salen lado a lado, como antes: los textos no se acortan. Solo se anota.
comprobar_vineta() {
  [ -e "$1" ] || return 0
  local m
  m=$(python3 vineta.py --comprobar "$1") || log "comprobación de la viñeta en $1: $(echo "$m" | tr '\n' ' ')"
}

json_ok() { python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$1" 2>/dev/null; }

# Los avisos de los grupos (ADR 0010): se leen, están los tres grupos y cada uno lleva saludo y de dos a tres puntos.
avisos_ok() { python3 scripts/avisos-comprobar.py "avisos/$PUBLICA.json" 2>>"$REG"; }

# Si los avisos no valen, el agente los escribe otra vez; si siguen sin valer, el reparador los arregla antes de las
# 6:40. Sin avisos que valgan, el bot no anuncia el número (ADR 0120).
comprobar_avisos() {
  avisos_ok && return 0
  log "avisos inválidos: se reintenta una vez"
  agente "$SONNET" 6-avisos 20
  avisos_ok && return 0
  log "AVISO: los avisos siguen sin valer tras repetirlos"
  incidencia "Los avisos de los grupos del número del $PUBLICA (avisos/$PUBLICA.json) no valen después de escribirlos dos veces: $(python3 scripts/avisos-comprobar.py "avisos/$PUBLICA.json" 2>&1 | tail -1). Sin ellos, el bot no anuncia el número a las 7:00. Arréglalos sin cambiar lo que dicen (o escríbelos, si faltan, con encargos/avisos.md). Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log"
}

# Un día sin piezas de la redacción: si entró un documento en la Biblioteca digital (ADR 0006) o
# toca un recurso del repositorio (ADR 0008), eso es el número del día, con su «Hace un año» (ADR 0040). Lo que
# no llegue a tres piezas, y la viñeta, salen del número de reserva (ADR 0021 y 0068): no puede haber ningún
# día sin número, y ninguno pobre.
solo_anexos() {
  local hay=0
  python3 scripts/publicado.py --sin "$FECHA" >> "$REG" 2>&1
  bash scripts/biblioteca.sh "$FECHA" && hay=1
  bash scripts/repositorio.sh "$FECHA" && hay=1
  bash scripts/hace-un-ano.sh "$FECHA"
  if python3 scripts/reserva.py usar "$FECHA" relleno >> "$REG" 2>&1; then
    log "sin piezas de la redacción: el número se completa con la reserva"
  fi
  [ "$(python3 -c 'import sys; sys.path.insert(0, "scripts"); import reserva; print(reserva.piezas_del_dia(sys.argv[1]))' "$FECHA")" -gt 0 ] && hay=1
  if [ $hay = 1 ]; then
    agente "$SONNET" 6-avisos 20
    comprobar_avisos
    revisar_dibujos_ca
    [ "$(date -d "$FECHA" +%u)" = 6 ] && bash scripts/reel-semana.sh "$FECHA"
    python3 generar.py >> "$REG" 2>&1 || { log "ERROR: el generador falla con la biblioteca o el repositorio"; exit 1; }
    touch "estado/$FECHA.listo"
    log "listo: número del $PUBLICA, sin piezas de la redacción"
    exit 0
  fi
  log "ERROR: ni piezas, ni repositorio, ni reserva: hoy no hay número"
  incidencia "Hoy no hay número: no había nada que contar, no ha salido nada del repositorio y no queda ninguna pieza de reserva. Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log" >> "$REG" 2>&1
  touch "estado/$FECHA.sin-numero"
  exit 0
}
. scripts/dibujos.sh   # revisar_dibujos y revisar_dibujos_traducidos (ADR 0005)
. scripts/traducir.sh   # traducir (ADR 0026)

log "=== número del $PUBLICA, con las conversaciones del $FECHA"
# Lo que se haya cambiado desde el portátil (encargos, generador) llega solo antes de empezar.
antes=$(git rev-parse HEAD)
git pull -q --ff-only >> "$REG" 2>&1 || log "AVISO: no se pudo traer lo último de GitHub; sigo con lo que hay"
# Suplencia (ADR 0112): si Fable ha llegado a su tope semanal, la viñeta la hace el modelo que diga el aguador de
# Vilamussol, que deja el nivel del agua junto a la configuración de los avisos. Sin ese archivo, nada cambia.
SUPLENTE=$(python3 -c 'import json,os,sys; print(json.load(open(os.path.expanduser("~/.config/avisar-juanjo/agua.json")))["suplencias"].get(sys.argv[1], ""))' "$FABLE" 2>/dev/null || true)
[ -n "$SUPLENTE" ] && { log "suplencia: $FABLE ha llegado a su tope semanal; la viñeta la hace $SUPLENTE"; FABLE="$SUPLENTE"; }
# Bash ya ha leído este script: si el pull lo ha cambiado, seguiría el viejo con los encargos
# nuevos. Se relanza una vez con la versión recién traída.
if [ "$(git rev-parse HEAD)" != "$antes" ] && [ -z "${NOCHE_RELANZADO:-}" ] \
   && ! git diff --quiet "$antes" HEAD -- scripts/noche.sh; then
  log "noche.sh ha cambiado con el pull: se relanza con la versión nueva"
  NOCHE_RELANZADO=1 exec bash "$RAIZ/scripts/noche.sh" "$FECHA"
fi
# Si ese número ya está publicado (su edición está en GitHub), no se rehace: pasa al restaurar
# el contenedor en otra máquina, donde estado/ empieza vacío.
if git ls-files --error-unmatch "ediciones/$FECHA.json" >/dev/null 2>&1 && [ "${REHACER:-0}" != 1 ]; then
  log "el número con las conversaciones del $FECHA ya está publicado: no se rehace (REHACER=1 para forzarlo)"
  touch "estado/$FECHA.listo" "estado/$FECHA.publicado"
  exit 0
fi
rm -f "estado/$FECHA.listo" "estado/$FECHA.sin-numero"

# Si el número de ayer salió con la reserva porque la redacción falló, sus conversaciones se cuentan hoy (ADR 0021)
ANT=$(date -d "$FECHA - 1 day" +%F)
RECUPERA=$(python3 -c 'import json,sys; print(1 if json.load(open(sys.argv[1])).get("reserva") in ("fallo", True) else 0)' "ediciones/$ANT.json" 2>/dev/null || echo 0)
[ "$RECUPERA" = 1 ] && log "el número de ayer salió con la reserva: hoy se cuentan también sus conversaciones"
RECUPERA=$RECUPERA python3 scripts/preparar.py "$DATOS" dias "$FECHA" >> "$REG" 2>&1
estado_preparar=$?
# El índice de los mensajes de los grupos, entero (ADR 0061): recoge también los editados. Cada consulta añade
# después los nuevos, así que si falla los agentes buscan igual en el de la noche anterior.
DATOS_BOT="$DATOS" python3 scripts/buscar_mensajes.py --indexar >> "$REG" 2>&1 || log "AVISO: no se pudo rehacer el índice de los mensajes; queda el anterior"
# La terminología del TERMCAT para los agentes (ADR 0094): se vuelve a bajar cada 30 días; si falla, queda la anterior
python3 scripts/termcat.py descargar --si-toca >> "$REG" 2>&1 || log "AVISO: no se pudo poner al día la terminología del TERMCAT; queda la anterior"
case $estado_preparar in
  0) ;;
  3) log "ningún mensaje en ningún grupo"
     # Sin conversaciones, el número puede ser solo del repositorio (ADR 0008)
     printf '{"fecha": "%s", "hay_edicion": false, "motivo": "ningún mensaje en ningún grupo", "piezas": [], "breves": []}\n' "$FECHA" > "ediciones/$FECHA.json"
     solo_anexos ;;
  *) log "ERROR: no se pudieron leer los mensajes de $DATOS"; exit 1 ;;
esac
# Lo publicado, sin el día que se prepara: si es un segundo intento, lo que dejó el primero no está publicado (ADR 0076)
python3 scripts/publicado.py --sin "$FECHA" >> "$REG" 2>&1

# 1. Redacción y repaso, por dos agentes distintos: el revisor no ha escrito nada (ADR 0001).
# Es lo único imprescindible: cada paso se reintenta una vez, y sin repaso no hay número.
rm -f "ediciones-borrador/$FECHA.json" "ediciones/$FECHA.json" "ediciones-borrador/$FECHA-pendientes.json"
# Los temas que otras noches no se pudieron confirmar, para que el redactor los vuelva a buscar (ADR 0128)
python3 scripts/pendientes.py abrir "$FECHA" >> "$REG" 2>&1 || log "AVISO: no se pudieron leer los temas pendientes"
for intento in 1 2; do
  agente "$SONNET" 1-redaccion 40
  json_ok "ediciones-borrador/$FECHA.json" && break
  log "el borrador no está o no es JSON válido (intento $intento)"
done
json_ok "ediciones-borrador/$FECHA.json" || { log "ERROR: no hay borrador"; exit 1; }
REDACCION_SESION=${SESIONES##* }
if python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get("hay_edicion") and d.get("piezas") else 1)' "ediciones-borrador/$FECHA.json"; then
  # El repaso del propio redactor (ADR 0125), en su misma conversación: lo que le corrigieron y las sospechas que un
  # programa encuentra en su borrador. Si falla, sigue el borrador como estaba (agente() vuelve a la copia si lo rompe).
  python3 scripts/marcas-estilo.py "$FECHA" > "estado/$FECHA.1-redaccion-repaso.extra" 2>>"$REG"
  AGENTE_REANUDA="$REDACCION_SESION" agente "$SONNET" 1-redaccion-repaso 15 \
    || log "AVISO: el repaso del redactor no ha acabado bien: el revisor recibe el borrador como esté"
  # Lo ya contado (ADR 0103): un programa reúne lo parecido ya publicado y el revisor juzga si es nuevo,
  # continuación o repetido; después, otro comprueba que ha juzgado cada cosa y abierto cada fuente.
  rm -f "ediciones-borrador/$FECHA-veredictos.json" "ediciones-borrador/$FECHA-falta.md"
  python3 scripts/antecedentes.py reunir "$FECHA" >> "$REG" 2>&1 \
    || log "AVISO: no se pudo reunir lo ya contado: el revisor busca solo con sus herramientas"
  SESIONES=""
  for intento in 1 2; do
    agente "$SONNET" 1-repaso 40
    json_ok "ediciones/$FECHA.json" && break
    log "la edición repasada no está o no es JSON válido (intento $intento)"
  done
  json_ok "ediciones/$FECHA.json" || { log "ERROR: el revisor no dejó la edición: sin repaso no se publica"; exit 1; }
  if ! python3 scripts/antecedentes.py comprobar "$FECHA" $SESIONES >> "$REG" 2>&1; then
    agente "$SONNET" 1-repaso-completar 20
    json_ok "ediciones/$FECHA.json" || { log "ERROR: la vuelta del revisor dejó la edición rota"; exit 1; }
    python3 scripts/antecedentes.py comprobar "$FECHA" $SESIONES >> "$REG" 2>&1 \
      || log "AVISO: el revisor ha dejado sin hacer parte de su repaso aun después de una segunda vuelta (ediciones-borrador/$FECHA-falta.md)"
  fi
else
  cp "ediciones-borrador/$FECHA.json" "ediciones/$FECHA.json"   # sin número: no hay nada que repasar
fi

# 1 ter. Lo que ha quedado sin confirmar, para las noches siguientes, y los avisos de que algo ya publicado está mal
# (ADR 0128): el verificador lo comprueba en su fuente y propone la corrección en los cinco idiomas; el revisor, en
# otra sesión, abre la fuente y la aprueba o no, y un programa la aplica. Sin avisos abiertos no se lanza a nadie.
# Nunca impide el número.
corregir_publicado() {
  python3 scripts/pendientes.py recoger "$FECHA" >> "$REG" 2>&1 || { log "AVISO: no se pudo guardar lo que queda pendiente"; return 0; }
  python3 scripts/pendientes.py errores "$FECHA" >> "$REG" 2>&1 || return 0
  agente "$SONNET" 41-errores 20
  SESIONES=""
  json_ok "ediciones-borrador/$FECHA-errores.json" && agente "$OPUS" 42-errores-repaso 20
  local salida
  # shellcheck disable=SC2086
  salida=$(python3 scripts/pendientes.py corregir "$FECHA" $SESIONES 2>>"$REG") || log "AVISO: no se pudieron aplicar las correcciones de lo publicado"
  [ -n "$salida" ] && while IFS= read -r l; do
    log "$l"
    case $l in "JUANJO: "*) avisar-juanjo --de "Diario de IA Educativa" --tipo revisar "Alguien avisó de que algo publicado en el diario está mal y en tres noches no se ha podido resolver. ${l#JUANJO: }" >/dev/null 2>&1 || true ;; esac
  done <<< "$salida"
  return 0
}
corregir_publicado
if ! python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get("hay_edicion") and d.get("piezas") else 1)' "ediciones/$FECHA.json"; then
  log "la redacción decide que hoy no hay número: $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("motivo",""))' "ediciones/$FECHA.json")"
  solo_anexos
fi

# Lo publicado, con las piezas de hoy: la Biblioteca, el Repositorio y el reportaje las enlazan (encargos/enlaces.md)
python3 scripts/publicado.py >> "$REG" 2>&1

# 1 bis. El número especial de fin de año (ADR 0116), la noche de ESPECIALES (scripts/cifras_ano.py): antes de la
# viñeta, el material del año (semanas/FECHA.md) y las cifras fijas de su portada (especiales/AÑO.json); el encargo
# del reportaje especial, si la dirección no ha puesto otro (ADR 0110), y lo que se añade a la viñeta, que esa noche
# es la del año. Si algo falla, el número sale como uno normal.
if ANO_ESPECIAL=$(python3 scripts/cifras_ano.py especial "$FECHA" 2>/dev/null); then
  if python3 scripts/cifras_ano.py material-especial "$FECHA" >> "$REG" 2>&1; then
    [ -s "estado/$FECHA.reportaje-especial" ] || printf '%s\n' "El número especial de fin de año: $ANO_ESPECIAL en los tres grupos. Sigue encargos/especial-ano.md, que manda sobre encargos/reportaje.md donde no coinciden. El material, con las cifras (solo esas), los tres balances ya publicados y el mapa del año, está en semanas/$FECHA.md." > "estado/$FECHA.reportaje-especial"
    for paso in 3-guiones 4-juez; do
      printf '%s\n' "ESTA NOCHE LA VIÑETA ES LA DEL AÑO: el número de mañana es el especial de fin de año de $ANO_ESPECIAL. Lee el apartado «La viñeta del año» de encargos/especial-ano.md, que manda sobre lo de arriba donde no coincide." > "estado/$FECHA.$paso.extra"
    done
    log "número especial de $ANO_ESPECIAL: material, encargo del reportaje y viñeta del año preparados"
  else
    incidencia "No se pudo preparar el material del número especial de fin de año (noche del $FECHA): el número sale como uno normal. Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log"
  fi
fi

# 2. Ilustraciones y guiones, a la vez. Antes, lo que salió en las viñetas de los tres números
# anteriores, para que el guionista y el juez no repitan escenario ni caras (ADR 0024).
mkdir -p vinetas/recientes
python3 vineta.py --recientes "$FECHA" > "vinetas/recientes/$FECHA.md" 2>>"$REG"
agente "$SONNET" 2-ilustraciones 40 & p1=$!
agente "$FABLE" 3-guiones 40 & p2=$!
wait $p1 $p2
# 2 bis. Los dibujos, vistos en la página en claro y oscuro: programa, revisor y una vuelta más.
revisar_dibujos

# 3. El juez. Sin guiones o sin juez, el número sale sin viñeta (y la reserva pone la suya, ADR 0068). Antes, un
# programa marca qué candidatas caben con los globos en el orden en que se leen (ADR 0022): el juez no ejecuta nada.
if json_ok "vinetas/candidatas/$FECHA.json"; then
  python3 vineta.py --marcar-cabe "vinetas/candidatas/$FECHA.json" >> "$REG" 2>&1 || true
  agente "$FABLE" 4-juez 30
  json_ok "vinetas/$FECHA.json" || { log "el juez no dejó una viñeta válida: sale sin ella"; rm -f "vinetas/$FECHA.json"; }
  comprobar_vineta "vinetas/$FECHA.json"
  [ -e "vinetas/$FECHA.json" ] && { m=$(python3 vineta.py --repite "$FECHA" "vinetas/$FECHA.json") || log "variedad de la viñeta: $m"; }
else
  log "no hay guiones válidos: sale sin viñeta"
fi

# 3 bis (antes). Un reportaje especial por encargo de la dirección (ADR 0110): si existe estado/FECHA.reportaje-especial,
# su contenido es el encargo y el reportaje sale con este número, sea el día que sea. Si cae en sábado, sustituye al
# del domingo. Si no sale, el número sale sin él (no se pone uno de reserva) y se avisa. Nunca impide el número.
ESPECIAL_HECHO=0
if [ -s "estado/$FECHA.reportaje-especial" ]; then
  ESPECIAL="$(cat "estado/$FECHA.reportaje-especial")" bash scripts/reportaje.sh "$FECHA"
  codigo=$?
  if [ "$codigo" = 0 ]; then
    ESPECIAL_HECHO=1
  else
    rm -f reportajes/"$FECHA".json $(traducidos reportajes)
    incidencia "El reportaje especial encargado para el número del $(date -d "$FECHA + 1 day" +%F) no ha podido salir (código $codigo): el número sale sin él. Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log"
  fi
fi

# 3 bis. El reportaje del domingo, si la semana acaba hoy (sábado). Nunca impide el número.
if [ "$ESPECIAL_HECHO" = 1 ]; then
  log "reportaje: este número lleva el especial encargado; no se escribe el del domingo"
elif [ "$(date -d "$FECHA" +%u)" = 6 ] || [ "${REPORTAJE:-0}" = 1 ]; then
  if [ -e "estado/$FECHA.reportaje-reserva" ]; then   # decisión de la redacción: sale el de reserva (ADR 0028)
    log "reportaje: se ha pedido publicar el de reserva; no se escribe uno nuevo"
    log "sin reportaje: se ha pedido publicar el de reserva"
    codigo=2
  else
    bash scripts/reportaje.sh "$FECHA"
    codigo=$?
  fi
  if [ "$codigo" != 0 ]; then   # el reportaje sale siempre (ADR 0028): si no ha podido ser, el de reserva
    [ "$codigo" = 2 ] || { log "el reportaje falló de forma inesperada"; rm -f reportajes/"$FECHA".json $(traducidos reportajes); }
    porque=$(grep 'sin reportaje: ' "$REG" | tail -1 | sed 's/.*sin reportaje: //')
    # Con varios de reserva, el juez elige el mejor (ADR 0028); con uno o si no decide, el más reciente
    elegido=""
    cands=$(python3 scripts/reserva_reportaje.py candidatos 2>>"$REG")
    if [ "$(printf '%s\n' "$cands" | grep -c .)" -gt 1 ]; then
      rm -f "reportajes-borrador/$FECHA-eleccion.json"
      lista=$(for c in $cands; do printf '%s/reportajes.json (clave %s; su infografía, en %s/ilustraciones/); ' "$c" "${c##*/}" "$c"; done)
      agente "$OPUS" 11b-reportaje-eleccion 30 "No hay reportaje nuevo esta semana: elige solo entre los de reserva. Los de reserva: $lista"
      elegido=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("elegido",""))' "reportajes-borrador/$FECHA-eleccion.json" 2>/dev/null)
      log "juez de reportajes, entre los de reserva: ${elegido:-sin decisión (el más reciente)}"
      [ "$elegido" = nuevo ] && elegido=""
    fi
    if python3 scripts/reserva_reportaje.py usar "$FECHA" $elegido >> "$REG" 2>&1; then
      log "el domingo sale con el reportaje de reserva"
      # Su infografía, mirada con el programa en su página (no se pudo al escribirla): si falla, sale sin ella
      rid=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "reportajes/$FECHA.json")
      python3 generar.py >> "$REG" 2>&1 && python3 scripts/revisar-dibujos.py "$FECHA" es "$rid" >> "$REG" 2>&1
      if [ $? = 4 ]; then
        mkdir -p "revision/$FECHA/retirados"
        for f in ilustraciones/"$FECHA-$rid".svg $(for c in $TRADUCCIONES; do printf 'ilustraciones-%s/%s-%s.svg ' "$c" "$FECHA" "$rid"; done); do
          [ -e "$f" ] && mv -f "$f" "revision/$FECHA/retirados/${f%%/*}-$FECHA-$rid.svg"
        done
        guardar_motivos
        log "la infografía del reportaje de reserva falla la revisión: se retira"
        dibujo_retirado "la infografía del reportaje de reserva no pasa la revisión" "$rid"
      fi
      if [ -e "estado/$FECHA.reportaje-reserva" ]; then
        avisar-juanjo --de "Diario de IA Educativa" --tipo info "Como pediste, el domingo sale con el reportaje de reserva, y mañana se escribe otro de reserva. Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log" >/dev/null 2>&1 || true
      else
        incidencia "El reportaje de esta semana no ha podido salir (${porque:-fallo inesperado}): el domingo sale con el reportaje de reserva, y mañana se escribe otro de reserva. Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log"
      fi
    else
      incidencia "El número del domingo sale sin reportaje: no ha podido salir (${porque:-fallo inesperado}) y no queda ningún reportaje de reserva que valga. Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log"
    fi
  fi
fi

# 3 ter. La Biblioteca digital: un artículo por cada documento que entró hoy (ADR 0006). Nunca impide el número.
bash scripts/biblioteca.sh "$FECHA"
[ $? -le 2 ] || { log "la biblioteca falló de forma inesperada: sale sin ella"; rm -f biblioteca/"$FECHA".json $(traducidos biblioteca); }

# 3 quater. El repositorio de Vibe Coding Educativo: hasta dos de la cola cada día y la semana el viernes (ADR 0008). Nunca impide el número.
bash scripts/repositorio.sh "$FECHA"
[ $? -le 2 ] || { log "el repositorio falló de forma inesperada: sale sin él"; rm -f repositorio/"$FECHA".json $(traducidos repositorio); }

# 3 quinquies (antes). «Hace un año» (ADR 0040): lo que se hablaba en los grupos el mismo día del año anterior.
# Nunca impide el número.
bash scripts/hace-un-ano.sh "$FECHA"
[ $? -le 2 ] || { log "«Hace un año» falló de forma inesperada: sale sin él"; rm -f hace-un-ano/"$FECHA".json $(traducidos hace-un-ano); }

# 3 quinquies (después). La columna de opinión del miércoles (ADR 0092): la noche del martes, la escribe GPT-6.3-Astra
# y, si hay una de reserva, el juez elige entre las dos. Nunca impide el número.
if [ "$(date -d "$FECHA" +%u)" = 2 ] || [ "${COLUMNA:-0}" = 1 ]; then
  bash scripts/columna.sh "$FECHA"
  case $? in
    0) ;;
    2) incidencia "El número del miércoles sale sin columna de opinión: ni la nueva ni la de reserva han valido (o no quedaba ninguna de reserva). Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log" ;;
    *) log "la columna de opinión falló de forma inesperada: sale sin ella"; rm -f columnas/"$FECHA".json $(traducidos columnas) ;;
  esac
fi

# 3 quinquies. El domingo cierra la semana de los mensajes: el comentario de la semana para su página (ADR 0038).
# Nunca impide el número.
if [ "$(date -d "$FECHA" +%u)" = 7 ] || [ "${COMENTARIO:-0}" = 1 ]; then
  bash scripts/comentario-semana.sh "$(date -d "$FECHA" +%G-%V)"
  [ $? -le 2 ] || log "el comentario de la semana falló de forma inesperada: la semana sale sin él"
fi

# 3 sexies (antes). El número de reserva, por partes (ADR 0068): si el número no llega a tres piezas, se completa
# con las de reserva, y si le falta la viñeta o «Hace un año», los de reserva. Sin IA; no dice nada en la web.
python3 scripts/reserva.py usar "$FECHA" relleno >> "$REG" 2>&1
[ $? = 0 ] && log "número completado con la reserva: $(grep 'reserva: el número del' "$REG" | tail -1 | sed 's/.*se le ha puesto //')"

# 3 sexies. Que no se atribuya a un autor del diario lo de otra persona con su mismo nombre (ADR 0066): la
# comprobación, sin IA; si encuentra algo, un corrector lo mira antes de traducir la edición y escribir los
# avisos, y lo que quede se le dice a Juanjo antes de la vista previa. Nunca impide el número.
revisar_autoria() {   # revisar_autoria [corrige]
  local f="registro/$FECHA-autoria.txt"
  python3 scripts/revisar-autoria.py --dia "$FECHA" > "$f" 2>>"$REG"
  [ $? = 4 ] || { rm -f "$f"; return 0; }
  log "autoría dudosa: $(wc -l < "$f") caso(s), en $f"
  if [ "$1" = corrige ]; then
    agente "$SONNET" 28-autoria 15
    python3 scripts/revisar-autoria.py --dia "$FECHA" > "$f" 2>>"$REG"
    [ $? = 4 ] || { log "autoría: corregido"; rm -f "$f"; return 0; }
  fi
  incidencia --tipo revisar "Puede que el número atribuya a un autor del diario algo que es de otra persona; míralo en la vista previa. Casos: /volume1/docker/diario-ia-educativa/repo/$f"
}
revisar_autoria corrige

# 3 sexies (después). El corrector de estilo (ADR 0083): lee los artículos del día como un lector cualquiera y corrige lo
# que cuesta entender o no cumple el libro de estilo, sin tocar datos. Un programa comprueba después que no ha cambiado
# cifras, enlaces, citas ni campos que no son texto: los textos donde los ha cambiado vuelven a la redacción del
# revisor y el resto de sus cambios se queda; si ha roto la edición o tocado lo que no es texto, vuelve entera. Lo que
# cambia queda en ediciones-borrador/FECHA-corrector.json. Nunca impide el número; CORRECTOR=0 lo salta.
corregir_estilo() {
  [ "${CORRECTOR:-1}" = 1 ] || return 0
  python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get("hay_edicion") and d.get("piezas") else 1)' \
    "ediciones/$FECHA.json" 2>/dev/null || return 0
  local antes="ediciones-borrador/$FECHA-antes-corrector.json" cambios="ediciones-borrador/$FECHA-corrector.json" rc=0 n
  cp "ediciones/$FECHA.json" "$antes"
  rm -f "$cambios"
  agente "$OPUS" 36-corrector-estilo 25
  if json_ok "ediciones/$FECHA.json"; then
    python3 scripts/comprobar-corrector.py --arreglar --registro "$cambios" "$antes" "ediciones/$FECHA.json" >> "$REG" 2>&1 || rc=$?
  else
    rc=5
  fi
  n=$(python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); print(len(c), sum(1 for x in c if x.get("descartado")))' "$cambios" 2>/dev/null)
  n=${n:-"? ?"}
  case $rc in 0|3) python3 scripts/experiencia.py corrector "$FECHA" 2>>"$REG" ;; esac   # lo que le corrige al redactor (ADR 0119)
  case $rc in
    0) log "corrector de estilo: ${n%% *} cambios" ;;
    3) log "corrector de estilo: ${n%% *} cambios, ${n##* } descartados por tocar datos (esos textos, con la redacción del revisor)" ;;
    *) cp "$antes" "ediciones/$FECHA.json"
       log "AVISO: el corrector de estilo rompió la edición o cambió algo que no es texto: vuelve entera la versión del revisor" ;;
  esac
}
corregir_estilo

# 3 septies. Normas de estilo que se comprueban sin IA (ADR 0067): sin el relativo «quien» y sin citas solo en
# inglés en las ediciones que no son inglesas. Si encuentra algo, un corrector lo arregla en castellano y en sus
# traducciones. Lo que quede, solo se anota.
revisar_estilo() {
  local f="registro/$FECHA-estilo.txt"
  python3 scripts/revisar-estilo.py --dia "$FECHA" > "$f" 2>>"$REG"
  [ $? = 4 ] || { rm -f "$f"; return 0; }
  log "estilo: $(wc -l < "$f") frase(s) que corregir, en $f"
  agente "$SONNET" 29-estilo 15
  python3 scripts/revisar-estilo.py --dia "$FECHA" > "$f" 2>>"$REG"
  [ $? = 4 ] && log "estilo: quedan $(wc -l < "$f") frase(s), en $f" || { log "estilo: corregido"; rm -f "$f"; }
}
revisar_estilo

# 4. Traducción y avisos, a la vez.
traducir 5-traduccion edicion 50 & p1=$!
agente "$SONNET" 6-avisos 20 & p2=$!
wait $p1 $p2
for c in $TRADUCCIONES; do
  comprobar_vineta "vinetas-$c/$FECHA.json"
done
comprobar_avisos

# 4 bis (antes). La autoría, otra vez, con la edición traducida y los avisos: lo que salga, solo se avisa.
revisar_autoria

# 4 bis. Los dibujos traducidos, solo con el programa: el que falle, en castellano.
revisar_dibujos_traducidos
# Lo que se quitó de alguna traducción esta noche, en un solo aviso (ADR 0026): esa edición sale con el castellano
if [ -s "registro/$FECHA-traduccion.txt" ]; then
  incidencia "Alguna traducción del número de hoy no ha pasado la comprobación y esa parte sale en castellano: $(sort -u "registro/$FECHA-traduccion.txt" | tr '\n' ' ')Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log"
fi

# 4 ter. El sábado, «La semana en vídeo» para el número del domingo (ADR 0016). Nunca impide el número.
reel_semana() {
  if [ "$(date -d "$FECHA" +%u)" = 6 ] || [ "${REEL:-}" = 1 ]; then
    bash scripts/reel-semana.sh "$FECHA" || log "sin reel de la semana"
  fi
}
reel_semana
# Lo que no llegó a Internet Archive otra noche se vuelve a probar (ADR 0037); sin pendientes, no hace nada.
python3 scripts/subir-videos.py --minutos 15 >> "$REG" 2>&1 || log "AVISO: queda algún vídeo sin subir a Internet Archive"

# Las erratas que siguen una regla fija («y» ante «i», comillas españolas en inglés) las corrige un programa,
# sin IA, y avisa en el registro de los titulares de más de 90 caracteres (ADR 0059). No impide que el número salga.
python3 scripts/corregir-erratas.py --dia "$FECHA" >> "$REG" 2>&1 || true

# Las normas públicas en las otras lenguas (ADR 0085): solo si alguna ha cambiado desde su última traducción
bash scripts/normas-traducir.sh >> "$REG" 2>&1 || log "AVISO: no se pudieron traducir las normas; esas lenguas enlazan al castellano"

# 5. Que el sitio se genere con todo esto antes de darlo por listo.
if ! python3 generar.py >> "$REG" 2>&1; then
  log "ERROR: el generador falla con la edición nueva"
  exit 1
fi
# Que el número salga entero en las cinco lenguas (ADR 0129). Se mira en el sitio recién generado, con horas para arreglarlo.
if ! m=$(python3 scripts/idiomas.py salen "$FECHA" 2>&1); then
  log "ERROR: el número no sale entero en todas las lenguas: $(printf '%s' "$m" | tr '\n' ';')"
  incidencia "El número de hoy no sale entero en todas las lenguas, y tiene que salir en las cinco: $(printf '%s' "$m" | tr '\n' ';' | cut -c1-600). Compruébalo con «python3 generar.py && python3 scripts/idiomas.py salen $FECHA». Registro: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA.log"
fi
# Castellano que se haya colado en las ediciones traducidas, fuera de lo que traduce el traductor (ADR 0056).
# Lo mira un programa, sin IA, en el sitio recién generado; no impide que el número salga.
if ! python3 scripts/revisar-idiomas.py --dia "$FECHA" > "registro/$FECHA-idiomas.txt" 2>>"$REG"; then
  log "AVISO: queda castellano en las ediciones traducidas: $(wc -l < "registro/$FECHA-idiomas.txt") textos (registro/$FECHA-idiomas.txt)"
  incidencia "En las ediciones traducidas del número de hoy quedan $(wc -l < "registro/$FECHA-idiomas.txt") textos en castellano. El primero: $(head -1 "registro/$FECHA-idiomas.txt" | cut -f1-3 | cut -c1-220). Lista: /volume1/docker/diario-ia-educativa/repo/registro/$FECHA-idiomas.txt"
fi
touch "estado/$FECHA.listo"
log "listo: número del $PUBLICA preparado"
# Los AVISO y ERROR de esta noche, al reparador: si no hay nada que arreglar, no se le dice nada a nadie (ADR 0087)
python3 scripts/reparador.py incidencia --sin-aviso --fecha "$FECHA" --registro "$REG" --desde "$INICIO_REG" >/dev/null 2>&1 || true

# Una vez por semana, los enlaces caídos de lo ya publicado (ADR 0056): un programa, sin IA, que va despacio
# y en segundo plano, con el número ya listo; los que llevan dos semanas seguidas caídos los anota el reparador (ADR 0130).
if [ "$(date +%u)" = 3 ]; then
  nohup python3 scripts/revisar-enlaces.py --encargar >> registro/enlaces.log 2>&1 &
fi
