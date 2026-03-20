"""
Fetchers para tipos de cambio del dólar en Argentina.
Fuentes: DolarAPI (dolarapi.com) y Bluelytics como respaldo.
"""
import logging
from datetime import datetime
from typing import Optional
import requests

logger = logging.getLogger(__name__)

DOLARAPI_BASE = "https://dolarapi.com/v1/dolares"
BLUELYTICS_URL = "https://api.bluelytics.com.ar/v2/latest"

TIMEOUT = 10


def _get(url: str) -> Optional[dict]:
    try:
        resp = requests.get(url, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        logger.warning("Error fetching %s: %s", url, e)
        return None


def fetch_dolares() -> dict:
    """
    Retorna un dict con los distintos tipos de cambio del dólar.
    Estructura de cada tipo:
        { "compra": float, "venta": float, "variacion": float | None, "fuente": str }
    """
    tipos = {
        "oficial":    f"{DOLARAPI_BASE}/oficial",
        "blue":       f"{DOLARAPI_BASE}/blue",
        "bolsa":      f"{DOLARAPI_BASE}/bolsa",
        "contadoconliqui": f"{DOLARAPI_BASE}/contadoconliqui",
        "mayorista":  f"{DOLARAPI_BASE}/mayorista",
        "tarjeta":    f"{DOLARAPI_BASE}/tarjeta",
        "cripto":     f"{DOLARAPI_BASE}/cripto",
    }

    resultado: dict = {}

    for nombre, url in tipos.items():
        data = _get(url)
        if data:
            resultado[nombre] = {
                "compra":    data.get("compra"),
                "venta":     data.get("venta"),
                "variacion": data.get("variacion"),
                "fuente":    "DolarAPI",
                "actualizado": data.get("fechaActualizacion"),
            }

    # Si oficial o blue fallaron, intentar con Bluelytics como respaldo
    if "oficial" not in resultado or "blue" not in resultado:
        blue_data = _get(BLUELYTICS_URL)
        if blue_data:
            if "oficial" not in resultado:
                of = blue_data.get("oficial", {})
                resultado["oficial"] = {
                    "compra":    of.get("value_buy"),
                    "venta":     of.get("value_sell"),
                    "variacion": None,
                    "fuente":    "Bluelytics",
                    "actualizado": blue_data.get("last_update"),
                }
            if "blue" not in resultado:
                bl = blue_data.get("blue", {})
                resultado["blue"] = {
                    "compra":    bl.get("value_buy"),
                    "venta":     bl.get("value_sell"),
                    "variacion": None,
                    "fuente":    "Bluelytics",
                    "actualizado": blue_data.get("last_update"),
                }

    return resultado


def calcular_brechas(dolares: dict) -> dict:
    """
    Calcula las brechas porcentuales respecto al dólar oficial.
    """
    brechas: dict = {}
    oficial_venta = dolares.get("oficial", {}).get("venta")

    if not oficial_venta:
        return brechas

    for tipo, datos in dolares.items():
        if tipo == "oficial":
            continue
        venta = datos.get("venta")
        if venta and oficial_venta:
            brecha = ((venta - oficial_venta) / oficial_venta) * 100
            brechas[tipo] = round(brecha, 1)

    return brechas
