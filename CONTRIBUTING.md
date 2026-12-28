# Cómo contribuir

¡Gracias por tu interés en mejorar este benchmark abierto de pre-contabilidad española (PGC)!

## Qué aceptamos
- Nuevos **casos límite sintéticos** frecuentes en pymes y autónomos de España (facturas, tickets, albaranes, suplidos, retenciones, recargo de equivalencia, operaciones intracomunitarias, extractos bancarios ficticios).
- Mejoras en el script de evaluación (`scripts/evaluar_benchmark.py`) manteniendo **cero dependencias externas** (stdlib de Python 3).
- Resultados reproducibles de modelos locales o APIs europeas sobre `dataset/casos/`, indicando modelo exacto, cuantización/versión, hardware y fecha.

## Requisitos antes de abrir un PR
1. Usa **solo datos 100 % ficticios** (ver [SECURITY.md](SECURITY.md)).
2. Verifica matemáticamente los dígitos de control NIF/CIF/DNI y que `base + IVA - IRPF + no_sujeto == total` (margen `±0,02 €`).
3. Ejecuta las comprobaciones locales:
   ```bash
   python3 -m unittest discover -s tests -v
   python3 scripts/evaluar_benchmark.py --demo
   ```
