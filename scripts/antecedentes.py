#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lo ya contado, para el revisor de la redacción, y la comprobación de su repaso (ADR 0103).

    python3 scripts/antecedentes.py reunir FECHA
        Antes del revisor: para cada artículo y cada breve de ediciones-borrador/FECHA.json, lo publicado más
        parecido (por significado y por palabras, juntos), lo publicado con las mismas fuentes y los mensajes
        anteriores de los grupos que se le parecen; al final, el titular y la entradilla de todo lo publicado en
        los últimos DIAS_LISTA días.
        Lo deja en ediciones-borrador/FECHA-antecedentes.md.

    python3 scripts/antecedentes.py comprobar FECHA [SESIÓN…]
        Después del revisor: que ediciones-borrador/FECHA-veredictos.json da un veredicto a cada artículo y
        cada breve de ediciones/FECHA.json, que lo que dice que es continuación enlaza lo anterior y, si se le
        dan las sesiones del revisor (los --session-id de agente() en noche.sh), que abrió con WebFetch cada
        fuente y cada mensaje que quedan en la edición. Sale con 0 si está todo; si no, con 1, y deja lo que
        falta en ediciones-borrador/FECHA-falta.md, que lee el encargo 1-repaso-completar.

Lo parecido se ordena con dos buscadores juntos (fusión de puestos): el de palabras (scripts/buscar.py), que
acierta con nombres, productos y direcciones, y el de significados, el modelo que ya comparten los bots en el NAS
(servicio `bot-significado`, SIGNIFICADO_URL), que ve el mismo asunto dicho con otras palabras. Medido con 68
continuaciones publicadas, juntos ponen la anterior entre las seis primeras en 57 casos; solo palabras, en 53, y
solo significados, en 55 (ADR 0103). Ninguno basta: por eso el programa no decide nada; reúne, y el juicio es del
revisor, que tiene además la lista de titulares. Sin el servicio, solo palabras. Los vectores de lo publicado se
guardan en cache/significado-publicado.npz y cada noche solo se calculan los nuevos. Lo que sí se
comprueba sin IA es que el revisor ha juzgado cada cosa y ha abierto cada fuente: el 29-11-2026 se saltó la
mitad de su lista y nadie lo notó.
"""
import datetime
import glob
import hashlib
import json
import os
import pathlib
import re
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import buscar as B  # noqa: E402

RAIZ = B.RAIZ
DIAS_LISTA = 60          # los días de titulares y entradillas que lee el revisor
MAX_PARECIDAS = 8        # lo publicado más parecido, por artículo
SIGNIFICADO = os.environ.get("SIGNIFICADO_URL", "http://significado:8000")
VECTORES = RAIZ / "cache" / "significado-publicado.npz"
SONDA = "Diario de IA Educativa: lo que se habla en los grupos de docentes, explicado cada mañana."
MAX_MENSAJES = 5         # los mensajes anteriores de los grupos, por artículo
VEREDICTOS = ("nuevo", "continuación", "repetido")
ALIAS = {"chatgpt": "ChatGPTedu", "vce": "vceduca", "edumedia": "EduMediaIAG"}
URL = re.compile(r"https?://[^\s)\]>\"'«»]+")


def norma_url(u):
    """Una dirección comparable: sin esquema, sin «www.», sin fragmento, sin parámetros de seguimiento ni barra final."""
    u = u.strip().rstrip(".,;:")
    u = re.sub(r"#.*$", "", u)
    u = re.sub(r"^https?://", "", u, flags=re.I)
    host, _, resto = u.partition("/")
    host = host.lower().removeprefix("www.")
    resto = re.sub(r"[?&](utm_[a-z]+|fbclid|gclid)=[^&]*", "", resto).rstrip("?&/")
    return host + ("/" + resto if resto else "")


def norma_mensaje(u):
    """t.me/<alias>/<id>, con o sin ?embed: el mensaje, en minúsculas."""
    m = re.search(r"t\.me/(?:s/)?([A-Za-z0-9_]+)/(\d+)", u)
    return f"{m.group(1).lower()}/{m.group(2)}" if m else None


def urls_de(x):
    """Las direcciones web de un texto o de una pieza entera (cuerpo, fuentes, url del breve)."""
    if isinstance(x, str):
        return URL.findall(x)
    if isinstance(x, list):
        return [u for y in x for u in urls_de(y)]
    if isinstance(x, dict):
        return [u for k, y in x.items() if k not in ("comprobado", "repaso", "ilustracion", "ilustracion_alt")
                for u in urls_de(y)]
    return []


def texto_de(art):
    """Lo que dice un artículo o un breve, para buscar lo que se le parece."""
    if "texto" in art and "titular" not in art:
        return B.sin_marcas(art.get("texto", ""))
    cuerpo = art.get("cuerpo")
    primero = cuerpo[0] if isinstance(cuerpo, list) and cuerpo else (cuerpo or "")
    return B.sin_marcas("\n".join(x for x in (art.get("antetitulo"), art.get("titular"), art.get("entradilla"), primero)
                                  if isinstance(x, str)))


def mensajes_de(art):
    """Los mensajes de los grupos de un artículo o un breve, como alias/id."""
    m = art.get("mensaje")
    lista = m if isinstance(m, list) else [m] if m else []
    out = [f"{ALIAS[x['grupo']].lower()}/{x['id']}" for x in lista
           if isinstance(x, dict) and x.get("grupo") in ALIAS and str(x.get("id", "")).isdigit()]
    return out + [k for k in (norma_mensaje(u) for u in urls_de(art.get("cuerpo") or art.get("texto") or "")) if k]


def publicados(fecha):
    """Lo publicado antes de FECHA, con una clave para citarlo: pieza:… o breve:AAAA-MM-DD."""
    docs = [d for d in B.documentos() if d["fecha"] < fecha]
    for d in docs:
        if d["donde"] == "breve":
            d["clave"] = f"breve:{d['fecha']}"
        d["urls"] = {norma_url(u) for u in URL.findall(d["texto"]) if not norma_mensaje(u)}
    return docs


def vectores(ruta, textos):
    """Los vectores de unos textos, normalizados, pedidos al servicio de significado (ruta: /consulta o /pasajes)."""
    import numpy as np
    partes = []
    for i in range(0, len(textos), 16):
        pet = urllib.request.Request(SIGNIFICADO + ruta, json.dumps({"textos": textos[i:i + 16]}).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(pet, timeout=600) as r:
            partes.append(np.frombuffer(r.read(), dtype="<f4").reshape(-1, int(r.headers["X-Dim"])))
    V = np.vstack(partes)
    return V / np.linalg.norm(V, axis=1, keepdims=True)


def pasaje(d):
    """Lo que se compara de un documento publicado: antetítulo, titular, entradilla y el principio del cuerpo."""
    return d["texto"][:1000]


def vectores_publicado(docs):
    """Los vectores de lo publicado, con los ya calculados guardados por la huella de su texto. Junto a ellos va el
    de un texto fijo (la sonda): si el servicio ya no lo calcula igual, ha cambiado el modelo y se rehacen todos."""
    import numpy as np
    huellas = [hashlib.sha1(pasaje(d).encode()).hexdigest() for d in docs]
    sonda = vectores("/pasajes", [SONDA])[0]
    guardados = {}
    if VECTORES.exists():
        z = np.load(VECTORES)
        if "sonda" in z.files and z["sonda"].shape == sonda.shape and float(z["sonda"] @ sonda) > 0.999:
            guardados = dict(zip(z["huellas"].tolist(), z["V"]))
    nuevos = [i for i, h in enumerate(huellas) if h not in guardados]
    if nuevos:
        for i, v in zip(nuevos, vectores("/pasajes", [pasaje(docs[i]) for i in nuevos])):
            guardados[huellas[i]] = v
        VECTORES.parent.mkdir(exist_ok=True)
        np.savez(VECTORES, huellas=np.array(list(guardados)), V=np.array(list(guardados.values())), sonda=sonda)
    return np.array([guardados[h] for h in huellas]), len(nuevos)


def cercanas(docs, db, vocab, V, texto):
    """Lo publicado más parecido a un texto: los puestos de los dos buscadores, fundidos (RRF, k = 60)."""
    lx = B.orden_parecidas(db, vocab, len(docs), texto)
    puestos = {x: {"palabras": r + 1} for r, x in enumerate(lx)}
    if V is not None:
        q = vectores("/consulta", [texto])[0]
        for r, x in enumerate(sorted(range(len(docs)), key=lambda x: -float(V[x] @ q))):
            puestos.setdefault(x, {})["significado"] = r + 1
    nota = {x: sum(1 / (60 + p) for p in ps.values()) for x, ps in puestos.items()}
    return [(x, puestos[x]) for x in sorted(nota, key=lambda x: -nota[x])[:MAX_PARECIDAS]]


def reunir(fecha):
    borrador = json.loads((RAIZ / "ediciones-borrador" / f"{fecha}.json").read_text())
    docs = publicados(fecha)
    db, vocab = B.indice(docs)
    try:
        V, calculados = vectores_publicado(docs)
        aviso_sig = None
    except Exception as e:   # sin el servicio, solo palabras
        V, calculados, aviso_sig = None, 0, f"{type(e).__name__}: {e}"
    ayer = (datetime.date.fromisoformat(fecha) - datetime.timedelta(days=1)).isoformat()
    try:
        from buscar_mensajes import buscar_mensajes
    except Exception as e:   # sin el índice de los mensajes, lo demás sigue valiendo
        buscar_mensajes, fallo = None, e
    arts = [("Artículo", p.get("id", "?"), p.get("titular", ""), p) for p in borrador.get("piezas", [])]
    arts += [("Breve", str(i), B.sin_marcas(b.get("texto", ""))[:120], b) for i, b in enumerate(borrador.get("breves", []), 1)]
    out = [f"# Lo ya contado: antecedentes del borrador del {fecha}", "",
           "Lo ha reunido un programa. Lo más parecido sale de dos buscadores juntos: uno compara palabras (acierta con",
           "nombres, productos y fuentes) y otro, significados (ve el mismo asunto dicho con otras palabras). Ninguno es",
           "seguro: a veces lo anterior queda lejos en los dos, y por eso al final tienes el titular y la entradilla de",
           f"todo lo publicado en los últimos {DIAS_LISTA} días. Que algo salga aquí no quiere decir que esté repetido, ni",
           "que no salga, que sea nuevo.", ""]
    if aviso_sig:
        out += ["(Hoy el buscador de significados no ha respondido: lo más parecido sale solo por palabras.)", ""]
    for tipo, ident, titulo, art in arts:
        out += [f"## {tipo} {ident}: {titulo}", "", "### Lo publicado más parecido", ""]
        for x, ps in cercanas(docs, db, vocab, V, texto_de(art)):
            d = docs[x]
            donde = ", ".join(f"{k}: {v}.º" for k, v in sorted(ps.items()))
            resumen = d["titular"] + (f" — {d['entradilla']}" if d.get("entradilla") else "")
            out.append(f"- {d['clave']} · publicado el {B.publicada(d['fecha'])} · {d['seccion']} · {resumen} ({donde})")
        out.append("")
        mias = {norma_url(u) for u in urls_de(art) if not norma_mensaje(u)}
        iguales = [(d, sorted(mias & d["urls"])) for d in docs if mias & d["urls"]]
        out += ["### Lo publicado con las mismas fuentes", ""]
        out += [f"- {d['clave']} · publicado el {B.publicada(d['fecha'])} · {d['titular']} (comparte: {', '.join(u)})"
                for d, u in iguales[-8:]] or ["Ninguna de sus fuentes se ha usado antes."]
        out += ["", "### Mensajes anteriores de los grupos que se le parecen", ""]
        if buscar_mensajes:
            out += [buscar_mensajes(parecidas=texto_de(art), hasta=ayer, maximo=MAX_MENSAJES).strip(), ""]
        else:
            out += [f"(No se han podido buscar: {fallo}. Usa mcp__diario__buscar_mensajes.)", ""]
    desde = (datetime.date.fromisoformat(fecha) - datetime.timedelta(days=DIAS_LISTA)).isoformat()
    out += [f"## Todo lo publicado en los últimos {DIAS_LISTA} días", "",
            "Del más reciente al más antiguo: clave, día en que lo vio el lector, sección, titular y entradilla.", ""]
    for d in sorted((d for d in docs if d["fecha"] >= desde), key=lambda d: d["fecha"], reverse=True):
        resumen = d["titular"] + (f" — {d['entradilla']}" if d.get("entradilla") else "")
        out.append(f"- {d['clave']} · {B.publicada(d['fecha'])} · {d['seccion']} · {resumen}")
    destino = RAIZ / "ediciones-borrador" / f"{fecha}-antecedentes.md"
    destino.write_text("\n".join(out) + "\n")
    print(f"antecedentes: {len(arts)} artículos y breves, {sum(1 for d in docs if d['fecha'] >= desde)} "
          f"publicados en {DIAS_LISTA} días → {destino.relative_to(RAIZ)}; "
          + (f"sin significados ({aviso_sig})" if aviso_sig else f"significados: {calculados} vectores nuevos"))


def abiertas(sesiones):
    """Las direcciones que el revisor pidió con WebFetch en sus sesiones. None si no se encuentra ninguna."""
    base = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude") / "projects"
    urls, hallada = set(), False
    for s in sesiones:
        for f in glob.glob(str(base / "*" / f"{s}.jsonl")):
            hallada = True
            for linea in open(f, encoding="utf-8"):
                try:
                    d = json.loads(linea)
                except ValueError:
                    continue
                contenido = (d.get("message") or {}).get("content")
                for c in contenido if isinstance(contenido, list) else []:
                    if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "WebFetch":
                        urls.add(str((c.get("input") or {}).get("url", "")))
    return urls if hallada else None


def comprobar(fecha, sesiones):
    ed = json.loads((RAIZ / "ediciones" / f"{fecha}.json").read_text())
    falta = []
    if not ed.get("hay_edicion") or not ed.get("piezas"):
        print("comprobación del repaso: no hay número, nada que comprobar")
        return 0
    docs = publicados(fecha)
    claves = {d["clave"] for d in docs}
    ruta = RAIZ / "ediciones-borrador" / f"{fecha}-veredictos.json"
    try:
        ver = json.loads(ruta.read_text())
    except (OSError, ValueError):
        ver = None
        falta.append(f"No hay veredictos: escribe `ediciones-borrador/{fecha}-veredictos.json` como dice el encargo.")
    # Las piezas de reserva ya pasaron su repaso cuando se escribieron (ADR 0068)
    reserva = set(ed.get("titulares_reserva") or [])
    arts = [(f"el artículo «{p.get('id')}»", "piezas", p.get("id"), p) for p in ed["piezas"]
            if p.get("titular") not in reserva]
    arts += [(f"el breve {i}", "breves", str(i), b) for i, b in enumerate(ed.get("breves", []), 1)]
    if ver is not None:
        for nombre, lista, ident, art in arts:
            v = (ver.get(lista) or {}).get(ident) if isinstance(ver.get(lista), dict) else None
            if not isinstance(v, dict) or v.get("veredicto") not in VEREDICTOS:
                falta.append(f"Falta el veredicto {'d' + nombre if nombre.startswith('el ') else 'de ' + nombre} (nuevo, continuación o repetido).")
                continue
            if v["veredicto"] == "repetido":
                falta.append(f"{nombre.capitalize()} sigue en la edición y lo das por repetido: quítalo, o déjalo en "
                             "un breve que enlace la anterior si trae algo nuevo.")
                continue
            ks = v.get("claves") or []
            if v["veredicto"] == "continuación":
                malas = [k for k in ks if k not in claves]
                if not ks:
                    falta.append(f"{nombre.capitalize()} es continuación, pero no dices de qué: pon sus claves.")
                elif malas:
                    falta.append(f"{nombre.capitalize()}: estas claves no son de nada publicado: {', '.join(malas)}.")
                piezas = [k for k in ks if k.startswith("pieza:") and k in claves]
                texto = json.dumps([art.get("cuerpo"), art.get("texto"), art.get("entradilla")], ensure_ascii=False)
                if piezas and not any(f"({k})" in texto for k in piezas):
                    falta.append(f"{nombre.capitalize()} es continuación de {', '.join(piezas)}, pero no la enlaza: "
                                 "enlázala en el texto y di lo que ha cambiado.")
    vistas = abiertas(sesiones) if sesiones else None
    if vistas is None:
        print("comprobación del repaso: sin la sesión del revisor no se comprueba qué fuentes abrió")
    else:
        hechas = {norma_url(u) for u in vistas}
        msj = {norma_mensaje(u) for u in vistas} - {None}
        for nombre, _, _, art in arts:
            sin = sorted({u for u in urls_de(art) if not norma_mensaje(u) and norma_url(u) not in hechas})
            if sin:
                falta.append(f"En {nombre} no has abierto con WebFetch: " + ", ".join(sin) + ".")
            sinm = sorted({m for m in mensajes_de(art) if m not in msj})
            if sinm:
                falta.append(f"En {nombre} no has comprobado el mensaje: " +
                             ", ".join(f"https://t.me/{m}?embed=1&mode=tme" for m in sinm) + ".")
    destino = RAIZ / "ediciones-borrador" / f"{fecha}-falta.md"
    if not falta:
        destino.unlink(missing_ok=True)
        print(f"comprobación del repaso: completo ({len(arts)} artículos y breves)")
        return 0
    destino.write_text(f"# Lo que falta del repaso del {fecha}\n\n" + "\n".join(f"- {x}" for x in falta) + "\n")
    print(f"comprobación del repaso: {'falta 1 cosa' if len(falta) == 1 else f'faltan {len(falta)} cosas'} → {destino.relative_to(RAIZ)}")
    for x in falta:
        print(f"  - {x}")
    return 1


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("reunir", "comprobar"):
        sys.exit(__doc__)
    orden, fecha = sys.argv[1], sys.argv[2]
    if orden == "reunir":
        reunir(fecha)
    else:
        sys.exit(comprobar(fecha, sys.argv[3:]))


if __name__ == "__main__":
    main()
