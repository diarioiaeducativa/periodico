# SPDX-License-Identifier: AGPL-3.0-or-later
"""La experiencia de los agentes (ADR 0119). python3 -m unittest pruebas/test_experiencia.py"""
import contextlib
import datetime
import io
import json
import os
import pathlib
import re
import sys
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
os.environ["EXPERIENCIA_RAIZ"] = tempfile.mkdtemp()
sys.path.insert(0, str(RAIZ / "scripts"))
import experiencia as e  # noqa: E402


def orden(*a, entrada=""):
    s, antes = io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(entrada)
    try:
        with contextlib.redirect_stdout(s):
            e.main(list(a))
    finally:
        sys.stdin = antes
    return s.getvalue()


class Experiencia(unittest.TestCase):
    def setUp(self):
        for f in sorted(e.EXP.rglob("*"), reverse=True) if e.EXP.exists() else []:
            f.rmdir() if f.is_dir() else f.unlink()

    def test_cada_paso_tiene_su_agente(self):
        for f in (RAIZ / "encargos" / "pasos").glob("[0-9]*.md"):
            if "traduccion" not in f.stem:
                self.assertTrue(e.agente_de(f.stem), f.stem)
        self.assertEqual(e.agente_de("_5-traduccion-ca"), "traductor-ca")
        self.assertEqual(e.agente_de("_2e-en"), "traductor-en")
        self.assertEqual(e.agente_de("_32-segunda"), "redactor")

    def test_todos_los_lanzadores_estan_conectados(self):
        for f in (RAIZ / "scripts").glob("*.sh"):
            t = f.read_text()
            if "claude -p" in t:
                self.assertIn("experiencia.py hoja", t, f.name)
                self.assertIn('"Edit(//proyecto/experiencia/**)"', t, f.name)
                self.assertIn('"Read(//proyecto/experiencia/apuntes/**)"', t, f.name)

    def test_los_apuntes_se_guardan_saneados_y_con_tope(self):
        orden("recoge", "1-repaso", "2026-12-06", entrada="Hecho\n" + "APUNTE · Fuente caída · La web no se abre <b>nunca</b>\n" * 5
              + "- `CORRIGE · dato-sin-confirmar · La cifra no está en la fuente`\nCORRIGE sin forma\n")
        a = e.apuntes()
        self.assertEqual([x["agente"] for x in a], ["revisor", "revisor", "redactor"])
        self.assertEqual((a[0]["tipo"], a[0]["de"]), ("fuente-caida", "propio"))
        self.assertNotIn("<", a[0]["que"])

    def test_lo_repetido_tres_veces_se_revisa_y_lo_de_juanjo_una(self):
        orden("hecha", "--informe")
        self.assertFalse(e.semana()["revisar"])
        for _ in range(2):
            orden("apunta", "ilustrador", "mancha", "Se ve una mancha")
        self.assertFalse(e.semana()["revisar"])
        orden("apunta", "ilustrador", "mancha", "Se ve una mancha")
        self.assertEqual(e.semana()["nuevas"][0]["tipo"], "mancha")
        orden("aplazar", "ilustrador", "mancha", "no merece")
        self.assertFalse(e.semana()["revisar"])
        orden("juanjo", "portavoz", "El aviso era muy largo")
        self.assertEqual(e.semana()["nuevas"][0]["agente"], "portavoz")

    def test_los_topes_no_se_saltan(self):
        with self.assertRaises(SystemExit):
            orden("poner", "redactor", "x", "palabra " * 61)
        for i in range(5):
            orden("poner", "redactor", f"t{i}", "palabra " * 60)
        with self.assertRaises(SystemExit):
            orden("poner", "redactor", "otra", "no cabe ya")
        self.assertEqual(len(e.lecciones()), 5)
        with self.assertRaises(SystemExit):
            orden("poner", "nadie", "x", "no existe ese agente")

    def test_de_la_hoja_al_cuaderno_al_archivo_y_vuelta(self):
        orden("poner", "redactor", "siglas", "Explica siempre las siglas")
        self.assertIn("Explica siempre las siglas", e.hoja("1-redaccion"))
        self.assertNotIn("Tu experiencia", e.hoja("3-guiones"))
        orden("bajar", "1", "Las siglas")
        self.assertNotIn("Explica siempre", e.hoja("1-redaccion"))
        self.assertIn("cuadernos/redactor.md", e.hoja("1-redaccion"))
        self.assertIn("Explica siempre", (e.CUADERNOS / "redactor.md").read_text())
        orden("subir", "1", "Explica cada sigla")
        self.assertFalse((e.CUADERNOS / "redactor.md").exists())
        orden("quitar", "1", "prueba")
        self.assertEqual(e.lecciones(), [])
        orden("recuperar", "1")
        self.assertIn("Explica cada sigla", e.hoja("1-redaccion"))

    def test_a_los_28_dias_se_mira_si_ha_servido(self):
        orden("poner", "redactor", "siglas", "Explica siempre las siglas")
        ls = e.lecciones()
        ls[0]["desde"] = (e.hoy() - datetime.timedelta(days=30)).isoformat()
        e.guardar(e.LECCIONES, ls)
        self.assertEqual(e.semana()["a_prueba"][0]["ahora"], 0)
        orden("costumbre", "1")
        self.assertEqual(e.semana()["a_prueba"], [])
        self.assertIn("Costumbres", e.hoja("1-redaccion"))

    def test_en_la_noche_nunca_falla(self):
        e.EXP.mkdir(exist_ok=True)
        e.LECCIONES.write_text("[{roto")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(e.main(["recoge"]), 0)
            self.assertEqual(e.main(["corrector", "2000-01-01"]), 0)
        self.assertTrue(re.search("APUNTE", e.hoja("1-redaccion")))

    def test_el_corrector(self):
        d = e.RAIZ / "ediciones-borrador"
        d.mkdir(exist_ok=True)
        (d / "2026-12-06-corrector.json").write_text(json.dumps([{"antes": "quien", "por que": "Sin el relativo «quien»."},
            {"antes": "x", "por que": "y", "tipo": "Frase comprimida"}, {"antes": "z", "por que": "w", "descartado": True}]))
        orden("corrector", "2026-12-06")
        self.assertEqual([x["tipo"] for x in e.apuntes()], ["quien-relativo", "frase-comprimida"])

    def test_el_informe_mide_al_redactor_por_texto(self):
        d = e.RAIZ / "ediciones"
        d.mkdir(exist_ok=True)
        ayer, hoy = e.hoy() - datetime.timedelta(days=1), e.hoy().isoformat()
        (d / f"{ayer}.json").write_text(json.dumps({"piezas": [1, 2, 3], "breves": [1], "piezas_reserva": []}))
        for _ in range(6):
            e.apuntar("redactor", "corrector", "frase-comprimida", "algo comprimido", hoy)
        e.apuntar("redactor", "revisor", "atribucion", "no cuenta para la medida por texto", hoy)
        self.assertIn("por texto, 1.50", orden("informe"))


if __name__ == "__main__":
    unittest.main()
