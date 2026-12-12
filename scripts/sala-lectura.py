#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Guarda qué documentos tiene la Sala de lectura de ChatGPT-IA-edu (ADR 0124).

    scripts/sala-lectura.py

La Sala (https://chatgpt-ia-edu.github.io/biblioteca/) es la web en la que se leen los documentos del
tema «Biblioteca digital»; cada uno tiene su dirección, #libro=<número del mensaje>. La ficha «El documento»
de un artículo de la Biblioteca enlaza a la Sala si el documento está en ella y, si no (una publicación
reenviada que no es un documento), al mensaje de Telegram. generar.py no se conecta a internet: lee la lista
que deja aquí este programa, en cache/sala-lectura.json. Lo lanza noche.sh al empezar. Si la Sala no
responde, se queda la lista anterior; sin lista, la ficha enlaza a Telegram, como antes.
"""
import datetime
import json
import pathlib
import sys
import urllib.request

URL = "https://chatgpt-ia-edu.github.io/biblioteca/datos/libros.json"
SALIDA = pathlib.Path(__file__).resolve().parent.parent / "cache" / "sala-lectura.json"
MINIMO = 50   # la Sala tenía 140 documentos el 12-12-2026: una lista mucho más corta es un fallo de la descarga


def main():
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "diario-ia-educativa"})
        libros = json.load(urllib.request.urlopen(req, timeout=30))
        ids = sorted({int(x["id"]) for x in libros if x.get("id")})
    except Exception as ex:
        print(f"AVISO: no se ha podido leer la Sala de lectura ({ex}); se queda la lista anterior", file=sys.stderr)
        return 0
    if len(ids) < MINIMO:
        print(f"AVISO: la Sala de lectura solo da {len(ids)} documentos; se queda la lista anterior", file=sys.stderr)
        return 0
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps({"actualizada": datetime.datetime.now().isoformat(timespec="seconds"), "ids": ids}) + "\n")
    print(f"Sala de lectura: {len(ids)} documentos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
