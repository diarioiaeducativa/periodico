#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Las sospechas de estilo en el borrador del redactor, para su repaso antes de entregar (ADR 0125).

    marcas-estilo.py FECHA        lista lo sospechoso de ediciones-borrador/FECHA.json, texto a texto

Busca lo que el corrector de estilo le corrige una y otra vez y un programa puede encontrar: el «quien» relativo, el
titular largo, las siglas y los nombres de programas en su primera mención, los términos que ya le corrigió el corrector
(los aprende solo de sus explicaciones de los últimos 60 días), las frases largas o con muchos «que», los «de»
encadenados, las frases que empiezan por el verbo sin decir quién y «el grupo» a secas. Son sospechas: el redactor
decide. Nunca impide el número: si algo falla, no escribe nada y sale con 0.
"""
import datetime
import json
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
TOPE_MARCAS = 60
# Lo que el corrector le ha corregido ya muchas veces (lecciones del ADR 0119); lo demás lo aprende de sus explicaciones
JERGA = ["repositorio", "servidor", "API", "librería", "prompt", "agente", "modelo de lenguaje", "beta", "en local", "desplegar",
         "consola", "JSON", "CSV", "código abierto", "pesos abiertos", "rastreo", "script", "plugin", "token", "framework",
         "backend", "frontend", "open source", "LLM", "endpoint", "navegador sin interfaz", "extensión", "sandbox", "entorno aislado"]
# Siglas y nombres que el lector ya conoce
CONOCIDAS = {"IA", "ESO", "UE", "EE", "UU", "PDF", "ChatGPT", "Google", "YouTube", "WhatsApp", "TikTok", "Instagram", "Facebook",
             "Microsoft", "Apple", "Android", "iPhone", "iPad", "Windows", "Word", "Excel", "PowerPoint", "Telegram", "Wikipedia",
             "FP", "TIC", "DNI", "ONU", "OMS", "PISA", "LOMLOE", "TFG", "TFM", "PDI", "PAU", "EBAU", "TV", "OK", "VCE", "IAG",
             "EduMedia", "ChatGPT-IA-edu", "MIAE", "URL", "USB", "GPS", "WiFi", "Wi-Fi", "LinkedIn", "Gmail", "OpenAI", "XTEC"}
VERBO_SIN_SUJETO = re.compile(r"^(Permite|Incluye|Ofrece|Admite|Añade|Genera|Crea|Funciona|Sirve|Usa|Utiliza|Requiere|Necesita|"
                              r"Puede|Tiene|Muestra|Deja|Facilita|Propone|Recoge|Explica)\b")


def leer(f, defecto):
    try:
        return json.loads(pathlib.Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def jerga_aprendida(fecha, dias=60):
    """Los términos entre comillas latinas de las explicaciones del corrector a la jerga: «Prompts» sin explicar…"""
    hasta = datetime.date.fromisoformat(fecha)
    vistos = []
    for n in range(dias):
        for x in leer(RAIZ / "ediciones-borrador" / f"{hasta - datetime.timedelta(days=n)}-corrector.json", []):
            if not isinstance(x, dict) or x.get("tipo") != "jerga-sin-explicar":
                continue
            # Solo el primero de la explicación, que es el término corregido («"Prompts" sin explicar, y dos "para"
            # seguidos»), y solo si estaba en el texto que se corrigió
            if (m := re.search(r"«([^»]{2,40})»", x.get("por que") or "")) and len(m[1].split()) <= 3 \
                    and not re.search(r"[.,;:]", m[1]) and m[1].lower() in (x.get("antes") or "").lower():
                vistos.append(m[1].strip())
    return list(dict.fromkeys(vistos))


def plano(texto):
    """Sin enlaces en Markdown (se queda su texto) ni comillas de cita: lo que lee el lector."""
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", texto or "")


def frases(texto):
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+(?=[«¿¡A-ZÁÉÍÓÚÑ0-9])", texto) if f.strip()]


def corta(f, n=14):
    p = f.split()
    return " ".join(p[:n]) + ("…" if len(p) > n else "")


def textos(d):
    """(nombre, campos) de cada texto del borrador, con lo que se lee de cada campo."""
    for i, p in enumerate(d.get("piezas") or []):
        campos = [(f"piezas[{i}].{k}", p.get(k)) for k in ("antetitulo", "titular", "entradilla") if isinstance(p.get(k), str)]
        campos += [(f"piezas[{i}].cuerpo[{j}]", c) for j, c in enumerate(p.get("cuerpo") or []) if isinstance(c, str)]
        yield f"piezas[{i}] («{corta(p.get('titular') or p.get('id') or '', 10)}»)", campos
    for i, b in enumerate(d.get("breves") or []):
        yield f"breves[{i}] («{corta(plano(b.get('texto')), 8)}»)", [(f"breves[{i}].texto", b.get("texto"))]


def marcas(d, jerga):
    salida = []
    re_jerga = [(t, re.compile(rf"(?<![\w-]){re.escape(t)}(s|es)?(?![\w-])", re.I)) for t in jerga]
    for nombre, campos in textos(d):
        m, vistas, terminos = [], set(), set()
        for campo, texto in campos:
            t = plano(texto)
            if campo.endswith(".titular") and len(t) > 90:
                m.append(f"{campo}: el titular tiene {len(t)} caracteres (90 como mucho).")
            for q in re.finditer(r"(?<!¿)(?<!¿ )\b([Qq]uien(es)?)\b(?![^¿]*\?)", t):
                m.append(f"{campo}: «{q[1]}» relativo: «{corta(t[max(0, q.start() - 30):][:120], 10)}».")
            for termino, r in re_jerga:
                if termino.lower() not in terminos and (x := r.search(t)):
                    terminos.add(termino.lower())
                    m.append(f"{campo}: «{x[0]}», que ya te han corregido otras veces: ¿lo entiende un docente que no sabe de IA?")
            for s in re.finditer(r"(?<![\w-])([A-ZÁÉÍÓÚÑ]{2,}[\w-]*|[A-Za-z]+[a-z][A-Z][\w-]*)(?![\w-])", t):
                w = s[1]
                if w in vistas or w in CONOCIDAS or w.split("-")[0] in CONOCIDAS or w.isdigit():
                    continue
                vistas.add(w)
                despues = t[s.end():s.end() + 3]
                if not despues.startswith((",", " (", " —")):
                    m.append(f"{campo}: «{w}», primera vez: ¿dice al lado qué es?")
            for f in frases(t):
                n = len(f.split())
                if n > 30:
                    m.append(f"{campo}: frase de {n} palabras: «{corta(f)}».")
                elif len(re.findall(r"\bque\b", f, re.I)) >= 3:
                    m.append(f"{campo}: frase con tres «que»: «{corta(f)}».")
                if x := re.search(r"\b(?!\d)\w+ de (?:la |las |los |el |un |una )?(?!(?:enero|febrero|marzo|abril|mayo|junio|julio|"
                                  r"agosto|septiembre|octubre|noviembre|diciembre)\b)\w+ de \w+", f):
                    m.append(f"{campo}: «de» encadenados: «{x[0]}».")
                if VERBO_SIN_SUJETO.match(f):
                    m.append(f"{campo}: empieza por el verbo, ¿se sabe quién?: «{corta(f, 8)}».")
                if re.search(r"\b(el|del|al) grupo\b(?! [A-ZÁÉÍÓÚ«])", f):
                    m.append(f"{campo}: «el grupo» sin decir cuál: «{corta(f, 10)}».")
        if m:
            salida.append((nombre, m))
    return salida


def main(fecha):
    d = leer(RAIZ / "ediciones-borrador" / f"{fecha}.json", {})
    if not isinstance(d, dict) or not d.get("piezas"):
        return ""
    lista, n = [], 0
    for nombre, m in marcas(d, list(dict.fromkeys(JERGA + jerga_aprendida(fecha)))):
        quedan = TOPE_MARCAS - n
        if quedan <= 0:
            break
        lista.append(f"\n{nombre}\n" + "\n".join(f"- {x}" for x in m[:quedan]))
        n += len(m[:quedan])
    if not lista:
        return "Un programa ha mirado tu borrador y no ha encontrado nada sospechoso. Repásalo igual con la pregunta del corrector.\n"
    return (f"Lo que un programa ha encontrado en tu borrador ({n} sospechas). Son sospechas, no errores seguros: mira cada una "
            "en su contexto y corrige solo lo que de verdad cueste entender o incumpla el libro de estilo.\n" + "\n".join(lista) + "\n")


if __name__ == "__main__":
    try:
        sys.stdout.write(main(sys.argv[1]))
    except Exception as e:      # noqa: BLE001  nunca impide el número
        print(f"marcas-estilo: {e!r}", file=sys.stderr)
    sys.exit(0)
