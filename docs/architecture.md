# Manufacturing Intelligence Dashboard architecture

[English](#english) | [Español](#espanol)

[README](../README.md) · [Technical guide / Guía técnica](../DOCUMENTACION.md)

<a id="contents"></a>

**Table of Contents · Índice**

| # | English | Español |
|---:|---|---|
| 1 | [Batch and HTTP boundaries](#en-1) | [Límites entre el lote y HTTP](#es-1) |
| 2 | [Dynamic filtering and advanced production analytics](#en-2) | [Filtrado dinámico y analítica avanzada de producción](#es-2) |
| 3 | [Frontend architecture](#en-3) | [Arquitectura del frontend](#es-3) |
| 4 | [Running the service](#en-4) | [Ejecución del servicio](#es-4) |
| 5 | [Error handling and limitations](#en-5) | [Gestión de errores y limitaciones](#es-5) |
| 6 | [Verification](#en-6) | [Verificación](#es-6) |

<a id="english"></a>

**English version** · [Español](#espanol) · [Contents](#contents)

**Manufacturing Intelligence Dashboard architecture**

> The architecture below predates the standalone User Manual. There are now six sidebar sections and [106 Python tests](testing.md). Contextual help and the bilingual manual use local modules. See [current components](../DOCUMENTACION.md#en-11).

<a id="en-1"></a>

## Batch and HTTP boundaries

```mermaid
flowchart TD
    CLI["python -m src.main"] --> Pipeline["pipeline.py"]
    Pipeline --> Processing["processing.py"]
    CSV["data/sample_data.csv"] --> Processing
    Processing -->|Typed records and quality| Analytics["analytics.py"]
    Analytics -->|Metrics and coverage| Pipeline
    Processing -->|Same typed batch| Detection["anomaly_detection.py"]
    Detection -->|Scores and exclusions| Pipeline
    Processing -->|Quality report| Pipeline
    Pipeline -->|Atomic replacement| JSON["output/results.json"]
    Pipeline -->|Private event projection| Rows["results.json.events.json"]
    Rows --> Advanced["advanced_analytics.py · cached Pandas frame"]
    Advanced -->|Filtered aggregates| API
    Server["Uvicorn"] --> API["src.api:app"]
    Client["Dashboard · Fetch API"] -->|GET health and results| API
    API -->|HTML and static assets| Client
    JSON -->|Read one snapshot| API
    API --> Contract["schemas.py · Pydantic"]
    Contract -->|Public JSON| Client
```

The CLI runs the batch. Processing preserves source row numbers and validation
issues. Analytics computes the five metrics and their coverage. The pipeline
then fits and scores one Isolation Forest per eligible machine using the
same DataFrame. See [model design](anomaly_detection.md). The operational
criterion for records with defects is `Defect Count > 0`. See [analytics](analytics.md) for denominators
and [processing](data_processing.md) for field eligibility.

Uvicorn loads the ASGI app independently. Each full-batch request reads and validates
one snapshot in a synchronous FastAPI dependency. It never opens the CSV,
imports the batch pipeline or trains a model. The next request sees a replaced
report without restarting the service. A single results request keeps all
sections on the same snapshot across batch refreshes.

<a id="en-2"></a>

## Dynamic filtering and advanced production analytics

The pipeline writes a private sibling of the configured report, appending
`.events.json` to the filename. It contains normalized identifiers, status,
source timestamp, cycle duration, defect count, validity, data error and numeric issue
flags. Temperature is used to derive the issue flag and is not stored. IDs
flagged by processing are grouped with missing IDs. No event file is mounted
as an HTTP resource. Keep both outputs outside the public static directory.

The file contains the SHA-256 digest of the public report. Each file is
replaced atomically. When either file's identity, size or modification time
changes, the next dynamic request checks the report digest and population
before caching a read-only DataFrame in that worker. A missing file or a
mismatch during publication returns 503. Retry after the batch finishes.
The original batch endpoints work without the event file. This design
assumes trusted, single-writer batch files and enough memory per worker.

`GET /api/v1/filter-options` lists observed dimensions and valid timestamp
bounds. `GET /api/v1/analytics` accepts repeated `machine_id`, `product_id`
and `production_status` values. Values within one dimension match with OR,
dimensions combine with AND. Optional `date_from` and `date_to` are inclusive
source calendar days. Missing timestamps remain in undated queries only.
Invalid or reversed dates return 422. No matches return 200 with zero events,
empty groups and null rates or means.

The original functions in `analytics.py` compute assessment metrics for the
selection. The active mean uses nonnegative Completed and Rejected cycles
directly. Each machine, product and observed pair has its own cycle sample
size and known and unknown defect coverage. Missing combinations have zero
events and no defined rate. Zero known defects yield no defined defect share.

| Percentage | Numerator | Denominator |
|---|---|---|
| Defect distribution | Known defects in group | Known defects in selection |
| Error Percentage | Distinct data error rows | All events in the same group |
| Defect record percentage | Events with positive defect counts | All events in the same group |
| Critical validation errors | Events with critical validation errors | Selected events |
| Numeric issues | Distinct events with invalid or missing cycle, temperature or defect values, except permitted downtime blanks | Selected events |
| Status or production share | Events with the given status or group | Selected events |
| Anomalies | Full-batch Isolation Forest flags | Evaluated batch events |

<a id="en-3"></a>

## Frontend architecture

FastAPI serves `frontend/index.html` at `/` and mounts only the frontend
directory at `/static`. The report, CSV and Python source live outside that
mount. Hash navigation switches between five sections without another server
request. Architecture and documentation remain usable if a batch is missing.

- `js/api.js` fetches health, results, options and analytics from the same origin,
  checks HTTP and JSON responses and times out stalled requests. The dedicated
  metric, machine, quality and anomaly routes are linked in the documentation.
- `js/production.js` applies the selection once for all five production views.
  Tab changes use the same response. Charts update existing instances on
  filter changes. Global anomaly results remain separate from filtered data.
- `js/dashboard.js` formats backend values, renders text safely, controls the
  mobile menu and handles retry. Machine filtering, score sorting and ten-row
  pagination apply to the anomaly table. Summary charts show the full batch.
- `js/charts.js` creates and destroys Chart.js instances when views change.
  Production bars turn horizontal on phones. The scatter plot uses the two
  server-provided classes. The histogram groups signed scores into intervals
  of 0.025 anchored at zero for display. It does not change model predictions.
- `npm ci` and `npm run build` compile Tailwind from `frontend/css/input.css`
  and copy the pinned chart library, font and licenses into local assets.

The backend owns all five metrics. Missing values display as unavailable.
The interface shows measurement coverage and warns when defect totals and
rates are lower bounds. The API indicator measures server availability only.
For screenshots see the [overview](screenshots/overview.png) and
[anomaly charts](screenshots/anomalies.png).

<a id="en-4"></a>

## Running the service

From the repository root with the virtual environment activated, run the
batch when a new report is needed, then start the service.

```powershell
python -m src.main
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

The factory argument `create_app(results_path=...)` takes precedence over
`RESULTS_PATH`, which defaults to `output/results.json`. Relative paths resolve
from the project root. Set the environment variable before startup. Clients
cannot supply filesystem paths in requests.

[Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc)
and [OpenAPI](http://127.0.0.1:8000/openapi.json) describe the service.

| GET route | Response model | Scope |
|---|---|---|
| /health | HealthResponse | Server liveness independent of report availability |
| /api/v1/filter-options | FilterOptions | Available filters and date bounds |
| /api/v1/analytics | AnalyticsResponse | Selection metrics and group breakdowns |
| /api/v1/metrics | MetricsResponse | Five production metrics |
| /api/v1/machines | MachineProductionResponse | Counts including unassigned events |
| /api/v1/data-quality | DataQualityResponse | Validation details and metric coverage |
| /api/v1/anomalies | AnomalyResponse | Statistical flags, normal points, signed scores and exclusions |
| /api/v1/results | ResultsResponse | Complete public snapshot |

Example request and response for the supplied batch:

```powershell
curl.exe http://127.0.0.1:8000/api/v1/machines
```

```json
{
  "production_count_by_machine": {
    "MC-001": 312, "MC-002": 313, "MC-003": 313, "MC-004": 313,
    "MC-005": 310, "MC-006": 312, "MC-007": 312, "MC-008": 313,
    "unassigned": 2
  }
}
```

<a id="en-5"></a>

## Error handling and limitations

Responses use a JSON `detail` string for errors. Unknown routes return 404.
Invalid declared request parameters return 422. The current GET routes have
no required parameters. Unreadable, missing, malformed or incompatible
reports return 503 on dependent routes. Unexpected failures return 500.
Error bodies omit exception text and file paths.

Pydantic excludes undeclared properties, constrains machine IDs and limits
transformation text to known public descriptions. Update that list when
processing descriptions change. Nullable metrics retain JSON null. Unknown
defect counts limit the defect sum and percentage. Units remain unconfirmed.
The API does not assess report age. Refresh after a batch replacement to
reload the choices and global anomaly report.
Reports from earlier batches without anomaly results still serve the original
routes. The anomaly endpoint returns 503 until a new batch is generated.
The full snapshot now includes scatter points, increasing response size.
The dashboard uses manual refresh and has no authentication in this phase.

<a id="en-6"></a>

## Verification

The 96 passing Python cases include individual and combined filters, private
file availability, coverage, empty groups, original metric equality and dates.
Chrome checks exercise multi-selection, reset, all five analysis views,
empty results, chart updates and responsive navigation.

Open [the dashboard](http://127.0.0.1:8000/) and run `npm run test:ui`
with Chrome installed and the service running to check layouts and interactions.
The separate Python suite can run offline with `python -m pytest -q`.
FastAPI TestClient uses HTTPX against the ASGI
application with temporary pipeline reports. Tests compare analytics and API
responses, verify public fields, null handling, error sanitization, refreshed
files and OpenAPI contracts. No external server is needed.

---

<a id="espanol"></a>

**Versión en español** · [English](#english) · [Índice](#contents)

**Arquitectura de Manufacturing Intelligence Dashboard**

> La arquitectura descrita precede al manual independiente. Actualmente hay seis secciones laterales y [106 pruebas de Python](testing.md). La ayuda contextual y el manual bilingüe usan módulos locales. Consulta los [componentes actuales](../DOCUMENTACION.md#es-11).

<a id="es-1"></a>

## Límites entre el lote y HTTP

```mermaid
flowchart TD
    CLI["python -m src.main"] --> Pipeline["pipeline.py"]
    Pipeline --> Processing["processing.py"]
    CSV["data/sample_data.csv"] --> Processing
    Processing -->|Typed records and quality| Analytics["analytics.py"]
    Analytics -->|Metrics and coverage| Pipeline
    Processing -->|Same typed batch| Detection["anomaly_detection.py"]
    Detection -->|Scores and exclusions| Pipeline
    Processing -->|Quality report| Pipeline
    Pipeline -->|Atomic replacement| JSON["output/results.json"]
    Pipeline -->|Private event projection| Rows["results.json.events.json"]
    Rows --> Advanced["advanced_analytics.py · cached Pandas frame"]
    Advanced -->|Filtered aggregates| API
    Server["Uvicorn"] --> API["src.api:app"]
    Client["Dashboard · Fetch API"] -->|GET health and results| API
    API -->|HTML and static assets| Client
    JSON -->|Read one snapshot| API
    API --> Contract["schemas.py · Pydantic"]
    Contract -->|Public JSON| Client
```

La CLI ejecuta el lote. El procesamiento conserva las referencias a las filas y las incidencias. La analítica calcula cinco métricas y su cobertura. A continuación el pipeline entrena y evalúa un Isolation Forest por máquina elegible con el mismo DataFrame. Consulta el [diseño del modelo](anomaly_detection.md). El criterio para registros con defectos es `Defect Count > 0`. Consulta [analítica](analytics.md) para los denominadores y [procesamiento](data_processing.md) para la elegibilidad por campo.

Uvicorn carga la aplicación ASGI de forma independiente. Cada petición de lote completo lee y valida una instantánea mediante una dependencia síncrona de FastAPI. No abre el CSV, importa el pipeline por lotes ni entrena modelos. La siguiente solicitud ve el informe sustituido sin reiniciar el servicio. Solicitar los resultados completos en una llamada mantiene sus secciones sobre la misma versión durante actualizaciones.

<a id="es-2"></a>

## Filtrado dinámico y analítica avanzada de producción

El pipeline añade `.events.json` al nombre del informe configurado para crear un archivo privado junto a él. Contiene identificadores normalizados, estado, fecha original, ciclo, defectos e indicadores de validez, errores de datos e incidencias numéricas. La temperatura contribuye al indicador y se omite en el archivo. Los identificadores marcados se agrupan con los ausentes. El archivo de eventos no se publica como recurso HTTP. Mantén ambas salidas fuera del directorio estático público.

El archivo contiene el resumen SHA-256 del informe público. Cada archivo se sustituye atómicamente. Si cambia la identidad, tamaño o fecha de modificación de cualquiera, la siguiente petición dinámica comprueba el resumen y la población antes de guardar en caché un DataFrame de solo lectura por proceso. La ausencia de archivos o una discrepancia durante la publicación produce 503. Reintenta al finalizar el lote. Las rutas originales funcionan sin el archivo de eventos. El diseño presupone archivos de confianza, un solo escritor y memoria suficiente por proceso.

`GET /api/v1/filter-options` enumera las dimensiones observadas y los límites válidos de fechas. `GET /api/v1/analytics` admite valores repetidos de `machine_id`, `product_id` y `production_status`. Se aplica OR dentro de una dimensión y AND entre dimensiones. Los días opcionales `date_from` y `date_to` son inclusivos en el calendario de origen. Las fechas ausentes solo permanecen en consultas sin límites temporales. Fechas incorrectas o invertidas devuelven 422. Sin coincidencias se obtiene 200 con cero eventos, grupos vacíos y tasas o medias nulas.

Las funciones originales de `analytics.py` calculan las métricas de la evaluación para la selección. La media activa usa directamente ciclos no negativos de Completed y Rejected. Cada máquina, producto y par observado tiene su tamaño de muestra y cobertura de defectos conocidos y desconocidos. Las combinaciones ausentes tienen cero eventos y tasa indefinida. Con cero defectos conocidos la participación queda indefinida.

| Porcentaje | Numerador | Denominador |
|---|---|---|
| Distribución de defectos | Defectos conocidos del grupo | Defectos conocidos de la selección |
| Error Percentage | Filas distintas con errores de datos | Eventos del mismo grupo |
| Porcentaje de registros con defectos | Eventos con defectos positivos | Eventos del mismo grupo |
| Errores críticos | Eventos con errores críticos de validación | Eventos seleccionados |
| Incidencias numéricas | Eventos distintos con ciclo, temperatura o defectos inválidos o ausentes, salvo vacíos permitidos en paros | Eventos seleccionados |
| Estado o participación de producción | Eventos del estado o grupo | Eventos seleccionados |
| Anomalías | Alertas de Isolation Forest del lote completo | Eventos evaluados del lote |

<a id="es-3"></a>

## Arquitectura del frontend

FastAPI sirve `frontend/index.html` en `/` y monta solo el directorio frontend en `/static`. El informe, el CSV y las fuentes Python quedan fuera. La navegación por fragmentos cambia entre las cinco secciones originales sin otra petición al servidor. Arquitectura y documentación funcionan aunque falte el lote.

- `js/api.js` solicita salud, resultados, opciones y analítica al mismo origen, comprueba HTTP y JSON y limita el tiempo de espera. La documentación enlaza rutas específicas de métricas, máquinas, calidad y anomalías.
- `js/production.js` aplica una selección para las cinco vistas. Cambiar de pestaña reutiliza la respuesta. Los gráficos actualizan sus instancias al filtrar. Las anomalías globales permanecen separadas.
- `js/dashboard.js` formatea resultados, representa texto de forma segura, controla el menú móvil y los reintentos. El filtro de máquina, el orden por puntuación y las páginas de diez filas afectan a la tabla de anomalías. Los gráficos de resumen conservan el lote.
- `js/charts.js` crea y destruye instancias Chart.js al cambiar de vista. Las barras de producción pasan a horizontales en teléfonos. La dispersión usa las dos clases del servidor. El histograma agrupa puntuaciones con signo en intervalos de 0.025 desde cero sin alterar predicciones.
- `npm ci` y `npm run build` compilan Tailwind desde `frontend/css/input.css` y copian localmente las versiones fijadas de la biblioteca de gráficos, la fuente y las licencias.

El backend calcula las cinco métricas. La interfaz indica valores no disponibles, cobertura y límites inferiores de totales y tasas de defectos. El indicador de API solo mide disponibilidad del servidor. Consulta las capturas de [vista general](screenshots/overview.png) y [anomalías](screenshots/anomalies.png).

<a id="es-4"></a>

## Ejecución del servicio

Desde la raíz con el entorno virtual activo, ejecuta el lote cuando necesites un informe nuevo y arranca el servicio.

```powershell
python -m src.main
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

El argumento `create_app(results_path=...)` tiene prioridad sobre `RESULTS_PATH`, cuyo valor predeterminado es `output/results.json`. Las rutas relativas parten de la raíz. Define la variable antes del arranque. Los clientes no proporcionan rutas del sistema de archivos en las solicitudes.

[Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc)
y [OpenAPI](http://127.0.0.1:8000/openapi.json) describen el servicio.

| Ruta GET | Modelo de respuesta | Alcance |
|---|---|---|
| /health | HealthResponse | Servidor activo independientemente de la disponibilidad del informe |
| /api/v1/filter-options | FilterOptions | Filtros disponibles y límites temporales |
| /api/v1/analytics | AnalyticsResponse | Métricas de la selección y desglose por grupos |
| /api/v1/metrics | MetricsResponse | Cinco métricas de producción |
| /api/v1/machines | MachineProductionResponse | Conteos con eventos sin asignar |
| /api/v1/data-quality | DataQualityResponse | Validación y cobertura de métricas |
| /api/v1/anomalies | AnomalyResponse | Alertas estadísticas, puntos normales, puntuaciones con signo y exclusiones |
| /api/v1/results | ResultsResponse | Instantánea pública completa |

Ejemplo de petición y respuesta para el lote suministrado.

```powershell
curl.exe http://127.0.0.1:8000/api/v1/machines
```

```json
{
  "production_count_by_machine": {
    "MC-001": 312, "MC-002": 313, "MC-003": 313, "MC-004": 313,
    "MC-005": 310, "MC-006": 312, "MC-007": 312, "MC-008": 313,
    "unassigned": 2
  }
}
```

<a id="es-5"></a>

## Gestión de errores y limitaciones

Los errores incluyen una cadena JSON `detail`. Las rutas desconocidas devuelven 404. Los parámetros declarados no válidos producen 422. Ninguna ruta GET actual exige parámetros de consulta. Los informes ilegibles, ausentes, mal formados o incompatibles producen 503 en rutas dependientes. Los fallos inesperados devuelven 500. Los mensajes omiten detalles de excepciones y rutas locales.

Pydantic excluye propiedades no declaradas, restringe identificadores de máquina y limita las transformaciones a descripciones públicas conocidas. Actualiza la lista si cambian los textos de procesamiento. Las métricas anulables conservan null. Los conteos desconocidos limitan suma y porcentaje. Las unidades siguen sin confirmar. La API no evalúa la antigüedad del informe. Tras sustituirlo, actualiza para recargar opciones y anomalías globales.

Los informes antiguos sin anomalías siguen funcionando en las rutas originales. La ruta de anomalías devuelve 503 hasta generar otro lote. Los puntos de dispersión aumentan el tamaño de la respuesta completa. La actualización es manual y en esta fase no hay autenticación.

<a id="es-6"></a>

## Verificación

Los 96 casos de Python superados en esa fase cubrían filtros individuales y combinados, disponibilidad del archivo privado, cobertura, grupos vacíos, igualdad de métricas originales y fechas. Chrome comprueba selección múltiple, restablecimiento, cinco vistas, resultados vacíos, actualización de gráficos y navegación adaptable.

Abre [el dashboard](http://127.0.0.1:8000/) y ejecuta `npm run test:ui` con Chrome instalado y el servicio iniciado para comprobar diseño e interacciones. La batería Python funciona sin conexión con `python -m pytest -q`. TestClient de FastAPI usa HTTPX sobre ASGI con informes temporales. Las pruebas comparan analítica y API y verifican campos públicos, nulos, errores sin información privada, renovación de archivos y contratos OpenAPI. No hace falta servidor externo.

[↑ Table of Contents · Índice](#contents)
