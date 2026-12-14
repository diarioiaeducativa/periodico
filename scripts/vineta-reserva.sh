#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Escribe una viñeta de reserva (ADR 0068): una tira de Tiza y Algoritmo sobre un asunto que no caduca, para el
# día en que el número no pueda tener la suya. La lanza reserva.sh cuando no queda ninguna vigente; también a mano:
#
#   scripts/vineta-reserva.sh
#
# El humorista (Opus) piensa cinco ideas y deja la mejor en vinetas/CLAVE.json; los traductores (Sonnet, uno por
# idioma) la pasan a vinetas-XX/; reserva_vineta.py la guarda en reserva/vinetas/CLAVE/. Sale con 0 si la guarda.
set -uo pipefail
RAIZ="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
cd "$RAIZ"
FECHA=$(python3 scripts/reserva_vineta.py clave) || exit 1
PUBLICA="$FECHA"
SONNET="${MODELO_SONNET:-claude-sonnet-5-5}"
FABLE="${MODELO_FABLE:-claude-fable-5-2}"   # la viñeta (ADR 0086)
mkdir -p registro vinetas
REG="registro/$FECHA.log"

log() { printf '%s  %s\n' "$(date '+%F %T')" "$*" | tee -a "$REG"; }
# Suplencia (ADR 0112): como en noche.sh, si Fable ha llegado a su tope semanal la hace el modelo que diga el aguador.
SUPLENTE=$(python3 -c 'import json,os,sys; print(json.load(open(os.path.expanduser("~/.config/avisar-juanjo/agua.json")))["suplencias"].get(sys.argv[1], ""))' "$FABLE" 2>/dev/null || true)
[ -n "$SUPLENTE" ] && { log "suplencia: $FABLE ha llegado a su tope semanal; la viñeta la hace $SUPLENTE"; FABLE="$SUPLENTE"; }

agente() {   # el mismo de noche.sh: sin terminal y sin leer fuera de la redacción (ADR 0002)
  local modelo=$1 paso=$2 minutos=$3 salida
  log "empieza $paso ($modelo)"
  salida=$({ python3 scripts/experiencia.py hoja "$paso" antes 2>>"$REG"; sed -e "s/{FECHA}/$FECHA/g" -e "s/{PUBLICA}/$PUBLICA/g" "encargos/pasos/$paso.md"; python3 scripts/experiencia.py hoja "$paso" despues 2>>"$REG"; } \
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
. scripts/traducir.sh   # traducir (ADR 0026)

log "=== viñeta de reserva, con la clave $FECHA"
rm -f vinetas/"$FECHA".json $(traducidos vinetas)
agente "$FABLE" 30-vineta-reserva 20
if ! python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1])).get("elegida") else 1)' "vinetas/$FECHA.json" 2>/dev/null; then
  log "sin viñeta de reserva: el humorista no dejó una válida"
  rm -f vinetas/"$FECHA".json
  exit 2
fi
m=$(python3 vineta.py --comprobar "vinetas/$FECHA.json") || log "comprobación de la viñeta de reserva: $(echo "$m" | tr '\n' ' ')"
traducir 31-vineta-reserva-traduccion vineta 10
python3 scripts/reserva_vineta.py guardar "$FECHA"
