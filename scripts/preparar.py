#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Prepara la entrada de la redacción: los mensajes de un día de los tres grupos, en Markdown.

    preparar.py <carpeta de datos del bot> <carpeta de salida> <AAAA-MM-DD> [...]

Lee <datos>/<grupo>/mensajes.jsonl y temas.json (los que guarda el Bot de IA Educativa) y
escribe <salida>/<fecha>.md con los mensajes de ese día y, como contexto, los del anterior.
Al final, la lista de los documentos de la Biblioteca digital de ChatGPT-IA-edu, para enlazar el
que una pieza nombre aunque llegara hace meses (encargos/enlaces.md).
Con RECUPERA=1 (el número del día anterior salió con la reserva, ADR 0021), los del anterior no
son contexto sino noticia, como los del día: así no se pierde ninguno.
Si existe rescatar/<fecha>.json (ADR 0114), los mensajes que lista, de días anteriores y descartados por
error, se añaden como noticia en un bloque «RESCATADO», con las respuestas que tuvieron.
Los enlaces cortos (ja.cat, bit.ly, youtu.be…) llevan al lado adónde llevan: WebFetch no sigue la redirección
solo, y los agentes lo apuntaban como fallo casi cada noche (11-12-2026). Los destinos se guardan en
cache/enlaces-cortos.json y solo se piden los nuevos; si uno no responde, se queda como está.
Sin IA: solo ordena. Termina con código 3 si el día no tiene ningún mensaje en ningún grupo.
"""
import datetime
import os
import json
import pathlib
import re
import sys
import urllib.request

from biblioteca import ALIAS, TEMA, entradas   # los documentos de la Biblioteca digital (ADR 0006)
from personas import Etiquetas   # quién escribe, sin confundir nombres iguales (ADR 0066)

NOMBRES = {"chatgpt": ("ChatGPT-IA-edu", "https://t.me/ChatGPTedu"),
           "vce": ("Vibe Coding Educativo", "https://t.me/vceduca"),
           "edumedia": ("EduMedia-IAG", "https://t.me/EduMediaIAG")}


def cargar(base):
    msgs = {}
    for g in NOMBRES:
        temas = json.loads((base / g / "temas.json").read_text())
        imagenes = base / g / "imagenes"   # lo que se ve en cada imagen, lo describe el bot (su ADR 0028)
        msgs[g] = []
        for linea in (base / g / "mensajes.jsonl").open():
            m = json.loads(linea)
            m["tema_nombre"] = temas.get(str(m.get("tema")), "General")
            d = imagenes / f"{m['id']}.txt"
            if d.exists():
                m["imagen"] = d.read_text().strip()
            msgs[g].append(m)
    etiqueta = Etiquetas([m for ms in msgs.values() for m in ms])
    for ms in msgs.values():
        for m in ms:
            m["quien"] = etiqueta(m)
    return msgs


ACORTADORES = r"ja\.cat|bit\.ly|tinyurl\.com|goo\.gl|t\.co|youtu\.be|buff\.ly|ow\.ly|is\.gd|lnkd\.in|shorturl\.at|cutt\.ly|rebrand\.ly|s\.id"
CORTO = re.compile(r"(?<![\w./])(?:https?://)?(?:www\.)?(?:" + ACORTADORES + r")/[^\s\])»>\"']+")
CACHE_CORTOS = pathlib.Path(__file__).resolve().parent.parent / "cache" / "enlaces-cortos.json"
_cortos = None


def destino(corto):
    """Adónde lleva un enlace corto, o None si no responde o no lleva a otro sitio."""
    global _cortos
    if _cortos is None:
        try:
            _cortos = json.loads(CACHE_CORTOS.read_text())
        except (OSError, ValueError):
            _cortos = {}
    if corto in _cortos:
        return _cortos[corto]
    url = corto if corto.startswith("http") else "https://" + corto
    final = None
    for metodo in ("HEAD", "GET"):
        try:
            pet = urllib.request.Request(url, method=metodo, headers={"User-Agent": "diario-ia-educativa"})
            with urllib.request.urlopen(pet, timeout=8) as r:
                final = r.geturl()
            break
        except Exception:  # noqa: BLE001 — sin respuesta, el enlace se queda como está
            continue
    if final and final.rstrip("/") == url.rstrip("/"):
        final = None
    if final:   # solo se guarda lo que ha respondido: lo que falla se vuelve a probar otra noche
        _cortos[corto] = final
        try:
            CACHE_CORTOS.parent.mkdir(exist_ok=True)
            CACHE_CORTOS.write_text(json.dumps(_cortos, ensure_ascii=False, indent=0))
        except OSError:
            pass
    return final


def con_destinos(texto):
    """El texto con «(lleva a …)» después de cada enlace corto que responde."""
    def uno(m):
        corto = m.group(0).rstrip(".,;:")
        resto = m.group(0)[len(corto):]
        final = destino(corto)
        return f"{corto} (lleva a {final}){resto}" if final else m.group(0)
    return CORTO.sub(uno, texto)


def fmt(m):
    r = f" (responde a #{m['responde_a']})" if m.get("responde_a") else ""
    imagen = f"\n[imagen: {m['imagen']}]" if m.get("imagen") else ""
    # La vista previa del enlace: muchas veces es el único sitio del mensaje donde está la dirección
    w = m.get("web") or {}
    web = (f"\n[enlace: {w['url']}" + (f" · «{w['titulo']}»" if w.get("titulo") else "") +
           (f" · {' '.join(w['descripcion'].split())}" if w.get("descripcion") else "") + "]") if w.get("url") else ""
    texto = con_destinos(f"{(m.get('texto') or '').strip()}{web}")
    return f"#{m['id']} · {m['fecha'][11:16]} · tema «{m['tema_nombre']}» · {m.get('quien', m['autor'])}{r}\n{texto}{imagen}\n"


def biblioteca_digital(base):
    """Los documentos de la Biblioteca digital: fecha, título y enlace al mensaje (ADR 0031)."""
    try:
        docs = entradas(base)
    except OSError:
        return ""   # sin la lista, la redacción sigue: solo pierde estos enlaces
    # Sin ficha de texto, el nombre del archivo (los primeros documentos, de 2025, llegaron así)
    archivos = {}
    for linea in (base / "chatgpt" / "mensajes.jsonl").open():
        m = json.loads(linea)
        if str(m.get("tema")) == TEMA and m.get("archivo"):
            archivos[str(m["id"])] = "archivo «" + str(m["archivo"]).rsplit(".", 1)[0].replace("_", " ") + "»"
    lineas = [f"- {d['fecha'][:10]} · {d['titulo'] or archivos.get(str(d['id']), 'sin título')} · "
              f"https://t.me/{ALIAS}/{TEMA}/{d['id']}"
              for d in sorted(docs, key=lambda d: d["fecha"], reverse=True)]
    return ("\n## Documentos de la Biblioteca digital de ChatGPT-IA-edu\n\n"
            "No son noticia (tienen su sección). Si una pieza nombra uno de estos documentos, se enlaza "
            "también su mensaje (encargos/enlaces.md). Del más reciente al más antiguo.\n\n" + "\n".join(lineas) + "\n")


RESCATAR = pathlib.Path(__file__).resolve().parent.parent / "rescatar"


def rescatados(dia):
    """Lo que Juanjo ha pedido contar aunque sea de otro día (ADR 0114): {grupo: [(id, motivo)]}.

    rescatar/<dia>.json es una lista de {"mensaje": "grupo:id", "motivo": "…"}."""
    f = RESCATAR / f"{dia}.json"
    if not f.exists():
        return {}
    r = {}
    for e in json.loads(f.read_text()):
        g, i = e["mensaje"].split(":")
        if g not in NOMBRES:
            raise SystemExit(f"rescatar/{dia}.json: grupo desconocido «{g}»")
        r.setdefault(g, []).append((i, e.get("motivo", "")))
    return r


def main():
    base, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    msgs = cargar(base)
    vacio = False
    for dia in sys.argv[3:]:
        ant = (datetime.date.fromisoformat(dia) - datetime.timedelta(days=1)).isoformat()
        partes = [f"# Mensajes de los grupos · día {dia}\n"]
        total = 0
        rescate = rescatados(dia)
        for g, (nom, url) in NOMBRES.items():
            hoy = [m for m in msgs[g] if m["fecha"].startswith(dia)]
            prev = [m for m in msgs[g] if m["fecha"].startswith(ant)]
            total += len(hoy)
            if os.environ.get("RECUPERA") == "1":
                total += len(prev)
                partes.append(f"\n## Grupo {nom} ({url}) — clave {g}\n\n### RECUPERADO: día anterior ({ant}), "
                              f"{len(prev)} mensajes (su número salió con la reserva: es noticia como los de hoy)\n")
            else:
                partes.append(f"\n## Grupo {nom} ({url}) — clave {g}\n\n### Contexto: día anterior ({ant}), "
                              f"{len(prev)} mensajes (solo para entender hilos; no es noticia de hoy)\n")
            partes += [fmt(m) for m in prev]
            for i, motivo in rescate.get(g, []):
                orig = [m for m in msgs[g] if str(m["id"]) == i]
                if not orig:
                    print(f"{dia}: AVISO: no está el mensaje rescatado {g}:{i}", file=sys.stderr)
                    continue
                resp = [m for m in msgs[g] if str(m.get("responde_a")) == i]
                total += 1
                partes.append(f"\n### RESCATADO: mensaje del {orig[0]['fecha'][:10]} descartado por error "
                              f"(es noticia como los de hoy; ADR 0114)" + (f". {motivo}" if motivo else "") + "\n")
                partes += [fmt(m) for m in orig + resp]
            partes.append(f"\n### DÍA {dia}: {len(hoy)} mensajes\n")
            partes += [fmt(m) for m in hoy]
        partes.append(biblioteca_digital(base))
        (out / f"{dia}.md").write_text("\n".join(partes))
        print(f"{dia}: {total} mensajes del día")
        vacio = vacio or total == 0
    sys.exit(3 if vacio else 0)


if __name__ == "__main__":
    main()
