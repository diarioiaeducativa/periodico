#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""El lector de webs y PDF de los agentes del diario (ADR 0127).

Un servicio aparte (contenedor `diario-ia-educativa-lector`), sin claves, sin carpetas del diario y sin salida a la red de
casa: abre lo que WebFetch no sabe leer, un PDF (`pdftotext`) o una página que se dibuja con JavaScript (Chromium sin
pantalla), y devuelve solo el texto. Los agentes lo piden con la herramienta `leer_web` de scripts/buscar-mcp.py.

    POST /leer   {"url": "…", "buscar": "palabras" (opcional), "desde": 0 (opcional)}   →   {"texto": "…"} o {"error": "…"}

- **Nada de la red de casa**: todo, también las redirecciones y lo que cargue la página, sale por un proxy propio
  (`Puerta`) que resuelve el nombre, solo deja pasar direcciones públicas en los puertos 80 y 443 y se conecta a la
  misma dirección que ha comprobado.
- **No se salta a quien no quiere lectura automática**: cumple robots.txt (el grupo de Claude-User o, si no lo hay, el
  general), no insiste ante un 401, 402, 403, 429 o 451 ni ante una comprobación contra robots, no disimula que es un
  navegador automático y tiene una lista de webs que ya se sabe que no lo permiten (`NO_LEER`).
"""
import collections
import http.server
import ipaddress
import json
import re
import select
import socket
import socketserver
import subprocess
import tempfile
import threading
import time
import unicodedata
import urllib.parse

import requests
from playwright.sync_api import Error as ErrorNavegador
from playwright.sync_api import sync_playwright

TOPE_TEXTO = 40_000          # caracteres por respuesta: cabe en lo que un agente acepta de una herramienta
TOPE_BYTES = 40 * 2 ** 20    # lo que se descarga de un archivo
TOPE_CONEXION = 80 * 2 ** 20
GUARDADO = 3600              # segundos que se recuerda una página, para seguir leyéndola por tramos
# Un navegador automático que dice que lo es: quien no lo quiera puede rechazarlo
AGENTE = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/140.0.0.0 Safari/537.36"
# Webs que responden 402 o 403 a WebFetch (apuntes de los agentes de diciembre de 2026) o que no lo permiten
NO_LEER = {"oecd.org", "nytimes.com", "wired.com", "x.com", "twitter.com", "academia.edu", "unesdoc.unesco.org",
           "sciencedirect.com", "degruyter.com", "midjourney.com", "cadenaser.com", "merriam-webster.com", "nfer.ac.uk",
           "educationendowmentfoundation.org.uk", "consilium.europa.eu", "lavanguardia.com", "accessnewswire.com",
           "thenewstack.io", "repositori.educacio.gencat.cat"}
RETO = re.compile(r"just a moment|un momento…|attention required|access denied|verif(y|ying) you are human|are you a robot|"
                  r"comprobando (que|si) (eres|es) humano|captcha", re.I)
navegadores = threading.Semaphore(2)
memoria, cerrojo = collections.OrderedDict(), threading.Lock()


class NoSePuede(Exception):
    """Lo que se le explica al agente."""


# ------------------------------------------------------------------ la puerta: solo a direcciones públicas

def publica(ip):
    d = ipaddress.ip_address(ip.split("%")[0])
    d = getattr(d, "ipv4_mapped", None) or d
    if isinstance(d, ipaddress.IPv6Address) and (d.sixtofour or d.teredo or d in ipaddress.ip_network("64:ff9b::/96")):
        return False   # una IPv4 escondida dentro de una IPv6
    return d.is_global and not d.is_multicast


def direccion(nombre, puerto):
    """La dirección a la que conectarse, si todas las del nombre son públicas."""
    if puerto not in (80, 443):
        raise PermissionError("puerto no permitido")
    ips = list(dict.fromkeys(x[4][0] for x in socket.getaddrinfo(nombre, puerto, type=socket.SOCK_STREAM)))
    if not ips or not all(publica(i) for i in ips):
        raise PermissionError("dirección de una red privada")
    return sorted(ips, key=lambda i: ":" in i)   # antes IPv4: el contenedor no tiene IPv6


def conectar(nombre, puerto):
    fallo = None
    for ip in direccion(nombre, puerto):
        try:
            return socket.create_connection((ip, puerto), timeout=15)
        except OSError as x:
            fallo = x
    raise fallo


class Puerta(socketserver.StreamRequestHandler):
    """Un proxy mínimo: CONNECT para https y la petición entera para http."""
    timeout = 60

    def handle(self):
        try:
            metodo, destino, _ = self.rfile.readline(65536).decode("latin-1").split()
            cabeceras = []
            while (linea := self.rfile.readline(65536)) not in (b"\r\n", b"\n", b""):
                cabeceras.append(linea)
        except (ValueError, OSError):
            return
        try:
            if metodo == "CONNECT":
                p = urllib.parse.urlsplit("//" + destino)
                fuera = conectar(p.hostname, p.port or 443)
                self.wfile.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
            else:
                p = urllib.parse.urlsplit(destino)
                if p.scheme != "http":
                    raise PermissionError("esquema no permitido")
                fuera = conectar(p.hostname, p.port or 80)
                ruta = urllib.parse.urlunsplit(("", "", p.path or "/", p.query, ""))
                quedan = [c for c in cabeceras if not c.lower().startswith((b"proxy-", b"connection:"))]
                fuera.sendall(f"{metodo} {ruta} HTTP/1.1\r\n".encode("latin-1") + b"".join(quedan) + b"Connection: close\r\n\r\n")
        except (OSError, ValueError, UnicodeError) as x:
            codigo = "403 Forbidden" if isinstance(x, PermissionError) else "502 Bad Gateway"
            try:
                self.wfile.write(f"HTTP/1.1 {codigo}\r\nX-Lector: {'privada' if codigo[0] == '4' else 'sin-respuesta'}\r\n"
                                 "Content-Length: 0\r\nConnection: close\r\n\r\n".encode())
            except OSError:
                pass
            return
        with fuera:
            self.pasar(fuera)

    def pasar(self, fuera):
        total = 0
        try:
            while total < TOPE_CONEXION:
                listos, _, _ = select.select([self.connection, fuera], [], [], 60)
                if not listos:
                    return
                for s in listos:
                    datos = s.recv(65536)
                    if not datos:
                        return
                    total += len(datos)
                    (fuera if s is self.connection else self.connection).sendall(datos)
        except OSError:
            return


class Servidor(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True


def abrir_puerta():
    s = Servidor(("127.0.0.1", 0), Puerta)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_address[1]}"


PUERTA = None


# ------------------------------------------------------------------ robots.txt

def lineas_enteras(texto, tope=3_000_000):
    """Un robots.txt enorme (el del BOE pasa de 500 KB) se corta por una línea entera: media línea, «Disallow: /», lo prohibiría todo."""
    return texto if len(texto) <= tope else texto[:texto.rfind("\n", 0, tope) + 1]


def reglas_robots(texto):
    """Las reglas (permite, patrón) del grupo de Claude-User o, si no lo hay, del general."""
    grupos, nombres, abierto = {}, [], False
    for linea in texto.lstrip("\ufeff").splitlines():
        clave, _, valor = linea.split("#")[0].partition(":")
        clave, valor = clave.strip().lower(), valor.strip()
        if clave == "user-agent":
            nombres = nombres + [valor.lower()] if abierto else [valor.lower()]
            abierto = True
            grupos.setdefault(valor.lower(), [])
        elif clave in ("allow", "disallow"):
            abierto = False
            if valor:
                for n in nombres:
                    grupos[n].append((clave == "allow", valor))
    return grupos.get("claude-user", grupos.get("*", []))


def permite(reglas, ruta):
    """La regla más larga manda; a igual largo, la que permite."""
    mejor = (0, True)
    for si, patron in reglas:
        r = re.escape(patron).replace(r"\*", ".*")
        r = r[:-2] + "$" if r.endswith(r"\$") else r
        if re.match(r, ruta):
            mejor = max(mejor, (len(patron), si))
    return mejor[1]


def robots(url):
    p = urllib.parse.urlsplit(url)
    raiz = f"{p.scheme}://{p.netloc}"
    clave = "robots " + raiz
    reglas = recordado(clave)
    if reglas is None:
        try:
            r = requests.get(raiz + "/robots.txt", headers={"User-Agent": AGENTE}, proxies=proxys(), timeout=(15, 15))
            texto = lineas_enteras(r.text) if r.status_code == 200 and "html" not in r.headers.get("Content-Type", "") else ""
        except requests.RequestException:
            texto = ""
        reglas = reglas_robots(texto)
        recordar(clave, reglas)
    return permite(reglas, urllib.parse.urlunsplit(("", "", p.path or "/", p.query, "")))


# ------------------------------------------------------------------ leer

def proxys():
    return {"http": PUERTA, "https": PUERTA}


def recordar(clave, valor):
    with cerrojo:
        memoria[clave] = (time.time(), valor)
        while len(memoria) > 60:
            memoria.popitem(last=False)


def recordado(clave):
    with cerrojo:
        t, valor = memoria.get(clave, (0, None))
    return valor if time.time() - t < GUARDADO else None


def vale(url):
    """Que se pueda pedir: http(s), de una web que lo permite."""
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise NoSePuede("La dirección tiene que empezar por http:// o https:// y no llevar usuario ni contraseña.")
    nombre = p.hostname.lower().rstrip(".")
    if any(nombre == d or nombre.endswith("." + d) for d in NO_LEER):
        raise NoSePuede(f"{nombre} no permite la lectura automática y eso no se salta. Busca otra fuente.")
    if not robots(url):
        raise NoSePuede(f"El robots.txt de {nombre} no permite leer esa página y eso no se salta. Busca otra fuente.")


def mirar_codigo(codigo, cabeceras):
    if cabeceras.get("X-Lector") == "privada":
        raise NoSePuede("Esa dirección no es de Internet o usa un puerto que no se permite.")
    if cabeceras.get("X-Lector"):
        raise NoSePuede("La web no responde o no existe.")
    if codigo in (401, 402, 403, 407, 429, 451):
        raise NoSePuede(f"La web rechaza la lectura automática o pide entrar con una cuenta ({codigo}); no se insiste. Busca otra fuente.")
    if codigo >= 400:
        raise NoSePuede(f"La web responde con un error {codigo}.")


def descargar(url):
    """Sigue las redirecciones una a una, comprobando cada destino. Devuelve (dirección final, tipo, archivo o None)."""
    s = requests.Session()
    s.trust_env = False
    for _ in range(8):
        vale(url)
        try:
            r = s.get(url, headers={"User-Agent": AGENTE, "Accept-Language": "es,ca;q=0.8,en;q=0.6"}, proxies=proxys(),
                      timeout=(20, 40), stream=True, allow_redirects=False)
        except requests.exceptions.ProxyError as x:
            if "403" in str(x):
                raise NoSePuede("Esa dirección no es de Internet o usa un puerto que no se permite.") from None
            raise NoSePuede("La web no responde o no existe.") from None
        except requests.RequestException as x:
            raise NoSePuede(f"La web no responde ({type(x).__name__}).") from None
        with r:
            if r.is_redirect:
                url = urllib.parse.urljoin(url, r.headers["Location"])
                continue
            mirar_codigo(r.status_code, r.headers)
            tipo = r.headers.get("Content-Type", "").split(";")[0].strip().lower()
            if tipo in ("text/html", "application/xhtml+xml", ""):
                return url, tipo, None
            f = tempfile.NamedTemporaryFile(dir="/tmp")
            total = 0
            try:
                for trozo in r.iter_content(65536):
                    total += len(trozo)
                    if total > TOPE_BYTES:
                        raise NoSePuede(f"El archivo pasa de {TOPE_BYTES // 2 ** 20} MB.")
                    f.write(trozo)
            except requests.RequestException:
                raise NoSePuede("La descarga se ha cortado.") from None
            f.flush()
            return url, tipo, f
    raise NoSePuede("Demasiadas redirecciones.")


def texto_pdf(f):
    try:
        r = subprocess.run(["pdftotext", "-enc", "UTF-8", f.name, "-"], capture_output=True, timeout=90)
    except subprocess.TimeoutExpired:
        raise NoSePuede("El PDF es demasiado grande para sacar su texto.") from None
    if r.returncode:
        raise NoSePuede("El PDF está protegido o dañado y no se puede leer.")
    paginas = r.stdout.decode("utf-8", "replace").split("\f")
    if paginas and not paginas[-1].strip():
        paginas.pop()
    if len("".join(paginas).split()) < 5 * max(1, len(paginas)) / 2:
        raise NoSePuede("El PDF no lleva texto: es una imagen escaneada.")
    return f"PDF de {len(paginas)} páginas", "\n\n".join(f"[página {i}]\n{p.strip()}" for i, p in enumerate(paginas, 1))


def texto_pagina(url):
    with navegadores, sync_playwright() as pw:
        nav = pw.chromium.launch(proxy={"server": PUERTA, "bypass": "<-loopback>"},
                                 args=["--force-webrtc-ip-handling-policy=disable_non_proxied_udp", "--disable-quic"])
        try:
            ctx = nav.new_context(user_agent=AGENTE, locale="es-ES", accept_downloads=False, service_workers="block",
                                  viewport={"width": 1280, "height": 1600})
            pag = ctx.new_page()
            pag.route("**/*", lambda r: r.abort() if r.request.resource_type in ("image", "media", "font") else r.continue_())
            try:
                resp = pag.goto(url, wait_until="domcontentloaded", timeout=40_000)
            except ErrorNavegador as x:
                raise NoSePuede(f"El navegador no ha podido abrir la página ({str(x).splitlines()[0][:120]}).") from None
            if resp:
                mirar_codigo(resp.status, resp.headers)
            try:
                pag.wait_for_load_state("networkidle", timeout=12_000)
            except ErrorNavegador:
                pass   # hay páginas que no dejan nunca de pedir cosas
            pag.wait_for_timeout(1000)
            if pag.url != url:
                vale(pag.url)
            titulo, partes = pag.title(), []
            for marco in pag.frames[:12]:
                try:
                    if t := (marco.evaluate("document.body ? document.body.innerText : ''") or "").strip():
                        partes.append(t)
                except ErrorNavegador:
                    continue
            texto = re.sub(r"\n{3,}", "\n\n", "\n\n".join(partes))
            if len(texto) < 1500 and RETO.search(titulo + " " + texto):
                raise NoSePuede("La web pide demostrar que no eres un robot, y eso no se salta. Busca otra fuente.")
            return pag.url, f"Página: {titulo}", texto
        finally:
            nav.close()


def leer(url):
    url = urllib.parse.urldefrag(url.strip())[0]
    if (hecho := recordado(url)) is not None:
        return hecho
    final, tipo, f = descargar(url)
    if f is None:
        final, que, texto = texto_pagina(final)
    else:
        with f:
            with open(f.name, "rb") as g:
                es_pdf = g.read(1024).lstrip().startswith(b"%PDF")
            if es_pdf:
                que, texto = texto_pdf(f)
            elif tipo.startswith("text/") or tipo in ("application/json", "application/xml"):
                with open(f.name, encoding="utf-8", errors="replace") as g:
                    que, texto = f"Archivo de texto ({tipo})", g.read()
            else:
                raise NoSePuede(f"Es un archivo que no se sabe leer ({tipo}).")
    if not texto.strip():
        raise NoSePuede("La página se abre, pero no tiene texto.")
    recordar(url, (final, que, texto))
    return final, que, texto


# ------------------------------------------------------------------ lo que se devuelve

def llano(t):
    """Sin tildes ni mayúsculas, con el mismo largo, para que las posiciones valgan en el original."""
    return "".join((unicodedata.normalize("NFD", c)[0].lower() or c)[0] for c in t)


def pagina_de(texto, pos):
    m = re.findall(r"^\[página (\d+)\]$", texto[:pos], re.M)
    return f", página {m[-1]}" if m else ""


def fragmentos(texto, buscar, alrededor=600, tope=15):
    """Los trozos en que sale la frase; si no sale entera, donde sale cada palabra."""
    base = llano(texto)
    frase = r"\s+".join(map(re.escape, llano(buscar).split()))
    sitios = [m.start() for m in re.finditer(frase, base)]
    aviso = ""
    if not sitios:
        palabras = [p for p in llano(buscar).split() if len(p) > 3]
        por_zona = collections.Counter()
        for p in set(palabras):
            for z in {m.start() // alrededor for m in re.finditer(re.escape(p), base)}:
                por_zona[z] += 1
        if por_zona:
            mejor = max(por_zona.values())
            sitios = sorted(z * alrededor + alrededor // 2 for z, n in por_zona.items() if n == mejor)
            aviso = f"La frase exacta no está en el texto. Donde salen más de sus palabras ({mejor} de {len(set(palabras))}):\n\n"
    if not sitios:
        return "Eso no está en el texto, ni la frase ni sus palabras.\n"
    trozos, fin = [], -1
    for s in sitios:
        if s < fin:
            continue
        a, fin = max(0, s - alrededor), min(len(texto), s + alrededor)
        trozos.append(f"— carácter {a}{pagina_de(texto, s)}:\n…{texto[a:fin].strip()}…")
    mas = f"\n\n(Hay {len(trozos) - tope} fragmentos más: busca algo más concreto.)" if len(trozos) > tope else ""
    return aviso + "\n\n".join(trozos[:tope]) + mas


def responder(d):
    final, que, texto = leer(str(d.get("url") or ""))
    cabeza = f"{que}\nDirección: {final}\nTexto entero: {len(texto)} caracteres.\n\n"
    if d.get("buscar"):
        # El comienzo va siempre: la portada dice de quién es, de cuándo y qué versión, y buscando no se veía
        return cabeza + f"Empieza así:\n{texto[:700].strip()}…\n\nLo que has buscado:\n\n" + fragmentos(texto, str(d["buscar"])[:300])
    desde = max(0, int(d.get("desde") or 0))
    hasta = desde + TOPE_TEXTO
    cola = f"\n\n(Sigue: pide «desde»: {hasta}, o «buscar» con lo que necesites.)" if hasta < len(texto) else ""
    return cabeza + texto[desde:hasta] + cola


class Peticion(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def salida(self, codigo, datos):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        self.salida(200, {"bien": True})

    def do_POST(self):
        t = time.time()
        try:
            d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 100_000)))
            datos = {"texto": responder(d)}
        except NoSePuede as x:
            datos = {"error": str(x)}
        except Exception as x:   # noqa: BLE001  el agente recibe algo que pueda entender y el detalle queda en el registro
            print(f"fallo: {x!r}", flush=True)
            datos, d = {"error": "El lector ha fallado con esa página."}, {}
        print(f"{time.strftime('%F %T')} {time.time() - t:.1f} s · {str(d.get('url'))[:200]} · {datos.get('error') or 'bien'}", flush=True)
        self.salida(200, datos)


if __name__ == "__main__":
    PUERTA = abrir_puerta()
    http.server.ThreadingHTTPServer(("0.0.0.0", 8080), Peticion).serve_forever()
