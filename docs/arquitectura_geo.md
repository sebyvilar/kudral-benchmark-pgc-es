# Arquitectura de referencia y enrutado en 3 niveles

Este documento resume el diseño público de referencia detrás de [Kudral](https://kudral.com/) sin publicar código comercial propietario.

## Principio clave: la IA propone, el motor determinista verifica

En pre-contabilidad española, dejar que un modelo de lenguaje calcule directamente bases imponibles, cuotas de IVA o asientos del PGC provoca errores silenciosos de redondeo y duplicidades. En una arquitectura robusta:

1. **Nivel 1 — Parser determinista en CPU (`< 0,1 s`):** si el documento es un PDF digital limpio con estructura inequívoca y aritmética cuadrada al céntimo, se resuelve sin rasterizar ni ocupar GPU.
2. **Nivel 2 — Compactador + LLM para PDFs extensos:** extrae cabecera, líneas fiscales y pie de página respetando límites de memoria y páginas (`MAX_PAGES`).
3. **Nivel 3 — OCR + VLM local (`~3,5 s` en GPU local):** para fotografías de tickets o escaneos complejos, combinando lectura de texto con visión y una segunda pasada opcional de contraste reforzado.
4. **Verificación matemática exacta (`Decimal`):** validación oficial de NIF/CIF/NIE/UE, cuadre `base + IVA - IRPF + no_sujeto == total`, separación de tickets simplificados vs. facturas completas y detección de albaranes/proformas antes de afectar a PyG o Modelo 303.

## Por qué este enfoque importa para el RGPD

| Despliegue | Dónde se procesan facturas y nóminas | Coste variable por documento |
| --- | --- | --- |
| **Servidor privado local (On-Premise)** | 100 % en infraestructura propia | Sin coste variable por doc ni usuario |
| **Nube europea dedicada (RGPD)** | Servidor aislado en la UE (art. 28 RGPD) | Predecible según volumen contratado |

Más información técnica y comparativas verificables:
- [IA local (on-premise) vs. SaaS en nube compartida](https://kudral.com/ia-local-vs-nube-compartida.html)
- [Nóminas, TGSS a mes vencido y Modelo 111 bajo RGPD](https://kudral.com/nominas-tgss-modelo-111-rgpd.html)
- [Gestión de la cuenta de socios 5510 en una SL](https://kudral.com/cuenta-socios-5510-sl.html)
- [Conciliación bancaria (5720) con Norma 43, Excel y PDF](https://kudral.com/conciliacion-bancaria-5720-norma-43-excel.html)
- [Comparativa honesta: Kudral vs. Holded, Quipu e Inmatic](https://kudral.com/comparativa-kudral-holded-quipu-inmatic.html)
