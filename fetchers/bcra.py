"""
Fetchers para datos del Banco Central de la República Argentina (BCRA).

Fuentes:
  - api.bcra.gob.ar/estadisticas/v2.0  → base monetaria, tasas, reservas
  - api.bcra.gob.ar/estadisticascambiarias/v1.0 → tipos de cambio oficiales
  - estadisticasbcra.com (requiere token)  → series históricas y variables monetarias
"""
import logging
from datetime import date, timedelta
from typing import Optional
import requests

from config import BCRA_TOKEN

logger = logging.getLogger(__name__)
TIMEOUT = 10

# ─── BCRA API pública (sin token) ────────────────────────────────────────────
BCRA_STATS_BASE = "https://api.bcra.gob.ar/estadisticas/v2.0"
BCRA_FX_BASE = "https://api.bcra.gob.ar/estadisticascambiarias/v1.0"

# Variable IDs de la API pública del BCRA (principales variables)
VARIABLE_IDS = {
    "reservas_internacionales_mmusd": 1,
    "base_monetaria_mmars":           4,
    "tasa_politica_monetaria":        6,
    "tasa_pases_activos_1d":          15,
    "tasa_pases_pasivos_1d":          16,
    "tipo_cambio_minorista":          19,
    "tipo_cambio_mayorista":          25,
    "tipo_cambio_referencia":         27,
    "tipo_cambio_euro":               28,
    "tipo_cambio_real_brasileno":     29,
}

# ─── API con token (estadisticasbcra.com) ────────────────────────────────────
BCRA_TOKEN_BASE = "http://api.estadisticasbcra.com"


def _get(url: str, headers: Optional[dict] = None) -> Optional[dict | list]:
    try:
        resp = requests.get(url, headers=headers or {}, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        logger.warning("Error fetching %s: %s", url, e)
        return None


def _get_ultimas_n_observaciones(id_variable: int, n: int = 5) -> Optional[list]:
    """
    Obtiene las últimas n observaciones de una variable del BCRA usando la API
    pública. Busca hacia atrás hasta 60 días para encontrar datos recientes.
    """
    hoy = date.today()
    desde = hoy - timedelta(days=60)
    url = (
        f"{BCRA_STATS_BASE}/DatosVariable/{id_variable}"
        f"/{desde.isoformat()}/{hoy.isoformat()}"
    )
    data = _get(url)
    if data and isinstance(data, dict):
        resultados = data.get("results", [])
        return resultados[-n:] if resultados else None
    return None


def _ultimo_valor(id_variable: int) -> Optional[float]:
    observaciones = _get_ultimas_n_observaciones(id_variable, n=1)
    if observaciones:
        return observaciones[-1].get("valor")
    return None


# ─── Funciones públicas ───────────────────────────────────────────────────────

def fetch_principales_variables() -> dict:
    """
    Retorna un dict con las principales variables monetarias y cambiarias
    del BCRA (último valor disponible).
    """
    resultado: dict = {}

    for nombre, id_var in VARIABLE_IDS.items():
        valor = _ultimo_valor(id_var)
        resultado[nombre] = valor

    return resultado


def fetch_tasas() -> dict:
    """
    Retorna las tasas de interés más relevantes.
    """
    tasas_ids = {
        "politica_monetaria":  6,
        "pases_activos_1d":    15,
        "pases_pasivos_1d":    16,
    }

    tasas: dict = {}
    for nombre, id_var in tasas_ids.items():
        obs = _get_ultimas_n_observaciones(id_var, n=3)
        if obs:
            tasas[nombre] = {
                "valor_actual":   obs[-1].get("valor"),
                "fecha":          obs[-1].get("fecha"),
                "historico":      obs,
            }

    # Si tenemos token, complementar con BADLAR
    if BCRA_TOKEN:
        tasas.update(_fetch_tasas_token())

    return tasas


def _fetch_tasas_token() -> dict:
    headers = {"Authorization": f"Bearer {BCRA_TOKEN}"}
    extras: dict = {}

    endpoints = {
        "badlar_privados":        "/tasa_depositos_30_dias",
        "prestamos_personales":   "/tasa_prestamos_personales",
    }

    for nombre, path in endpoints.items():
        data = _get(f"{BCRA_TOKEN_BASE}{path}", headers=headers)
        if data and isinstance(data, list) and len(data) > 0:
            ultimo = data[-1]
            extras[nombre] = {
                "valor_actual": ultimo.get("v"),
                "fecha":        ultimo.get("d"),
                "historico":    data[-3:],
            }

    return extras


def fetch_base_monetaria() -> dict:
    """
    Retorna datos de la base monetaria (en millones de pesos).
    Incluye los últimos 5 valores para mostrar tendencia.
    """
    obs = _get_ultimas_n_observaciones(VARIABLE_IDS["base_monetaria_mmars"], n=10)
    if not obs:
        return {}

    return {
        "valor_actual":  obs[-1].get("valor"),
        "fecha":         obs[-1].get("fecha"),
        "historico":     obs,
        "unidad":        "millones de pesos",
    }


def fetch_reservas() -> dict:
    """
    Retorna reservas internacionales del BCRA (en millones de USD).
    """
    obs = _get_ultimas_n_observaciones(VARIABLE_IDS["reservas_internacionales_mmusd"], n=10)
    if not obs:
        return {}

    return {
        "valor_actual": obs[-1].get("valor"),
        "fecha":        obs[-1].get("fecha"),
        "historico":    obs,
        "unidad":       "millones de USD",
    }


def fetch_tipo_cambio_oficial_historico(dias: int = 30) -> list:
    """
    Retorna el histórico reciente del tipo de cambio oficial minorista.
    Útil para visualizar la evolución dentro de las bandas cambiarias.
    """
    hoy = date.today()
    desde = hoy - timedelta(days=dias)
    url = (
        f"{BCRA_STATS_BASE}/DatosVariable/{VARIABLE_IDS['tipo_cambio_minorista']}"
        f"/{desde.isoformat()}/{hoy.isoformat()}"
    )
    data = _get(url)
    if data and isinstance(data, dict):
        return data.get("results", [])
    return []


def fetch_bandas_cambiarias() -> dict:
    """
    Retorna información sobre las bandas cambiarias del BCRA.

    Argentina adoptó un esquema de bandas cambiarias en abril de 2025.
    Las bandas se amplían mensualmente (1% por mes).

    Intentamos obtener la banda inferior y superior desde la API pública.
    Si no están disponibles, retornamos los valores de referencia conocidos.
    """
    # Bandas cambiarias vigentes (publicadas por BCRA, se actualizan mensualmente)
    # Valores de referencia: banda inferior 1.000 ARS/USD, superior 1.400 ARS/USD
    # (vigentes al inicio del esquema, abril 2025)
    # Estos valores crecen 1% mensual.

    banda_inferior_base = 1000.0
    banda_superior_base = 1400.0
    fecha_inicio = date(2025, 4, 14)     # Fecha de inicio del esquema
    crecimiento_mensual = 0.01           # 1% mensual

    hoy = date.today()
    meses_transcurridos = (
        (hoy.year - fecha_inicio.year) * 12 + (hoy.month - fecha_inicio.month)
    )
    meses_transcurridos = max(0, meses_transcurridos)

    factor = (1 + crecimiento_mensual) ** meses_transcurridos
    banda_inferior = round(banda_inferior_base * factor, 2)
    banda_superior = round(banda_superior_base * factor, 2)

    # Intentar obtener el tipo de cambio de referencia actual
    tc_referencia = _ultimo_valor(VARIABLE_IDS["tipo_cambio_referencia"])
    tc_minorista = _ultimo_valor(VARIABLE_IDS["tipo_cambio_minorista"])

    resultado = {
        "banda_inferior": banda_inferior,
        "banda_superior": banda_superior,
        "amplitud_banda": round(banda_superior - banda_inferior, 2),
        "fecha_inicio_esquema": fecha_inicio.isoformat(),
        "crecimiento_mensual_pct": crecimiento_mensual * 100,
        "tc_referencia": tc_referencia,
        "tc_minorista":  tc_minorista,
        "fuente": "Cálculo basado en comunicado BCRA (14/04/2025)",
    }

    # Posición dentro de la banda (si tenemos el TC de referencia)
    tc = tc_referencia or tc_minorista
    if tc and banda_inferior and banda_superior:
        posicion_pct = (
            (tc - banda_inferior) / (banda_superior - banda_inferior) * 100
        )
        resultado["posicion_en_banda_pct"] = round(posicion_pct, 1)

    return resultado
