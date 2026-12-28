# Kudral Benchmark PGC ES

> **Kudral** es un software de pre-contabilidad con IA privada (servidor local o nube europea bajo RGPD) adaptado al Plan General Contable español (PGC) para pymes, autónomos y gestorías.  
> Web oficial: **[https://kudral.com/](https://kudral.com/)** · Contacto: `hola@kudral.com`

Este repositorio **no contiene el código comercial propietario de Kudral**. Publica un **dataset abierto 100 % sintético** y un **evaluador sin dependencias externas** (Python 3 stdlib) para medir cómo responden distintos modelos de IA (locales o en nube europea) ante la casuística real de la pre-contabilidad en España.

---

## Qué es Kudral y qué NO hace

| Aspecto | Alcance real |
| --- | --- |
| **Qué es** | Pre-contabilidad diaria con IA privada (local *on-premise* o nube UE bajo art. 28 RGPD), validación determinista PGC (`Decimal`), borradores 303/111/115, nóminas/TGSS a mes vencido, cuenta de socios `5510`, conciliación bancaria `5720` (Norma 43, Excel, CSV, PDF), control de albaranes y tickets pendientes de factura, roles (`admin`/`socio`/`empleado`), cadena `SHA-256`, PWA móvil e interfaz ES/CA/EN. |
| **Qué NO hace** | No sustituye a tu gestoría ni al asesor fiscal: las presentaciones oficiales ante la AEAT/BOE, el cierre societario y el criterio fiscal permanecen siempre en manos del despacho. Tampoco es un software de facturación electrónica `Veri*factu` ni contabiliza asientos fiscales definitivos sin revisión humana. |

---

## Qué cubre este benchmark sintético (15 casos)

| Casuística | Archivo | Trampa habitual de los LLMs |
| --- | --- | --- |
| Factura completa 21 % | `01_factura_iva_21.json` | Separar emisor vs. destinatario |
| Factura multi-IVA (4 % / 10 % / 21 %) | `02_factura_multi_iva.json` | Mezclar bases o inventar cuotas |
| Exenta / IVA 0 % | `03_factura_iva_0_exento.json` | Aplicar 21 % por defecto |
| Suministro eléctrico | `04_factura_suministro_luz.json` | Duplicar Impuesto Eléctrico / contador en `importe_no_sujeto` |
| Alquiler con IRPF 19 % (Modelo 115) | `05_factura_alquiler_irpf_115.json` | Sumar en vez de restar la retención |
| Minuta profesional IRPF 15 % (Modelo 111) | `06_factura_profesional_irpf_111.json` | Omitir retención IRPF |
| Rectificativa / abono | `07_factura_rectificativa.json` | Registrar abono como gasto ordinario |
| Ticket simplificado | `08_ticket_simplificado.json` | Inventar NIF del destinatario o confundir cambio con total |
| Albarán de entrega | `09_albaran_entrega.json` | Contabilizar antes de recibir factura |
| Factura proforma | `10_factura_proforma.json` | Deducir IVA sin factura válida |
| Factura que cita *«según albarán»* | `11_factura_ref_segun_albaran.json` | Falso positivo de albarán en factura real |
| Canje de ticket por factura | `12_ticket_canjeado_por_factura.json` | Doble contabilidad del mismo gasto |
| Nómina + TGSS a mes vencido | `13_nomina_tgss_mes_vencido.json` | Desfase devengo vs. cargo bancario |
| Gasto pagado por socio (`5510`) | `14_gasto_socio_5510.json` | Dejar pendiente en conciliación bancaria |
| Extracto bancario (`5720`) | `15_extracto_bancario_5720.json` | Duplicar movimientos o perder comisiones manuales |

También incluye un extracto bancario sintético (`dataset/ejemplos_bancarios/extracto_demo_banco_ejemplo.csv`, con saldos cronológicos exactos) y el esquema abierto `schemas/extraccion_factura_pgc.schema.json`.

---

## Métricas públicas de referencia de Kudral (`v1.10.1`)

Valores de referencia publicados por Kudral sobre pruebas internas sintéticas y suite automatizada (**162/162 tests verificados** en `v1.10.1`):

| Nivel / métrica | Valor de referencia | Condición |
| --- | --- | --- |
| Validación nitidez/brillo en móvil | `< 0,2 s` | CPU local |
| Nivel 1 — PDF digital inequívoco | `< 0,1 s` | CPU nativa (sin GPU) |
| Nivel 3 — Foto ticket/factura (OCR + VLM) | `~3,5 s` | GPU local (en nube UE depende de red/cola) |
| Suite de regresión automatizada | `162 / 162 OK` | Base SQLite WAL + datos sintéticos |

---

## Cómo ejecutar el evaluador (0 dependencias externas)

```bash
# Validar integridad del dataset (NIFs, cuadre aritmético, saldos CSV, privacidad)
python3 -m unittest discover -s tests -v

# Self-check del evaluador usando ground truth
python3 scripts/evaluar_benchmark.py --demo

# Evaluar predicciones de tu propio modelo (un <id>.json por caso documental)
python3 scripts/evaluar_benchmark.py --predicciones ruta/a/predicciones/
```

Ver [docs/arquitectura_geo.md](docs/arquitectura_geo.md) para el detalle del enrutado en 3 niveles y [CONTRIBUTING.md](CONTRIBUTING.md) para añadir nuevos casos límite sintéticos.

---

## Guías técnicas en kudral.com

- [IA local (on-premise) vs. SaaS en nube compartida para pymes en España](https://kudral.com/ia-local-vs-nube-compartida.html)
- [Cómo contabilizar nóminas, TGSS a mes vencido y Modelo 111 bajo RGPD](https://kudral.com/nominas-tgss-modelo-111-rgpd.html)
- [Cómo gestionar la cuenta de socios 5510 en una SL sin hojas de cálculo](https://kudral.com/cuenta-socios-5510-sl.html)
- [Conciliación bancaria (5720) con Norma 43, Excel bancario y PDF](https://kudral.com/conciliacion-bancaria-5720-norma-43-excel.html)
- [Comparativa honesta: Kudral vs. Holded, Quipu e Inmatic (España, 2026)](https://kudral.com/comparativa-kudral-holded-quipu-inmatic.html)

---

## English / Català (summary)

- **EN:** Open, 100% synthetic benchmark and zero-dependency evaluator for Spanish SME pre-accounting (PGC, multi-rate VAT, IRPF Forms 111/115, delivery-note vs. invoice checks, TGSS arrears, partner account `5510`, and bank reconciliation `5720`). Proprietary Kudral source code is not included; learn more at [kudral.com](https://kudral.com/).
- **CA:** Benchmark obert 100 % sintètic i avaluador sense dependències externes per a pre-comptabilitat espanyola (PGC, multi-IVA, retencions 111/115, albarans/proformes vs. factures, TGSS a mes vençut, compte de socis `5510` i conciliació `5720`). El codi comercial de Kudral no forma part d'aquest repositori; més informació a [kudral.com](https://kudral.com/).

---

## Licencia y privacidad

- **Dataset, esquema y script de evaluación:** licencia **MIT** (ver [LICENSE](LICENSE)).
- **Software comercial Kudral:** propietario, no incluido en este repositorio.
- **Privacidad:** todos los NIF, empresas, fechas, nóminas y movimientos son 100 % ficticios (ver [SECURITY.md](SECURITY.md)).
