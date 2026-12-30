#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Publica el número preparado por noche.sh: regenera el sitio, lo sube a GitHub Pages, guarda
# en el repositorio de la redacción lo que han escrito los agentes y deja los avisos de los
# grupos donde los recoge el bot. Lo lanza reloj.sh a las 6:50, para que el sitio ya esté
# en línea cuando el bot avise a las 7:00.
#
#   scripts/publicar-nas.sh [AAAA-MM-DD]   (la fecha de las conversaciones; por defecto, ayer)
set -uo pipefail

RAIZ="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
cd "$RAIZ"
FECHA="${1:-$(date -d yesterday +%F)}"
PUBLICA=$(date -d "$FECHA + 1 day" +%F)
SITIO="${SITIO_REPO:-/sitio}"
AVISOS_BOT="${AVISOS_BOT:-/avisos-bot}"
REG="registro/$FECHA.log"
NOTA="Modelo: Claude Sonnet 5.6 (claude-sonnet-5-6), Claude Opus 5.6 (claude-opus-5-6) y, en la viñeta, Claude Fable 5.2 (claude-fable-5-2) · Claude Code, redacción nocturna en el NAS"

log() { printf '%s  %s\n' "$(date '+%F %T')" "$*" | tee -a "$REG"; }

# Si el NAS vuelve tarde (se fue la luz o Internet en casa) y el vigilante de GitHub ya ha publicado este número
# con la reserva (ADR 0021, desde las 7:30 si el NAS no respondía), no se pisa: lo que preparó la redacción se
# guarda aparte (git stash) y la noche siguiente recupera las conversaciones de ese día, como en cualquier fallo.
if git fetch -q origin 2>>"$REG" && git cat-file -e "@{u}:ediciones/$FECHA.json" 2>/dev/null \
   && ! git cat-file -e "HEAD:ediciones/$FECHA.json" 2>/dev/null; then
  log "el vigilante ya ha publicado el número del $PUBLICA con la reserva: no se pisa"
  # shellcheck disable=SC2046
  git stash push -q --include-untracked -m "número del $PUBLICA preparado en el NAS y no publicado (lo publicó el vigilante)" -- \
    $(ls -d ediciones* repositorio* biblioteca* vinetas* hace-un-ano* reportajes* ilustraciones* avisos reserva publicado.txt 2>/dev/null) >> "$REG" 2>&1
  git pull -q --rebase --autostash >> "$REG" 2>&1 || log "AVISO: no se pudo traer lo que publicó el vigilante"
  touch "estado/$FECHA.publicado"
  avisar-juanjo --de "Diario de IA Educativa" --tipo info "El NAS ha vuelto, pero el vigilante de GitHub ya había publicado el número de hoy con la reserva: no lo piso. Las conversaciones de ayer salen mañana. Lo que preparó la redacción queda guardado (git stash). Registro: /volume1/docker/diario-ia-educativa/repo/$REG" >/dev/null 2>&1 || true
  exit 0
fi

# Los avisos de los grupos, si no valen, no se le dan al bot, que no los publicaría ni lo diría: el reparador los
# arregla y se los da después (ADR 0120; el bot los publica hasta las 12:00).
AVISOS_OK=1
if ! python3 scripts/avisos-comprobar.py "avisos/$PUBLICA.json" 2>>"$REG"; then
  AVISOS_OK=0
  log "AVISO: los avisos de los grupos no valen; no se le dan al bot"
  python3 scripts/reparador.py incidencia --fecha "$FECHA" "Los avisos de los grupos del número del $PUBLICA (avisos/$PUBLICA.json) no valen a la hora de publicar: $(python3 scripts/avisos-comprobar.py "avisos/$PUBLICA.json" 2>&1 | tail -1). El bot no anunciará el número hasta que se arreglen. Arréglalos sin cambiar lo que dicen (o escríbelos, si faltan, con encargos/avisos.md); al aplicarlo, se le dan al bot. Registro: /volume1/docker/diario-ia-educativa/repo/$REG" >/dev/null 2>&1 \
    || avisar-juanjo --de "Diario de IA Educativa" --tipo fallo "Los avisos de los grupos de hoy no valen y el bot no anunciará el número. Registro: /volume1/docker/diario-ia-educativa/repo/$REG" >/dev/null 2>&1 || true
fi

# La imagen de vista previa del número y la cabecera de los avisos (ADR 0010). Si fallan, el sitio
# sale con la imagen genérica y el bot publica los avisos sin cabecera.
python3 scripts/og-numero.py >> "$REG" 2>&1 || log "AVISO: no se pudo hacer la imagen del número; queda la genérica"
python3 scripts/avisos-cabecera.py "$FECHA" >> "$REG" 2>&1 || log "AVISO: los avisos salen sin la cabecera del número"
# Y a quién avisa el bot por privado: quien ha aportado algo que sale en el número (ADR 0052)
python3 scripts/avisos-personas.py "$FECHA" >> "$REG" 2>&1 || log "AVISO: hoy el bot no avisará por privado a quien sale en el número"
# Las imágenes del carrusel de Instagram (ADR 0015); las publica reloj.sh a las 7:05. Si fallan, ese día no hay carrusel.
python3 scripts/instagram.py imagenes "$FECHA" >> "$REG" 2>&1 || log "AVISO: no se pudieron hacer las imágenes de Instagram; hoy no habrá carrusel"
# Las cifras de los grupos que deja el Bot de IA Educativa una vez por semana (ADR 0029): las nuevas, al
# repositorio, para que el diagrama de «La redacción» y el pie salgan también desde GitHub.
mkdir -p comunidades
for f in /bot-datos/comunidades/????-??-??.json; do
  [ -f "$f" ] && [ ! -e "comunidades/${f##*/}" ] && cp "$f" comunidades/ && log "comunidades: cifras del ${f##*/}"
done
python3 generar.py >> "$REG" 2>&1 || { log "ERROR: el generador falla"; exit 1; }
# La portada del número en miniatura para la hemeroteca (ADR 0053): se captura del sitio ya montado y otra vuelta
# del generador la pone en el calendario. Si falla, la hemeroteca sale con las anteriores.
if python3 scripts/portadas.py >> "$REG" 2>&1; then
  python3 generar.py >> "$REG" 2>&1 || { log "ERROR: el generador falla"; exit 1; }
else
  log "AVISO: no se pudo hacer la portada del número para la hemeroteca"
fi
# El número, en las cinco lenguas (ADR 0129): si falta algo se publica igual lo que hay, y el reparador lo arregla
if ! m=$(python3 scripts/idiomas.py salen "$FECHA" 2>&1); then
  log "ERROR: el número no sale entero en todas las lenguas: $(printf '%s' "$m" | tr '\n' ';')"
  python3 scripts/reparador.py incidencia --fecha "$FECHA" "El número del $PUBLICA se está publicando sin alguna de sus lenguas entera: $(printf '%s' "$m" | tr '\n' ';' | cut -c1-600). Arréglalo y vuelve a publicar la web (scripts/publicar-web.sh). Registro: /volume1/docker/diario-ia-educativa/repo/$REG" >/dev/null 2>&1 || true
fi
# El índice del buscador (ADR 0007). Si falla, el sitio sale igual con el índice anterior.
python3 -m pagefind --site sitio >> "$REG" 2>&1 || log "AVISO: no se pudo rehacer el índice del buscador; queda el anterior"

# El sitio: lo generado, sin tocar lo que solo vive en su repositorio.
# --rebase: la copia de los comentarios (ADR 0030) sube sola al sitio y puede ir por delante de un intento
# anterior que no llegó a subir; la nota del modelo sigue a su commit
git -c notes.rewriteRef=refs/notes/ia -C "$SITIO" pull -q --rebase >> "$REG" 2>&1 || { log "ERROR: no se pudo actualizar $SITIO"; exit 1; }
rsync -a --delete --exclude .git --exclude .github --exclude /comentarios/ --exclude README.md --exclude LICENSE --exclude LICENSE-CODIGO \
  --exclude .nojekyll --exclude fuentes/OFL.txt sitio/ "$SITIO/"
git -C "$SITIO" add -A
if ! git -C "$SITIO" diff --cached --quiet; then
  git -C "$SITIO" commit -qm "Número del $PUBLICA" &&
  git -C "$SITIO" notes --ref=ia add -f -m "$NOTA" HEAD || { log "ERROR: no se pudo preparar el commit del sitio"; exit 1; }
fi
# Se sube también lo que un intento anterior dejó sin subir (reintentos de reloj.sh, ADR 0021)
if [ -n "$(git -C "$SITIO" rev-list '@{u}..HEAD' 2>/dev/null)" ]; then
  # Si entretanto ha subido la copia de los comentarios, se pone encima y se vuelve a intentar
  { git -C "$SITIO" push -q || { git -c notes.rewriteRef=refs/notes/ia -C "$SITIO" pull -q --rebase && git -C "$SITIO" push -q; }; } &&
    git -C "$SITIO" push -q origin refs/notes/ia ||
    { log "ERROR: no se pudo subir el sitio"; exit 1; }
  log "sitio publicado: $(git -C "$SITIO" log --oneline -1)"
fi

# Lo publicado, para que el bot busque en el diario (ADR 0017): solo con el sitio ya subido, para que
# no cite piezas que aún no están en línea. Se cambia de una vez, para que nunca lea un archivo a medias.
if [ -f indice/diario.json ] && [ -d "$AVISOS_BOT" ]; then
  cp indice/diario.json "$AVISOS_BOT/.hemeroteca.tmp" && mv "$AVISOS_BOT/.hemeroteca.tmp" "$AVISOS_BOT/hemeroteca.json" &&
    log "índice del diario entregado al bot" || log "AVISO: no se pudo entregar al bot el índice del diario"
fi

# Los avisos, solo cuando el sitio ya está subido: el bot los publica a las 7:00.
if [ "$AVISOS_OK" = 0 ]; then
  log "avisos sin entregar al bot: no valen (el reparador los arregla y se los da)"
elif [ -f "avisos/$PUBLICA.json" ] && [ -d "$AVISOS_BOT" ]; then
  cp "avisos/$PUBLICA.json" "$AVISOS_BOT/$PUBLICA.json" && log "avisos entregados al bot"
else
  log "sin avisos para el $PUBLICA: el bot no anunciará el número"
fi

# El número, a la Wayback Machine (ADR 0046): en segundo plano, para no retrasar nada; el script espera a
# que GitHub Pages lo despliegue y deja su registro en registro/archivo.log.
nohup python3 scripts/archivar.py "$FECHA" >> registro/archivo.log 2>&1 &
# Y a la web personal de Juanjo, para que su quiosco de prensa copie el número en cuanto esté en línea (ADR 0121)
nohup python3 scripts/avisar-portada.py "$FECHA" >> registro/portada.log 2>&1 &

# Lo escrito por los agentes, al repositorio de la redacción (los mensajes de dias/ no se suben).
# Solo las carpetas que existen: si falta una, git add no añade nada y la redacción no se guarda.
# Las carpetas traducidas, una por idioma (ADR 0026); las de borradores no se suben (.gitignore).
TRAD=$(for c in $(python3 scripts/idiomas.py lista); do printf ' %s-%s' ediciones "$c" ilustraciones "$c" vinetas "$c" reportajes "$c" biblioteca "$c" repositorio "$c" comentario-semana "$c" hace-un-ano "$c" columnas "$c" multimedia "$c"; done)
# shellcheck disable=SC2086
git add -A $(ls -d og/numeros og/piezas portadas videos reels multimedia ediciones ilustraciones vinetas avisos publicado.txt reportajes especiales biblioteca repositorio reserva comunidades comentario-semana hace-un-ano columnas docs/traducciones $TRAD 2>/dev/null) >> "$REG" 2>&1 ||
  log "AVISO: no se pudo preparar lo escrito por la redacción para subirlo"
if ! git diff --cached --quiet; then
  git commit -qm "Número del $PUBLICA" || log "AVISO: no se pudo preparar el commit de la redacción"
fi
# Si desde el portátil se ha subido código mientras tanto, se coloca encima antes de subir. La nota
# va después del rebase, que cambia el identificador del commit. Sube también lo que un intento
# anterior dejó sin subir.
if [ -n "$(git rev-list '@{u}..HEAD' 2>/dev/null)" ]; then
  git pull -q --rebase && git notes --ref=ia add -f -m "$NOTA" HEAD && git push -q && git push -q origin refs/notes/ia ||
    log "AVISO: no se pudo subir la redacción a GitHub"
fi
touch "estado/$FECHA.publicado"
log "publicado el número del $PUBLICA"
