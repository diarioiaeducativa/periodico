#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""El lector de webs y PDF (ADR 0127): a qué no llega y a quién respeta. En su contenedor:

    docker exec -i diario-ia-educativa-lector python3 -B - < pruebas/test_lector.py
"""
import http.client
import http.server
import pathlib
import sys
import threading
import unittest
from unittest import mock

sys.path[:0] = ["/lector", str(pathlib.Path.cwd() / "nas" / "lector")]
import lector as L   # noqa: E402


class Red(unittest.TestCase):
    def test_solo_direcciones_publicas(self):
        for ip in ("127.0.0.1", "10.0.0.1", "192.168.1.113", "172.18.0.2", "169.254.169.254", "100.64.0.1", "0.0.0.0", "224.0.0.1",
                   "::1", "fe80::1", "fd00::1", "::ffff:192.168.1.1", "2002:c0a8:0101::1", "64:ff9b::c0a8:101"):
            self.assertFalse(L.publica(ip), ip)
        for ip in ("8.8.8.8", "2606:4700:4700::1111"):
            self.assertTrue(L.publica(ip), ip)

    def test_basta_una_direccion_privada_para_rechazar_el_nombre(self):
        with mock.patch.object(L.socket, "getaddrinfo", return_value=[(0, 0, 0, "", ("8.8.8.8", 443)), (0, 0, 0, "", ("192.168.1.1", 443))]):
            self.assertRaises(PermissionError, L.direccion, "trampa.example", 443)

    def test_puertos(self):
        self.assertRaises(PermissionError, L.direccion, "example.com", 22)

    def test_la_puerta_no_deja_pasar(self):
        nombre, puerto = L.abrir_puerta().removeprefix("http://").split(":")
        for metodo, destino in (("GET", "http://127.0.0.1:80/"), ("GET", "http://192.168.1.113/"), ("CONNECT", "192.168.1.1:443")):
            c = http.client.HTTPConnection(nombre, int(puerto), timeout=10)
            c.putrequest(metodo, destino, skip_host=True)
            c.endheaders()
            r = c.getresponse()
            self.assertEqual((r.status, r.headers["X-Lector"]), (403, "privada"), destino)

    def test_una_redireccion_a_la_red_de_casa(self):
        class Trampa(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(302)
                self.send_header("Location", "http://192.168.1.113/")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *a):
                pass
        s = http.server.HTTPServer(("127.0.0.1", 0), Trampa)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        L.PUERTA = L.abrir_puerta()
        verdadera = L.direccion
        # La web de la trampa pasa por pública; adonde redirige se comprueba de verdad
        with mock.patch.object(L, "direccion", lambda n, p: ["127.0.0.1"] if n == "trampa.example" else verdadera(n, p)), \
                mock.patch.object(L, "robots", return_value=True):
            with self.assertRaisesRegex(L.NoSePuede, "no es de Internet"):
                L.descargar(f"http://trampa.example:{s.server_address[1]}/")


class Respeto(unittest.TestCase):
    def test_robots(self):
        r = L.reglas_robots("User-agent: *\nDisallow: /privado/\nAllow: /privado/si\nDisallow: /*.zip$\nDisallow: /b?*lang=ca\n")
        for ruta, si in (("/", True), ("/privado/x", False), ("/privado/si", True), ("/a.zip", False), ("/a.zip?x", True),
                         ("/b?id=1&lang=ca", False), ("/b?id=1", True)):
            self.assertEqual(L.permite(r, ruta), si, ruta)

    def test_el_grupo_de_claude_manda(self):
        t = "User-agent: *\nDisallow:\n\nUser-agent: GPTBot\nUser-agent: Claude-User\nDisallow: /\n"
        self.assertFalse(L.permite(L.reglas_robots(t), "/x"))
        self.assertTrue(L.permite(L.reglas_robots("User-agent: *\nDisallow:\n\nUser-agent: GPTBot\nDisallow: /\n"), "/x"))

    def test_un_robots_enorme_no_se_corta_a_media_linea(self):
        t = "User-agent: *\n" + "Disallow: /viejo/1\n" * 50
        for tope in range(20, len(t)):
            self.assertTrue(L.permite(L.reglas_robots(L.lineas_enteras(t, tope)), "/otro"), tope)

    def test_webs_que_no_lo_permiten(self):
        for u in ("https://www.oecd.org/a", "https://X.com/b", "https://unesdoc.unesco.org/c"):
            self.assertRaises(L.NoSePuede, L.vale, u)

    def test_codigos(self):
        for c in (401, 402, 403, 429, 451, 500):
            self.assertRaises(L.NoSePuede, L.mirar_codigo, c, {})
        L.mirar_codigo(200, {})

    def test_solo_http(self):
        for u in ("file:///etc/passwd", "ftp://a.es/", "javascript:1", "https://yo:clave@a.es/", ""):
            self.assertRaises(L.NoSePuede, L.vale, u)


class Texto(unittest.TestCase):
    T = "[página 1]\nLa Evaluación continua.\n\n[página 2]\n" + "x " * 900 + "Artículo 113. Entrada en vigor."

    def test_buscar(self):
        self.assertIn("página 1", L.fragmentos(self.T, "evaluacion CONTINUA"))
        self.assertIn("página 2", L.fragmentos(self.T, "articulo 113"))
        self.assertIn("La frase exacta no está", L.fragmentos(self.T, "vigor de la entrada"))
        self.assertIn("no está en el texto", L.fragmentos(self.T, "marsupial"))

    def test_al_buscar_se_ve_tambien_el_comienzo(self):
        with mock.patch.object(L, "leer", return_value=("https://a.es/x.pdf", "PDF de 2 páginas", "V1.2 de febrero\n" + self.T)):
            self.assertIn("V1.2 de febrero", L.responder({"url": "https://a.es/x.pdf", "buscar": "Artículo 113"}))

    def test_llano_conserva_el_largo(self):
        t = "ÁÑçİßﬁ—«»"
        self.assertEqual(len(L.llano(t)), len(t))


if __name__ == "__main__":
    unittest.main(argv=["test_lector"])
