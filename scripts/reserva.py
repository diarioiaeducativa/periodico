#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Las piezas de reserva: el plan B para que no haya ningún día sin número (ADR 0021).

    scripts/reserva.py cuantas             cuántas piezas de reserva hay listas
    scripts/reserva.py faltan              cuántas faltan para tener OBJETIVO listas
    scripts/reserva.py clave               una clave libre para escribir la siguiente
    scripts/reserva.py siguiente           de qué fuente escribir la siguiente: repositorio o biblioteca
    scripts/reserva.py guardar CLAVE [repositorio|biblioteca]
                                           pasa a reserva/CLAVE/ lo que repositorio.sh o biblioteca.sh escribió con esa clave
    scripts/reserva.py caducar             retira las que pasan de CADUCA días (se escribirán otras)
    scripts/reserva.py usar AAAA-MM-DD [fallo|relleno]
                                           completa el número de esas conversaciones con el número de reserva

Una pieza de reserva es un artículo del fondo del Repositorio de VCE («Del fondo del repositorio»), desde el
08-11-2026 del fondo de la Biblioteca digital («Del fondo de la biblioteca») y, desde el 16-11-2026, del historial
de EduMedia-IAG («Del fondo de EduMedia», ADR 0077): uno por grupo, para que el número tenga siempre como mínimo un
artículo de cada grupo. Se escribe primero el del grupo que tenga menos en la reserva.
Puede caducar (el recurso cambia de dirección, desaparece o pasa a ser de pago): a los CADUCA días
sin usarse se retira y se escribe otra, y antes de usarla se comprueba que el recurso sigue
respondiendo (ADR 0028). La escribe repositorio.sh o biblioteca.sh, con su documentalista, su revisor y su
traductor, con una clave de fecha provisional (2099-01-NN) que no choca con ningún número; aquí se guarda en
reserva/CLAVE/ con su captura.

El número de reserva (ADR 0068): las piezas de reserva, la viñeta de reserva (reserva_vineta.py), «Hace un año»
escrito por adelantado (reserva_hace_un_ano.py) y el reportaje de reserva (reserva_reportaje.py). «usar» lo pone
entero o por partes, sin IA: completa el número hasta MINIMO piezas con las de reserva (se cambia la clave por la
fecha del día en el JSON y en el nombre de la captura) y, si le faltan, pone la viñeta y «Hace un año». Un número sin
ninguna pieza propia se marca con "reserva": «fallo» (la redacción no pudo prepararlo: la web lo dice y la noche
siguiente recupera las conversaciones de ese día, noche.sh) o «relleno» (no había nada que contar: no dice nada). Lo
lanza noche.sh cada noche con «relleno», antes de traducir, y los planes B (reserva de las 6:30 y vigilante) con
«fallo»; en estos, si faltan los avisos de los grupos, se escriben aquí, sin IA.

«usar» sale con 0 si ha puesto algo, con 4 si no hacía falta nada y con 3 si el número se queda sin piezas.
"""
import datetime
import json
import pathlib
import shutil
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
RESERVA = RAIZ / "reserva"
OBJETIVO = 6          # piezas de reserva: dos números enteros (Juanjo, 15-11-2026; antes 3)
MINIMO = 3            # piezas que lleva como mínimo cada número: lo que falte, de la reserva (Juanjo, 15-11-2026)
CADUCA = 60           # días sin usarse: se retira y se escribe otra (Juanjo, 06-11-2026)
CADUCA_TIPO = {"edumedia": 30}   # las herramientas de imagen y vídeo cambian antes de precio y condiciones (ADR 0077)
TRADUCCIONES = ("ca", "gl", "eu", "en")   # los idiomas a los que se traduce (scripts/idiomas.py, ADR 0026)
PREFIJO = "2099-01-"  # las claves provisionales: una fecha que nunca será un número
TIPOS = ("edumedia", "biblioteca", "repositorio")   # las fuentes de la reserva, en este orden a la par
# La carpeta del número adonde va cada tipo, que es también el nombre de su archivo en reserva/CLAVE/: la pieza de
# EduMedia es una pieza más de la edición del día (ediciones/FECHA.json), en la sección Multimedia (ADR 0077)
CARPETA = {"repositorio": "repositorio", "biblioteca": "biblioteca", "edumedia": "ediciones"}


def tipo(d):
    """repositorio, biblioteca o edumedia, según lo que guarde la reserva."""
    if (d / "biblioteca.json").exists():
        return "biblioteca"
    return "edumedia" if (d / "ediciones.json").exists() else "repositorio"


def principal(d):
    return d / f"{CARPETA[tipo(d)]}.json"


def caduca(d):
    return CADUCA_TIPO.get(tipo(d), CADUCA)


def escrita(d):
    """La fecha en que se escribió (escrita.txt; si falta, la del archivo)."""
    try:
        return datetime.date.fromisoformat((d / "escrita.txt").read_text().strip())
    except (OSError, ValueError):
        return datetime.date.fromtimestamp(principal(d).stat().st_mtime)


def listas():
    """Las reservas vigentes con alguna pieza, la más antigua primero."""
    out = []
    hoy = datetime.date.today()
    for d in sorted(RESERVA.glob(PREFIJO + "*")):
        f = principal(d)
        try:
            if json.loads(f.read_text()).get("piezas") and (hoy - escrita(d)).days <= caduca(d):
                out.append(d)
        except (OSError, ValueError):
            pass
    return out


def retirar(d, motivo):
    viejo = RESERVA / "retiradas" / d.name
    viejo.parent.mkdir(exist_ok=True)
    shutil.rmtree(viejo, ignore_errors=True)
    shutil.move(str(d), viejo)
    (viejo / "motivo.txt").write_text(f"{datetime.date.today().isoformat()}: {motivo}\n")
    print(f"reserva: {d.name} retirada ({motivo})")


def lo_que_presenta(d):
    """Las direcciones de lo que presenta cada pieza de una reserva: el recurso, el documento o la herramienta (las
    mismas que comprueba vigente()). Las fuentes que solo respaldan un dato no cuentan: una licencia o una página
    de ayuda salen en muchas piezas."""
    urls = set()
    for p in json.loads(principal(d).read_text()).get("piezas", []):
        urls |= {r.get("url") for r in p.get("recursos", [])}
        urls |= {(p.get("documento") or {}).get("url"), (p.get("herramienta") or {}).get("url")}
    return {u for u in urls if u}


def mensajes_de(p):
    """Los mensajes de los grupos de los que sale una pieza, como (grupo, id)."""
    m = p.get("mensaje")
    return {(x["grupo"], int(x["id"])) for x in (m if isinstance(m, list) else [m] if m else [])
            if isinstance(x, dict) and x.get("grupo") and str(x.get("id", "")).isdigit()}


def mensajes_publicados():
    """De cada mensaje de los grupos del que ha salido una pieza publicada, la clave y el titular de la pieza."""
    out = {}
    for carpeta in ("ediciones", "biblioteca", "repositorio", "hace-un-ano"):
        for f in sorted((RAIZ / carpeta).glob("*.json")):
            if f.stem >= PREFIJO[:4]:
                continue
            try:
                piezas = json.loads(f.read_text()).get("piezas", [])
            except ValueError:
                continue
            for p in piezas:
                for m in mensajes_de(p):
                    out.setdefault(m, {"clave": f"pieza:{f.stem}/{p.get('id')}", "titular": p.get("titular", "")})
    return out


def ya_publicada(d, docs=None, mensajes=None):
    """Si el diario ya ha publicado lo que presenta la reserva, con otra pieza (ADR 0105): la pieza que lo hace
    ({"clave", "titular"}), o None. Dos señales seguras, sin IA: la dirección de lo que presenta (normalizada como
    en scripts/antecedentes.py) o el mismo mensaje de los grupos del que sale."""
    from antecedentes import URL, norma_url
    from buscar import documentos
    mensajes = mensajes if mensajes is not None else mensajes_publicados()
    for p in json.loads(principal(d).read_text()).get("piezas", []):
        for m in mensajes_de(p):
            if m in mensajes:
                return mensajes[m]
    mias = {norma_url(u) for u in lo_que_presenta(d)}
    if not mias:
        return None
    # La portada de un sitio (sin ruta, como notebook.google.com) la enlazan muchas piezas que solo nombran la
    # herramienta de pasada: sola no prueba nada. Cuenta si además el titular o la entradilla de la pieza publicada
    # nombran lo que presenta la reserva. El 01-12-2026, una pieza sobre los resúmenes en vídeo de Gemini Notebook se
    # retiró por un cómic de la tabla periódica que enlazaba esa portada.
    portadas = {u for u in mias if "/" not in u}
    concretas = mias - portadas
    nombres = [n.lower() for n in nombres_de(d)]
    for x in docs if docs is not None else documentos():
        if x["fecha"] >= PREFIJO[:4]:   # las claves provisionales y lo que aún no ha salido
            continue
        suyas = {norma_url(u) for u in URL.findall(x["texto"])}
        if concretas & suyas:
            return x
        if portadas & suyas and any(n in (x.get("titular", "") + " " + x.get("entradilla", "")).lower() for n in nombres):
            return x
    return None


def nombres_de(d):
    """Los nombres de lo que presenta cada pieza de una reserva (la herramienta, el recurso, el documento)."""
    out = set()
    for p in json.loads(principal(d).read_text()).get("piezas", []):
        out.add((p.get("herramienta") or {}).get("nombre"))
        out.add((p.get("documento") or {}).get("titulo"))
        out |= {r.get("nombre") or r.get("titulo") for r in p.get("recursos", [])}
    return {n.strip() for n in out if n and len(n.strip()) >= 3}


def caducar():
    """Retira lo que ha caducado y, desde el 29-11-2026, lo que el diario ya ha publicado por otro lado mientras
    esperaba (ADR 0105): lo lanza reserva.sh cada mañana, con el número ya publicado, antes de escribir lo que
    falte, así que lo retirado se repone ese mismo día. También antes de usar una (poner_una)."""
    hoy = datetime.date.today()
    docs = mensajes = None
    for d in sorted(RESERVA.glob(PREFIJO + "*")):
        if not principal(d).exists():
            continue
        if (hoy - escrita(d)).days > caduca(d):
            retirar(d, f"escrita el {escrita(d)}, pasa de {caduca(d)} días")
            continue
        try:
            if docs is None:
                from buscar import documentos
                docs, mensajes = documentos(), mensajes_publicados()
            x = ya_publicada(d, docs, mensajes)
        except Exception as e:   # sin esta comprobación, la reserva sigue como antes
            print(f"reserva: no se ha podido comprobar si {d.name} ya está publicada ({type(e).__name__}: {e})")
            continue
        if x:
            retirar(d, f"lo que presenta ya está publicado o preparado en {x['clave']} («{x['titular'][:80]}»)")


def vigente(d):
    """Que cada recurso, o el documento, siga respondiendo en su dirección (sin IA, para que el plan B
    sea rápido)."""
    import reserva_reportaje   # noqa: E402 — la misma comprobación de enlaces
    for p in json.loads(principal(d).read_text()).get("piezas", []):
        urls = [r.get("url") for r in p.get("recursos", [])] + [(p.get("documento") or {}).get("url")] + \
            [(p.get("herramienta") or {}).get("url")]
        for u in urls:
            if u and not reserva_reportaje.responde(u):
                return False, f"{u} no responde"
    return True, ""


def siguiente():
    """La fuente de la siguiente pieza: la que tenga menos en la reserva; a la par, en el orden de TIPOS."""
    n = {t: 0 for t in TIPOS}
    for d in listas():
        n[tipo(d)] += 1
    return min(TIPOS, key=lambda t: n[t])


def mover_dibujos(origen_clave, destino_clave, de, a):
    """Los dibujos de las piezas (ilustraciones/ y sus traducciones) de la carpeta de la reserva a la
    redacción o al revés, cambiando la clave del nombre."""
    for carpeta in [RAIZ / "ilustraciones"] + [RAIZ / f"ilustraciones-{c}" for c in TRADUCCIONES]:
        sub = carpeta.name
        desde = (de / sub) if de else carpeta
        for f in desde.glob(f"{origen_clave}-*.svg"):
            hasta = (a / sub) if a else carpeta
            hasta.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), hasta / f.name.replace(origen_clave, destino_clave))


def clave_libre():
    usadas = {d.name for d in RESERVA.glob(PREFIJO + "*")} | \
             {f.stem for c in ("repositorio", "repositorio-borrador", "biblioteca", "biblioteca-borrador",
                               "ediciones", "ediciones-borrador")
              for f in (RAIZ / c).glob(PREFIJO + "*.json")}
    for n in range(1, 32):
        k = f"{PREFIJO}{n:02d}"
        if k not in usadas:
            return k
    raise SystemExit("reserva: no quedan claves libres")


def guardar(clave, fuente="repositorio"):
    """De repositorio/ (o biblioteca/, o ediciones/ si es de EduMedia) a reserva/CLAVE/. Lo que el documentalista descartó se guarda
    igual, para que repositorio.py o biblioteca.py no vuelvan a proponerlo (cuentan reserva/ como ya
    contado)."""
    dest = RESERVA / clave
    dest.mkdir(parents=True, exist_ok=True)
    if fuente == "edumedia":   # ADR 0077: con o sin pieza se guarda, para que sus descartes no se vuelvan a proponer
        for c in ("",) + tuple(f"-{x}" for x in TRADUCCIONES):
            f = RAIZ / f"ediciones{c}" / f"{clave}.json"
            if f.exists():
                shutil.move(str(f), dest / f"ediciones{c}.json")
        if not (dest / "ediciones.json").exists():
            borrador = RAIZ / "ediciones-borrador" / f"{clave}.json"
            try:
                b = json.loads(borrador.read_text())
            except (OSError, ValueError):
                b = {}
            (dest / "ediciones.json").write_text(json.dumps(
                {"fecha": clave, "fondo": "edumedia", "piezas": [], "breves": [],
                 "descartado": list(b.get("descartado", [])) + [f"mensaje {(p.get('mensaje') or {}).get('id')}: el revisor no lo dio por bueno" for p in b.get("piezas", [])]},
                ensure_ascii=False, indent=1) + "\n")
        mover_dibujos(clave, clave, None, dest)
        (dest / "escrita.txt").write_text(datetime.date.today().isoformat() + "\n")
        for f in [RAIZ / "ediciones-borrador" / f"{clave}.json", RAIZ / "edumedia-fondo-entrada" / f"{clave}.md"]:
            f.unlink(missing_ok=True)
        ok = json.loads((dest / "ediciones.json").read_text()).get("piezas")
        print(f"reserva: {clave} {'guardada (edumedia)' if ok else 'sin pieza (solo descartes)'}; listas: {len(listas())}")
        return 0 if ok else 2
    if fuente == "biblioteca":
        for origen, nombre in [("biblioteca", "biblioteca.json")] + [(f"biblioteca-{c}", f"biblioteca-{c}.json") for c in TRADUCCIONES]:
            f = RAIZ / origen / f"{clave}.json"
            if f.exists():
                shutil.move(str(f), dest / nombre)
        # Si el revisor no dio nada por bueno, biblioteca.sh borra el archivo: los candidatos se apuntan
        # igual como descartados, desde el borrador, para que biblioteca.py no los vuelva a proponer
        borrador = RAIZ / "biblioteca-borrador" / f"{clave}.json"
        if not (dest / "biblioteca.json").exists() and borrador.exists():
            try:
                b = json.loads(borrador.read_text())
            except ValueError:
                b = {}
            descartes = list(b.get("descartado", [])) + [
                f"mensaje {(p.get('mensaje') or {}).get('id')}: el revisor no lo dio por bueno"
                for p in b.get("piezas", [])]
            (dest / "biblioteca.json").write_text(json.dumps({"fecha": clave, "piezas": [], "descartado": descartes},
                                                             ensure_ascii=False, indent=1) + "\n")
        mover_dibujos(clave, clave, None, dest)
        (dest / "escrita.txt").write_text(datetime.date.today().isoformat() + "\n")
        for c in ("biblioteca-borrador", "biblioteca-entrada"):
            for f in (RAIZ / c).glob(f"{clave}*"):
                f.unlink()
        ok = (dest / "biblioteca.json").exists() and json.loads((dest / "biblioteca.json").read_text()).get("piezas")
        print(f"reserva: {clave} {'guardada (biblioteca)' if ok else 'sin pieza (solo descartes)'}; listas: {len(listas())}")
        return 0 if ok else 2
    for origen, nombre in [("repositorio", "repositorio.json")] + [(f"repositorio-{c}", f"repositorio-{c}.json") for c in TRADUCCIONES]:
        f = RAIZ / origen / f"{clave}.json"
        if f.exists():
            shutil.move(str(f), dest / nombre)
    (dest / "escrita.txt").write_text(datetime.date.today().isoformat() + "\n")
    for f in (RAIZ / "repositorio" / "capturas").glob(f"{clave}-*.jpg"):
        (dest / "capturas").mkdir(exist_ok=True)
        shutil.move(str(f), dest / "capturas" / f.name)
    for c in ("repositorio-borrador", "repositorio-entrada"):
        for f in (RAIZ / c).glob(f"{clave}.*"):
            f.unlink()
    ok = (dest / "repositorio.json").exists() and json.loads((dest / "repositorio.json").read_text()).get("piezas")
    print(f"reserva: {clave} {'guardada (repositorio)' if ok else 'sin pieza (solo descartes)'}; listas: {len(listas())}")
    return 0 if ok else 2


def piezas_del_dia(fecha):
    n = 0
    f = RAIZ / "ediciones" / f"{fecha}.json"
    if f.exists():
        d = json.loads(f.read_text())
        n += len(d.get("piezas", [])) if d.get("hay_edicion") else 0
    for c in ("biblioteca", "repositorio"):
        g = RAIZ / c / f"{fecha}.json"
        if g.exists():
            n += len(json.loads(g.read_text()).get("piezas", []))
    return n


GRUPOS = ("chatgpt", "vce", "edumedia")   # cada número lleva como mínimo una pieza de cada grupo (Juanjo, 16-11-2026)


def grupos_del_dia(fecha):
    """Los grupos que ya tienen pieza en el número de esas conversaciones."""
    out = set()
    for c in ("ediciones", "biblioteca", "repositorio"):
        g = RAIZ / c / f"{fecha}.json"
        if g.exists():
            d = json.loads(g.read_text())
            if c != "ediciones" or d.get("hay_edicion"):
                out |= {p.get("grupo") for p in d.get("piezas", [])}
    return out


def grupos_de(r):
    """Los grupos de las piezas de una reserva."""
    try:
        return {p.get("grupo") for p in json.loads(principal(r).read_text()).get("piezas", [])}
    except (OSError, ValueError):
        return set()


def titulares(fecha):
    out = []
    for c in ("ediciones", "biblioteca", "repositorio"):
        g = RAIZ / c / f"{fecha}.json"
        if g.exists():
            d = json.loads(g.read_text())
            if c != "ediciones" or d.get("hay_edicion"):
                out += [p.get("titular", "").rstrip(".") for p in d.get("piezas", []) if p.get("titular")]
    return out


def avisos(fecha, fallo):
    """Los avisos de los grupos sin IA, si el agente no los escribió: los titulares del número y, si
    la redacción falló, que las noticias de ayer salen mañana. El bot les pone la cabecera, el
    enlace y la imagen del número."""
    publica = (datetime.date.fromisoformat(fecha) + datetime.timedelta(days=1)).isoformat()
    f = RAIZ / "avisos" / f"{publica}.json"
    try:
        if json.loads(f.read_text()).get("avisos"):
            return
    except (OSError, ValueError):
        pass
    puntos = titulares(fecha)[:3 if not fallo else 2]
    if fallo:
        puntos.append("Las noticias de los grupos de ayer no han podido salir hoy por un fallo de la redacción del diario: salen mañana, junto con las de hoy")
    if len(puntos) < 2:
        puntos.append("Todas las piezas, con sus fuentes, en el diario")
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps({"fecha": publica, "avisos": {g: {"saludo": "Buenos días.", "puntos": puntos}
                                                           for g in ("chatgpt", "vce", "edumedia")}},
                            ensure_ascii=False, indent=2) + "\n")


TITULARES = {}   # clave de la pieza de reserva puesta -> sus titulares, para el informe del día (ADR 0069)


def poner_una(fecha, solo_grupos_que_faltan=False):
    """Añade al número de esas conversaciones una pieza de reserva vigente: primero la más antigua de un grupo que
    aún no tiene pieza en el número (ADR 0076) y, si no hay, la más antigua. Con solo_grupos_que_faltan, solo
    una de un grupo que falte. Devuelve su clave, o None si no queda ninguna que valga. Las que ya no responden
    se retiran por el camino."""
    caducar()
    faltan = set(GRUPOS) - grupos_del_dia(fecha)
    candidatas = [d for d in listas() if grupos_de(d) & faltan]
    if not solo_grupos_que_faltan:
        candidatas += [d for d in listas() if d not in candidatas]
    r = None
    for d in candidatas:
        ok, porque = vigente(d)
        if ok:
            r = d
            break
        retirar(d, porque)
    if r is None:
        return None
    clave = r.name
    t = CARPETA[tipo(r)]
    for nombre, destino in [(f"{t}.json", t)] + [(f"{t}-{c}.json", f"{t}-{c}") for c in TRADUCCIONES]:
        f = r / nombre
        if not f.exists():
            # Sin esa traducción (las escritas antes de añadir el idioma): si el día ya tiene su archivo en ese idioma,
            # la pieza va en castellano, porque si no esa edición la perdería (15-11-2026)
            if destino != t and (RAIZ / destino / f"{fecha}.json").exists():
                f = r / f"{t}.json"
            else:
                continue
        d = json.loads(f.read_text().replace(clave, fecha))   # la fecha y el nombre de la captura
        d["fecha"] = fecha
        g = RAIZ / destino / f"{fecha}.json"
        if g.exists():   # el día ya tenía un archivo (sus piezas o solo descartes): se le añaden las piezas
            viejo = json.loads(g.read_text())
            viejo["piezas"] = viejo.get("piezas", []) + d.get("piezas", [])
            d = viejo
        elif t == "ediciones":   # un día sin edición: solo la pieza, sin los descartes ni el repaso de la reserva
            d = {"fecha": fecha, "motivo": "", "piezas": d.get("piezas", []), "breves": []}
        if t == "ediciones":   # la pieza de EduMedia hace que el día tenga edición, aunque la redacción no la diera
            d["hay_edicion"] = True
        g.parent.mkdir(exist_ok=True)
        g.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    for f in (r / "capturas").glob("*.jpg"):
        (RAIZ / "repositorio" / "capturas").mkdir(parents=True, exist_ok=True)
        shutil.move(str(f), RAIZ / "repositorio" / "capturas" / f.name.replace(clave, fecha))
    mover_dibujos(clave, fecha, r, None)
    titulares_ = [p.get("titular", "") for p in json.loads((r / f"{t}.json").read_text()).get("piezas", [])]
    shutil.rmtree(r)
    TITULARES[clave] = titulares_
    return clave


def usar(fecha, motivo="fallo"):
    """El número de reserva (ADR 0068), entero o por partes: completa el número hasta MINIMO piezas con las de
    reserva (antes las de los grupos que no tienen pieza) y, si sigue faltando algún grupo y la reserva tiene de ese
    grupo, también esa; si le faltan, pone la viñeta y «Hace un año» de reserva. Un número sin ninguna pieza propia se
    marca con `motivo` («fallo»: la web lo dice y la noche siguiente recupera ese día; «relleno»: no dice nada).
    Sale con 0 si ha puesto algo, con 4 si no hacía falta nada y con 3 si el número se queda sin piezas."""
    propias = piezas_del_dia(fecha)
    puestas = []
    while piezas_del_dia(fecha) < MINIMO:
        clave = poner_una(fecha)
        if not clave:
            break
        puestas.append(clave)
    # Y, aunque ya tenga MINIMO, una de cada grupo que siga sin pieza, si la reserva tiene de ese grupo (ADR 0076).
    # Si el número no tiene ninguna pieza propia, no: es un número de reserva y no se gasta más de la cuenta.
    while propias:
        clave = poner_una(fecha, solo_grupos_que_faltan=True)
        if not clave:
            break
        puestas.append(clave)
    import reserva_vineta   # noqa: E402 — la viñeta y «Hace un año» de reserva, si al número le faltan
    import reserva_hace_un_ano   # noqa: E402
    otras = [x for x in (reserva_vineta.usar(fecha), reserva_hace_un_ano.usar(fecha)) if x]
    if puestas:
        ed = RAIZ / "ediciones" / f"{fecha}.json"
        d = json.loads(ed.read_text()) if ed.exists() else {"fecha": fecha, "hay_edicion": False, "piezas": [], "breves": []}
        if not propias:
            d["reserva"] = motivo
        d["piezas_reserva"] = d.get("piezas_reserva", []) + puestas
        d["titulares_reserva"] = d.get("titulares_reserva", []) + [x for c in puestas for x in TITULARES.get(c, [])]
        d["motivo"] = (d.get("motivo") + " · " if d.get("motivo") else "") + \
            f"{len(puestas)} pieza(s) de reserva ({', '.join(puestas)}; {motivo if not propias else 'para completar'})"
        ed.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    if motivo == "fallo":   # en los planes B no hay agente que escriba los avisos: se escriben aquí, sin IA
        avisos(fecha, not propias)
    hecho = puestas + otras
    if hecho:
        print(f"reserva: el número del {fecha} tenía {propias} pieza(s); se le ha puesto {', '.join(hecho)}; "
              f"quedan {len(listas())} piezas de reserva")
        return 0 if propias or puestas else 3
    if not propias:
        print("reserva: no queda ninguna pieza de reserva", file=sys.stderr)
        return 3
    print(f"reserva: el número del {fecha} ya tiene {propias} pieza(s); no hace falta la reserva")
    return 4


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "cuantas":
        print(len(listas()))
    elif orden == "caducar":
        caducar()
    elif orden == "faltan":
        print(max(0, OBJETIVO - len(listas())))
    elif orden == "clave":
        print(clave_libre())
    elif orden == "siguiente":
        print(siguiente())
    elif orden == "guardar" and len(sys.argv) in (3, 4) and (sys.argv[3:] or ["repositorio"])[0] in TIPOS:
        sys.exit(guardar(sys.argv[2], (sys.argv[3:] or ["repositorio"])[0]))
    elif orden == "usar" and len(sys.argv) in (3, 4) and (sys.argv[3:] or ["fallo"])[0] in ("fallo", "relleno"):
        codigo = usar(sys.argv[2], (sys.argv[3:] or ["fallo"])[0])
        # El sábado, el número del domingo lleva siempre reportaje: si la noche no llegó a hacerlo,
        # el de reserva (ADR 0028). No cambia lo que se responde sobre las piezas.
        if datetime.date.fromisoformat(sys.argv[2]).weekday() == 5:
            import reserva_reportaje   # noqa: E402
            reserva_reportaje.usar(sys.argv[2])
        sys.exit(codigo)
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
