#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Las normas del libro de estilo (encargos/estilo.md) que se pueden comprobar sin IA (ADR 0067 y 0083), en lo
escrito cada noche.

    scripts/revisar-estilo.py --dia AAAA-MM-DD   lo escrito esa noche, en castellano y en las traducciones no inglesas
    scripts/revisar-estilo.py --todo             todo lo publicado (para medir)

1. **Sin el relativo «quien»** con el sentido de «la persona que» (15-11-2026: «no quiero que se use quien o
   quienes en este sentido»). Solo en castellano: allí el relativo no lleva tilde y el interrogativo sí
   («¿quién?»), así que basta con buscar la palabra sin tilde. Las citas literales no se tocan.
2. **Ninguna cita solo en inglés en una edición que no es inglesa** (15-11-2026: «No debe haber fragmentos solo en
   inglés en idioma no inglés»): la cita va traducida o con su traducción al lado, entre paréntesis. Una cita es
   inglesa si al menos una de cada cinco de sus palabras es de las más corrientes del inglés.
3. **Vocabulario y forma** (ADR 0083), solo en castellano y fuera de las citas y las direcciones: «hoy», «ayer» y
   «esta semana» (salvo en «Hace un año», que compara con el presente, y en los avisos, que salen ese mismo día);
   «pieza» ante el lector; «el diario cuenta» o «contó», también con «ya» en medio; «app», «online» y «link» en minúscula (los nombres propios
   van con mayúscula); «la AI»; el condicional de rumor («habría lanzado»); el porcentaje sin espacio («25%»), y
   el nombre antiguo de un producto («NotebookLM», salvo «antes NotebookLM» o en «Hace un año»), y el cargo de una persona
   en el diario («responsable de este diario»), que solo va si el artículo trata del propio diario.
   Lo que es otro sentido o un nombre propio lo deja el corrector, que lo dice.
4. **Ladillos que dicen lo que cuenta su apartado** (ADR 0098; 22-11-2026, ante «Qué cuenta como prueba»: «se ve
   enseguida que son de ia»), en los reportajes en castellano: ni moldes de etiqueta («Qué…», «Lo que…», «Cómo…»,
   «Del X al Y», «X o Y», «El X y el Y», «X frente a Y», «Más allá de…», «lo aprendido») ni un ladillo ya usado en otro
   reportaje.
   El corrector lo reescribe en las cinco lenguas.
5. **Antetítulos sin esos moldes** (22-11-2026, ante «Lo que dice la investigación»: «No habiamos dicho de no
   poner lo con este sentido?»), en todo lo escrito en castellano: ni empezar como una pregunta o con «Lo que», ni
   «lo» con participio o adjetivo. El corrector lo reescribe en las cinco lenguas.
Escribe una línea por frase, con la norma, y sale con 4; sin nada, con 0.
"""
import datetime
import importlib.util
import json
import pathlib
import re
import sys
import unicodedata

RAIZ = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("autoria", RAIZ / "scripts" / "revisar-autoria.py")
autoria = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(autoria)

SECCIONES = ("ediciones", "reportajes", "biblioteca", "hace-un-ano", "repositorio", "columnas")
IDIOMAS = ("", "-ca", "-gl", "-eu")   # el inglés no: allí una cita inglesa es su idioma
QUIEN = re.compile(r"\b[Qq]uien(es)?\b")
CITA = re.compile(r"«([^»]*)»|“([^”]*)”")
INGLES = set("the an and or of to in for is are was were be been will would need your you we they with not that "
             "this these those by on as it its can could may should must have has had their our from at which who "
             "what when how does did if than more most only also into about".split())
TRADUCIDA = re.compile(r"^\s*\(\s*[«“]")   # la traducción, al lado: «…» («…»)
# Las normas de vocabulario y forma del libro de estilo (ADR 0083): (nombre, expresión, carpetas donde no vale)
NORMAS = [
    ("«hoy», «ayer» o «esta semana»: mejor la fecha o el día", re.compile(r"\b(?:[Hh]oy(?! en día)|[Aa]yer|[Ee]sta semana)\b"),
     ("hace-un-ano", "avisos")),
    ("«pieza»: ante el lector, «artículo»", re.compile(r"\b[Pp]iezas?\b"), ()),
    ("«el diario cuenta»: mejor «publica» o «recoge»",
     re.compile(r"\b(?:[Ee]l|[Ee]ste) diario (?:ya |también )?(?:l[oae]s? )?(?:cuenta|contó|contaba|ha contado|había contado|contará)\b"), ()),
    ("«app», «online» o «link»: mejor «aplicación», «en línea», «enlace»", re.compile(r"\b(?:apps?|online|links?)\b"), ()),
    ("«AI»: en castellano, «IA»", re.compile(r"\b(?:la|una|de la|con la|por la) AI\b"), ()),
    ("condicional de rumor: mejor «según…, ha…»",
     re.compile(r"\bhabrían? (?:lanzado|presentado|anunciado|publicado|desarrollado|comprado|adquirido|filtrado|cerrado|despedido)\b"), ()),
    ("porcentaje sin espacio: «25 %»", re.compile(r"\d%"), ()),
    # Los productos, con su nombre de ahora (23-11-2026: «en el diario aparece NotebookLM, pero ya no se llama así»);
    # el antiguo solo detrás de «antes», «antiguo» o «entonces». «Hace un año» habla de cuando se llamaba así
    ("«NotebookLM»: se llama Gemini Notebook desde el 16-07-2026; si hace falta, «Gemini Notebook (antes NotebookLM)»",
     re.compile(r"(?<!antes )(?<!antiguo )(?<!entonces )\bNotebookLM\b"), ("hace-un-ano",)),
    # El cargo en el diario, solo si el artículo trata del propio diario (24-11-2026, ante «Juan José de Haro, coautor
    # de este diario, ha creado la Guía…»: «cuando se hablaba de temas normales no se nombraba el cargo»)
    ("cargo en el diario: solo si el artículo trata del propio diario",
     # «participaron los autores de este diario» no es un cargo: es el aviso que pide el reportaje (reportaje.md)
     re.compile(r"(?<!participó un )(?<!participó una )(?<!participaron los )(?<!participaron dos )\b(?:co-?)?(?:autor|autora|autores|autoras|responsables?|creador|creadora|creadores|fundador|fundadora|"
                r"fundadores|director|directora|editor|editora)\b (?:de este [Dd]iario|del diario)\b"), ()),
]
URL = re.compile(r"\]\([^)]*\)|https?://\S+|pieza:\S+")
# Los moldes de ladillo que suenan a IA (ADR 0098): etiquetas que valdrían para cualquier texto
MOLDES = [
    ("empieza como una pregunta o con «Lo que»",
     re.compile(r"^¿?(?:Qué|Que|Cómo|Por qué|Para qué|Cuándo|Dónde|Quién|Quiénes|Cuál|Cuáles|Cuánto|Cuántos|Cuánta|"
                r"Cuántas|Lo que|Lo \w+ que)\b")),
    ("pareja abstracta «Del X al Y»", re.compile(r"^De(?:l| la| los| las)? \w+ (?:a|al|a la|a los|a las) \w+$")),
    ("pareja abstracta «X o Y»", re.compile(r"^\w+ o \w+$")),
    ("pareja abstracta «El X y el Y»", re.compile(r"^(?:El|La|Los|Las) \w+ y (?:el|la|los|las) \w+$")),
    ("pareja abstracta «X frente a Y»", re.compile(r"^(?:\w+ ){0,2}\w+ frente a (?:\w+ ){0,2}\w+$")),
    ("frase hecha «Más allá de…»", re.compile(r"^Más allá del?\b")),
    # «lo aprendido», «lo importante», esté donde esté (Juanjo, 22-11-2026: «No me gusta ese LO»)
    ("«lo» con participio o adjetivo («lo aprendido»)",
     re.compile(r"\b[Ll]o (?:\w+(?:ad|id)[oa]|hecho|dicho|escrito|visto|puesto|importante|esencial|fundamental|"
                r"principal|nuevo|mejor|peor|bueno|malo|único|mismo|demás|básico|necesario|posible|difícil|fácil|"
                r"justo|cierto|propio|contrario)\b")),
]


def normal(t):
    t = unicodedata.normalize("NFD", t.lower())
    return " ".join(re.sub(r"[^\w ]", " ", "".join(c for c in t if not unicodedata.combining(c))).split())


def ladillos(f):
    try:
        d = json.loads(f.read_text())
    except (OSError, ValueError):
        return None, []
    return d.get("titular"), [(i, a.get("ladillo") or "") for i, a in enumerate(d.get("apartados") or [])]


def usados(f, titular):
    """Los ladillos de los reportajes anteriores a este y de los de reserva: {ladillo normalizado: archivo}.
    Uno de reserva ya puesto en reportajes/ tiene el mismo titular que su original: ese no cuenta."""
    out = {}
    otros = [g for g in (RAIZ / "reportajes").glob("20*.json") if g.stem < f.stem]
    otros += list((RAIZ / "reserva" / "reportajes").glob("*/reportajes.json"))
    for g in sorted(otros):
        if g.resolve() == f.resolve():
            continue
        t, ls = ladillos(g)
        if t != titular:
            for _, l in ls:
                out.setdefault(normal(l), g.relative_to(RAIZ))
    return out


# En los antetítulos, solo los moldes que no dependen de la forma de titular: «Del fondo de EduMedia» es un ámbito
ANTE = [MOLDES[0], MOLDES[-1]]


def antetitulos(d, ruta=""):
    """(ruta, antetítulo) de todo el JSON, esté donde esté el campo."""
    if isinstance(d, dict):
        for k, v in d.items():
            r = f"{ruta}.{k}" if ruta else k
            if k == "antetitulo" and isinstance(v, str):
                yield r, v
            else:
                yield from antetitulos(v, r)
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield from antetitulos(v, f"{ruta}[{i}]")


def revisar_antetitulos(f, d):
    out = []
    for ruta, a in antetitulos(d):
        for nombre, expr in ANTE:
            if expr.search(a.strip()):
                out.append(f"{f.relative_to(RAIZ)} · {ruta} · antetítulo genérico: {nombre} · «{a.strip()}»")
    return out


def revisar_ladillos(f):
    titular, ls = ladillos(f)
    if not ls:
        return []
    out, previos, aqui = [], usados(f, titular), set()
    for i, l in ls:
        l = l.strip()
        if not l:
            continue
        sitio = f"{f.relative_to(RAIZ)} · apartados[{i}].ladillo · ladillo genérico"
        for nombre, expr in MOLDES:
            if expr.search(l):
                out.append(f"{sitio}: {nombre} · «{l}»")
        n = normal(l)
        if n in previos or n in aqui:
            out.append(f"{sitio}: repite uno ya usado ({previos.get(n, 'en este mismo reportaje')}) · «{l}»")
        aqui.add(n)
    return out


def inglesa(t):
    """Una frase inglesa: no el título enlazado de una obra («[The components…](…)»), que va en su idioma, ni
    un nombre propio con una sola palabra corriente («Ask the Three Questions»)."""
    if t.lstrip().startswith("["):
        return False
    p = re.findall(r"[A-Za-z']+", t)
    comunes = sum(x.lower() in INGLES for x in p)
    return len(p) >= 3 and comunes >= 2 and comunes / len(p) >= 0.2 and not re.search(r"[áéíóúñçàèòïül·]", t.lower())


def revisar(f, castellano):
    try:
        d = json.loads(f.read_text())
    except (OSError, ValueError):
        return []
    out = []
    for ruta, t in autoria.textos(d):
        for fr in autoria.frases(t):
            if castellano and QUIEN.search(CITA.sub("", fr)):
                out.append(f"{f.relative_to(RAIZ)} · {ruta} · «quien» relativo · «{fr.strip()[:300]}»")
            if castellano:
                limpio = URL.sub(" ", CITA.sub("", fr))
                for nombre, expr, fuera in NORMAS:
                    if f.parent.name not in fuera and expr.search(limpio):
                        out.append(f"{f.relative_to(RAIZ)} · {ruta} · {nombre} · «{fr.strip()[:300]}»")
            for m in CITA.finditer(fr):
                cita = m.group(1) or m.group(2) or ""
                if inglesa(cita) and not TRADUCIDA.match(fr[m.end():]):
                    out.append(f"{f.relative_to(RAIZ)} · {ruta} · cita solo en inglés: {m.group(0)[:120]} · «{fr.strip()[:300]}»")
    if castellano:
        out += revisar_antetitulos(f, d)
    if castellano and f.parent.name == "reportajes":
        out += revisar_ladillos(f)
    return out


def main():
    if "--todo" in sys.argv:
        fs = sorted(f for s in SECCIONES for c in IDIOMAS for f in (RAIZ / f"{s}{c}").glob("20*.json"))
        fs += sorted((RAIZ / "avisos").glob("20*.json"))
    else:
        fecha = sys.argv[sys.argv.index("--dia") + 1]
        sig = (datetime.date.fromisoformat(fecha) + datetime.timedelta(days=1)).isoformat()
        fs = [RAIZ / f"{s}{c}" / f"{fecha}.json" for s in SECCIONES for c in IDIOMAS] + [RAIZ / "avisos" / f"{sig}.json"]
        fs = [f for f in fs if f.exists()]
    hallado = [h for f in fs for h in revisar(f, castellano=f.parent.name in SECCIONES or f.parent.name == "avisos")]
    print("\n".join(hallado) if hallado else f"revisar-estilo: nada que corregir ({len(fs)} archivos)")
    return 4 if hallado else 0


if __name__ == "__main__":
    sys.exit(main())
