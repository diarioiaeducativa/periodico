#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Pone al día los miembros de los grupos para las cifras de fin de año (ADR 0108) y los sube al repositorio, para que
# los tenga el balance de esa noche. Lo lanza el crontab del portátil de Juanjo los sábados de los balances y el 30-12;
# si el portátil está apagado, el balance usa el último recuento, con su fecha.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
ANO=$(date +%Y)
git pull -q --rebase
~/.local/share/telegram-cuenta/venv/bin/python scripts/miembros_grupos.py "$ANO"
git add "cifras/$ANO/miembros.json"
git diff --cached --quiet || { git commit -q -m "Miembros de los grupos a $(date +%F), para las cifras del año (ADR 0108)" && git push -q; }
