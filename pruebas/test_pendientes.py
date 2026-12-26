"""Lo que queda sin confirmar de una noche para otra (ADR 0128). python3 -m unittest pruebas/test_pendientes.py"""
import contextlib
import importlib
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
U = "https://ejemplo.org/estudio"


class Pendientes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.r = pathlib.Path(self.tmp.name)
        os.environ["PENDIENTES_RAIZ"] = self.tmp.name
        import pendientes
        self.P = importlib.reload(pendientes)
        for l in self.P.LENGUAS:
            f = self.P.archivo("ediciones", l, "2026-12-14")
            f.parent.mkdir(parents=True)
            f.write_text(json.dumps({"piezas": [{"id": "a", "titular": "T", "cuerpo": [f"En {l} eran 1.200 conversaciones."]}],
                                     "breves": [{"texto": f"Un breve {l} con 30 centros."}]}))
        (self.r / "ediciones-borrador").mkdir()

    def tearDown(self):
        os.environ.pop("PENDIENTES_RAIZ")
        self.tmp.cleanup()

    def pon(self, f, x):
        (self.r / "ediciones-borrador" / f).write_text(json.dumps(x))

    def corre(self, *a, **k):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            self.P.__dict__[a[0]](*a[1:], **k)
        return s.getvalue()

    def error(self, clave="pieza:2026-12-14/a"):
        self.pon("2026-12-15-pendientes.json", {"errores": [{"clave": clave, "dice": "conversaciones", "correcto": "docentes"}]})
        self.corre("recoger", "2026-12-15")
        return self.P.estado()["errores"][0]["id"]

    def propuesta(self, i, antes="En {} eran 1.200 conversaciones.", **k):
        return dict({"id": i, "resultado": "confirmado", "fuente": U,
                     "cambios": [{l: {"antes": antes.format(l), "despues": f"En {l} eran 1.200 docentes."} for l in self.P.LENGUAS}],
                     "nota": {l: "decía otra cosa." for l in self.P.LENGUAS}}, **k)

    def corrige(self, p, aprobado=True, fecha="2026-12-15"):
        self.pon(f"{fecha}-errores.json", [p])
        self.pon(f"{fecha}-errores-visto.json", [{"id": p["id"], "aprobado": aprobado}])
        return self.corre("corregir", fecha, [], a_mano=True)

    def pieza(self, l="es"):
        return json.loads(self.P.archivo("ediciones", l, "2026-12-14").read_text())["piezas"][0]

    def test_tema_tres_noches(self):
        self.pon("2026-12-15-pendientes.json", {"temas": [{"tema": "Un estudio", "url": U}, {"tema": "Un estudio", "url": U}]})
        self.corre("recoger", "2026-12-15")
        self.corre("recoger", "2026-12-15")   # la noche repetida no lo duplica
        for d in ("16", "17"):
            self.corre("abrir", f"2026-12-{d}")
            self.assertIn("Un estudio", (self.r / f"ediciones-borrador/2026-12-{d}-seguimiento.md").read_text())
            self.corre("recoger", f"2026-12-{d}")
            self.assertEqual(len(self.P.estado()["temas"]), 1)
        self.corre("recoger", "2026-12-18")
        self.assertEqual(self.P.estado()["temas"], [])

    def test_tema_publicado_se_cierra(self):
        self.pon("2026-12-15-pendientes.json", {"temas": [{"tema": "Un estudio"}]})
        self.corre("recoger", "2026-12-15")
        self.pon("2026-12-16-pendientes.json", {"resueltos": [{"id": self.P.estado()["temas"][0]["id"], "resultado": "publicado"}]})
        self.corre("recoger", "2026-12-16")
        self.assertEqual(self.P.estado()["temas"], [])

    def test_archivo_mal_hecho(self):
        for x in ([], {"temas": "x", "errores": [3, {"clave": "../../etc", "correcto": "y"}]}, {"temas": [{"tema": None}]}):
            self.pon("2026-12-15-pendientes.json", x)
            self.corre("recoger", "2026-12-15")
        self.assertEqual(self.P.estado(), {"temas": [], "errores": []})

    def test_corrige_en_cinco_lenguas(self):
        self.assertIn("CORREGIDO", self.corrige(self.propuesta(self.error())))
        for l in self.P.LENGUAS:
            self.assertEqual(self.pieza(l)["cuerpo"], [f"En {l} eran 1.200 docentes."])
            self.assertEqual(self.pieza(l)["corregido"], "2026-12-16")
        self.assertEqual(self.pieza()["correccion"], "Corregido el 16 de diciembre de 2026: decía otra cosa.")
        self.assertEqual(self.P.estado()["errores"], [])

    def test_breve(self):
        i = self.error("breve:2026-12-14")
        p = self.propuesta(i)
        p["cambios"] = [{l: {"antes": f"Un breve {l} con 30 centros.", "despues": f"Un breve {l} con 20 centros."} for l in self.P.LENGUAS}]
        self.assertIn("CORREGIDO", self.corrige(p))
        b = json.loads(self.P.archivo("ediciones", "en", "2026-12-14").read_text())["breves"][0]["texto"]
        self.assertEqual(b, "Un breve en con 20 centros. (Corrected on 16 December 2026: decía otra cosa.)")

    def test_no_se_aplica(self):
        i = self.error()
        cifra = self.propuesta(i)
        cifra["cambios"][0]["eu"]["despues"] = "En eu eran 1.300 docentes."
        enlace = self.propuesta(i)
        enlace["cambios"][0]["ca"]["despues"] += " [x](https://otra.example)"
        falta = self.propuesta(i)
        del falta["cambios"][0]["gl"]
        for p in (cifra, enlace, falta, self.propuesta(i, antes="No está en {} ninguna vez"), self.propuesta(i, nota={"es": "x"})):
            self.assertNotIn("CORREGIDO", self.corrige(p))
        self.assertNotIn("CORREGIDO", self.corrige(self.propuesta(i), aprobado=False))
        self.corre("errores", "2026-12-16")   # el motivo del revisor le llega al verificador la noche siguiente
        self.assertIn("Por qué no se resolvió la última vez", (self.r / "ediciones-borrador/2026-12-16-errores.md").read_text())
        for l in self.P.LENGUAS:
            self.assertNotIn("correccion", self.pieza(l))

    def test_sin_abrir_la_fuente_no_vale(self):
        i = self.error()
        self.pon("2026-12-15-errores.json", [self.propuesta(i)])
        self.pon("2026-12-15-errores-visto.json", [{"id": i, "aprobado": True}])
        self.assertNotIn("CORREGIDO", self.corre("corregir", "2026-12-15", ["no-existe"]))

    def test_a_las_tres_noches_a_juanjo(self):
        i = self.error()
        p = {"id": i, "resultado": "sin-comprobar", "motivo": "No se abre."}
        self.assertNotIn("JUANJO", self.corrige(p) + self.corrige(p, fecha="2026-12-16"))
        self.assertIn("JUANJO: pieza:2026-12-14/a", self.corrige(p, fecha="2026-12-17"))
        self.assertEqual(self.P.estado()["errores"], [])

    def test_miles_y_fechas(self):
        self.assertEqual(self.P.cifras("337.826 y 72 %"), self.P.cifras("72% of 337,826"))
        self.assertEqual(self.P.cifras("337 826"), ["337826"])


if __name__ == "__main__":
    unittest.main()
