# Production Dashboard integration QA

[English](#english) | [Español](#espanol)

[README](../README.md) · [Technical guide / Guía técnica](../DOCUMENTACION.md)

<a id="contents"></a>

**Table of Contents · Índice**

| # | English | Español |
|---:|---|---|
| 1 | [Testing Strategy](#en-1) | [Estrategia de pruebas](#es-1) |
| 2 | [Test Environment](#en-2) | [Entorno de pruebas](#es-2) |
| 3 | [Unit Testing](#en-3) | [Pruebas unitarias](#es-3) |
| 4 | [Integration Testing](#en-4) | [Pruebas de integración](#es-4) |
| 5 | [API Testing](#en-5) | [Pruebas de API](#es-5) |
| 6 | [Machine Learning Validation](#en-6) | [Validación del aprendizaje automático](#es-6) |
| 7 | [Frontend Testing](#en-7) | [Pruebas del frontend](#es-7) |
| 8 | [Test Results](#en-8) | [Resultados](#es-8) |
| 9 | [Issues Identified and Resolved](#en-9) | [Problemas detectados y resueltos](#es-9) |
| 10 | [Known Limitations](#en-10) | [Limitaciones conocidas](#es-10) |
| 11 | [Pending Manual Tests](#en-11) | [Pruebas manuales pendientes](#es-11) |
| 12 | [Documentation validation](#en-12) | [Validación documental](#es-12) |

<a id="english"></a>

**English version** · [Español](#espanol) · [Contents](#contents)

**Production Dashboard integration QA**

> Phase 8 results. Subsequent [browser checks](../tests/dashboard.cjs) also cover the separate manual, languages and dialogs.

<a id="en-1"></a>

## Testing Strategy

On 2026-12-30, branch `test/integration` started at `21255ef`. The review followed one
batch through processing, reporting, the API and the browser. Independent calculations
use Python's CSV reader, Decimal and Counter. Pytest writes to temporary paths.
SHA-256 checks before and after testing matched for the original CSV, quality report,
public report and private event file.

<a id="en-2"></a>

## Test Environment

Windows PowerShell, Python 3.14.11, pytest 9.2.0, pandas 3.1.2, scikit-learn 1.10.0,
FastAPI 0.170.4, Pydantic 2.14.4, Uvicorn 0.58.0 and HTTPX 0.29.0 in the project
environment. Browser checks used Node.js 26.15.1, npm 10.8.3, Playwright Core and
installed Chrome. Chart.js and Tailwind assets were built locally.

A temporary copy started with tracked files only. The QA edits were copied into it
before the final validation. A new virtual environment, pip install, pip check and
npm ci succeeded. No existing report, project virtual environment or node_modules
directory was copied. To repeat in a disposable working copy with Python 3.14 on PATH,
run these PowerShell commands from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
npm.cmd ci
python -m src.main
npm.cmd run build
python -m pytest -v --tb=short --basetemp=".pytest_tmp_$(Get-Random)" -p no:cacheprovider
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

From another terminal in the same directory run `npm.cmd run test:ui`.
The QA run used a free loopback port via `DASHBOARD_URL` and stopped the server after testing.

<a id="en-3"></a>

## Unit Testing

Processing tests cover file errors, column normalization, typing, missing fields,
duplicate marking and row references. Analytics tests isolate valid denominators,
negative counts, unknown totals and grouping. Detection tests exercise eligibility,
per-machine history, labels, signed scores and repeatability.

<a id="en-4"></a>

## Integration Testing

Two runs produced byte-identical reports and event files. The rebuilt files also
matched the original output hashes. All 2,500 events remain in the batch, including
one repeated row and 11 rows with validation errors. Eligibility is specific to each metric.

| Requirement | Independent result | Automated evidence under tests/ |
| --- | --- | --- |
| Input records | 2,500 CSV rows excluding header | test_integration.py · test_csv_metrics_and_coverage |
| Average cycle time | 57.87349238171611 over 2,494 nonnegative values including zero. Four missing and two negative times excluded | test_integration.py · test_csv_metrics_and_coverage |
| Total defects | 383 from 2,498 known counts. Two values of −1 remain unknown | test_integration.py · test_csv_metrics_and_coverage |
| Production count by machine | MC-001 through MC-008 in order — 312, 313, 313, 313, 310, 312, 312, 313 plus 2 unassigned | test_integration.py · test_csv_metrics_and_coverage |
| Records with defects | 234 / 2,500 = 9.36%. Each of 102 multi-defect events counts once | test_integration.py · test_csv_metrics_and_coverage |
| Data quality and publication | Missing, invalid and duplicate rows, deterministic output and recovery | test_processing.py, test_integration.py |
| Filtered analysis | Group totals, inclusive bounds, statuses, cycle time, production and defect shares, error rates | test_advanced_analytics.py, test_integration.py · test_real_combined_filter_denominators |
| REST API | Schema, status, privacy and agreement across routes | test_api.py, test_integration.py · test_read_only_endpoints |
| Isolation Forest | Outlier, source row partition, signs, rates, grouping and repeatability | test_anomaly_detection.py, test_integration.py |
| Dashboard | API values, interaction, responsive layout and fallback states | dashboard.cjs |

Active cycle time uses only Completed and Rejected attempts with valid times.
Its unfiltered mean is 60.64558403361344 over 2,380 attempts. Group defect record rates use
group events. Production and defect shares use selected events and selected known
defects respectively. Unknown counts limit the reported defect sum and defect record rate.

<a id="en-5"></a>

## API Testing

TestClient checked `/health`, `/`, `/docs`, `/redoc`, `/openapi.json` and all seven
routes under `/api/v1` — metrics, machines, data-quality, anomalies, results,
filter-options and analytics. Guards fail the test if a request processes the CSV,
runs the pipeline or fits Isolation Forest. Public responses matched the generated
report. Missing or invalid files return sanitized 503 responses on affected routes.
Invalid dates and reversed ranges return 422. Unmatched IDs produce empty selections
with null rates. Tests cover single and repeated selections, combined fields and inclusive days.

Code review covered module boundaries, imports, annotations, documentation, exception
handling, paths, dependencies and browser rendering. The CSV and private report are
outside the static mount. Direct and encoded traversal probes returned 404.
No embedded credentials were identified in reviewed application code. Dynamic values
use text rendering. Keep custom output paths outside `frontend/` because the entire
directory is public. This review covers the local configuration only.

<a id="en-6"></a>

## Machine Learning Validation

Each machine uses cycle time and temperature, at least 256 eligible observations,
100 trees, automatic contamination and seed 42. The controlled 280-row test detected
the deliberately isolated last observation. Source row checks compared measurements,
machine IDs and anomaly details with CSV records and verified finite signed scores.

- 2,371 evaluated = 1,938 normal + 433 anomalous (18.2623% of evaluated events).
- 129 excluded = 11 quality errors + 1 duplicate + 115 non-production events + 2 missing measurements after prior exclusions.
- Flags by machine from MC-001 to MC-008 were 41, 77, 37, 52, 49, 57, 66 and 54.

These are retrospective flags. No labeled outcomes support accuracy, precision,
recall or F1 estimates.

<a id="en-7"></a>

## Frontend Testing

Chrome ran at 1440×1000, 1280×800, 820×1050 and 390×844. Checks covered CSS,
JavaScript, Chart.js, KPIs, all analysis views, multiple selections, reset, navigation,
sorting, pagination, refresh, sidebar widths, localStorage persistence, keyboard
activation, tooltips, chart resizing and horizontal overflow. The browser compared
displayed values with live HTTP responses. Intercepted responses exercised loading,
empty selections, 503, retry and null values. No unexpected console errors occurred.
Both GitHub link targets matched the repository URL. Both Swagger links targeted
`/docs` and its HTML included the Swagger bootstrap.

Calculated contrast ratios for selected CSS colors were 14.08 for body text on the
page, 10.24 for sidebar text, 4.76 for muted text on white and 4.64 for white on
the primary button. These samples do not constitute an accessibility audit.

<a id="en-8"></a>

## Test Results

**Subsequent data quality regression.** 117 Python cases passed in 20.04 s with one Starlette warning. Chrome verified all five KPIs before and after filtering and reset. Independent CSV checks confirmed 234 positive records (9.36%) and 17 data error records (0.68%). The historical Phase 8 runs follow.

| Final run | Collected | Passed | Failed | Errors | Skipped | Warnings | Pytest time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Project virtual environment | 106 | 106 | 0 | 0 | 0 | 1 | 22.97 s |
| Fresh virtual environment | 106 | 106 | 0 | 0 | 0 | 1 | 23.06 s |

Chrome passed separately. No coverage tool was installed in the project environment.
Starlette emitted a TestClient HTTPX deprecation warning. The frontend build
reported stale Browserslist data. Both completed successfully.

<a id="en-9"></a>

## Issues Identified and Resolved

Five regression cases failed before the fixes and passed afterward.

| Failure | Correction | Regression in test_integration.py |
| --- | --- | --- |
| A locked public report left new private events paired with the old report | Restore prior event bytes on report I/O failure or remove the new orphan on first publication | test_failed_report_replace_preserves_previous_batch |
| Invalid product text, a string boolean or an impossible timestamp could leak through filters, corrupt counts or produce 500 | Validate event fields on cache miss before pandas conversion and return a generic 503 | test_invalid_private_event_is_unavailable (three cases) |
| An in-range anomaly rate contradicted the counts | Compare the reported percentage with the evaluated population and anomaly count | test_inconsistent_anomaly_rate_is_unavailable |

<a id="en-10"></a>

## Known Limitations

- Each file replacement is atomic individually. Use one batch writer. A process kill or failed rollback can still require batch regeneration. Readers reject mismatched pairs.
- Python dependencies use version ranges. Reproducibility was checked on the tested stack.
- The browser test requires installed Chrome or a configured compatible browser.
- Local QA supports final documentation and deployment preparation. Hosted behavior and capacity remain unverified.

<a id="en-11"></a>

## Pending Manual Tests

- Open the external GitHub destination and exercise Swagger UI with its external assets available.
- Check full keyboard focus order, screen readers, zoom, physical mobile devices and other browsers.
- In a future authorized staging environment, verify startup, output persistence, permissions, concurrent requests and recovery after interruption.

---

<a id="en-12"></a>

## Documentation validation

Phase 9 checked eight Markdown files. This review is separate from the Phase 8 test runs above.

| Check | Result |
|---|---|
| Navigation | Local links, file targets, section IDs and bilingual index entries resolved. The README has nine sections per language and the technical guide has sixteen. |
| Translation | Compared paired headings, tables, formulas and terminology. Fenced code blocks match across languages, including commands and Mermaid definitions. |
| Architecture | Rendered all 14 Mermaid blocks in Chrome with Mermaid 11.12.0, including five technical diagrams per language. |
| Contracts | TestClient verified 14 GET examples against the local application, including all eight OpenAPI paths. An invalid date returned 422. The combined filter example selected 61 events. |
| Evidence | Cross-checked 15 requirement IDs, implementation references, test names and sample results. Verified CLI help and installed Python dependencies with pip check. |
| Scope | No new deployment or platform certification. Linux/macOS steps were reviewed only. Phase 8 remains the source for the two full regression timings. |

<a id="espanol"></a>

**Versión en español** · [English](#english) · [Índice](#contents)

**QA de integración de Production Dashboard**

> Resultados de la fase 8. Las [pruebas de navegador](../tests/dashboard.cjs) posteriores cubren también el manual independiente, los idiomas y los diálogos.

<a id="es-1"></a>

## Estrategia de pruebas

El 2026-12-30 la rama `test/integration` partió de `21255ef`. Se siguió un lote por procesamiento, informes, API y navegador. Los cálculos independientes usaron el lector CSV de Python, Decimal y Counter. Pytest escribió en rutas temporales. Las huellas SHA-256 anteriores y posteriores coincidieron para el CSV, el informe de calidad, el informe público y el archivo de eventos privado.

<a id="es-2"></a>

## Entorno de pruebas

Windows PowerShell, Python 3.14.11, pytest 9.2.0, pandas 3.1.2, scikit-learn 1.10.0, FastAPI 0.170.4, Pydantic 2.14.4, Uvicorn 0.58.0 y HTTPX 0.29.0 en el entorno del proyecto. Para el navegador se usaron Node.js 26.15.1, npm 10.8.3, Playwright Core y Chrome instalado. Los recursos de Chart.js y Tailwind se prepararon localmente.

Una copia temporal comenzó únicamente con archivos versionados. Se copiaron los cambios de QA antes de la validación final. Se creó un entorno virtual y se completaron pip install, pip check y npm ci. No se copiaron informes previos, entorno virtual ni node_modules. Para repetir en una copia desechable con Python 3.14 en PATH, ejecuta en PowerShell desde la raíz.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
npm.cmd ci
python -m src.main
npm.cmd run build
python -m pytest -v --tb=short --basetemp=".pytest_tmp_$(Get-Random)" -p no:cacheprovider
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

En otra terminal del mismo directorio ejecuta `npm.cmd run test:ui`. QA utilizó un puerto local libre mediante `DASHBOARD_URL` y detuvo el servidor al terminar.

<a id="es-3"></a>

## Pruebas unitarias

Procesamiento cubre errores de archivo, normalización de columnas, tipos, ausencias, duplicados y referencias de filas. Analítica aísla denominadores válidos, negativos, totales desconocidos y agrupación. Detección comprueba elegibilidad, historial por máquina, etiquetas, puntuaciones con signo y repetibilidad.

<a id="es-4"></a>

## Pruebas de integración

Dos ejecuciones generaron informes y archivos de eventos idénticos byte a byte. Las huellas también coincidieron con los originales. Permanecieron los 2,500 eventos, incluida una copia y 11 filas con errores de validación. La elegibilidad depende de cada métrica.

| Requisito | Resultado independiente | Evidencia automática en tests/ |
|---|---|---|
| Registros | 2,500 filas sin encabezado | test_integration.py · test_csv_metrics_and_coverage |
| Media de ciclo | 57.87349238171611 con 2,494 valores no negativos, incluido cero. Se excluyen cuatro ausentes y dos negativos | test_integration.py · test_csv_metrics_and_coverage |
| Defectos | 383 en 2,498 conteos conocidos. Dos −1 quedan desconocidos | test_integration.py · test_csv_metrics_and_coverage |
| Producción por máquina | MC-001 a MC-008 en orden — 312, 313, 313, 313, 310, 312, 312, 313 y 2 sin asignar | test_integration.py · test_csv_metrics_and_coverage |
| Registros con defectos | 234 / 2,500 = 9.36%. Cada uno de los 102 eventos con varios defectos cuenta una vez | test_integration.py · test_csv_metrics_and_coverage |
| Calidad y publicación | Datos ausentes, inválidos y duplicados, salida determinista y recuperación | test_processing.py, test_integration.py |
| Análisis filtrado | Totales por grupo, límites inclusivos, estados, tiempos, participación de producción y defectos, tasas de error | test_advanced_analytics.py, test_integration.py · test_real_combined_filter_denominators |
| API REST | Esquema, estado, privacidad y coherencia entre rutas | test_api.py, test_integration.py · test_read_only_endpoints |
| Isolation Forest | Extremo, partición por fila, signos, tasas, grupos y repetibilidad | test_anomaly_detection.py, test_integration.py |
| Dashboard | Valores de API, interacción, diseño adaptable y estados alternativos | dashboard.cjs |

El ciclo activo considera solo intentos Completed y Rejected con tiempos válidos. La media sin filtros es 60.64558403361344 en 2,380 intentos. La tasa de registros con defectos usa eventos del grupo. Las participaciones de producción y defectos usan eventos seleccionados y defectos conocidos seleccionados respectivamente. Los conteos desconocidos limitan la suma y la tasa de registros con defectos.

<a id="es-5"></a>

## Pruebas de API

TestClient comprobó `/health`, `/`, `/docs`, `/redoc`, `/openapi.json` y las siete rutas de `/api/v1` para metrics, machines, data-quality, anomalies, results, filter-options y analytics. La prueba falla si una solicitud procesa el CSV, ejecuta el pipeline o entrena Isolation Forest. Las respuestas públicas coincidieron con el informe. Archivos ausentes o inválidos producen 503 sin detalles internos. Las fechas inválidas o invertidas producen 422. Los identificadores sin coincidencias generan selecciones vacías con tasas nulas. Se prueban selecciones simples, repetidas, combinadas y días inclusivos.

<a id="es-6"></a>

## Validación del aprendizaje automático

Cada máquina usa ciclo y temperatura, al menos 256 observaciones elegibles, 100 árboles, contaminación automática y semilla 42. La prueba controlada de 280 filas detectó la última observación aislada deliberadamente. Se contrastaron mediciones, identificadores y detalles de anomalías con las filas CSV y se verificaron puntuaciones finitas con signo.

- 2,371 evaluados = 1,938 normales + 433 anómalos (18.2623% de los evaluados).
- 129 excluidos = 11 errores de calidad + 1 copia + 115 eventos sin producción + 2 mediciones ausentes tras exclusiones previas.
- Las alertas de MC-001 a MC-008 fueron 41, 77, 37, 52, 49, 57, 66 y 54.

Son alertas retrospectivas. Sin etiquetas no hay base para estimar exactitud, precisión, sensibilidad ni F1.

<a id="es-7"></a>

## Pruebas del frontend

Chrome se ejecutó a 1440×1000, 1280×800, 820×1050 y 390×844. Se comprobaron CSS, JavaScript, Chart.js, indicadores, todas las vistas de análisis, selección múltiple, restablecimiento, navegación, orden, paginación, actualización, anchos de barra lateral, persistencia en localStorage, teclado, ayudas emergentes, ajuste de gráficas y desbordamiento horizontal. El navegador comparó valores mostrados con respuestas HTTP reales. Se interceptaron respuestas para simular carga, selecciones vacías, 503, reintento y nulos. No hubo errores inesperados de consola. Ambos enlaces GitHub coincidieron con el repositorio. Los dos enlaces Swagger apuntaban a `/docs` y el HTML incluía la inicialización de Swagger.

Los contrastes calculados fueron 14.08 para el texto principal, 10.24 para la barra lateral, 4.76 para texto secundario sobre blanco y 4.64 para blanco en el botón principal. La muestra no constituye una auditoría de accesibilidad.

<a id="es-8"></a>

## Resultados

**Regresión posterior de calidad de datos.** Pasaron 117 casos de Python en 20.04 s con una advertencia de Starlette. Chrome verificó los cinco indicadores antes y después de filtrar y restablecer. La comprobación independiente confirmó 234 registros positivos (9.36%) y 17 registros con errores de datos (0.68%). A continuación se conservan las ejecuciones históricas de la fase 8.

| Ejecución final | Recopiladas | Superadas | Fallidas | Errores | Omitidas | Advertencias | Tiempo Pytest |
|---|---:|---:|---:|---:|---:|---:|---:|
| Entorno virtual del proyecto | 106 | 106 | 0 | 0 | 0 | 1 | 22.97 s |
| Entorno virtual nuevo | 106 | 106 | 0 | 0 | 0 | 1 | 23.06 s |

Chrome pasó por separado. El entorno carecía de herramienta de cobertura. Starlette advirtió sobre la obsolescencia de HTTPX con TestClient y la compilación sobre datos de Browserslist desactualizados. Ambos procesos terminaron correctamente.

<a id="es-9"></a>

## Problemas detectados y resueltos

Cinco casos fallaron antes de las correcciones y pasaron después.

| Fallo | Corrección | Regresión en test_integration.py |
|---|---|---|
| El bloqueo del informe público dejaba eventos nuevos con el informe anterior | Restaurar los bytes anteriores ante fallo de escritura o retirar el archivo huérfano en la primera publicación | test_failed_report_replace_preserves_previous_batch |
| Un producto inválido, un booleano textual o una fecha imposible podían filtrarse, alterar conteos o provocar 500 | Validar campos al cargar en caché antes de convertir con pandas y devolver 503 genérico | test_invalid_private_event_is_unavailable (tres casos) |
| Porcentaje dentro del rango pero contradictorio con los conteos | Comparar la tasa con la población evaluada y las anomalías | test_inconsistent_anomaly_rate_is_unavailable |

<a id="es-10"></a>

## Limitaciones conocidas

- Las sustituciones son atómicas por archivo. Usa un solo escritor. Una terminación abrupta o una restauración fallida pueden requerir regenerar el lote. Los lectores rechazan pares incoherentes.
- Python usa rangos de versiones. La reproducibilidad se verificó en el entorno probado.
- La prueba de navegador requiere Chrome instalado o un navegador compatible configurado.
- QA local permite preparar documentación y despliegue. Capacidad y comportamiento alojado siguen sin verificar.

<a id="es-11"></a>

## Pruebas manuales pendientes

- Abrir el destino externo GitHub y usar Swagger UI con sus recursos externos disponibles.
- Comprobar orden completo de foco, lectores de pantalla, zoom, móviles físicos y otros navegadores.
- En un entorno de preproducción autorizado, comprobar arranque, persistencia, permisos, concurrencia y recuperación tras interrupciones.

<a id="es-12"></a>

## Validación documental

En la fase 9 se revisaron ocho archivos Markdown. Esta revisión es independiente de las ejecuciones de la fase 8 anteriores.

| Comprobación | Resultado |
|---|---|
| Navegación | Se resolvieron enlaces locales, destinos, identificadores de sección y entradas de los índices bilingües. El README tiene nueve secciones por idioma y la guía técnica dieciséis. |
| Traducción | Se contrastaron encabezados, tablas, fórmulas y terminología. Los bloques de código coinciden en ambos idiomas, incluidos los comandos y diagramas Mermaid. |
| Arquitectura | Se renderizaron los 14 bloques Mermaid en Chrome con Mermaid 11.12.0, incluidos cinco diagramas técnicos por idioma. |
| Contratos | TestClient verificó 14 ejemplos GET con la aplicación local, incluidas las ocho rutas OpenAPI. Una fecha inválida devolvió 422. El ejemplo combinado seleccionó 61 eventos. |
| Evidencia | Se contrastaron 15 requisitos, referencias de implementación, nombres de pruebas y resultados de la muestra. Se verificaron la ayuda de la CLI y las dependencias instaladas con pip check. |
| Alcance | No se realizó despliegue ni certificación en otras plataformas. Los pasos de Linux/macOS solo se revisaron. Los tiempos de ambas regresiones completas proceden de la fase 8. |

[↑ Table of Contents · Índice](#contents)
