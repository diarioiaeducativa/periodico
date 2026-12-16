#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Guarda el sitio de cada recurso del repositorio en el campus de Vibe Coding Educativo (ADR 0126).

    scripts/campus-vce.py

El campus (https://vibe-coding-educativo.github.io/app_edu/campus/) enseña los recursos del repositorio colgados
en las paredes de sus aulas, y cada uno tiene su dirección corta, campus/#<clave>: la clave son las cifras de la
fecha de alta. Los artículos del repositorio enlazan a ella junto a la ficha. generar.py no se conecta a internet:
lee la lista que deja aquí este programa, en cache/campus-vce.json. Lo lanza noche.sh al empezar. Solo entra lo que
ya tiene pared. Si la web no responde, se queda la lista anterior; sin lista, el artículo sale sin ese enlace.
"""
import datetime
import json
import pathlib
import re
import sys
import urllib.request

WEB = "https://vibe-coding-educativo.github.io/app_edu/"
SALIDA = pathlib.Path(__file__).resolve().parent.parent / "cache" / "campus-vce.json"
MINIMO = 200   # el 16-12-2026 había 391 recursos colocados: una lista mucho más corta es un fallo de la descarga


def baja(ruta):
    req = urllib.request.Request(WEB + ruta, headers={"User-Agent": "diario-ia-educativa"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def main():
    try:
        colocados = {k for e in baja("campus/clasificacion.json")["edificios"] for a in e["aulas"]
                     for p in a["paredes"] for k in p.get("apps", [])}
        claves = {}
        for r in baja("datos/recursos.json")["recursos"]:
            k = re.sub(r"\D", "", str(r.get("fecha") or ""))
            if r.get("url") and k in colocados:
                claves[r["url"].strip()] = k
    except Exception as ex:
        print(f"AVISO: no se ha podido leer el campus de VCE ({ex}); se queda la lista anterior", file=sys.stderr)
        return 0
    if len(claves) < MINIMO:
        print(f"AVISO: el campus de VCE solo da {len(claves)} recursos; se queda la lista anterior", file=sys.stderr)
        return 0
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps({"actualizada": datetime.datetime.now().isoformat(timespec="seconds"), "claves": claves},
                                 ensure_ascii=False) + "\n")
    print(f"Campus de VCE: {len(claves)} recursos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
