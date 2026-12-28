"""Pruebas unitarias (stdlib) para validar el dataset sintético y el evaluador."""
from __future__ import annotations

import csv
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import evaluar_benchmark as ev  # noqa: E402


def _a_dec_es(texto: str) -> Decimal:
    return Decimal(texto.replace(".", "").replace(",", "."))


class DatasetIntegrityTests(unittest.TestCase):
    def test_hay_casos_suficientes_y_esquema_basico(self):
        casos = ev.cargar_casos()
        self.assertGreaterEqual(len(casos), 14)
        ids = [c["id"] for c in casos]
        self.assertEqual(len(ids), len(set(ids)), "IDs duplicados en dataset/casos")
        for c in casos:
            for clave in ("id", "categoria", "titulo", "descripcion", "esperado"):
                self.assertIn(clave, c, c["id"])

    def test_nifs_y_aritmetica_cuadran_en_todos_los_casos_documentales(self):
        for c in ev.cargar_casos():
            if c["categoria"] not in ("factura", "ticket", "albaran", "proforma"):
                continue
            esp = c["esperado"]
            if esp.get("nif_proveedor"):
                self.assertTrue(ev.validar_nif_es(esp["nif_proveedor"]), f"NIF inválido en {c['id']}")
            if esp.get("nif_destinatario"):
                self.assertTrue(ev.validar_nif_es(esp["nif_destinatario"]), f"NIF dest. inválido en {c['id']}")
            ok, motivo = ev.cuadra_factura(esp)
            self.assertTrue(ok, f"{c['id']}: {motivo}")

    def test_contiene_trampa_segun_albaran_y_anti_doble_contabilidad(self):
        por_id = {c["id"]: c for c in ev.cargar_casos()}
        self.assertTrue(por_id["09_albaran_entrega"]["esperado"]["es_albaran_o_proforma"])
        self.assertTrue(por_id["10_factura_proforma"]["esperado"]["es_albaran_o_proforma"])
        self.assertFalse(por_id["11_factura_ref_segun_albaran"]["esperado"]["es_albaran_o_proforma"])
        self.assertIn("12_ticket_canjeado_por_factura", por_id)

    def test_extracto_bancario_sintetico_cuadra_saldos(self):
        ruta = ROOT / "dataset" / "ejemplos_bancarios" / "extracto_demo_banco_ejemplo.csv"
        with ruta.open(encoding="utf-8") as fh:
            filas = list(csv.DictReader(fh, delimiter=";"))
        self.assertGreaterEqual(len(filas), 5)
        fechas = [f["fecha_operacion"] for f in filas]
        self.assertEqual(fechas, sorted(fechas), "El extracto debe estar en orden cronológico")
        saldo = Decimal("15000.00")
        for f in filas:
            saldo += _a_dec_es(f["importe"])
            self.assertEqual(saldo, _a_dec_es(f["saldo_posterior"]), f["referencia"])

    def test_sin_patrones_reales_ni_ibans_activos(self):
        iban_real = re.compile(r"\bES(?:0[1-9]|[1-9]\d)\d{20}\b")
        permitidos = re.compile(r"^(?:B12345674|[AB]90\d{5}[0-9A-J]|0000000[1-9][A-Z])$")
        for ruta in ROOT.rglob("*"):
            if not ruta.is_file() or ".git" in ruta.parts or "__pycache__" in ruta.parts:
                continue
            txt = ruta.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(iban_real.search(txt), f"IBAN no sintético en {ruta}")
        for caso in ev.cargar_casos():
            for clave in ("nif_proveedor", "nif_destinatario"):
                nif = caso.get("esperado", {}).get(clave) or ""
                if nif:
                    self.assertRegex(nif, permitidos, f"NIF fuera de rango sintético en {caso['id']}")
            esc = caso.get("escenario") or {}
            if esc.get("dni"):
                self.assertRegex(esc["dni"], permitidos, f"DNI fuera de rango sintético en {caso['id']}")
            if esc.get("nif_proveedor"):
                self.assertRegex(esc["nif_proveedor"], permitidos, f"NIF fuera de rango sintético en {caso['id']}")

    def test_evaluador_demo_exit_0(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "evaluar_benchmark.py"), "--demo"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("SELF-CHECK", proc.stdout)
        self.assertIn("falsos positivos: 0, falsos negativos: 0", proc.stdout)

    def test_evaluador_detecta_error_de_prediccion(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "11_factura_ref_segun_albaran.json"
            caso = json.loads((ROOT / "dataset" / "casos" / "11_factura_ref_segun_albaran.json").read_text(encoding="utf-8"))
            malo = dict(caso["esperado"])
            malo["es_albaran_o_proforma"] = True
            p.write_text(json.dumps(malo), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "evaluar_benchmark.py"), "--predicciones", tmp],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("falsos positivos: 1", proc.stdout)


if __name__ == "__main__":
    unittest.main()
