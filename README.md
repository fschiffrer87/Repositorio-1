# 📊 Informe Económico Diario — Argentina

Genera automáticamente un informe HTML/PDF con los principales indicadores económicos de Argentina:

- 💵 **Tipos de cambio**: Oficial, Blue, MEP/Bolsa, CCL, Mayorista, Tarjeta
- 🎯 **Banda cambiaria BCRA**: límites vigentes y posición del TC de referencia
- 📉 **Tasas de interés**: Política Monetaria, Pases, BADLAR
- 🏛️ **Base monetaria y reservas internacionales**
- 📈 **Gráfico de evolución** del tipo de cambio oficial (30 días)
- 🤖 **Análisis narrativo** redactado por Claude AI (opcional)

---

## ⚡ Instalación rápida

```bash
# 1. Clonar / descargar el repositorio
git clone <repo-url>
cd Repositorio-1

# 2. Crear entorno virtual e instalar dependencias
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus API keys
```

---

## 🔑 API Keys necesarias

| Variable | Descripción | Requerida |
|---|---|---|
| `ANTHROPIC_API_KEY` | Clave de Claude AI para el análisis narrativo | Opcional |
| `BCRA_TOKEN` | Token de la API de estadísticasbcra.com | Opcional |

### Obtener las API keys

**Claude AI (Anthropic):**
1. Ir a [console.anthropic.com](https://console.anthropic.com)
2. Crear cuenta → API Keys → Create Key
3. Copiar en `.env`: `ANTHROPIC_API_KEY=sk-ant-...`

**BCRA Token (estadisticasbcra.com):**
1. Ir a [estadisticasbcra.com/api/registracion](https://estadisticasbcra.com/api/registracion)
2. Registrarse con email (gratuito, 100 consultas/día)
3. Copiar el token en `.env`: `BCRA_TOKEN=<token>`

> **Sin ninguna API key**, el sistema igual genera el informe usando DolarAPI y la API pública del BCRA (ambas sin registro).

---

## 🚀 Uso

```bash
# Informe básico en HTML
python main.py

# Informe HTML + PDF
python main.py --pdf

# Informe sin análisis de IA
python main.py --sin-ia

# Generar y abrir en el navegador
python main.py --abrir

# Ver todas las opciones
python main.py --help
```

Los informes se guardan en la carpeta `reports/` con el nombre:
```
reports/informe_economico_YYYYMMDD_HHMM.html
```

---

## 📁 Estructura del proyecto

```
├── main.py               # Punto de entrada principal
├── config.py             # Configuración y variables de entorno
├── report_builder.py     # Construcción del informe y análisis IA
├── fetchers/
│   ├── dolar.py          # Tipos de cambio (DolarAPI + Bluelytics)
│   └── bcra.py           # BCRA: tasas, base monetaria, reservas, bandas
├── templates/
│   └── informe.html      # Template HTML del informe (Jinja2 + Chart.js)
├── reports/              # Informes generados (ignorado por git)
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🔌 Fuentes de datos

| Fuente | URL | Auth | Datos |
|---|---|---|---|
| DolarAPI | dolarapi.com | ❌ Sin registro | Todos los tipos de dólar |
| Bluelytics | bluelytics.com.ar | ❌ Sin registro | Oficial y Blue (respaldo) |
| BCRA Estadísticas | api.bcra.gob.ar | ❌ Sin registro | TC oficial, tasas, reservas, base |
| BCRA Series | estadisticasbcra.com | ✅ Token gratis | BADLAR, series históricas |

---

## 🗓️ Automatización con cron (Linux/Mac)

Para generar el informe todos los días a las 9:00 AM:

```bash
crontab -e
```

Agregar línea:
```
0 9 * * 1-5 /path/to/venv/bin/python /path/to/Repositorio-1/main.py --abrir
```

---

## 📋 Requisitos

- Python 3.10+
- Conexión a internet
- WeasyPrint (opcional, para PDF): puede requerir dependencias del sistema (`libpango`, `libcairo`)
