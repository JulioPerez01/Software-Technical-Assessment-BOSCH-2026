# Production Dashboard

[English](#english) | [Español](#espanol)

<a id="contents"></a>

**Table of Contents · Índice**

| # | English | Español |
|---:|---|---|
| 1 | [Problem Description](#en-1) | [Descripción del problema](#es-1) |
| 2 | [Solution Architecture](#en-2) | [Arquitectura de la solución](#es-2) |
| 3 | [Technologies Used](#en-3) | [Tecnologías utilizadas](#es-3) |
| 4 | [Installation Instructions](#en-4) | [Instrucciones de instalación](#es-4) |
| 5 | [Run Instructions](#en-5) | [Instrucciones de ejecución](#es-5) |
| 6 | [Sample Results](#en-6) | [Resultados de ejemplo](#es-6) |
| 7 | [Tests Performed](#en-7) | [Pruebas realizadas](#es-7) |
| 8 | [Known Limitations](#en-8) | [Limitaciones conocidas](#es-8) |
| 9 | [AI Tools Used and Their Purpose](#en-9) | [Herramientas de IA utilizadas y su propósito](#es-9) |

<a id="english"></a>

**English version** · [Español](#espanol) · [Contents](#contents)

<a id="en-1"></a>

## Problem Description

Turn a [production CSV](data/sample_data.csv) into five event-level measures. Investigate process defects, unreliable data and unusual machine behavior separately.

<a id="en-2"></a>

## Solution Architecture

```mermaid
flowchart LR
  CSV --> P["Python · Pandas"]
  P --> A["analytics.py"]
  P --> M["Isolation Forest"]
  A --> R["results.json"]
  M --> R
  P --> E["results.json.events.json"]
  E --> F["advanced_analytics.py"]
  F --> API["FastAPI"]
  R --> API
  API <--> UI["Dashboard · Fetch"]
```

The CLI publishes two files. Requests read batch results or aggregate selected events without retraining.
[Technical guide](DOCUMENTACION.md#en-1) · [Architecture](docs/architecture.md#english) · [API reference](DOCUMENTACION.md#en-9)

<a id="en-3"></a>

## Technologies Used

Python, Pandas, scikit-learn, FastAPI, Uvicorn, Pydantic, CSV, JSON, HTML, JavaScript, Tailwind CSS, Chart.js, pytest, HTTPX, Playwright Core.

<a id="en-4"></a>

## Installation Instructions

From the repository root in PowerShell with Python 3.14 on PATH. Frontend assets are included. See [Linux/macOS, npm and troubleshooting](DOCUMENTACION.md#en-13).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

<a id="en-5"></a>

## Run Instructions

```powershell
python -m src.main
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

[Dashboard](http://127.0.0.1:8000/) · [Swagger UI](http://127.0.0.1:8000/docs) · [User Manual](http://127.0.0.1:8000/#manual)

Run the batch again after changing the CSV. Use Refresh to read the new report. Select **i** for contextual help.

<a id="en-6"></a>

## Sample Results

| Required metric | Supplied CSV |
|---|---|
| Input records | 2,500 |
| Average cycle time | 57.873492 (n = 2,494) |
| Total known defects | 383 |
| Events by machine | MC-001 … MC-008 → 312, 313, 313, 313, 310, 312, 312, 313 + 2 `unassigned` |
| Defect Count · records with defects | 234 / 2,500 = 9.36% (`Defect Count > 0`) |
| Error Percentage · data quality | 17 / 2,500 = 0.68% |

[Exploration](docs/data_analysis.md#english) · [Validation](docs/data_processing.md#english) · [Formulas](docs/analytics.md#english) · [Isolation Forest](docs/anomaly_detection.md#english)

<a id="en-7"></a>

## Tests Performed

Phase 8 passed 106/106 Python tests in both the project and clean environments. Chrome checks passed for filters, charts, navigation and error recovery. Later checks passed for dialogs and the separate bilingual manual. [QA](docs/testing.md#english)

<a id="en-8"></a>

## Known Limitations

Events do not establish finished quantities. Physical units are unspecified. Two unknown counts limit defect totals and defect record rates. Flags are retrospective and lack verified failure labels. Azure deployment was not run in this review.

<a id="en-9"></a>

## AI Tools Used and Their Purpose

- **ChatGPT** — planning, architecture design, prompt preparation, error analysis and technical support.
- **OpenAI Codex in VS Code** — implementation assistance, code generation, testing and documentation.

---

<a id="espanol"></a>

**Versión en español** · [English](#english) · [Índice](#contents)

<a id="es-1"></a>

## Descripción del problema

Convierte un [CSV de producción](data/sample_data.csv) en cinco métricas por evento. Investiga por separado los defectos del proceso, los datos poco fiables y los patrones inusuales de cada máquina.

<a id="es-2"></a>

## Arquitectura de la solución

```mermaid
flowchart LR
  CSV --> P["Python · Pandas"]
  P --> A["analytics.py"]
  P --> M["Isolation Forest"]
  A --> R["results.json"]
  M --> R
  P --> E["results.json.events.json"]
  E --> F["advanced_analytics.py"]
  F --> API["FastAPI"]
  R --> API
  API <--> UI["Dashboard · Fetch"]
```

La CLI publica dos archivos. Las peticiones leen el lote o agregan los eventos seleccionados sin reentrenar.
[Guía técnica](DOCUMENTACION.md#es-1) · [Arquitectura](docs/architecture.md#espanol) · [Referencia de la API](DOCUMENTACION.md#es-9)

<a id="es-3"></a>

## Tecnologías utilizadas

Python, Pandas, scikit-learn, FastAPI, Uvicorn, Pydantic, CSV, JSON, HTML, JavaScript, Tailwind CSS, Chart.js, pytest, HTTPX, Playwright Core.

<a id="es-4"></a>

## Instrucciones de instalación

Desde la raíz en PowerShell con Python 3.14 en PATH. Los recursos del frontend ya están incluidos. Consulta [Linux/macOS, npm y solución de problemas](DOCUMENTACION.md#es-13).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

<a id="es-5"></a>

## Instrucciones de ejecución

```powershell
python -m src.main
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

[Dashboard](http://127.0.0.1:8000/) · [Swagger UI](http://127.0.0.1:8000/docs) · [User Manual](http://127.0.0.1:8000/#manual)

Vuelve a ejecutar el lote si cambia el CSV. Pulsa Refresh para leer el nuevo informe y **i** para consultar la ayuda contextual.

<a id="es-6"></a>

## Resultados de ejemplo

| Métrica obligatoria | CSV proporcionado |
|---|---|
| Registros de entrada | 2,500 |
| Tiempo de ciclo promedio | 57.873492 (n = 2,494) |
| Total de defectos conocidos | 383 |
| Eventos por máquina | MC-001 … MC-008 → 312, 313, 313, 313, 310, 312, 312, 313 + 2 `unassigned` |
| Defect Count · registros con defectos | 234 / 2,500 = 9.36% (`Defect Count > 0`) |
| Error Percentage · calidad de datos | 17 / 2,500 = 0.68% |

[Exploración](docs/data_analysis.md#espanol) · [Validación](docs/data_processing.md#espanol) · [Fórmulas](docs/analytics.md#espanol) · [Isolation Forest](docs/anomaly_detection.md#espanol)

<a id="es-7"></a>

## Pruebas realizadas

En la fase 8 pasaron 106/106 pruebas Python tanto en el entorno del proyecto como en uno limpio. Chrome verificó filtros, gráficas, navegación y recuperación de errores. Las verificaciones posteriores de diálogos y manual bilingüe independiente también pasaron. [QA](docs/testing.md#espanol)

<a id="es-8"></a>

## Limitaciones conocidas

Los eventos no determinan cantidades terminadas. Faltan las unidades físicas. Dos conteos desconocidos limitan el total de defectos y la tasa de registros con defectos. Las alertas son retrospectivas y carecen de etiquetas de falla verificadas. Esta revisión no ejecutó el despliegue en Azure.

<a id="es-9"></a>

## Herramientas de IA utilizadas y su propósito

- **ChatGPT** — planificación, diseño de arquitectura, preparación de prompts, análisis de errores y apoyo técnico.
- **OpenAI Codex en VS Code** — asistencia en implementación, generación de código, pruebas y documentación.

[↑ Table of Contents · Índice](#contents)
