#!/usr/bin/env python3
"""Evaluador abierto (stdlib Python 3) para el benchmark sintético PGC de Kudral.

Uso:
    python3 scripts/evaluar_benchmark.py --demo
    python3 scripts/evaluar_benchmark.py --predicciones ruta/a/predicciones/
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
CASOS_DIR = ROOT / "dataset" / "casos"

TOLERANCIA = Decimal("0.02")
DNI_LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE"
CIF_LETRAS = "JABCDEFGHI"


def normalizar_nif(valor: str | None) -> str:
    if not valor:
        return ""
    return re.sub(r"[^A-Z0-9]", "", str(valor).upper())


def validar_nif_es(valor: str | None) -> bool:
    """Valida DNI, NIE o CIF español mediante dígito de control oficial."""
    nif = normalizar_nif(valor)
    if not nif:
        return False
    if re.fullmatch(r"\d{8}[A-Z]", nif):
        return DNI_LETRAS[int(nif[:8]) % 23] == nif[8]
    if re.fullmatch(r"[XYZ]\d{7}[A-Z]", nif):
        prefijo = {"X": "0", "Y": "1", "Z": "2"}[nif[0]]
        return DNI_LETRAS[int(prefijo + nif[1:8]) % 23] == nif[8]
    if re.fullmatch(r"[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]", nif):
        tipo, siete, control = nif[0], nif[1:8], nif[8]
        suma = 0
        for idx, ch in enumerate(siete):
            d = int(ch)
            if idx % 2 == 0:
                doble = d * 2
                suma += (doble // 10) + (doble % 10)
            else:
                suma += d
        cd = (10 - (suma % 10)) % 10
        esperado_num = str(cd)
        esperado_letra = CIF_LETRAS[cd]
        if tipo in "KPQS":
            return control == esperado_letra
        if tipo in "ABEH":
            return control == esperado_num
        return control in (esperado_num, esperado_letra)
    return False


def a_dec(valor) -> Decimal | None:
    if valor is None or isinstance(valor, bool):
        return None
    try:
        dec = Decimal(str(valor))
        return dec if dec.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def cuadra_factura(esperado: dict) -> tuple[bool, str]:
    """Comprueba base + IVA - IRPF + no_sujeto == total y suma de líneas IVA."""
    base = a_dec(esperado.get("base_imponible"))
    iva = a_dec(esperado.get("cuota_iva"))
    irpf = a_dec(esperado.get("retencion_irpf"))
    no_suj = a_dec(esperado.get("importe_no_sujeto"))
    total = a_dec(esperado.get("total_a_pagar"))
    if None in (base, iva, irpf, no_suj, total):
        return False, "faltan importes numéricos"
    calculado = base + iva - irpf + no_suj
    if abs(calculado - total) > TOLERANCIA:
        return False, f"total calculado {calculado} != {total}"
    lineas = esperado.get("lineas_iva") or []
    if lineas:
        suma_base = sum((a_dec(l.get("base")) or Decimal(0)) for l in lineas)
        suma_iva = sum((a_dec(l.get("cuota")) or Decimal(0)) for l in lineas)
        if abs(suma_base - base) > TOLERANCIA:
            return False, f"suma bases líneas {suma_base} != {base}"
        if abs(suma_iva - iva) > TOLERANCIA:
            return False, f"suma cuotas líneas {suma_iva} != {iva}"
        for linea in lineas:
            lb = a_dec(linea.get("base"))
            lp = a_dec(linea.get("porcentaje"))
            lc = a_dec(linea.get("cuota"))
            if None in (lb, lp, lc):
                return False, "línea IVA incompleta"
            if abs((lb * lp / Decimal(100)) - lc) > Decimal("0.05"):
                return False, f"cuota línea {lc} no cuadra con {lb} * {lp}%"
    return True, "ok"


def cargar_casos() -> list[dict]:
    casos = []
    for ruta in sorted(CASOS_DIR.glob("*.json")):
        casos.append(json.loads(ruta.read_text(encoding="utf-8")))
    return casos


def comparar_caso(esperado: dict, pred: dict) -> list[str]:
    errores: list[str] = []
    for campo in ("numero_factura", "fecha"):
        if str(pred.get(campo, "")).strip() != str(esperado.get(campo, "")).strip():
            errores.append(f"{campo}: esperado={esperado.get(campo)!r}, obtenido={pred.get(campo)!r}")
    for campo in ("nif_proveedor", "nif_destinatario"):
        if normalizar_nif(pred.get(campo)) != normalizar_nif(esperado.get(campo)):
            errores.append(f"{campo}: esperado={esperado.get(campo)!r}, obtenido={pred.get(campo)!r}")
    for campo in ("es_simplificada", "es_rectificativa", "es_albaran_o_proforma"):
        if bool(pred.get(campo)) != bool(esperado.get(campo)):
            errores.append(f"{campo}: esperado={esperado.get(campo)!r}, obtenido={pred.get(campo)!r}")
    for campo in ("base_imponible", "cuota_iva", "retencion_irpf", "importe_no_sujeto", "total_a_pagar"):
        ev = a_dec(esperado.get(campo))
        pv = a_dec(pred.get(campo))
        if ev is None or pv is None or abs(ev - pv) > TOLERANCIA:
            errores.append(f"{campo}: esperado={esperado.get(campo)!r}, obtenido={pred.get(campo)!r}")
    return errores


def evaluar(pred_dir: Path | None, demo: bool) -> int:
    casos = cargar_casos()
    if not casos:
        print("No se encontraron casos en dataset/casos/", file=sys.stderr)
        return 1

    facturables = [c for c in casos if c.get("categoria") in ("factura", "ticket", "albaran", "proforma")]
    evaluados = 0
    aciertos = 0
    fp_albaran = 0
    fn_albaran = 0

    print(f"Kudral Benchmark PGC ES — {len(casos)} casos totales ({len(facturables)} documentales)\n")
    for caso in facturables:
        cid = caso["id"]
        esperado = caso["esperado"]
        if demo:
            pred = esperado
        else:
            ruta_pred = pred_dir / f"{cid}.json"
            if not ruta_pred.is_file():
                print(f"[FALTA] {cid}: no existe {ruta_pred.name}")
                continue
            pred = json.loads(ruta_pred.read_text(encoding="utf-8"))

        evaluados += 1
        errores = comparar_caso(esperado, pred)
        esp_alb = bool(esperado.get("es_albaran_o_proforma"))
        pred_alb = bool(pred.get("es_albaran_o_proforma"))
        if pred_alb and not esp_alb:
            fp_albaran += 1
        if esp_alb and not pred_alb:
            fn_albaran += 1

        if not errores:
            aciertos += 1
            print(f"[OK]    {cid} ({caso['categoria']})")
        else:
            print(f"[FALLO] {cid}: " + "; ".join(errores))

    tasa = (aciertos / evaluados * 100.0) if evaluados else 0.0
    etiqueta = " (SELF-CHECK con ground truth)" if demo else ""
    print(f"\nResumen{etiqueta}: {aciertos}/{evaluados} ({tasa:.1f} % exactos)")
    print(f"Trampas albarán/proforma -> falsos positivos: {fp_albaran}, falsos negativos: {fn_albaran}")
    return 0 if evaluados > 0 and aciertos == evaluados else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Evalúa predicciones JSON sobre el dataset sintético PGC.")
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--demo", action="store_true", help="Ejecuta un self-check usando los valores esperados.")
    grupo.add_argument("--predicciones", type=Path, help="Directorio con un <id>.json por caso.")
    args = parser.parse_args()
    return evaluar(args.predicciones, demo=args.demo)


if __name__ == "__main__":
    raise SystemExit(main())
