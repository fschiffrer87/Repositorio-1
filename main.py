#!/usr/bin/env python3
"""
Informe Económico Diario – Argentina
=====================================
Genera automáticamente un informe HTML (y PDF opcional) con:
  - Tipos de cambio (oficial, blue, MEP, CCL, mayorista, tarjeta)
  - Banda cambiaria del BCRA
  - Tasas de interés (política monetaria, BADLAR, etc.)
  - Base monetaria y reservas internacionales
  - Análisis narrativo redactado por Claude AI (opcional)

Uso:
    python main.py                  → genera solo HTML
    python main.py --pdf            → genera HTML + PDF
    python main.py --sin-ia         → omite el análisis de Claude AI
    python main.py --ayuda          → muestra este mensaje
"""
import argparse
import logging
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

# ── Configuración de logging ──────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("informe")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generador de Informe Económico Diario – Argentina",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Genera también una versión PDF del informe (requiere WeasyPrint)",
    )
    parser.add_argument(
        "--sin-ia",
        action="store_true",
        help="Omite el análisis narrativo generado por Claude AI",
    )
    parser.add_argument(
        "--abrir",
        action="store_true",
        help="Abre el informe en el navegador al terminar",
    )
    return parser.parse_args()


def imprimir_banner():
    print("\n" + "=" * 60)
    print("  INFORME ECONÓMICO DIARIO – ARGENTINA")
    print(f"  {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("=" * 60)


def main():
    args = parse_args()
    imprimir_banner()

    # ── 1. Obtener datos ──────────────────────────────────────────────────────
    from fetchers.dolar import fetch_dolares, calcular_brechas
    from fetchers.bcra import (
        fetch_principales_variables,
        fetch_tasas,
        fetch_base_monetaria,
        fetch_reservas,
        fetch_tipo_cambio_oficial_historico,
        fetch_bandas_cambiarias,
    )

    logger.info("Obteniendo tipos de cambio...")
    dolares = fetch_dolares()
    brechas = calcular_brechas(dolares)

    logger.info("Obteniendo datos del BCRA...")
    tasas          = fetch_tasas()
    base_monetaria = fetch_base_monetaria()
    reservas       = fetch_reservas()
    bandas         = fetch_bandas_cambiarias()
    tc_historico   = fetch_tipo_cambio_oficial_historico(dias=30)

    datos = {
        "dolares":        dolares,
        "brechas":        brechas,
        "tasas":          tasas,
        "base_monetaria": base_monetaria,
        "reservas":       reservas,
        "bandas":         bandas,
        "tc_historico":   tc_historico,
        "fecha":          datetime.now().strftime("%d/%m/%Y"),
    }

    # ── 2. Resumen en consola ─────────────────────────────────────────────────
    print("\n── Tipos de Cambio ────────────────────────────────────────")
    etiquetas = {
        "oficial":          "Oficial     ",
        "blue":             "Blue        ",
        "bolsa":            "MEP/Bolsa   ",
        "contadoconliqui":  "CCL         ",
        "mayorista":        "Mayorista   ",
        "tarjeta":          "Tarjeta     ",
    }
    for k, label in etiquetas.items():
        d = dolares.get(k, {})
        venta = d.get("venta")
        brecha = brechas.get(k)
        if venta:
            brecha_str = f" | Brecha: {brecha:+.1f}%" if brecha is not None else ""
            print(f"  {label} ${venta:>8,.0f}{brecha_str}")
        else:
            print(f"  {label} N/D")

    print("\n── Banda Cambiaria BCRA ───────────────────────────────────")
    if bandas:
        print(f"  Inferior : ${bandas.get('banda_inferior', 0):,.0f}")
        print(f"  Superior : ${bandas.get('banda_superior', 0):,.0f}")
        if bandas.get("tc_referencia"):
            print(f"  Referencia: ${bandas['tc_referencia']:,.0f}")
        if "posicion_en_banda_pct" in bandas:
            print(f"  Posición en banda: {bandas['posicion_en_banda_pct']:.1f}%")

    print("\n── Tasas de Interés (TNA) ─────────────────────────────────")
    etiq_tasas = {
        "politica_monetaria": "Política Monetaria",
        "pases_activos_1d":   "Pases Activos 1d  ",
        "pases_pasivos_1d":   "Pases Pasivos 1d  ",
        "badlar_privados":    "BADLAR Privados   ",
    }
    for k, label in etiq_tasas.items():
        if tasas.get(k):
            v = tasas[k].get("valor_actual")
            print(f"  {label}: {v:.2f}%" if v else f"  {label}: N/D")

    print("\n── Magnitudes Monetarias ──────────────────────────────────")
    if reservas.get("valor_actual"):
        print(f"  Reservas: USD {reservas['valor_actual']:,.0f} MM (al {reservas['fecha']})")
    if base_monetaria.get("valor_actual"):
        print(f"  Base Mon: ${base_monetaria['valor_actual']:,.0f} MM (al {base_monetaria['fecha']})")

    # ── 3. Análisis narrativo con Claude AI ───────────────────────────────────
    narrativa = None
    if not args.sin_ia:
        logger.info("Generando análisis narrativo con Claude AI...")
        from report_builder import generar_narrativa
        narrativa = generar_narrativa(datos)
        if narrativa:
            print("\n── Análisis IA generado ✓ ─────────────────────────────────")
        else:
            print("\n── Análisis IA: omitido (sin API key o error) ─────────────")

    # ── 4. Generar HTML ───────────────────────────────────────────────────────
    logger.info("Generando informe HTML...")
    from report_builder import generar_html, guardar_html, guardar_pdf

    html = generar_html(datos, narrativa=narrativa)
    ruta_html = guardar_html(html)

    print(f"\n✅ Informe generado: {ruta_html}")

    # ── 5. Generar PDF (opcional) ─────────────────────────────────────────────
    if args.pdf:
        logger.info("Generando PDF...")
        ruta_pdf = guardar_pdf(html, ruta_html)
        if ruta_pdf:
            print(f"✅ PDF generado: {ruta_pdf}")

    # ── 6. Abrir en navegador (opcional) ─────────────────────────────────────
    if args.abrir:
        webbrowser.open(ruta_html.resolve().as_uri())

    print("=" * 60 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrumpido por el usuario.")
        sys.exit(0)
    except Exception as e:
        logger.error("Error inesperado: %s", e, exc_info=True)
        sys.exit(1)
