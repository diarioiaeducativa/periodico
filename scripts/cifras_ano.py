#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Las cifras del año de los grupos, calculadas por programa, sin IA: para los balances de fin de año y el número
especial del 31 de diciembre (ADR 0108).

    python3 scripts/cifras_ano.py 2026                       hasta hoy
    python3 scripts/cifras_ano.py 2026 --hasta 2026-12-12    hasta ese día (el sábado de un balance)
    python3 scripts/cifras_ano.py balance 2026-12-12          el grupo del balance de ese sábado, o nada (sale con 1)
    python3 scripts/cifras_ano.py material 2026-12-12         el material del balance para los agentes, en semanas/
    python3 scripts/cifras_ano.py especial 2026-12-30         el año del número especial que se prepara esa noche, o nada (sale con 1)
    python3 scripts/cifras_ano.py material-especial 2026-12-30  el material del especial (semanas/) y sus cifras fijas (especiales/)
    python3 scripts/cifras_ano.py comprobar-meses 2026-12-30    los doce meses del reportaje especial, contra su enlace (sale con 1 si fallan)

Deja en `cifras/AÑO/` un JSON y un Markdown por grupo (`chatgpt`, `vce`, `edumedia`) y los de los tres juntos
(`conjunto`). El Markdown es lo que lee el agente que escribe: cada cifra, con lo que mide y hasta qué día.
`material` junta en `semanas/FECHA.md` (donde el reportaje busca su material) las cifras del grupo y un mapa del año:
las conversaciones que reunieron a más personas, mes a mes, con su enlace. Lo demás lo busca el agente en el
historial con los buscadores del diario. `material-especial` hace lo mismo para el número especial del 31 de diciembre
(ADR 0116): lo de los tres juntos, lo esencial de cada grupo y los tres balances, y deja en `especiales/AÑO.json` las
cifras que pinta su portada, fijas desde esa noche (esas sí van a git).

Lee los mensajes que guarda el Bot de IA Educativa (`$DATOS_BOT`, por omisión /bot-datos). Los miembros no están
ahí: salen del recuento que hace `scripts/miembros_grupos.py` con la cuenta de Juanjo (`cifras/AÑO/miembros.json`,
solo totales); si no está, las cifras salen sin miembros.

Lo que no hace, a propósito: ninguna clasificación de personas (quién escribe más). Las personas se cuentan por su
número de cuenta, no por el nombre que enseñan, y sin los bots.
"""
import argparse
import collections
import datetime
import json
import os
import pathlib
import re
import sys
import urllib.parse

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DATOS = pathlib.Path(os.environ.get("DATOS_BOT", "/bot-datos"))
GRUPOS = {"chatgpt": "ChatGPT-IA-edu", "vce": "Vibe Coding Educativo", "edumedia": "EduMedia-IAG"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
# Los balances del año, uno por grupo, en lugar del reportaje del domingo (Juanjo, 21-11-2026): la fecha es la del
# sábado en que se escribe, como la de cualquier reportaje. El orden lo eligió él: el grupo más grande, el último.
BALANCES = {"2026-12-12": "edumedia", "2026-12-19": "vce", "2026-12-26": "chatgpt"}
# El número especial de fin de año (ADR 0116): la fecha es la de la noche en que se prepara, la víspera del 31.
ESPECIALES = {"2026-12-30": "2026"}
ALIAS = {"chatgpt": "ChatGPTedu", "vce": "vceduca", "edumedia": "EduMediaIAG"}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
URL = re.compile(r"https?://[^\s<>()\"'«»]+")
# Dominios que no son una herramienta o una web que se recomienda: Telegram, acortadores y lo del propio diario.
DOMINIOS_FUERA = {"t.me", "telegram.me", "telegram.org", "bit.ly", "ja.cat", "tinyurl.com", "goo.gl",
                  "diarioiaeducativa.github.io", "chatgpt-ia-edu.github.io", "vceduca.github.io"}


def es_bot(m):
    return (m.get("usuario") or "").lower().endswith("bot") or not m.get("autor_id") or m["autor_id"] <= 0


def dominio(url):
    try:
        d = urllib.parse.urlsplit(url).hostname or ""
    except ValueError:
        return ""
    d = d.lower().removeprefix("www.").removeprefix("m.")
    return d


def cargar(grupo):
    f = DATOS / grupo / "mensajes.jsonl"
    ms = [json.loads(linea) for linea in f.open(encoding="utf-8") if linea.strip()]
    t = DATOS / grupo / "temas.json"
    temas = json.loads(t.read_text(encoding="utf-8")) if t.exists() else {}
    return ms, temas


def dentro(m, desde, hasta):
    return desde <= m["fecha"][:10] <= hasta


def cifras_grupo(grupo, ano, hasta):
    ms, temas = cargar(grupo)
    desde = f"{ano}-01-01"
    ano_m = [m for m in ms if dentro(m, desde, hasta)]
    personas_m = [m for m in ano_m if not es_bot(m)]
    # El mismo tramo del año anterior, para comparar (si el grupo ya existía).
    hasta_ant = f"{int(ano) - 1}{hasta[4:]}"
    ant = [m for m in ms if dentro(m, f"{int(ano) - 1}-01-01", hasta_ant) and not es_bot(m)]
    primero = min(m["fecha"][:10] for m in ms)

    por_mes = collections.Counter(int(m["fecha"][5:7]) for m in personas_m)
    por_dia = collections.Counter(datetime.date.fromisoformat(m["fecha"][:10]).weekday() for m in personas_m)
    por_hora = collections.Counter(int(m["fecha"][11:13]) for m in personas_m)
    por_fecha = collections.Counter(m["fecha"][:10] for m in personas_m)

    autores = {m["autor_id"] for m in personas_m}
    antes = {m["autor_id"] for m in ms if m["fecha"][:10] < desde and not es_bot(m)}
    autores_ant = {m["autor_id"] for m in ant}

    # Conversaciones: cada mensaje sube por las respuestas hasta el primero, que da nombre a la conversación.
    por_id = {m["id"]: m for m in ms}

    def raiz(m):
        vistos = set()
        while m.get("responde_a") in por_id and m["id"] not in vistos:
            vistos.add(m["id"])
            m = por_id[m["responde_a"]]
        return m

    conv = collections.defaultdict(lambda: {"respuestas": 0, "personas": set()})
    for m in personas_m:
        r = raiz(m)
        c = conv[r["id"]]
        c["personas"].add(m["autor_id"])
        if m["id"] != r["id"]:
            c["respuestas"] += 1

    def ficha(rid):
        r = por_id[rid]
        texto = " ".join((r.get("texto") or (r.get("web") or {}).get("titulo") or "").split())
        return {"enlace": r.get("enlace"), "fecha": r["fecha"][:10], "tema": temas.get(str(r.get("tema")), "General"),
                "respuestas": conv[rid]["respuestas"], "personas": len(conv[rid]["personas"]),
                "empieza": texto[:280]}

    mas_resp = sorted(conv, key=lambda i: (-conv[i]["respuestas"], -len(conv[i]["personas"])))[:5]
    mas_pers = sorted(conv, key=lambda i: (-len(conv[i]["personas"]), -conv[i]["respuestas"]))[:5]

    # Enlaces: cada web cuenta una vez por persona, para que nadie la suba compartiéndola muchas veces.
    dom_personas = collections.defaultdict(set)
    url_personas = collections.defaultdict(set)
    titulo = {}
    for m in personas_m:
        urls = set(URL.findall(m.get("texto") or ""))
        w = m.get("web") or {}
        if w.get("url"):
            urls.add(w["url"])
            titulo[w["url"].rstrip("/.,;")] = w.get("titulo") or ""
        for u in urls:
            u = u.rstrip("/.,;")
            d = dominio(u)
            if not d or d in DOMINIOS_FUERA:
                continue
            dom_personas[d].add(m["autor_id"])
            url_personas[u].add(m["autor_id"])
    webs = sorted(dom_personas, key=lambda d: (-len(dom_personas[d]), d))[:15]
    urls = [u for u in sorted(url_personas, key=lambda u: (-len(url_personas[u]), u)) if len(url_personas[u]) >= 3][:10]

    por_tema = collections.Counter(temas.get(str(m.get("tema")), "General") for m in personas_m)

    mes_top = max(por_mes, key=por_mes.get) if por_mes else None
    return {
        "grupo": GRUPOS[grupo], "clave": grupo, "ano": int(ano), "desde": desde, "hasta": hasta,
        "grupo_desde": primero,
        "mensajes": len(personas_m),
        "mensajes_bots": len(ano_m) - len(personas_m),
        "mensajes_mismo_tramo_ano_anterior": len(ant) if primero <= f"{int(ano) - 1}-01-01" else None,
        "mensajes_mismo_tramo_ano_anterior_parcial": len(ant) if primero > f"{int(ano) - 1}-01-01" else None,
        "por_mes": {MESES[i - 1]: por_mes.get(i, 0) for i in range(1, int(hasta[5:7]) + 1)},
        "mes_mas_activo": MESES[mes_top - 1] if mes_top else None,
        "por_dia_semana": {DIAS[i]: por_dia.get(i, 0) for i in range(7)},
        "dia_semana_mas_activo": DIAS[max(por_dia, key=por_dia.get)] if por_dia else None,
        "por_hora": {f"{h:02d}": por_hora.get(h, 0) for h in range(24)},
        "hora_mas_activa": f"{max(por_hora, key=por_hora.get):02d}" if por_hora else None,
        "dia_mas_activo": max(por_fecha, key=por_fecha.get) if por_fecha else None,
        "mensajes_dia_mas_activo": max(por_fecha.values()) if por_fecha else 0,
        "personas_que_escriben": len(autores),
        "personas_que_escriben_por_primera_vez": len(autores - antes),
        "personas_que_escribieron_mismo_tramo_ano_anterior": len(autores_ant) if autores_ant else None,
        "conversaciones_con_mas_respuestas": [ficha(i) for i in mas_resp],
        "conversaciones_con_mas_personas": [ficha(i) for i in mas_pers],
        "webs_mas_compartidas": [{"web": d, "personas": len(dom_personas[d])} for d in webs],
        "enlaces_compartidos_por_mas_personas": [{"url": u, "titulo": titulo.get(u, ""), "personas": len(url_personas[u])}
                                                 for u in urls],
        "por_tema": dict(por_tema.most_common()),
        "_autores": autores,   # solo para lo conjunto; no se guarda
    }


def miembros(ano):
    f = RAIZ / "cifras" / str(ano) / "miembros.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def conjunto(cg, ano, hasta, mb):
    todos = set().union(*(c["_autores"] for c in cg.values()))
    en = collections.Counter(a for c in cg.values() for a in c["_autores"])
    por_mes = collections.Counter()
    for c in cg.values():
        por_mes.update(c["por_mes"])
    return {
        "grupos": [c["grupo"] for c in cg.values()], "ano": int(ano), "desde": f"{ano}-01-01", "hasta": hasta,
        "mensajes": sum(c["mensajes"] for c in cg.values()),
        "mensajes_por_grupo": {c["grupo"]: c["mensajes"] for c in cg.values()},
        "por_mes": {m: por_mes[m] for m in MESES if m in por_mes},
        "personas_que_escriben": len(todos),
        "personas_que_escriben_en_dos_grupos_o_mas": sum(1 for v in en.values() if v >= 2),
        "personas_que_escriben_en_los_tres": sum(1 for v in en.values() if v == 3),
        "miembros": mb.get("conjunto") if mb else None,
    }


def markdown(c, mb=None):
    l = [f"# Cifras de {c['ano']}: {c.get('grupo') or 'los tres grupos juntos'}", "",
         f"Calculadas por programa (sin IA) con los mensajes del {c['desde']} al {c['hasta']}, ambos incluidos. "
         "Las personas se cuentan por su cuenta de Telegram, sin los bots. Sin datos de nadie en concreto: "
         "no se publica quién escribe más.", ""]
    if "grupos" in c:
        l += [f"- Mensajes de los tres grupos: **{c['mensajes']}** ({', '.join(f'{g}: {n}' for g, n in c['mensajes_por_grupo'].items())})",
              f"- Personas distintas que han escrito en alguno: **{c['personas_que_escriben']}**; "
              f"en dos grupos o más: {c['personas_que_escriben_en_dos_grupos_o_mas']}; en los tres: {c['personas_que_escriben_en_los_tres']}",
              "- Mensajes por mes, los tres juntos: " + ", ".join(f"{m} {n}" for m, n in c["por_mes"].items())]
        if c["miembros"]:
            m = c["miembros"]
            l.append(f"- Miembros (personas distintas en alguno de los tres grupos, el {m['fecha']}): **{m['total']}**; "
                     f"en dos grupos o más: {m['en_dos_o_mas']}")
        return "\n".join(l) + "\n"
    ant = c["mensajes_mismo_tramo_ano_anterior"]
    l += [f"- Mensajes del año: **{c['mensajes']}**" + (f" (el mismo tramo de {c['ano'] - 1}: {ant})" if ant else ""),
          f"- El grupo existe desde el {c['grupo_desde']}"
          + (f"; de {c['ano'] - 1} solo hay datos desde esa fecha ({c['mensajes_mismo_tramo_ano_anterior_parcial']} mensajes hasta el mismo día)"
             if c["mensajes_mismo_tramo_ano_anterior_parcial"] is not None else ""),
          "- Mensajes por mes: " + ", ".join(f"{m} {n}" for m, n in c["por_mes"].items()),
          f"- Mes más activo: {c['mes_mas_activo']}; día de la semana: {c['dia_semana_mas_activo']}; "
          f"hora: de {c['hora_mas_activa']} a {int(c['hora_mas_activa']) + 1:02d} h; "
          f"el día con más mensajes, el {c['dia_mas_activo']} ({c['mensajes_dia_mas_activo']})",
          f"- Personas distintas que han escrito: **{c['personas_que_escriben']}**"
          + ((f" (el mismo tramo de {c['ano'] - 1}: " if ant else f" (en {c['ano'] - 1}, desde que se creó el grupo hasta el mismo día: ")
             + f"{c['personas_que_escribieron_mismo_tramo_ano_anterior']})"
             if c["personas_que_escribieron_mismo_tramo_ano_anterior"] else "")
          + f"; de ellas, {c['personas_que_escriben_por_primera_vez']} escriben por primera vez en el grupo"]
    if mb and c["clave"] in mb.get("grupos", {}):
        g = mb["grupos"][c["clave"]]
        l.append(f"- Miembros el {mb['fecha']}: **{g['total']}**; de ellos, {g['entraron_en_el_ano']} entraron en {c['ano']} "
                 "(solo cuenta quien sigue en el grupo: quien entró y se fue no aparece)")
    l += ["", "## Conversaciones con más respuestas", "",
          "Una conversación es un mensaje y todo lo que le responde, directa o indirectamente.", ""]
    for x in c["conversaciones_con_mas_respuestas"]:
        l.append(f"- {x['respuestas']} respuestas, {x['personas']} personas · {x['fecha']} · tema «{x['tema']}» · {x['enlace']}\n  Empieza: {x['empieza']}")
    l += ["", "## Conversaciones con más personas distintas", ""]
    for x in c["conversaciones_con_mas_personas"]:
        l.append(f"- {x['personas']} personas, {x['respuestas']} respuestas · {x['fecha']} · tema «{x['tema']}» · {x['enlace']}\n  Empieza: {x['empieza']}")
    l += ["", "## Webs más compartidas (por número de personas distintas que las enlazan)", ""]
    l += [f"- {x['web']}: {x['personas']}" for x in c["webs_mas_compartidas"]]
    if c["enlaces_compartidos_por_mas_personas"]:
        l += ["", "## Enlaces concretos que han compartido tres personas o más", ""]
        l += [f"- {x['personas']} personas · {x['url']}" + (f" · {x['titulo']}" if x["titulo"] else "")
              for x in c["enlaces_compartidos_por_mas_personas"]]
    if len(c["por_tema"]) > 1:
        l += ["", "## Mensajes por tema del grupo", ""] + [f"- {t}: {n}" for t, n in c["por_tema"].items()]
    return "\n".join(l) + "\n"


def mapa_del_ano(grupo, ano, hasta, por_mes=6):
    """Mes a mes, las conversaciones que reunieron a más personas distintas (tres como mínimo)."""
    ms, temas = cargar(grupo)
    por_id = {m["id"]: m for m in ms}

    def raiz(m):
        vistos = set()
        while m.get("responde_a") in por_id and m["id"] not in vistos:
            vistos.add(m["id"])
            m = por_id[m["responde_a"]]
        return m

    conv = collections.defaultdict(lambda: {"respuestas": 0, "personas": set()})
    for m in ms:
        if not dentro(m, f"{ano}-01-01", hasta) or es_bot(m):
            continue
        r = raiz(m)
        conv[r["id"]]["personas"].add(m["autor_id"])
        conv[r["id"]]["respuestas"] += m["id"] != r["id"]
    l = []
    for mes in range(1, int(hasta[5:7]) + 1):
        clave = f"{ano}-{mes:02d}"
        aqui = [i for i in conv if por_id[i]["fecha"][:7] == clave and len(conv[i]["personas"]) >= 3]
        aqui.sort(key=lambda i: (-len(conv[i]["personas"]), -conv[i]["respuestas"]))
        l += ["", f"### {MESES[mes - 1].capitalize()}", ""]
        if not aqui:
            l.append("- Ninguna conversación reunió a tres personas o más.")
        for i in aqui[:por_mes]:
            r = por_id[i]
            texto = " ".join((r.get("texto") or (r.get("web") or {}).get("titulo") or "").split())[:280]
            l.append(f"- {r['fecha'][:10]} · {len(conv[i]['personas'])} personas, {conv[i]['respuestas']} respuestas · "
                     f"tema «{temas.get(str(r.get('tema')), 'General')}» · {r.get('enlace')}\n  Empieza: {texto}")
    return "\n".join(l)


def material(fecha):
    grupo = BALANCES[fecha]
    ano = fecha[:4]
    md = (RAIZ / "cifras" / ano / f"{grupo}.md").read_text(encoding="utf-8")
    texto = (f"# Balance del año {ano} de {GRUPOS[grupo]} (no hay mensajes de la semana)\n\n"
             f"Este sábado no se escribe el reportaje de la semana: el del domingo es el balance del año del grupo "
             f"{GRUPOS[grupo]}. Sigue encargos/balance.md. Aquí tienes las cifras del año, calculadas por programa, y un "
             f"mapa: las conversaciones que reunieron a más personas, mes a mes. No es todo lo que pasó: busca lo demás "
             f"con mcp__diario__buscar_mensajes (grupo {grupo}, desde {ano}-01-01) y abre cada conversación con "
             f"mcp__diario__contexto_mensaje antes de contarla.\n\n"
             + md.replace("\n# ", "\n## ").replace("\n## ", "\n### ").replace("# Cifras", "## Cifras", 1)
             + f"\n## Mapa del año: las conversaciones con más personas, mes a mes\n"
             + mapa_del_ano(grupo, ano, fecha) + "\n")
    sal = RAIZ / "semanas" / f"{fecha}.md"
    sal.parent.mkdir(exist_ok=True)
    sal.write_text(texto, encoding="utf-8")
    print(f"semanas/{fecha}.md: balance de {GRUPOS[grupo]}")


def calcular(ano, hasta):
    """Las cifras del año hasta `hasta`, en cifras/AÑO/ (JSON y Markdown por grupo y de los tres juntos)."""
    hasta = min(hasta, f"{ano}-12-31")
    sal = RAIZ / "cifras" / ano
    sal.mkdir(parents=True, exist_ok=True)
    mb = miembros(ano)
    cg = {g: cifras_grupo(g, ano, hasta) for g in GRUPOS}
    todo = dict(cg, conjunto=conjunto(cg, ano, hasta, mb))
    for clave, c in todo.items():
        c = {k: v for k, v in c.items() if not k.startswith("_")}
        if clave != "conjunto" and mb and clave in mb.get("grupos", {}):
            c["miembros"] = dict(mb["grupos"][clave], fecha=mb["fecha"])
        (sal / f"{clave}.json").write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (sal / f"{clave}.md").write_text(markdown(c, mb), encoding="utf-8")
        todo[clave] = c
    print(f"cifras/{ano}/: {', '.join(todo)} (hasta el {hasta}" + ("" if mb else "; sin miembros") + ")")
    return todo


def resumen_balance(fecha):
    """Lo publicado de un balance (reportajes/FECHA.json), para quien escribe el especial: lo que ya se contó."""
    f = RAIZ / "reportajes" / f"{fecha}.json"
    if not f.exists():
        return None
    try:
        r = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return None
    return r if r.get("hay_reportaje") and r.get("id") else None


def material_especial(fecha):
    """El material del número especial del 31 (ADR 0116): para los agentes, en semanas/FECHA.md; para la portada,
    las cifras en especiales/AÑO.json, calculadas esta noche y que ya no cambian."""
    ano = ESPECIALES[fecha]
    todo = calcular(ano, fecha)
    c = todo["conjunto"]
    l = [f"# El año {ano} en los tres grupos: material del número especial del 31 de diciembre", "",
         "Este número es el especial de fin de año (encargos/especial-ano.md). Aquí tienes las cifras del año, "
         "calculadas por programa, de los tres grupos juntos y de cada uno; los tres balances del año ya publicados, "
         "uno por grupo (lo que cuentan no se repite: se cita en una línea con su enlace); y un mapa del año de los "
         "tres grupos, mes a mes. Lo demás, búscalo con mcp__diario__buscar_mensajes y mcp__diario__buscar.", "",
         markdown(c).replace("# Cifras", "## Cifras", 1), "## Cada grupo, en dos líneas", ""]
    for g in GRUPOS:
        x = todo[g]
        l.append(f"- **{x['grupo']}** (https://t.me/{ALIAS[g]}): {x['mensajes']} mensajes; {x['personas_que_escriben']} "
                 f"personas han escrito; mes más activo, {x['mes_mas_activo']}"
                 + (f"; {x['miembros']['total']} miembros el {x['miembros']['fecha']}" if x.get("miembros") else "")
                 + ". Por mes: " + ", ".join(f"{m} {n}" for m, n in x["por_mes"].items()))
    l += ["", "## Los tres balances del año, ya publicados", ""]
    balances = []
    for bf, g in sorted(BALANCES.items()):
        if bf[:4] != ano:
            continue
        r = resumen_balance(bf)
        if not r:
            l.append(f"- {GRUPOS[g]}: su balance (reportajes/{bf}.json) no está; no lo cites.")
            continue
        balances.append({"fecha": bf, "grupo": g, "id": r["id"]})
        l.append(f"- {GRUPOS[g]}, publicado el {(datetime.date.fromisoformat(bf) + datetime.timedelta(days=1)).isoformat()}: "
                 f"«{r.get('titular', '')}». {r.get('entradilla', '')} Archivo: reportajes/{bf}.json (id «{r['id']}»); "
                 "sus claves: " + " / ".join(r.get("claves", [])))
    l += ["", "## Mapa del año: las conversaciones con más personas, mes a mes, en cada grupo", ""]
    for g in GRUPOS:
        l += [f"### {GRUPOS[g]}", mapa_del_ano(g, ano, fecha, por_mes=2).replace("\n### ", "\n#### "), ""]
    sal = RAIZ / "semanas" / f"{fecha}.md"
    sal.parent.mkdir(exist_ok=True)
    sal.write_text("\n".join(l) + "\n", encoding="utf-8")
    fijas = {"ano": int(ano), "fecha": fecha, "hasta": c["hasta"],
             "conjunto": {k: c[k] for k in ("mensajes", "personas_que_escriben", "personas_que_escriben_en_dos_grupos_o_mas",
                                           "personas_que_escriben_en_los_tres", "miembros")},
             "por_mes": {g: list(todo[g]["por_mes"].values()) for g in GRUPOS},
             "grupos": {g: {"nombre": GRUPOS[g], "url": f"https://t.me/{ALIAS[g]}", "mensajes": todo[g]["mensajes"],
                            "personas": todo[g]["personas_que_escriben"],
                            "miembros": (todo[g].get("miembros") or {}).get("total")} for g in GRUPOS},
             "balances": balances}
    esp = RAIZ / "especiales"
    esp.mkdir(exist_ok=True)
    (esp / f"{ano}.json").write_text(json.dumps(fijas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"semanas/{fecha}.md y especiales/{ano}.json: el especial de {ano}")


def comprobar_meses(fecha):
    """Lo que un programa puede comprobar de los doce meses del reportaje especial (ADR 0116): que estén los doce, en
    orden, con un texto de largo razonable y un enlace que exista (un mensaje de los grupos o una pieza publicada), y
    que si el texto nombra un solo grupo, el enlace sea de ese grupo. El 03-12-2026, en la prueba, marzo decía que la
    pregunta salió en ChatGPT-IA-edu y su enlace era de Vibe Coding Educativo, y el verificador no lo vio."""
    r = json.loads((RAIZ / "reportajes" / f"{fecha}.json").read_text(encoding="utf-8"))
    meses = r.get("meses") or []
    fallos = []
    if [m.get("mes") for m in meses if isinstance(m, dict)] != list(range(1, 13)):
        fallos.append("tienen que ser doce entradas, con «mes» del 1 al 12 en orden")
    publicado = (RAIZ / "publicado.txt").read_text(encoding="utf-8") if (RAIZ / "publicado.txt").exists() else ""
    alias_grupo = {a.lower(): g for g, a in ALIAS.items()}
    for m in meses:
        if not isinstance(m, dict):
            continue
        n, texto, u = m.get("mes"), (m.get("texto") or "").strip(), (m.get("enlace") or "").strip()
        nombre = MESES[n - 1] if isinstance(n, int) and 1 <= n <= 12 else f"mes {n}"
        if not 40 <= len(texto) <= 130:
            fallos.append(f"{nombre}: el texto tiene {len(texto)} caracteres (de 60 a 110)")
        t = re.fullmatch(r"https://t\.me/([A-Za-z0-9_]+)/\d+(?:/\d+)?", u)
        pz = re.fullmatch(r"pieza:(\d{4}-\d{2}-\d{2})/([\w-]+)", u)
        if t:
            g_enlace = alias_grupo.get(t.group(1).lower())
            if not g_enlace:
                fallos.append(f"{nombre}: el enlace {u} no es de ninguno de los tres grupos")
            nombrados = [g for g, n_ in GRUPOS.items() if n_.lower() in texto.lower()]
            if g_enlace and len(nombrados) == 1 and nombrados[0] != g_enlace:
                fallos.append(f"{nombre}: el texto habla de {GRUPOS[nombrados[0]]}, pero el enlace {u} es de {GRUPOS[g_enlace]}")
        elif pz:
            if f"{pz.group(1)}/{pz.group(2)}" not in publicado:
                fallos.append(f"{nombre}: la pieza {u} no está en publicado.txt")
        else:
            fallos.append(f"{nombre}: el enlace «{u}» no es un mensaje de los grupos ni una pieza del diario")
    for f in fallos:
        print(f)
    return not fallos


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "comprobar-meses":
        sys.exit(0 if comprobar_meses(sys.argv[2]) else 1)
    if len(sys.argv) == 3 and sys.argv[1] in ("especial", "material-especial"):
        fecha = sys.argv[2]
        if fecha not in ESPECIALES:
            sys.exit(1)
        if sys.argv[1] == "especial":
            print(ESPECIALES[fecha])
        else:
            material_especial(fecha)
        return
    if len(sys.argv) == 3 and sys.argv[1] in ("balance", "material"):
        fecha = sys.argv[2]
        if fecha not in BALANCES:
            sys.exit(1)
        if sys.argv[1] == "balance":
            print(BALANCES[fecha])
        else:
            material(fecha)
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ano")
    ap.add_argument("--hasta", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    calcular(a.ano, a.hasta)


if __name__ == "__main__":
    main()
