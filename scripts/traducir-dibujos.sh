#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Traduce los dibujos de un día que están en castellano y no en algún idioma: los que el reparador ha vuelto a
# poner después de retirarlos (ADR 0111), en cualquier sección. Cada dibujo, con sus rótulos y su descripción
# (`ilustracion_alt`), en cada idioma que ya tenga la pieza traducida, y con la comprobación de siempre: el que
# no la pase sale en castellano. Lo lanza el reparador cuando su informe pide "traducir": ["dibujos"].
#
#   scripts/traducir-dibujos.sh AAAA-MM-DD
set -uo pipefail

RAIZ="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
cd "$RAIZ"
FECHA="$1"
SONNET="${MODELO_SONNET:-claude-sonnet-5-5}"
TRADUCCIONES="${TRADUCCIONES:-$(python3 scripts/idiomas.py lista)}"
mkdir -p registro
REG="registro/$FECHA-traducir.log"

log() { printf '%s  %s\n' "$(date '+%F %T')" "$*" | tee -a "$REG"; }

agente() {   # el mismo de noche.sh, con {IDS}: sin terminal y sin leer fuera de la redacción (ADR 0002)
  local modelo=$1 paso=$2 minutos=$3 salida
  log "empieza $paso ($modelo)"
  salida=$({ python3 scripts/experiencia.py hoja "$paso" antes 2>>"$REG"; sed -e "s/{FECHA}/$FECHA/g" -e "s/{IDS}/$IDS/g" "encargos/pasos/$paso.md"; python3 scripts/experiencia.py hoja "$paso" despues 2>>"$REG"; } \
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
. scripts/dibujos.sh   # revisar_dibujos_traducidos

# Por cada idioma y sección, las piezas con dibujo en castellano y sin él en ese idioma (con la pieza ya traducida)
faltan() {   # faltan IDIOMA CARPETA → ids separados por espacios
  python3 - "$FECHA" "$1" "$2" <<'PY'
import json, pathlib, sys
fecha, c, carpeta = sys.argv[1:]
try:
    d = json.loads(pathlib.Path(f"{carpeta}/{fecha}.json").read_text())
except Exception:
    sys.exit(0)
if not pathlib.Path(f"{carpeta}-{c}/{fecha}.json").exists():
    sys.exit(0)
ids = [d["id"]] if carpeta == "reportajes" and d.get("id") else [p.get("id") for p in d.get("piezas") or []]
print(" ".join(i for i in ids if i and pathlib.Path(f"ilustraciones/{fecha}-{i}.svg").exists()
               and not pathlib.Path(f"ilustraciones-{c}/{fecha}-{i}.svg").exists()))
PY
}

hecho=""
for c in $TRADUCCIONES; do
  for carpeta in ediciones biblioteca repositorio hace-un-ano reportajes; do
    ids=$(faltan "$c" "$carpeta")
    [ -n "$ids" ] || continue
    IDS=$(echo "$ids" | sed 's/ /, /g')
    log "=== dibujos de $carpeta del $FECHA → $c: $ids"
    cp "$carpeta-$c/$FECHA.json" "registro/$FECHA-antes-dibujos-$carpeta-$c.json"
    python3 scripts/idiomas.py encargo 2e-ilustraciones-traduccion "$c" | sed "s/{CARPETA}/$carpeta/g" > "encargos/pasos/_2e-$c.md"
    agente "$SONNET" "_2e-$c" 20
    rm -f "encargos/pasos/_2e-$c.md"
    python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$carpeta-$c/$FECHA.json" 2>/dev/null \
      || { log "la traducción estropeó $carpeta-$c: se deja como estaba"; cp "registro/$FECHA-antes-dibujos-$carpeta-$c.json" "$carpeta-$c/$FECHA.json"; }
    python3 scripts/idiomas.py comprobar dibujos "$FECHA" "$c" >> "$REG" 2>&1
    hecho="$hecho $c:$carpeta"
  done
done
[ -n "$hecho" ] || { log "dibujos del $FECHA: no falta ninguno por traducir"; exit 0; }
revisar_dibujos_traducidos
log "dibujos del $FECHA traducidos:$hecho"
