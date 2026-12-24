#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Las fiestas del diario (ADR 0117): la felicitación de Navidad (el 25 de diciembre), de año nuevo (el 1 de enero) y
de Reyes (el 6 de enero), cada una con su dibujo, y el dibujo de las uvas del número especial del 31 (ADR 0116).

Los dibujos son de Tiza y Algoritmo, con las piezas de la viñeta (vineta.py) y sus mismas clases de color, para que
se vean igual en tema claro y oscuro. Son fijos: no los hace un agente cada noche. Lo que no tiene clase (el verde
del árbol, el dorado de la estrella y las coronas, las uvas) lleva su color fijo, como el gorro, y el contorno con la
tinta del tema. La fecha que cuenta es la de publicación del número (`publicacion()` en generar.py)."""
import vineta as V
from vineta import SUELO, ESCALA

FIESTAS = {"12-25": "navidad", "01-01": "ano", "01-06": "reyes"}
NIEVA = ("12-24", "12-25")   # los números que salen con nieve
TINTA = "stroke:var(--tinta);stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round"
ORO, VERDE, UVA, CAVA = "#f2c230", "#2f8a3c", "#9cc34a", "#f6dc7a"


def fiesta(publica):
    """La fiesta del número que sale ese día (AAAA-MM-DD), o None."""
    return FIESTAS.get(publica[5:10])


def nieva(publica):
    """¿Nieva en el número que sale ese día (AAAA-MM-DD)?"""
    return publica[5:10] in NIEVA


def _cabeza(quien, cx):
    """Dónde va lo que se pone en la cabeza (el centro del borde de abajo), en el dibujo, y su ancho."""
    if quien == "tiza":
        return cx + 1 * ESCALA, SUELO - 145 * ESCALA, 50
    if quien == "borrador":
        return cx, SUELO - (BORRADOR_ALTO + 15) * ESCALA, 56
    return cx, SUELO - 111 * ESCALA, 60


BORRADOR_ALTO = 70   # del suelo a lo alto del borrador, sin escalar


def borrador(cx, mira, expr, postura):
    """El borrador de la pizarra: el lomo de madera, con la cara, y el fieltro debajo, con polvo de tiza. Solo sale en
    el dibujo de Reyes, de tercer rey; tiene piernas como Tiza y los mismos brazos y caras de la viñeta."""
    arriba, abajo, medio = SUELO - BORRADOR_ALTO, SUELO - 18, 30
    madera = (f'<rect x="{-medio}" y="{arriba}" width="{medio * 2}" height="{abajo - arriba - 14}" rx="7" fill="#c98d55" '
              f'style="{TINTA}"/>')
    fieltro = f'<rect x="{-medio - 3}" y="{abajo - 16}" width="{medio * 2 + 6}" height="16" rx="3" fill="#5d6472" style="{TINTA}"/>'
    polvo = "".join(f'<circle cx="{x}" cy="{abajo - 8}" r="1.6" style="fill:#f1f1ec"/>' for x in (-20, -9, 4, 16))
    piernas = f'<path class="t" d="M-10 {abajo} L-12 {SUELO} L-20 {SUELO} M10 {abajo} L12 {SUELO} L20 {SUELO}"/>'
    br, mano = V.brazos(postura, arriba + 24, medio, "t")
    rostro = f'<g transform="translate(1 {arriba + 16})">{V.cara(expr, "cara", "fcara", 2.6)}</g>'
    return V.envolver(cx, mira, f"{piernas}{fieltro}{polvo}{madera}{rostro}{br}"), V.mano_abs(cx, mira, mano)


def cofre(x, y):
    """El oro: un cofre dorado con monedas."""
    return (f'<g transform="translate({x:.1f} {y:.1f})" style="{TINTA}"><rect x="-13" y="-12" width="26" height="16" rx="2" fill="{ORO}"/>'
            f'<path d="M-13 -12 Q0 -22 13 -12" fill="{ORO}"/><path d="M-13 -5 L13 -5" style="fill:none"/>'
            f'<circle cx="-5" cy="-19" r="3" fill="{ORO}"/><circle cx="3" cy="-21" r="3" fill="{ORO}"/></g>')


def incensario(x, y):
    """El incienso: un incensario con su humo."""
    return (f'<g transform="translate({x:.1f} {y:.1f})" style="{TINTA}"><path d="M-11 -10 L11 -10 Q10 4 0 5 Q-10 4 -11 -10 Z" fill="{ORO}"/>'
            f'<path d="M-6 -10 Q0 -16 6 -10" style="fill:none"/>'
            f'<path d="M-2 -18 Q-7 -24 -2 -30 Q3 -36 -2 -42 M5 -18 Q1 -23 5 -28" style="fill:none;stroke:var(--tinta-2);stroke-width:1.8"/></g>')


def frasco(x, y):
    """La mirra: un frasco de perfume."""
    return (f'<g transform="translate({x:.1f} {y:.1f})" style="{TINTA}"><path d="M-4 -22 L4 -22 L4 -16 Q11 -12 11 -3 Q11 5 0 5 Q-11 5 -11 -3 Q-11 -12 -4 -16 Z" '
            f'class="fr"/><rect x="-5" y="-28" width="10" height="6" rx="1.5" fill="{ORO}"/></g>')


def corona(x, y, ancho):
    s = ancho / 60
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" style="{TINTA}">'
            f'<path fill="{ORO}" d="M-30 0 L-30 -26 L-18 -12 L-8 -34 L0 -14 L8 -34 L18 -12 L30 -26 L30 0 Z"/>'
            '<circle class="fr" cx="0" cy="-6" r="4" style="stroke:none"/>'
            '<circle class="fz" cx="-17" cy="-6" r="3.2" style="stroke:none"/><circle class="fz" cx="17" cy="-6" r="3.2" style="stroke:none"/></g>')


def estrella(x, y, r, cola=False):
    puntas = []
    import math
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        puntas.append(f"{x + rr * math.cos(a):.1f},{y + rr * math.sin(a):.1f}")
    # La cola, hacia la izquierda y un poco hacia arriba: por encima de las cabezas y las coronas
    estela = (f'<path d="M{x - r * 0.7:.1f} {y:.1f} Q{x - r * 3:.1f} {y - r * 0.6:.1f} {x - r * 6:.1f} {y - r * 0.4:.1f} '
              f'M{x - r * 0.6:.1f} {y + r * 0.5:.1f} Q{x - r * 2.8:.1f} {y + r * 0.4:.1f} {x - r * 5:.1f} {y + r * 1.1:.1f}" '
              f'style="fill:none;stroke:{ORO};stroke-width:3;stroke-linecap:round"/>') if cola else ""
    return f'{estela}<polygon points="{" ".join(puntas)}" fill="{ORO}" style="{TINTA}"/>'


def regalo(x, y, ancho, alto, clase):
    return (f'<g transform="translate({x} {y})"><rect class="{clase}" x="{-ancho / 2}" y="{-alto}" width="{ancho}" height="{alto}" rx="2" style="{TINTA}"/>'
            f'<path d="M0 {-alto} L0 0 M{-ancho / 2} {-alto / 2} L{ancho / 2} {-alto / 2}" style="fill:none;stroke:{ORO};stroke-width:4"/>'
            f'<path d="M0 {-alto} Q-12 {-alto - 12} -4 {-alto - 2} M0 {-alto} Q12 {-alto - 12} 4 {-alto - 2}" style="fill:none;{TINTA}"/></g>')


def racimo(x, y):
    """Las doce uvas, en un cuenco pequeño en la mano."""
    granos = [(-9, -4), (0, -4), (9, -4), (-13, -12), (-4, -12), (5, -12), (14, -12), (-9, -20), (0, -20), (9, -20), (-4, -28), (5, -28)]
    uvas = "".join(f'<circle cx="{dx}" cy="{dy}" r="4.6" fill="{UVA}" style="stroke:var(--tinta);stroke-width:1.6"/>' for dx, dy in granos)
    return (f'<g transform="translate({x:.1f} {y:.1f})">{uvas}'
            f'<path class="fa" d="M-18 -2 L18 -2 Q16 12 0 12 Q-16 12 -18 -2 Z" style="{TINTA}"/></g>')


def copa(x, y, giro):
    return (f'<g transform="translate({x:.1f} {y:.1f}) rotate({giro})" style="{TINTA}">'
            f'<path fill="{CAVA}" d="M-7 -40 L7 -40 L5 -14 Q0 -8 -5 -14 Z"/><path d="M0 -10 L0 6 M-8 6 L8 6" style="fill:none"/>'
            '<circle cx="-1" cy="-30" r="1.4" style="fill:var(--papel);stroke:none"/><circle cx="2" cy="-22" r="1.1" style="fill:var(--papel);stroke:none"/></g>')


def bola(x, y, clase):
    return (f'<g transform="translate({x:.1f} {y:.1f})"><path d="M0 -14 L0 -9" style="fill:none;{TINTA}"/>'
            f'<circle class="{clase}" cx="0" cy="0" r="9" style="{TINTA}"/><path d="M-4 -3 Q-2 -6 2 -6" style="fill:none;stroke:var(--papel);stroke-width:1.8;stroke-linecap:round"/></g>')


def confeti(sitios):
    colores = ["fr", "fz", None]
    out = []
    for i, (x, y, a) in enumerate(sitios):
        c = colores[i % 3]
        estilo = f'fill:{ORO}' if c is None else ""
        clase = f' class="{c}"' if c else ""
        out.append(f'<rect{clase} x="{x}" y="{y}" width="7" height="3.4" rx="1" transform="rotate({a} {x} {y})" style="{estilo}"/>')
    return "".join(out)


# ---------- La inocentada del 28 de diciembre (ADR 0118) ----------

INOCENTES = "12-28"


def inocentes(publica):
    """¿El número que sale ese día (AAAA-MM-DD) es el del día de los Santos Inocentes?"""
    return publica[5:10] == INOCENTES


# La llufa, el muñequito de papel que se cuelga a escondidas en la espalda: a Tiza, en la cabecera, ese día. En las
# coordenadas de su dibujo de la cabecera (generar.TIZA_OREJA), pegada a su costado izquierdo con un trozo de celo.
LLUFA = ('<g transform="translate(-29 256) rotate(-9) scale(1.45)" style="stroke:var(--tinta);stroke-width:calc(1.2px * var(--k));stroke-linejoin:round">'
         '<path fill="#ffffff" d="M0 -14 C-4 -14 -5 -10 -4 -8 C-6 -7 -11 -6 -11 -3 C-11 -1 -8 0 -5 -1 L-5 4 L-8 13 C-8 15 -5 16 -4 14 '
         'L0 7 L4 14 C5 16 8 15 8 13 L5 4 L5 -1 C8 0 11 -1 11 -3 C11 -6 6 -7 4 -8 C5 -10 4 -14 0 -14 Z"/>'
         '<rect x="-4" y="-18" width="8" height="5" fill="#e9dfa8" opacity=".9" style="stroke:none"/></g>')


# ---------- El espumillón de la cabecera ----------

# Las bolas que cuelgan del espumillón: (sitio en % del ancho, color, radio, giro, hilo). Con hilo largo cuelgan de un
# clavo; con hilo corto, del punto más bajo de una guirnalda. Tamaños, colores y giros distintos, para que parezca
# puesto a mano.
BOLAS_CABECERA = ((1.5, "#2e8b3e", 7, 6, 14, "clavo"), (12.5, "#2c4fb8", 8, 6, 3, "fondo"), (25, ORO, 9, -4, 16, "clavo"),
                  (37.5, "#d62f2f", 7, 9, 3, "fondo"), (50, "#2e8b3e", 9, 3, 8, "clavo"), (62.5, "#2c4fb8", 8, -7, 3, "fondo"),
                  (75, "#d62f2f", 9, 5, 16, "clavo"), (87.5, ORO, 7, -6, 3, "fondo"), (98.5, "#d62f2f", 8, -8, 14, "clavo"))


def _bola_colgada(x, color, r, giro, hilo, arriba):
    """Una bola con su enganche y su hilo, colgada desde `arriba` (una medida CSS desde lo alto de la franja)."""
    alto = hilo + 4 + 2 * r + 2
    return (f'<svg class="bola-cabecera" style="left:{x}%;top:{arriba};width:{2 * r + 6}px;height:{alto}px;transform:translateX(-50%) rotate({giro}deg)" '
            f'viewBox="{-r - 3} 0 {2 * r + 6} {alto}" aria-hidden="true" focusable="false">'
            f'<path d="M0 0 L0 {hilo}" style="fill:none;stroke:var(--tinta-2);stroke-width:1"/>'
            f'<rect x="-2.6" y="{hilo}" width="5.2" height="4" rx="1" fill="#b9bcc4" style="stroke:var(--tinta);stroke-width:1"/>'
            f'<circle cx="0" cy="{hilo + 4 + r}" r="{r}" fill="{color}" style="stroke:var(--tinta);stroke-width:1.3"/>'
            f'<path d="M{-r * 0.55:.1f} {hilo + 4 + r * 0.7:.1f} Q{-r * 0.4:.1f} {hilo + 4 + r * 0.3:.1f} {-r * 0.05:.1f} {hilo + 4 + r * 0.25:.1f}" '
            f'style="fill:none;stroke:#ffffff;stroke-width:1.6;stroke-linecap:round;opacity:.8"/></svg>')


def espumillon():
    """La guirnalda de espumillón, con sus bolas, que cuelga por encima de la cabecera en las vacaciones de Navidad
    (las mismas fechas que el gorro, vineta.navidad; ADR 0117). La guirnalda se estira a lo ancho; las bolas no, para
    que no se deformen."""
    # cuatro guirnaldas de clavo a clavo (0, 25, 50, 75 y 100 %): el espumillón dorado y, más corto, uno rojo
    oro = "M0 3 " + " ".join(f"Q{50 + 100 * k} 58 {100 + 100 * k} 3" for k in range(4))
    rojo = "M0 3 " + " ".join(f"Q{50 + 100 * k} 40 {100 + 100 * k} 3" for k in range(4))
    tira = lambda d, color, oscuro: (
        f'<path d="{d}" style="fill:none;stroke:{color};stroke-width:9;stroke-linecap:round;opacity:.45" vector-effect="non-scaling-stroke"/>'
        f'<path d="{d}" style="fill:none;stroke:{color};stroke-width:11;stroke-dasharray:1.4 2.6" vector-effect="non-scaling-stroke"/>'
        f'<path d="{d}" style="fill:none;stroke:{oscuro};stroke-width:2" vector-effect="non-scaling-stroke"/>')
    guirnalda = ('<svg class="guirnalda" viewBox="0 0 400 48" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
                 f'{tira(oro, ORO, "#b8860b")}{tira(rojo, "#d62f2f", "#a81f24")}</svg>')
    # el punto más bajo de cada guirnalda dorada, a medio camino entre el clavo (3) y el control (58): 30,5 de 48, que
    # en los 2,4rem de alto de la guirnalda son 0,64 de su alto
    bolas = "".join(_bola_colgada(x, c, r, g, h, "0.1rem" if donde == "clavo" else "1.45rem") for x, c, r, g, h, donde in BOLAS_CABECERA)
    return f'<div class="espumillon" aria-hidden="true">{guirnalda}{bolas}</div>'


# Los copos de cada capa, en una baldosa que se repite: la de atrás, más pequeña y lenta
COPOS = [(180, 170, [(12, 20, 1.6), (58, 96, 2), (95, 34, 1.4), (131, 140, 1.8), (164, 72, 1.5), (30, 150, 1.4), (108, 112, 1.6)]),
         (260, 230, [(24, 60, 3), (88, 170, 2.6), (142, 28, 3.4), (201, 118, 2.8), (240, 204, 3.2), (56, 215, 2.4)])]


def nieve(sitio):
    """La nieve de los números del 24 y el 25 de diciembre (ADR 0117): dos capas de copos que caen por detrás del texto de `sitio`
    (la cabecera o la felicitación). En la cabecera llega hasta el filete, donde cuaja. La mueve diario.css, sin programa."""
    capas = ""
    for i, (ancho, alto, copos) in enumerate(COPOS, 1):
        ident = f"copos-{sitio}-{i}"
        puntos = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in copos)
        capas += (f'<svg class="copos copos-{i}" aria-hidden="true" focusable="false"><pattern id="{ident}" width="{ancho}" height="{alto}" '
                  f'patternUnits="userSpaceOnUse">{puntos}</pattern><rect width="100%" height="100%" fill="url(#{ident})"/></svg>')
    caen = f'<div class="nieve" aria-hidden="true">{capas}</div>'
    if sitio != "cabecera":
        return caen
    return (f'<div class="nevada" aria-hidden="true">{caen}<svg class="cuajada" viewBox="0 0 400 20" preserveAspectRatio="none" focusable="false">'
            '<path d="M0 20 L0 10 Q22 3 48 8 T104 9 T150 6 T206 11 T262 7 T312 10 T360 5 T400 10 L400 20 Z"/></svg></div>')


def escena(nombre, ano=None, rotulo="Diario de IA Educativa"):
    """El dibujo de una fiesta (`navidad`, `ano`, `reyes`), de las uvas del especial del 31 (`uvas`) o de la inocentada
    del 28 de diciembre (`pizarra`), en SVG."""
    p = []
    suelo = f'<path class="t fino" d="M14 {SUELO} L386 {SUELO}"/>'
    if nombre == "navidad":   # adornando el árbol: Tiza celebra, Algoritmo cuelga una bola
        arbol = (f'<path d="M200 118 L150 196 L170 196 L136 252 L160 252 L122 318 L278 318 L240 252 L264 252 L230 196 L250 196 Z" '
                 f'fill="{VERDE}" style="{TINTA}"/><rect class="mueble" x="190" y="318" width="20" height="14" style="{TINTA}"/>')
        p += [suelo, arbol, bola(178, 214, "fr"), bola(222, 236, "fz"), bola(168, 280, "fz"), bola(232, 292, "fr"),
              f'<circle cx="206" cy="174" r="6" fill="{ORO}" style="{TINTA}"/>', estrella(200, 112, 17),
              regalo(140, SUELO, 34, 26, "fr"), regalo(258, SUELO, 30, 22, "fz")]
        t, _ = V.tiza(78, "derecha", "riendo", "arriba", True)
        a, mano = V.algoritmo(316, "izquierda", "contento", "sostener", True)
        p += [t, a, bola(mano[0], mano[1] + 10, "fr")]
    elif nombre == "ano":   # el brindis, con el año nuevo en una guirnalda
        guirnalda = (f'<path d="M40 64 Q200 100 360 64" style="fill:none;stroke:var(--tinta-2);stroke-width:1.8"/>'
                     + "".join(f'<path class="{"fr" if i % 2 else "fz"}" d="M{x - 13} {y} L{x + 13} {y} L{x} {y + 30} Z" style="{TINTA};stroke-width:1.6"/>'
                               f'<text x="{x}" y="{y + 15}" text-anchor="middle" style="fill:var(--papel);font:700 14px Newsreader, Georgia, serif">{ch}</text>'
                               for i, (x, y, ch) in enumerate(zip((122, 174, 226, 278), (78, 86, 86, 78), str(ano or "")))))
        p += [suelo, guirnalda, confeti([(40, 190, 20), (90, 230, -30), (352, 200, 40), (316, 248, -15), (60, 286, 60), (344, 296, 10),
                                         (110, 176, -50), (296, 180, 25)])]
        t, mt = V.tiza(146, "derecha", "riendo", "sostener", True)
        a, ma = V.algoritmo(256, "izquierda", "contento", "sostener", True)
        p += [t, a, copa(mt[0] + 2, mt[1] + 6, 14), copa(ma[0] - 2, ma[1] + 6, -14),
              f'<path class="r" d="M196 {mt[1] - 46} L190 {mt[1] - 58} M204 {mt[1] - 48} L210 {mt[1] - 60} M200 {mt[1] - 50} L200 {mt[1] - 64}"/>']
    elif nombre == "reyes":   # los tres Reyes Magos en desfile hacia la estrella, cada uno con su regalo
        # Tiza y Algoritmo, y de tercer rey el borrador de la pizarra, compañero de la tiza (Juanjo pidió los tres
        # Reyes, 03-12-2026, y dejó la forma al agente). Oro, incienso y mirra, en ese orden.
        p += [suelo, estrella(370, 112, 15, cola=True)]
        t, mt = V.tiza(64, "derecha", "contento", "sostener")
        b, mb = borrador(184, "derecha", "riendo", "sostener")
        a, ma = V.algoritmo(298, "derecha", "contento", "sostener")
        p += [t, b, a, cofre(mt[0] + 4, mt[1] + 12), incensario(mb[0] + 4, mb[1] + 12), frasco(ma[0] + 4, ma[1] + 12)]
        for quien, cx in (("tiza", 64), ("borrador", 184), ("algoritmo", 298)):
            x, y, w = _cabeza(quien, cx)
            p.append(corona(x, y, w))
    elif nombre == "pizarra":   # la inocentada del 28-12 (ADR 0118): Tiza escribe el diario a mano, Algoritmo lo borra
        pizarra = (f'<rect class="mueble" x="52" y="96" width="300" height="168" rx="4" style="stroke:var(--tinta);stroke-width:2.5"/>'
                   f'<rect x="62" y="106" width="280" height="148" fill="#2f4a3a" style="stroke:var(--tinta);stroke-width:1.5"/>'
                   f'<text x="76" y="138" textLength="{min(262, 11 * len(rotulo))}" lengthAdjust="spacingAndGlyphs" style="fill:#f1f1ec;font:italic 600 21px Newsreader, Georgia, serif">{rotulo}</text>'
                   f'<path d="M76 160 Q90 154 104 160 T132 160 T160 160 T188 160 M76 178 Q88 172 100 178 T124 178 T148 178" '
                   f'style="fill:none;stroke:#f1f1ec;stroke-width:2;stroke-linecap:round;opacity:.85"/>'
                   # lo que ya ha borrado Algoritmo: manchas de polvo de tiza
                   f'<path d="M232 150 Q262 142 292 152 Q318 160 330 150 M236 170 Q266 162 300 172 Q320 178 332 168 M240 188 Q270 182 306 192" '
                   f'style="fill:none;stroke:#f1f1ec;stroke-width:10;stroke-linecap:round;opacity:.16"/>'
                   f'<path d="M62 264 L342 264" style="stroke:var(--tinta);stroke-width:5;stroke-linecap:round"/>')
        p += [suelo, pizarra]
        t, mt = V.tiza(112, "derecha", "orgulloso", "senalar")
        a, ma = V.algoritmo(300, "izquierda", "agotado", "senalar")
        p += [t, a, f'<g transform="translate({ma[0] - 4:.1f} {ma[1] - 2:.1f}) rotate(-24)" style="{TINTA};stroke-width:1.6">'
                    f'<rect x="-16" y="-9" width="32" height="12" rx="3" fill="#c98d55"/><rect x="-17" y="3" width="34" height="6" rx="2" fill="#5d6472"/></g>']
    elif nombre == "uvas":   # el 31: las doce uvas delante del reloj del campanario, a punto de dar las doce
        torre = (f'<path class="mueble" d="M160 332 L160 150 L200 112 L240 150 L240 332 Z" style="stroke:var(--tinta-2);stroke-width:1.8"/>'
                 f'<circle class="fa" cx="200" cy="176" r="24" style="{TINTA}"/>'
                 + "".join(f'<path d="M{200 + 20 * c:.1f} {176 + 20 * s:.1f} L{200 + 17 * c:.1f} {176 + 17 * s:.1f}" style="fill:none;stroke:var(--tinta);stroke-width:1.6"/>'
                           for c, s in ((0, -1), (1, 0), (0, 1), (-1, 0)))
                 + f'<path d="M200 176 L200 162 M200 176 L197 158" style="fill:none;{TINTA}"/>'
                 f'<path class="fondo" d="M184 214 L184 250 Q200 236 216 250 L216 214 Z"/>')
        estrellas = "".join(f'<circle cx="{x}" cy="{y}" r="1.8" style="fill:var(--tinta-2)"/>' for x, y in ((60, 132), (110, 112), (300, 118), (348, 140), (270, 98)))
        p += [suelo, estrellas, torre]
        t, mt = V.tiza(96, "derecha", "contento", "sostener", True)
        a, ma = V.algoritmo(306, "izquierda", "sorprendido", "sostener", True)
        p += [t, a, racimo(mt[0] + 4, mt[1] + 8), racimo(ma[0] - 4, ma[1] + 8)]
    else:
        return ""
    arriba = 50 if nombre == "ano" else 88   # el año nuevo lleva la guirnalda por encima de los gorros
    return f'<svg class="fiesta-svg" viewBox="0 {arriba} 400 {348 - arriba}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">{"".join(p)}</svg>'


if __name__ == "__main__":   # una página para verlos: python3 fiestas.py > prueba.html
    print("<!doctype html><meta charset=utf-8><link rel=stylesheet href=comun.css><link rel=stylesheet href=diario.css><body>")
    for n in ("uvas", "navidad", "ano", "reyes", "pizarra"):
        print(f'<figure class="vineta fiesta-ilu" style="max-width:28rem">{escena(n, 2027)}<figcaption>{n}</figcaption></figure>')
