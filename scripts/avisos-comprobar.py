#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""¿Valen los avisos de los grupos? (ADR 0010 y 0120)

    scripts/avisos-comprobar.py avisos/AAAA-MM-DD.json

Sale con 0 si el archivo se lee, trae los tres grupos y cada uno lleva saludo y de dos a tres puntos; si no, con 1
y una línea que dice qué falla. Lo usan noche.sh, tras escribir los avisos, y publicar-nas.sh, antes de dárselos al
bot: el bot no publica un aviso que no puede leer, y no lo dice (el 10-12-2026 el número salió sin anunciarse).
"""
import json
import sys

GRUPOS = {"chatgpt", "vce", "edumedia"}


def problema(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
    except FileNotFoundError:
        return "no existe"
    except ValueError as ex:
        return f"no es JSON válido ({ex})"
    avisos = datos.get("avisos") if isinstance(datos, dict) else None
    if not isinstance(avisos, dict):
        return "le falta el apartado «avisos»"
    if set(avisos) != GRUPOS:
        return f"los grupos de «avisos» son {sorted(avisos)} y tienen que ser {sorted(GRUPOS)}"
    for grupo, a in avisos.items():
        if not isinstance(a, dict) or not str(a.get("saludo") or "").strip():
            return f"al aviso de {grupo} le falta el saludo"
        puntos = a.get("puntos")
        if not isinstance(puntos, list) or not 2 <= len(puntos) <= 3 or not all(str(p).strip() for p in puntos):
            return f"el aviso de {grupo} tiene que llevar de dos a tres puntos"
    return None


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    p = problema(sys.argv[1])
    if p:
        print(f"avisos-comprobar: {sys.argv[1]}: {p}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
