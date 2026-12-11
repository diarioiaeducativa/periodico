#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Avisa a la web personal de Juanjo (jjdeharo.github.io) de que ha salido el número, para que su quiosco de
prensa lo copie enseguida (ADR 0121).

    scripts/avisar-portada.py [AAAA-MM-DD]   (fecha de las conversaciones; sin fecha, la de ayer)

Espera a que noticias.json publicado lleve el número (GitHub Pages tarda en desplegar), como mucho ESPERA_MAX
segundos, y lanza la tarea «Actualizar» de esa web, que es la que copia el número. Las horas fijas de esa tarea
siguen como red de seguridad: si este aviso falla, el quiosco se pone al día en la siguiente.
La clave, un token de grano fino que solo puede lanzar tareas de ese repositorio, está en
~/.config/diario-portada.json ({"token": "..."}); sin ella, no hace nada.
Lo lanza publicar-nas.sh en segundo plano, con el sitio ya subido; el registro va a registro/portada.log.
"""
import datetime
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

NOTICIAS = "https://diarioiaeducativa.github.io/noticias.json"
TAREA = "https://api.github.com/repos/jjdeharo/jjdeharo.github.io/actions/workflows/actualizar.yml/dispatches"
CLAVE = pathlib.Path(os.environ.get("PORTADA_CREDENCIALES", pathlib.Path.home() / ".config" / "diario-portada.json"))
PAUSA = 30           # segundos entre una comprobación y otra
ESPERA_MAX = 1800    # cuánto se espera a que el sitio publicado lleve el número
AGENTE = "DiarioIAEducativa-portada/1.0 (+https://diarioiaeducativa.github.io/)"


def log(texto):
    print(f"{datetime.datetime.now():%F %T}  {texto}", flush=True)


def publicado(dia):
    """Si noticias.json publicado ya lleva el número que sale el día dado."""
    pet = urllib.request.Request(f"{NOTICIAS}?t={int(time.time())}", headers={"User-Agent": AGENTE})
    try:
        with urllib.request.urlopen(pet, timeout=60) as r:
            return any(n.get("sale") == dia for n in json.load(r).get("noticias", []))
    except (urllib.error.URLError, OSError, ValueError) as e:
        log(f"no se pudo leer noticias.json: {e}")
        return False


def main():
    fecha = sys.argv[1] if len(sys.argv) > 1 else (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    dia = (datetime.date.fromisoformat(fecha) + datetime.timedelta(days=1)).isoformat()
    try:
        token = json.loads(CLAVE.read_text())["token"]
    except (OSError, ValueError, KeyError):
        log(f"sin la clave en {CLAVE}: no se avisa a la web personal")
        return 0
    limite = time.monotonic() + ESPERA_MAX
    while not publicado(dia):
        if time.monotonic() > limite:
            log(f"noticias.json no lleva el número del {dia} tras {ESPERA_MAX // 60} min: no se avisa")
            return 1
        time.sleep(PAUSA)
    pet = urllib.request.Request(TAREA, data=json.dumps({"ref": "main"}).encode(), method="POST", headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": AGENTE})
    try:
        with urllib.request.urlopen(pet, timeout=60) as r:
            log(f"número del {dia} publicado: la web personal se pone al día (GitHub responde {r.status})")
            return 0
    except urllib.error.HTTPError as e:
        log(f"GitHub no lanza la puesta al día de la web personal: {e.code} {e.read()[:300]!r}")
    except (urllib.error.URLError, OSError) as e:
        log(f"no se pudo avisar a la web personal: {e}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
