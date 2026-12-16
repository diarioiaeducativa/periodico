#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Prepara la entrada del documentalista para los recursos del Repositorio de VCE (ADR 0008).

    repositorio.py <carpeta de datos del bot> <carpeta de salida> <AAAA-MM-DD> [url ...]

El Repositorio de recursos de Vibe Coding Educativo es una hoja de cálculo publicada en CSV, la
misma que lee su web. Cada recurso que entra desde DESDE va a una cola; sale de ella cuando el
diario ya lo ha contado (en una pieza del redactor o en un artículo del repositorio) o cuando se
descarta. Cada noche decide qué toca, sin IA:

- viernes (el número del sábado): todo lo que queda en la cola, en una sola pieza («semana»), con
  la lista de lo que entró en la semana y ya tuvo su artículo, para que la pieza resuma la semana
  entera sin repetirlo;
- cualquier otro día con algo en la cola: hasta MAX_DIA recursos, por turnos de autor y el más
  antiguo primero, nunca dos de la misma persona («dia»; hasta el 13-11-2026, solo los días con
  menos de UMBRAL piezas);
- un día flojo con la cola vacía: tres candidatos del fondo del repositorio, para que el
  documentalista elija uno («fondo»).

De cada recurso abre la página en un Chromium sin pantalla, guarda una captura en
repositorio/capturas/ y el texto que se ve. Escribe <salida>/<fecha>.md (para el agente) y
<salida>/<fecha>.json. Con urls, prepara esos recursos sin mirar la cola. La variable
REPOSITORIO_MODO (dia, semana o fondo) fuerza el modo, para probar.
Sale con 0 si hay algo que escribir y con 3 si no.
"""
import csv
import datetime
import io
import json
import os
import pathlib
import random
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from personas import Etiquetas   # noqa: E402  quién escribe, sin confundir nombres iguales (ADR 0066)

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CSV = ("https://docs.google.com/spreadsheets/d/e/2PACX-1vSj_hltRI4Q0QolINWJVcKxCMMjfpdiCkKzSdgp9d8RlGTdU"
       "U1UIKvaj-TBSkq0JQGneDhfUkSQuFzy/pub?output=csv")
WEB = "https://vibe-coding-educativo.github.io/app_edu/"
DESDE = "2026-10-27"      # el día que el bot empezó a dar las altas: lo anterior es el fondo
UMBRAL = 4                # un número con menos piezas que estas es un día flojo (3 hasta el 04-11-2026)
MAX_DIA = 2               # recursos de la cola que se cuentan como mucho cada día (desde el 13-11-2026, también los días llenos)
CANDIDATOS_FONDO = 3
VIERNES = 5
# Lo que no se puede ver sin cuenta ni es una web: no va al fondo
NO_FONDO = ("chatgpt.com/g/", "chat.openai.com/g/", "gemini.google.com", "claude.ai", "g.co/gemini")
COLUMNAS = {"alta": "marca temporal", "autor": "tu nombre", "titulo": "título de la aplicación",
            "url": "enlace (url)", "descripcion": "descripción breve", "plataforma": "plataforma de creación",
            "tipo": "tipo de recurso", "niveles": "nivel o niveles", "areas": "área o áreas",
            "claves": "palabras clave", "licencia": "licencia de uso", "idiomas": "idiomas de la aplicación"}
ANCHO, ALTO = 1280, 800   # la captura, a la medida de una pantalla de portátil


def norm(u):
    """La misma dirección escrita de formas distintas cuenta como una sola."""
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    u = re.sub(r"[?#].*$", "", u)
    return re.sub(r"/(index\.html?)?$", "", u)


def enlace_ficha(url):
    """La vista de solo esa ficha en la web del repositorio, como la enlaza el bot (catalogo.enlace_catalogo)."""
    if not url.strip() or "," in url:
        return WEB
    return WEB + "?ids=" + urllib.parse.quote(url.strip(), safe=":/")


def fecha_alta(texto):
    """«3/11/2026 14:10:23» → «2026-11-03»."""
    m = re.match(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})", texto or "")
    return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}" if m else ""


def destino(url):
    """Adónde lleva de verdad un enlace: algunas fichas usan un acortador (ja.cat) y el diario
    enlaza la dirección final. Si no responde, la misma."""
    try:
        pet = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (diario-ia-educativa)"})
        with urllib.request.urlopen(pet, timeout=15) as r:
            return r.geturl()
    except Exception:
        return url


def ya_contado(r, hechos):
    if norm(r["url"]) in hechos:
        return True
    r.setdefault("destino", destino(r["url"]))
    return norm(r["destino"]) in hechos


def hoja():
    with urllib.request.urlopen(urllib.request.Request(CSV, headers={"User-Agent": "diario-ia-educativa"}), timeout=60) as r:
        filas = list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))
    if not filas:
        return []
    cab = {k: next((c for c in filas[0] if c.strip().lower().startswith(v)), None) for k, v in COLUMNAS.items()}
    recursos = {}
    for f in filas:   # como la web: si un enlace se repite, vale la última fila
        r = {k: (f.get(c) or "").strip() if c else "" for k, c in cab.items()}
        if not r["url"] or not r["titulo"]:
            continue
        r["alta"] = fecha_alta(r["alta"])
        recursos[norm(r["url"])] = r
    return list(recursos.values())


def contados():
    """Lo que el diario ya ha contado o ha descartado, por dirección normalizada."""
    hechos = set()
    for f in sorted((RAIZ / "ediciones").glob("*.json")):
        d = json.loads(f.read_text())
        textos = [json.dumps(p, ensure_ascii=False) for p in d.get("piezas", [])] + \
                 [json.dumps(b, ensure_ascii=False) for b in d.get("breves", [])]
        for t in textos:
            hechos.update(norm(u) for u in re.findall(r"https?://[^\s\"')\]]+", t))
    # También lo que espera en la reserva (ADR 0021): ni sale otra vez del fondo ni se repite
    for f in sorted((RAIZ / "repositorio").glob("*.json")) + sorted((RAIZ / "reserva").rglob("repositorio.json")):
        d = json.loads(f.read_text())
        for p in d.get("piezas", []):
            hechos.update(norm(x.get("url")) for x in p.get("recursos", []))
        for x in d.get("descartado", []):
            if isinstance(x, dict) and x.get("url"):
                hechos.add(norm(x["url"]))
    hechos.discard("")
    return hechos


def donde_contados():
    """Por dirección normalizada, dónde lo contó el diario: el artículo del repositorio antes que una
    noticia del redactor, y entre noticias, la primera. {"fecha", "id"} o {"fecha", "breve": n}."""
    sitio = {}
    for f in sorted((RAIZ / "ediciones").glob("*.json")):
        d = json.loads(f.read_text())
        if not (d.get("hay_edicion") and d.get("piezas")):
            continue
        for p in d["piezas"]:
            for u in re.findall(r"https?://[^\s\"')\]]+", json.dumps(p, ensure_ascii=False)):
                sitio.setdefault(norm(u), {"fecha": f.stem, "id": p["id"]})
        for i, b in enumerate(d.get("breves", []), 1):
            for u in re.findall(r"https?://[^\s\"')\]]+", json.dumps(b, ensure_ascii=False)):
                sitio.setdefault(norm(u), {"fecha": f.stem, "breve": i})
    for f in sorted((RAIZ / "repositorio").glob("*.json")):
        for p in json.loads(f.read_text()).get("piezas", []):
            for x in p.get("recursos", []):
                sitio[norm(x.get("url"))] = {"fecha": f.stem, "id": p["id"]}
    sitio.pop("", None)
    return sitio


def inicio_semana(fecha):
    """La semana del repositorio va del día siguiente al de la anterior hasta fecha (de sábado a
    viernes); la primera, desde DESDE."""
    previas = [f.stem for f in (RAIZ / "repositorio").glob("*.json") if f.stem < fecha and
               any(p.get("repositorio") == "semana" for p in json.loads(f.read_text()).get("piezas", []))]
    if not previas:
        return DESDE
    return (datetime.date.fromisoformat(max(previas)) + datetime.timedelta(days=1)).isoformat()


def contados_semana(fecha, todos, hechos):
    """Lo que entró en el repositorio esta semana y el diario ya contó: la pieza del sábado lo lista
    con el enlace a su artículo, sin volver a describirlo. Lo descartado no sale."""
    desde, sitio, ya = inicio_semana(fecha), donde_contados(), []
    for r in sorted(todos, key=lambda r: r["alta"]):
        if not (r["alta"] and desde <= r["alta"] <= fecha and ya_contado(r, hechos)):
            continue
        donde = sitio.get(norm(r["url"])) or sitio.get(norm(r.get("destino") or ""))
        if donde:
            ya.append(dict(donde, titulo=r["titulo"], autoria=r["autor"], url=r["url"]))
    return ya


def turnos():
    """Por autor, la fecha de su último recurso con artículo: quien lleva más tiempo sin salir va
    antes, para que nadie acapare el espacio (Juanjo, 04-11-2026: tratado como cualquiera)."""
    ultimo = {}
    for f in sorted((RAIZ / "repositorio").glob("*.json")):
        d = json.loads(f.read_text())
        fecha = d.get("fecha") or f.stem
        for p in d.get("piezas", []):
            for x in p.get("recursos", []):
                a = (x.get("autoria") or "").strip().lower()
                if a:
                    ultimo[a] = max(ultimo.get(a, ""), fecha)
    return ultimo


def piezas_del_dia(fecha):
    n = 0
    f = RAIZ / "ediciones" / f"{fecha}.json"
    if f.exists():
        d = json.loads(f.read_text())
        n += len(d.get("piezas", [])) if d.get("hay_edicion") else 0
    b = RAIZ / "biblioteca" / f"{fecha}.json"
    if b.exists():
        n += len(json.loads(b.read_text()).get("piezas", []))
    return n


def con_aviso(base):
    """Los recursos con un aviso pendiente de la revisión del repositorio (bot, ADR 0013): no van al fondo."""
    try:
        avisos = json.loads((base / "avisos.json").read_text())
    except (OSError, ValueError):
        return set()
    pendientes = {u: a for u, a in avisos.items() if (a or {}).get("estado") != "resuelto"}
    # Por enlace y por título: si el autor cambió el enlace sin dar el aviso por resuelto, sigue pendiente
    return {norm(u) for u in pendientes} | {"titulo:" + (a.get("titulo") or "").strip().lower() for a in pendientes.values()}


def ficha_corta(titulo):
    s = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode().lower()
    return "-".join(re.findall(r"[a-z0-9]+", s))[:40].strip("-") or "recurso"


def capturar(recursos, fecha):
    """Abre cada recurso como lo vería quien llega desde el diario y guarda captura y texto visible."""
    # La captura espera a que carguen todas las tipografías; si una no llega nunca (FoQo, 03-11-2026),
    # se queda colgada. Con esto no espera: sale con la letra de repuesto.
    os.environ.setdefault("PW_TEST_SCREENSHOT_NO_FONTS_READY", "1")
    from playwright.sync_api import sync_playwright
    carpeta = RAIZ / "repositorio" / "capturas"
    carpeta.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        ctx = nav.new_context(viewport={"width": ANCHO, "height": ALTO}, color_scheme="light", locale="es-ES")
        try:
            for r in recursos:
                r["captura"] = f"{fecha}-{r['id']}.jpg"
                pag = ctx.new_page()
                try:
                    resp = pag.goto(r["url"], wait_until="domcontentloaded", timeout=30000)
                    try:   # hay páginas con algún recurso que no acaba de cargar nunca: se espera un rato, no más
                        pag.wait_for_load_state("load", timeout=12000)
                    except Exception:
                        pass
                    pag.wait_for_timeout(2500)   # lo que se dibuja después de cargar
                    r["estado_http"] = resp.status if resp else None
                    r["direccion_final"] = pag.url
                    r["titulo_pagina"] = pag.title()
                    r["texto_visible"] = re.sub(r"\n{3,}", "\n\n", pag.inner_text("body"))[:6000]
                    r["pide_contrasena"] = pag.locator("input[type=password]").count() > 0
                    r["enlaces"] = pag.eval_on_selector_all(
                        "a[href]", "as => [...new Set(as.map(a => a.href).filter(h => /github|gitlab|licen|creativecommons|LICENSE/i.test(h)))].slice(0, 15)")
                    pag.screenshot(path=str(carpeta / r["captura"]), type="jpeg", quality=72)
                    r["abre"] = bool(resp and resp.status < 400)
                except Exception as ex:   # no abre, tarda demasiado o el navegador falla en esa página
                    r["abre"], r["error"] = False, str(ex).splitlines()[0][:200]
                    (carpeta / r["captura"]).unlink(missing_ok=True)
                    r["captura"] = ""
                finally:
                    pag.close()
        finally:
            nav.close()
    return recursos


GRUPOS_TG = {"vce": "Vibe Coding Educativo", "chatgpt": "ChatGPT-IA-edu", "edumedia": "EduMedia-IAG"}


def presentaciones(base, recursos):
    """Los mensajes de los grupos que comparten cada recurso (por su enlace, en el texto o en la vista
    previa): casi siempre, la presentación de su autor, que dice lo que la página no enseña de entrada
    (otro idioma, otra versión). Los más antiguos primero, como mucho dos por recurso."""
    claves = {}
    for r in recursos:
        for u in (r["url"], r.get("destino"), r.get("direccion_final")):
            if u and norm(u):
                claves.setdefault(norm(u), r["id"])
    hallados, todos = {}, []
    for g, nombre in GRUPOS_TG.items():
        try:
            lineas = (base / g / "mensajes.jsonl").read_text().splitlines()
        except OSError:
            continue
        for linea in lineas:
            try:
                m = json.loads(linea)
            except ValueError:
                continue
            todos.append(m)
            urls = re.findall(r"https?://[^\s)\]>»\"']+", m.get("texto") or "") + [(m.get("web") or {}).get("url") or ""]
            for u in {norm(u.rstrip(".,;:")) for u in urls if u}:
                if u in claves:
                    hallados.setdefault(claves[u], []).append(dict(m, grupo_nombre=nombre))
    etiqueta = Etiquetas(todos)
    for ms in hallados.values():
        for m in ms:
            m["quien"] = etiqueta(m)
    for rid, ms in hallados.items():
        hallados[rid] = sorted({m["enlace"]: m for m in ms}.values(), key=lambda m: m["fecha"])[:2]
    return hallados


def preparar(r, usados):
    base = ficha_corta(r["titulo"])
    rid, n = base, 2
    while rid in usados:
        rid, n = f"{base}-{n}", n + 1
    usados.add(rid)
    es_codigo = bool(re.match(r"https?://(www\.)?(github|gitlab)\.com/", r["url"], re.I))
    return dict(r, id=rid, ficha=enlace_ficha(r["url"]), es_codigo=es_codigo)


def elegir(fecha, base, pedidos):
    """Devuelve el modo, los recursos que hay que contar y, el viernes, lo ya contado en la semana."""
    todos = hoja()
    hechos = contados()
    if pedidos:
        p = {norm(u) for u in pedidos}
        return "dia", [r for r in todos if norm(r["url"]) in p], []
    cola = sorted((r for r in todos if r["alta"] and DESDE <= r["alta"] <= fecha and not ya_contado(r, hechos)),
                  key=lambda r: r["alta"])
    flojo = piezas_del_dia(fecha) < UMBRAL
    viernes = datetime.date.fromisoformat(fecha).isoweekday() == VIERNES
    ya = contados_semana(fecha, todos, hechos) if viernes or os.environ.get("REPOSITORIO_MODO") == "semana" else []
    # La pieza del sábado sale solo si presenta algún recurso: si todo lo de la semana ya tuvo su artículo, no
    # hay nada que leer de verdad (Juanjo, 05-12-2026, ADR 0008)
    modo = os.environ.get("REPOSITORIO_MODO") or (
        "semana" if viernes and cola else
        "dia" if cola else "fondo" if flojo else "")
    print(f"repositorio: {len(cola)} en la cola, {piezas_del_dia(fecha)} pieza(s) en el número, modo {modo or 'ninguno'}")
    if modo == "semana":
        return modo, cola, ya
    if modo == "dia":
        hueco = MAX_DIA   # cada día, los que se pueda hasta MAX_DIA, para que la cola vaya al día (ADR 0008)
        elegidos, autores = [], set()
        turno = turnos()   # por turnos de autor y, dentro, por antigüedad
        for r in sorted(cola, key=lambda r: (turno.get(r["autor"].strip().lower(), ""), r["alta"])):
            if r["autor"].lower() not in autores:
                elegidos.append(r)
                autores.add(r["autor"].lower())
            if len(elegidos) == hueco:
                break
        return modo, elegidos, []
    if modo == "fondo":
        avisos = con_aviso(base)
        fondo = [r for r in todos if r["alta"] and r["alta"] < DESDE and norm(r["url"]) not in hechos
                 and norm(r["url"]) not in avisos and "titulo:" + r["titulo"].strip().lower() not in avisos and r["licencia"] and not any(x in r["url"].lower() for x in NO_FONDO)]
        random.Random(fecha).shuffle(fondo)   # el mismo día da siempre los mismos candidatos
        turno = turnos()   # y, entre ellos, primero los autores que llevan más tiempo sin salir
        fondo.sort(key=lambda r: turno.get(r["autor"].strip().lower(), ""))
        # La dirección final cuenta también: hay fichas con acortador (ja.cat) y avisos guardados con la final
        buenos = [r for r in fondo[:CANDIDATOS_FONDO * 4] if not ya_contado(r, hechos) and norm(r["destino"]) not in avisos]
        return modo, buenos[:CANDIDATOS_FONDO * 2], []   # el doble, por si alguno no abre
    return "", [], []


def main():
    base, out, fecha = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
    modo, elegidos, ya = elegir(fecha, base, sys.argv[4:])
    if not elegidos and not ya:
        sys.exit(3)
    usados = set()
    recursos = capturar([preparar(r, usados) for r in elegidos], fecha) if elegidos else []
    abren = [r for r in recursos if r["abre"]]
    no_abren = [r for r in recursos if not r["abre"]]
    for r in no_abren:
        print(f"repositorio: no abre {r['url']} ({r.get('error') or r.get('estado_http')})")
    if modo == "fondo":
        abren = abren[:CANDIDATOS_FONDO]
    # El sábado, lo que sigue sin abrir sale de la cola: se descarta con su motivo
    descartes = [{"url": r["url"], "motivo": f"no abre: {r.get('error') or r.get('estado_http')}"} for r in no_abren] if modo == "semana" else []
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{fecha}.json").write_text(json.dumps({"fecha": fecha, "modo": modo, "recursos": abren, "descartes": descartes,
                                                   "ya_contados": ya}, ensure_ascii=False, indent=1))
    if not abren:
        print("repositorio: ninguno de los elegidos abre")
        sys.exit(3)
    grupos = presentaciones(base, abren)
    rotulo = {"dia": "Nuevo en el repositorio", "semana": "La semana del repositorio", "fondo": "Del fondo del repositorio"}[modo]
    que = {"dia": f"{len(abren)} recurso(s) de la cola: un artículo por cada uno.",
           "semana": (f"los {len(abren)} recursos que quedan en la cola: una sola pieza con todos." if len(abren) > 1 else
                      "el único recurso que queda en la cola: una sola pieza, la de la semana.")
                     if ya else
                     f"los {len(abren)} recursos que quedan en la cola: una sola pieza con todos." if len(abren) > 1 else
                     "el único recurso que queda en la cola: un artículo, como un día flojo.",
           "fondo": f"{len(abren)} candidatos del fondo del repositorio: elige uno y escribe su artículo."}[modo]
    partes = [f"# Repositorio de recursos de Vibe Coding Educativo · para el número con fecha {fecha}\n",
              f"- Modo: **{'dia' if modo == 'semana' and len(abren) == 1 and not ya else modo}** — {que}",
              f"- Antetítulo de la pieza: «{rotulo}»",
              f"- Web del repositorio: {WEB}\n"]
    if ya:
        partes.append(f"## Ya contados esta semana ({len(ya)})\n\n"
                      f"Esta semana (desde el {inicio_semana(fecha)}) han entrado en el repositorio {len(ya) + len(abren)} recursos: "
                      f"{len(abren)} se presentan en esta pieza y {len(ya)} ya tuvieron su artículo en el diario. Estos "
                      f"{len(ya)} no se describen otra vez: el programa añade al final de la pieza su lista, con el enlace a su "
                      "artículo. La entradilla da el total de la semana y cuántos se presentan aquí.\n")
        partes += [f"- «{x['titulo']}», de {x['autoria']} (artículo del {x['fecha']})" for x in ya]
        partes.append("")
    for r in abren:
        partes.append(f"\n## Recurso «{r['titulo']}» (id `{r['id']}`)\n")
        for etiqueta, clave in (("Autoría (tal como figura en la ficha)", "autor"), ("Enlace", "url"), ("Ficha en el repositorio", "ficha"),
                                ("Entró en el repositorio", "alta"), ("Licencia declarada", "licencia"), ("Tipo", "tipo"),
                                ("Niveles", "niveles"), ("Áreas", "areas"), ("Idiomas", "idiomas"), ("Plataforma de creación", "plataforma"),
                                ("Palabras clave", "claves")):
            if r.get(clave):
                partes.append(f"- {etiqueta}: {r[clave]}")
        partes.append(f"- Captura de la página al abrirla (mírala con Read): repositorio/capturas/{r['captura']} "
                      f"(en el campo `captura`, solo el nombre: «{r['captura']}»)")
        if r["es_codigo"]:
            partes.append("- El enlace es un repositorio de código, no la web que usará el lector: la captura muestra GitHub. "
                          "Busca si tiene una web pública (GitHub Pages) y, si no, di que se descarga desde su repositorio. "
                          "Deja `captura` vacío.")
        if r.get("pide_contrasena"):
            partes.append("- La página pide una contraseña: comprueba si se puede usar sin cuenta.")
        if r.get("enlaces"):
            partes.append("- Enlaces de la página a código o licencia: " + ", ".join(r["enlaces"]))
        partes.append(f"\n### Descripción de la ficha\n\n{r['descripcion']}\n")
        partes.append(f"### Texto que se ve al abrir la página (título: «{r.get('titulo_pagina', '')}»)\n\n{r.get('texto_visible', '')}\n")
        for m in grupos.get(r["id"], []):
            partes.append(f"### Mensaje que lo compartió en {m['grupo_nombre']} ({m['fecha'][:10]}, {m.get('quien', m['autor'])}; {m['enlace']})\n\n"
                          f"{(m.get('texto') or '').strip()[:4000]}\n")
    # Lo ya publicado más parecido a cada recurso, para enlazarlo (ADR 0106): sus agentes casi nunca buscaban
    from antecedentes import seccion_parecidas
    partes += seccion_parecidas([(f"Recurso «{r['titulo']}»", f"{r['titulo']}\n{r.get('autor') or ''}\n{r['descripcion'][:800]}")
                                 for r in abren], fecha)
    (out / f"{fecha}.md").write_text("\n".join(partes) + "\n")
    print(f"repositorio: {len(abren)} recurso(s) para el {fecha}, modo {modo} ({', '.join(r['id'] for r in abren)})")


def reponer(fecha, carpeta):
    """Devuelve a cada recurso la captura de su entrada si un agente la ha dejado vacía sin motivo: el artículo
    enlaza a la misma web que se capturó (Gestor de proyectos, 03-12-2026, y Diario de sesiones, 15-12-2026, que
    salían sin imagen). Se llama tras el documentalista y tras el revisor, antes de borrar lo que no se usa."""
    f = RAIZ / carpeta / f"{fecha}.json"
    ent = RAIZ / "repositorio-entrada" / f"{fecha}.json"
    if not f.exists() or not ent.exists():
        return
    d = json.loads(f.read_text())
    antes = {r["id"]: r for r in json.loads(ent.read_text()).get("recursos", [])}
    hechos = []
    for r in (r for p in d.get("piezas", []) for r in p.get("recursos", [])):
        a = antes.get(r.get("id")) or {}
        if (r.get("captura") or not a.get("captura") or a.get("es_codigo")
                or norm(r.get("url")) not in (norm(a.get("url")), norm(a.get("direccion_final")))
                or not (RAIZ / "repositorio" / "capturas" / a["captura"]).exists()):
            continue
        r["captura"] = a["captura"]
        r["captura_alt"] = r.get("captura_alt") or f"Página de inicio de «{r.get('titulo') or a.get('titulo')}»."
        hechos.append(r["captura"])
    if hechos:
        f.write_text(json.dumps(d, ensure_ascii=False, indent=1))
        print(f"repositorio: captura repuesta, que el agente había dejado vacía ({', '.join(hechos)})")


def recapturar(fecha):
    """Cuando el enlace de la ficha es un repositorio de código, el documentalista busca la web que usará el
    lector y deja `captura` vacío. Aquí se captura esa web, para que el artículo no se quede sin imagen
    (Forxa, 28-11-2026); `captura_alt` lo escribe después el revisor, que la mira."""
    reponer(fecha, "repositorio-borrador")
    bor = RAIZ / "repositorio-borrador" / f"{fecha}.json"
    ent = RAIZ / "repositorio-entrada" / f"{fecha}.json"
    if not bor.exists() or not ent.exists():
        return
    d = json.loads(bor.read_text())
    antes = {r["id"]: r["url"] for r in json.loads(ent.read_text()).get("recursos", [])}
    nuevos = [r for p in d.get("piezas", []) for r in p.get("recursos", [])
              if not r.get("captura") and r.get("id") in antes and r.get("url") and norm(r["url"]) != norm(antes[r["id"]])
              and not re.match(r"https?://(www\.)?(github|gitlab)\.com/", r["url"], re.I)]
    if not nuevos:
        return
    hechos = capturar([{"id": r["id"], "url": r["url"]} for r in nuevos], fecha)
    for r, h in zip(nuevos, hechos):
        if h.get("abre") and h.get("captura"):
            r["captura"], r["captura_alt"] = h["captura"], ""
            print(f"repositorio: captura de la web que da el artículo, {r['url']} ({h['captura']})")
        else:
            print(f"repositorio: la web que da el artículo no se pudo capturar, {r['url']} ({h.get('error') or h.get('estado_http')})")
    bor.write_text(json.dumps(d, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--recapturar"]:
        recapturar(sys.argv[2])
    elif sys.argv[1:2] == ["--reponer"]:
        reponer(sys.argv[2], "repositorio")
    else:
        main()
