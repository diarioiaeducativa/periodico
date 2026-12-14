#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# El reportaje del domingo: un tema de la semana, a fondo (ADR 0004). Lo lanza noche.sh la
# noche del sábado al domingo, cuando el número del día ya está preparado; también a mano:
#
#   scripts/reportaje.sh AAAA-MM-DD      (el sábado: la semana son los siete días que acaban en él)
#
# Cinco agentes, uno detrás de otro:
#   7. jefe de reportajes (Opus) → elige el tema: reportajes-borrador/FECHA-tema.json
#   8. reportero (Opus) → investiga y escribe: reportajes-borrador/FECHA.json
#   9. verificador (Sonnet, no ha escrito nada) → reportajes/FECHA.json
#  10. ilustrador (Sonnet) → la infografía;  11. traductor (Sonnet, uno por idioma) → reportajes-XX/ (ADR 0026)
# El reportaje sale siempre (ADR 0028): el jefe elige siempre un tema; si el verificador no lo da por
# bueno, el reportero lo corrige con sus motivos y se verifica otra vez; si el ilustrador estropea el
# archivo, sale sin infografía. Si aun así no hay, sale con 2 y noche.sh pone el reportaje de reserva
# (scripts/reserva_reportaje.py). Este guion nunca impide que salga el número.
#
# Los sábados de scripts/cifras_ano.py (BALANCES), el reportaje es el balance del año de un grupo (ADR 0108):
# el material son las cifras del año y su mapa, y cada agente recibe además lo propio del balance.
#
# Con ESPECIAL="el encargo" escribe un reportaje especial sobre el tema que se le da, para el número de cualquier día
# (ADR 0110). La noche del especial de fin de año (ESPECIALES de scripts/cifras_ano.py, ADR 0116), el material es el
# del año, que noche.sh ya ha dejado en semanas/FECHA.md. Lo lanza noche.sh cuando existe estado/FECHA.reportaje-especial, con ese archivo como encargo. El tema
# no lo elige el jefe de reportajes, el juez no lo cambia por uno de reserva y, si no sale, no se pone ninguno de reserva.
#
# Con RESERVA=1 y una clave 2099-02-NN escribe un reportaje de reserva, sobre un tema que no caduque:
#   RESERVA=1 scripts/reportaje.sh 2099-02-01      (lo lanza reserva.sh; después, reserva_reportaje.py guardar)
set -uo pipefail

RAIZ="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
cd "$RAIZ"
FECHA="$1"
PUBLICA=$(date -d "$FECHA + 1 day" +%F)
DATOS="${DATOS_BOT:-/bot-datos}"
SONNET="${MODELO_SONNET:-claude-sonnet-5-5}"
OPUS="${MODELO_OPUS:-claude-opus-5-5}"
mkdir -p registro reportajes reportajes-borrador semanas
REG="registro/$FECHA.log"

log() { printf '%s  %s\n' "$(date '+%F %T')" "$*" | tee -a "$REG"; }

agente() {   # el mismo de noche.sh, con un añadido opcional al encargo: sin terminal y sin leer fuera de la redacción (ADR 0002)
  local modelo=$1 paso=$2 minutos=$3 extra=${4:-} salida
  extra=${extra//\{FECHA\}/$FECHA}
  log "empieza $paso ($modelo)"
  salida=$({ python3 scripts/experiencia.py hoja "$paso" antes 2>>"$REG"; sed -e "s/{FECHA}/$FECHA/g" -e "s/{PUBLICA}/$PUBLICA/g" "encargos/pasos/$paso.md"; if [ -n "$extra" ]; then printf '\n%s\n' "$extra"; fi; python3 scripts/experiencia.py hoja "$paso" despues 2>>"$REG"; } \
    | timeout "$((minutos * 60))" claude -p --model "$modelo" \
        --permission-mode acceptEdits --mcp-config scripts/buscar-mcp.json --allowedTools WebFetch WebSearch mcp__diario \
        --disallowedTools "Bash" "Read(//home/**)" "Read(//proc/**)" "Read(//sitio/**)" "Read(//etc/**)" "Edit(//proyecto/experiencia/**)" "Read(//proyecto/experiencia/apuntes/**)" \
        --output-format text 2>>"$REG")
  local codigo=$?
  printf '%s\n' "$salida" >> "$REG"
  printf '%s\n' "$salida" | python3 scripts/experiencia.py recoge "$paso" "$FECHA" 2>>"$REG"   # ADR 0119
  log "acaba $paso (código $codigo)"
  return $codigo
}

json_ok() { python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$1" 2>/dev/null; }
. scripts/dibujos.sh   # revisar_dibujos (ADR 0005)
. scripts/traducir.sh   # traducir y traducidos (ADR 0026)
hay() { python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1])).get("hay_reportaje") else 1)' "$1" 2>/dev/null; }
sin() { log "sin reportaje: $*"; rm -f reportajes/"$FECHA".json $(traducidos reportajes); exit 2; }

log "=== reportaje ${ESPECIAL:+especial }del número del $PUBLICA, con la semana que acaba el $FECHA"
if [ "${RESERVA:-0}" = 1 ]; then   # un reportaje de reserva: sin semana, sobre un tema que no caduque
  cat > "semanas/$FECHA.md" <<'RES'
# Reportaje de reserva (no hay mensajes de esta semana)

Este reportaje no sale de una semana concreta: se guarda de reserva y saldrá un domingo en que el
reportaje de la semana no haya podido salir, dentro de un mes como mucho. Elige un tema que no caduque
en ese tiempo: un documento de la Biblioteca digital (biblioteca/*.json) que merezca explicarse a fondo
y no haya tenido reportaje, o un asunto de fondo de lo ya publicado (ediciones/, reportajes/). Nada
que dependa de la fecha: ni «esta semana», ni «ayer», ni novedades que puedan cambiar en días. Sin
mensajes de los grupos («mensajes»: []), salvo que enlaces piezas ya publicadas del diario. Hay otros
reportajes de reserva guardados (reserva/reportajes/*/reportajes.json, su titular y su entradilla): elige
un tema distinto de todos ellos, para que el sábado el juez tenga opciones de verdad.
RES
elif BALANCE=$(python3 scripts/cifras_ano.py balance "$FECHA" 2>/dev/null); then   # el balance del año de un grupo (ADR 0108)
  log "el reportaje de este domingo es el balance del año de $BALANCE"
  { python3 scripts/cifras_ano.py "${FECHA:0:4}" --hasta "$FECHA" && python3 scripts/cifras_ano.py material "$FECHA"; } >> "$REG" 2>&1 \
    || sin "no se pudo preparar el material del balance de $BALANCE"
elif [ -n "${ESPECIAL:-}" ] && python3 scripts/cifras_ano.py especial "$FECHA" > /dev/null 2>&1; then   # el de fin de año (ADR 0116)
  log "reportaje especial: el año en los tres grupos"
  [ -s "semanas/$FECHA.md" ] || python3 scripts/cifras_ano.py material-especial "$FECHA" >> "$REG" 2>&1 \
    || sin "no se pudo preparar el material del especial de fin de año"
elif [ -n "${ESPECIAL:-}" ]; then   # un especial: la semana es solo contexto; sin ella, sale igual (ADR 0110)
  log "reportaje especial por encargo de la dirección"
  python3 scripts/semana.py "$DATOS" semanas "$FECHA" >> "$REG" 2>&1 || printf '# Reportaje especial\n\nNo hay mensajes de la semana: el tema lo fija el encargo.\n' > "semanas/$FECHA.md"
else
  python3 scripts/semana.py "$DATOS" semanas "$FECHA" >> "$REG" 2>&1 || sin "la semana no tiene mensajes o no se pudieron leer"
fi
# En un balance, cada agente recibe además lo suyo (ADR 0108); en una semana normal, nada.
EXTRA_TEMA= EXTRA_REDACCION= EXTRA_REPASO= MIN_TEMA=20 MIN_REDACCION=60
if [ -n "${BALANCE:-}" ]; then
  EXTRA_TEMA="Este sábado no hay reportaje de la semana: es el balance del año del grupo $BALANCE. Lee encargos/balance.md. El tema ya está decidido; tu trabajo es elegir los hilos del año. Con semanas/{FECHA}.md y el historial del grupo (mcp__diario__buscar_mensajes, desde el 1 de enero), elige de tres a cinco temas que hayan durado o hayan cambiado a lo largo del año y lo que queda abierto. Pon el balance en \"tema\", la idea que define el año del grupo en \"enfoque\", cada hilo con sus mensajes clave en \"preguntas\" y \"mensajes\", y \"hay_reportaje\": true."
  EXTRA_REDACCION="Es el balance del año de un grupo: sigue encargos/balance.md, que manda sobre encargos/reportaje.md donde no coinciden. Las cifras, solo las de semanas/{FECHA}.md."
  EXTRA_REPASO="Es el balance del año de un grupo (encargos/balance.md). Las cifras del grupo y el gráfico de mensajes por mes se comprueban contra semanas/{FECHA}.md, que es su fuente, valor a valor; cada conversación citada, abriendo su mensaje con mcp__diario__contexto_mensaje. Y que no haya ninguna clasificación de personas."
  MIN_TEMA=30 MIN_REDACCION=90
fi
if [ -n "${ESPECIAL:-}" ]; then   # el tema lo fija la dirección del diario (ADR 0110)
  EXTRA_TEMA="Es un REPORTAJE ESPECIAL, encargado por la dirección del diario, y sale con el número del $PUBLICA. El tema ya está decidido y no se cambia; tu trabajo es el enfoque, las preguntas, los actores y los mensajes de los grupos que lo tocan (búscalos con mcp__diario__buscar_mensajes, también de semanas anteriores). Donde el encargo de la sección hable de «la semana» o «el domingo», entiende «este número». Pon \"hay_reportaje\": true. El encargo de la dirección: $ESPECIAL"
  EXTRA_REDACCION="Es un REPORTAJE ESPECIAL encargado por la dirección del diario, que sale con el número del $PUBLICA: no escribas «el reportaje del domingo» ni hables de «esta semana» como marco. Si el encargo trata de un documento, léelo entero antes de escribir y deja en \"comprobado\" que lo has leído entero y de dónde. El encargo: $ESPECIAL"
  EXTRA_REPASO="Es un REPORTAJE ESPECIAL encargado por la dirección del diario (no es el del domingo). Comprueba que responde a su encargo: $ESPECIAL"
  MIN_TEMA=30 MIN_REDACCION=90
fi
rm -f "reportajes-borrador/$FECHA-tema.json" "reportajes-borrador/$FECHA.json" "reportajes/$FECHA.json" $(traducidos reportajes)

agente "$OPUS" 7-reportaje-tema "$MIN_TEMA" "$EXTRA_TEMA"
json_ok "reportajes-borrador/$FECHA-tema.json" || sin "el jefe de reportajes no dejó el tema"
if ! hay "reportajes-borrador/$FECHA-tema.json"; then   # siempre hay reportaje: el jefe elige otro tema
  log "el jefe de reportajes no ve tema en la semana: se le pide otro"
  agente "$OPUS" 7-reportaje-tema 20 "Has dicho que la semana no da para un reportaje, pero el reportaje del domingo sale siempre. Elige un tema de las semanas anteriores que siga vivo (ediciones/, semanas/) o un documento de la Biblioteca digital (biblioteca/) que no haya tenido reportaje, y escribe de nuevo reportajes-borrador/{FECHA}-tema.json con \"hay_reportaje\": true."
  hay "reportajes-borrador/$FECHA-tema.json" || sin "el jefe de reportajes no ha encontrado tema ni a la segunda"
fi

# Los ladillos ya publicados, para que el reportero no repita ninguno (ADR 0098)
python3 - > reportajes-borrador/ladillos-usados.txt <<'PY' 2>>"$REG"
import glob, json
for f in sorted(glob.glob("reportajes/20*.json")) + sorted(glob.glob("reserva/reportajes/*/reportajes.json")):
    try:
        print("\n".join(a["ladillo"] for a in json.load(open(f)).get("apartados", []) if a.get("ladillo")))
    except (OSError, ValueError, KeyError):
        pass
PY
for intento in 1 2; do
  agente "$OPUS" 8-reportaje-redaccion "$MIN_REDACCION" "$EXTRA_REDACCION"
  json_ok "reportajes-borrador/$FECHA.json" && break
  log "el borrador del reportaje no está o no es JSON válido (intento $intento)"
done
hay "reportajes-borrador/$FECHA.json" || sin "no hay borrador del reportaje"

for intento in 1 2; do
  agente "$SONNET" 9-reportaje-repaso 60 "$EXTRA_REPASO"
  json_ok "reportajes/$FECHA.json" && break
  log "el reportaje verificado no está o no es JSON válido (intento $intento)"
done
if ! hay "reportajes/$FECHA.json"; then   # una segunda vuelta: el reportero lo corrige con los motivos del verificador
  motivo=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("motivo",""))' "reportajes/$FECHA.json" 2>/dev/null)
  log "el verificador no lo da por bueno ($motivo): el reportero lo corrige y se verifica otra vez"
  rm -f "reportajes/$FECHA.json"
  agente "$OPUS" 8-reportaje-redaccion "$MIN_REDACCION" "El verificador no ha dado por bueno tu primer borrador. Su motivo: «$motivo». Corrígelo a fondo con eso (quita o sustituye lo que no se pueda confirmar, con fuentes oficiales) y vuelve a escribir reportajes-borrador/{FECHA}.json. $EXTRA_REDACCION"
  json_ok "reportajes-borrador/$FECHA.json" && agente "$SONNET" 9-reportaje-repaso 60 "$EXTRA_REPASO"
  hay "reportajes/$FECHA.json" || sin "el verificador no lo da por bueno ni a la segunda: $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("motivo",""))' "reportajes/$FECHA.json" 2>/dev/null)"
fi

# El especial de fin de año: los doce meses, contra su enlace, por programa (ADR 0116). Si algo no cuadra, el
# verificador lo corrige con lo que ha encontrado el programa; si sigue sin cuadrar, se avisa y sale igual.
if [ -n "${ESPECIAL:-}" ] && python3 scripts/cifras_ano.py especial "$FECHA" > /dev/null 2>&1 \
   && ! fallos=$(python3 scripts/cifras_ano.py comprobar-meses "$FECHA" 2>&1); then
  log "los meses del especial no cuadran: $(echo "$fallos" | tr '\n' ' ')"
  cp "reportajes/$FECHA.json" "reportajes-borrador/$FECHA-verificado-meses.json"
  agente "$SONNET" 9-reportaje-repaso 30 "ESTA VEZ SOLO TIENES QUE CORREGIR EL CAMPO «meses» de reportajes/{FECHA}.json, que ya está verificado: no toques nada más ni vuelvas a partir del borrador. Un programa ha encontrado esto: $fallos. Abre el enlace de cada mes señalado (mcp__diario__contexto_mensaje o la pieza) y corrige el texto para que diga lo que muestra el enlace, o cambia el enlace por el del mensaje que lo dice."
  json_ok "reportajes/$FECHA.json" || { log "la corrección de los meses rompió el reportaje: vuelve el verificado"; cp "reportajes-borrador/$FECHA-verificado-meses.json" "reportajes/$FECHA.json" 2>/dev/null; }
  m=$(python3 scripts/cifras_ano.py comprobar-meses "$FECHA" 2>&1) || log "AVISO: los meses del especial siguen sin cuadrar: $(echo "$m" | tr '\n' ' ')"
fi
cp "reportajes/$FECHA.json" "reportajes-borrador/$FECHA-verificado.json"
agente "$SONNET" 10-reportaje-ilustracion 30
json_ok "reportajes/$FECHA.json" || { log "el ilustrador estropeó el JSON del reportaje: sale el verificado, sin infografía"; cp "reportajes-borrador/$FECHA-verificado.json" "reportajes/$FECHA.json"; }
# Uno de reserva no tiene número ni página donde mirar su infografía: se mira con el programa el
# domingo en que salga (noche.sh), y si falla sale sin ella
[ "${RESERVA:-0}" = 1 ] || revisar_dibujos "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "reportajes/$FECHA.json")"
# 11b. Si hay reportajes de reserva, el juez de reportajes elige el mejor entre el nuevo y todos ellos (ADR 0028).
# Si gana uno de reserva, se publica ese y el nuevo se guarda aparte, sin traducir; los demás siguen guardados.
# Un balance no compite con los de reserva: es el reportaje de ese domingo (ADR 0108).
if [ "${RESERVA:-0}" != 1 ] && [ -z "${BALANCE:-}" ] && [ -z "${ESPECIAL:-}" ] && cands=$(python3 scripts/reserva_reportaje.py candidatos 2>>"$REG") && [ -n "$cands" ]; then
  rm -f "reportajes-borrador/$FECHA-eleccion.json"
  lista=$(for c in $cands; do printf '%s/reportajes.json (clave %s; su infografía, en %s/ilustraciones/); ' "$c" "${c##*/}" "$c"; done)
  agente "$OPUS" 11b-reportaje-eleccion 30 "Los de reserva: $lista"
  elegido=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("elegido",""))' "reportajes-borrador/$FECHA-eleccion.json" 2>/dev/null)
  log "juez de reportajes: ${elegido:-sin decisión (gana el nuevo)}"
  case " $(echo $cands | xargs -n1 basename | tr '\n' ' ')" in *" $elegido "*) ;; *) [ -n "$elegido" ] && [ "$elegido" != nuevo ] && log "juez de reportajes: «$elegido» no es ninguno de reserva; gana el nuevo"; elegido=nuevo ;; esac
  if [ "$elegido" != nuevo ]; then
    rid=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "reportajes/$FECHA.json")
    mv -f "reportajes/$FECHA.json" "reportajes-borrador/$FECHA-descartado.json"
    for f in ilustraciones/"$FECHA-$rid".svg; do [ -e "$f" ] && mv -f "$f" "reportajes-borrador/$FECHA-descartado-$rid.svg"; done
    if python3 scripts/reserva_reportaje.py usar "$FECHA" "$elegido" >> "$REG" 2>&1; then
      # Su infografía no se pudo mirar en su página al escribirla: ahora sí, con revisor y una vuelta
      revisar_dibujos "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "reportajes/$FECHA.json")"
      log "reportaje listo (el de reserva): $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["titular"])' "reportajes/$FECHA.json")"
      exit 0
    fi
    # Si al final no se pudo poner el de reserva, vuelve el nuevo
    log "no se pudo poner el de reserva: sale el nuevo"
    mv -f "reportajes-borrador/$FECHA-descartado.json" "reportajes/$FECHA.json"
    [ -e "reportajes-borrador/$FECHA-descartado-$rid.svg" ] && mv -f "reportajes-borrador/$FECHA-descartado-$rid.svg" "ilustraciones/$FECHA-$rid.svg"
  fi
fi
traducir 11-reportaje-traduccion reportaje 40
log "reportaje listo: $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["titular"])' "reportajes/$FECHA.json")"
