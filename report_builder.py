"""
Construye el informe económico diario en HTML (y opcionalmente PDF).
Usa Claude AI para redactar el análisis narrativo si ANTHROPIC_API_KEY está configurada.
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
import locale

from jinja2 import Environment, FileSystemLoader
import anthropic

from config import ANTHROPIC_API_KEY, CLAUDE_MODEL, REPORTS_DIR, TEMPLATES_DIR

logger = logging.getLogger(__name__)

try:
    locale.setlocale(locale.LC_TIME, "es_AR.UTF-8")
except locale.Error:
    try:
        locale.setlocale(locale.LC_TIME, "es_ES.UTF-8")
    except locale.Error:
        pass  # Usar locale predeterminado


def _fmt_pesos(valor: Optional[float], decimales: int = 0) -> str:
    if valor is None:
        return "N/D"
    fmt = f"{{:,.{decimales}f}}"
    return "$" + fmt.format(valor).replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_pct(valor: Optional[float]) -> str:
    if valor is None:
        return "N/D"
    return f"{valor:.2f}%"


def _construir_prompt_narrativa(datos: dict) -> str:
    """Construye el prompt para el análisis narrativo de Claude."""
    dolares  = datos.get("dolares", {})
    brechas  = datos.get("brechas", {})
    bandas   = datos.get("bandas", {})
    tasas    = datos.get("tasas", {})
    reservas = datos.get("reservas", {})
    base_mon = datos.get("base_monetaria", {})
    fecha    = datos.get("fecha", datetime.now().strftime("%d/%m/%Y"))

    lineas = [
        f"Fecha del informe: {fecha}",
        "",
        "=== TIPOS DE CAMBIO ===",
    ]

    nombres_display = {
        "oficial": "Dólar Oficial",
        "blue": "Dólar Blue",
        "bolsa": "Dólar MEP/Bolsa",
        "contadoconliqui": "Dólar CCL",
        "mayorista": "Dólar Mayorista",
        "tarjeta": "Dólar Tarjeta",
    }
    for k, label in nombres_display.items():
        d = dolares.get(k, {})
        venta = d.get("venta")
        compra = d.get("compra")
        brecha = brechas.get(k)
        linea = f"  {label}: compra={_fmt_pesos(compra)} / venta={_fmt_pesos(venta)}"
        if brecha is not None:
            linea += f" (brecha vs oficial: {brecha:+.1f}%)"
        lineas.append(linea)

    lineas += ["", "=== BANDA CAMBIARIA ==="]
    if bandas:
        lineas.append(
            f"  Límite inferior: {_fmt_pesos(bandas.get('banda_inferior'))}"
        )
        lineas.append(
            f"  Límite superior: {_fmt_pesos(bandas.get('banda_superior'))}"
        )
        if bandas.get("tc_referencia"):
            lineas.append(
                f"  TC de referencia: {_fmt_pesos(bandas['tc_referencia'])}"
            )
        pos = bandas.get("posicion_en_banda_pct")
        if pos is not None:
            lineas.append(f"  Posición en banda: {pos:.1f}%")
        lineas.append(
            f"  Ajuste mensual de bandas: {bandas.get('crecimiento_mensual_pct', 1)}%"
        )

    lineas += ["", "=== TASAS DE INTERÉS (TNA) ==="]
    etiquetas_tasa = {
        "politica_monetaria":   "Política Monetaria",
        "pases_activos_1d":     "Pases Activos 1d",
        "pases_pasivos_1d":     "Pases Pasivos 1d",
        "badlar_privados":      "BADLAR Privados",
        "prestamos_personales": "Préstamos Personales",
    }
    for k, label in etiquetas_tasa.items():
        if tasas.get(k):
            valor = tasas[k].get("valor_actual")
            lineas.append(f"  {label}: {_fmt_pct(valor)}")

    lineas += ["", "=== MAGNITUDES MONETARIAS ==="]
    if reservas.get("valor_actual"):
        lineas.append(f"  Reservas internacionales: USD {reservas['valor_actual']:,.0f} millones")
    if base_mon.get("valor_actual"):
        lineas.append(f"  Base monetaria: ${base_mon['valor_actual']:,.0f} millones")

    contexto_datos = "\n".join(lineas)

    return f"""Eres un economista experto en macroeconomía argentina. \
Con base en los datos del día, redacta un análisis económico diario breve, claro y profesional en español argentino.

DATOS DEL DÍA:
{contexto_datos}

INSTRUCCIONES:
- Escribe 3 a 5 párrafos cortos con los puntos más relevantes del día.
- Menciona la situación cambiaria y las brechas entre tipos de cambio.
- Comenta sobre la posición del tipo de cambio dentro de las bandas del BCRA.
- Analiza las tasas de interés en contexto inflacionario argentino.
- Menciona las reservas y la base monetaria si hay cambios notables.
- Usa un tono informativo y objetivo, sin recomendaciones de inversión.
- No uses bullets ni listas, solo párrafos fluidos.
- Máximo 350 palabras.

Redactá el análisis a continuación, comenzando directamente con el primer párrafo sin título ni encabezado:
"""


def generar_narrativa(datos: dict) -> Optional[str]:
    """Llama a Claude para generar el análisis narrativo. Retorna None si no hay API key."""
    if not ANTHROPIC_API_KEY:
        logger.info("ANTHROPIC_API_KEY no configurada. Se omite el análisis narrativo.")
        return None

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        prompt = _construir_prompt_narrativa(datos)

        mensaje = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=600,
            messages=[{"role": "user", "content": prompt}],
        )
        return mensaje.content[0].text

    except anthropic.AuthenticationError:
        logger.error("API Key de Anthropic inválida. Verificar ANTHROPIC_API_KEY en .env")
        return None
    except Exception as e:
        logger.error("Error al generar narrativa con Claude: %s", e)
        return None


def generar_html(datos: dict, narrativa: Optional[str] = None) -> str:
    """Renderiza el template HTML con los datos del informe."""
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
    template = env.get_template("informe.html")

    dolares  = datos.get("dolares", {})
    brechas  = datos.get("brechas", {})
    bandas   = datos.get("bandas", {})
    tasas    = datos.get("tasas", {})
    reservas = datos.get("reservas", {})
    base_mon = datos.get("base_monetaria", {})
    tc_hist  = datos.get("tc_historico", [])

    ahora = datetime.now()

    try:
        fecha_larga = ahora.strftime("%-d de %B de %Y")
    except ValueError:
        fecha_larga = ahora.strftime("%d de %B de %Y")

    # Construir objetos accesibles en la plantilla Jinja2
    class AttrDict(dict):
        def __getattr__(self, k):
            return self.get(k)

    def to_attr(d):
        if isinstance(d, dict):
            return AttrDict({k: to_attr(v) for k, v in d.items()})
        return d

    dolares_tmpl  = {k: to_attr(v) for k, v in dolares.items()}
    bandas_tmpl   = to_attr(bandas)
    reservas_tmpl = to_attr(reservas)
    base_tmpl     = to_attr(base_mon)

    tasas_tmpl = {k: to_attr(v) for k, v in tasas.items()}

    return template.render(
        fecha          = ahora.strftime("%d/%m/%Y"),
        fecha_larga    = fecha_larga,
        fecha_generacion = ahora.strftime("%d/%m/%Y %H:%M"),
        dolares        = dolares_tmpl,
        brechas        = brechas,
        bandas         = bandas_tmpl,
        tasas          = tasas_tmpl,
        reservas       = reservas_tmpl,
        base_monetaria = base_tmpl,
        tc_historico   = tc_hist,
        tc_historico_json = json.dumps(tc_hist, ensure_ascii=False),
        narrativa      = narrativa,
        modelo_claude  = CLAUDE_MODEL if narrativa else "N/A",
    )


def guardar_html(contenido_html: str) -> Path:
    """Guarda el HTML y retorna la ruta del archivo."""
    nombre = f"informe_economico_{datetime.now().strftime('%Y%m%d_%H%M')}.html"
    ruta = REPORTS_DIR / nombre
    ruta.write_text(contenido_html, encoding="utf-8")
    logger.info("Informe HTML guardado en: %s", ruta)
    return ruta


def guardar_pdf(contenido_html: str, ruta_html: Path) -> Optional[Path]:
    """Convierte el HTML a PDF usando WeasyPrint (si está disponible)."""
    try:
        from weasyprint import HTML as WeasyprintHTML
        ruta_pdf = ruta_html.with_suffix(".pdf")
        WeasyprintHTML(string=contenido_html).write_pdf(str(ruta_pdf))
        logger.info("Informe PDF guardado en: %s", ruta_pdf)
        return ruta_pdf
    except ImportError:
        logger.warning("WeasyPrint no disponible. Solo se genera HTML.")
        return None
    except Exception as e:
        logger.error("Error al generar PDF: %s", e)
        return None
