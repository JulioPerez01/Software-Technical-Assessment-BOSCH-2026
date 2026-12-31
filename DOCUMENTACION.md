# Production Dashboard · Technical documentation / Documentación técnica

[English](#english) | [Español](#espanol)

[README](README.md) · [QA](docs/testing.md)

<a id="contents"></a>

**Table of Contents · Índice**

| # | English | Español |
|---:|---|---|
| 1 | [Project Overview](#en-1) | [Descripción general del proyecto](#es-1) |
| 2 | [Functional Requirements](#en-2) | [Requisitos funcionales](#es-2) |
| 3 | [Information Requirements](#en-3) | [Requisitos de información](#es-3) |
| 4 | [Non-Functional Requirements](#en-4) | [Requisitos no funcionales](#es-4) |
| 5 | [Software Architecture](#en-5) | [Arquitectura de software](#es-5) |
| 6 | [Project Structure](#en-6) | [Estructura del proyecto](#es-6) |
| 7 | [Data Processing and Validation](#en-7) | [Procesamiento y validación de datos](#es-7) |
| 8 | [Production Metrics and Formulas](#en-8) | [Métricas de producción y fórmulas](#es-8) |
| 9 | [REST API Documentation](#en-9) | [Documentación de la API REST](#es-9) |
| 10 | [AI Engineering and Machine Learning](#en-10) | [Ingeniería de IA y aprendizaje automático](#es-10) |
| 11 | [Frontend Architecture](#en-11) | [Arquitectura del frontend](#es-11) |
| 12 | [Testing and Quality Assurance](#en-12) | [Pruebas y aseguramiento de calidad](#es-12) |
| 13 | [Installation and Execution](#en-13) | [Instalación y ejecución](#es-13) |
| 14 | [Technical Decisions](#en-14) | [Decisiones técnicas](#es-14) |
| 15 | [Known Limitations and Future Improvements](#en-15) | [Limitaciones conocidas y mejoras futuras](#es-15) |
| 16 | [Conclusion](#en-16) | [Conclusión](#es-16) |

<a id="english"></a>

**English version** · [Español](#espanol) · [Contents](#contents)

<a id="en-1"></a>

## Project Overview

Production Dashboard turns a machine-event CSV into a reproducible report and an interactive inspection tool. The assessment requires five measures. The extensions expose a read-only REST API, add unsupervised detection and present filtered comparisons. Operators can distinguish recorded defects, input problems and statistical flags. There is no live machine control or confirmed failure diagnosis.

<a id="en-2"></a>

## Functional Requirements

Acceptance values refer to the supplied sample. Python references start in `src/` and JavaScript references in `frontend/js/`.

| ID | Requirement name | Description | Acceptance criteria | Implementation |
| --- | --- | --- | --- | --- |
| FR-01 | CSV | Load production events | Reject wrong widths before typing. Preserve source order. | `processing.load_csv` |
| FR-02 | Validation | Classify each row | Retain 11 invalid rows and one extra copy. | `processing.process_data` |
| FR-03 | Input count | Count every event | 2,500 including duplicates | `analytics.calculate_total_records` |
| FR-04 | Cycle mean | Average usable durations | 57.873492 (n = 2,494) | `analytics.calculate_average_cycle_time` |
| FR-05 | Defects | Sum known counts | 383, excluding both −1 values | `analytics.calculate_total_defects` |
| FR-06 | Machines | Group events by machine | 2,498 assigned + 2 unassigned | `analytics.calculate_production_by_machine` |
| FR-07 | Error Percentage | Count distinct rows with data errors | 17 / 2,500 = 0.68% | `analytics.record_metrics` |
| FR-08 | Publication | Write paired JSON files | Repeat runs match byte for byte. | `pipeline.run_pipeline` |
| FR-09 | REST API | Serve validated reports | GET matches files without fitting. | `api.create_app` |
| FR-10 | Detection | Score eligible attempts | Every row is normal, flagged or excluded. | `anomaly_detection.detect_anomalies` |
| FR-11 | Dashboard | Display KPIs and charts | UI agrees with API values. | `dashboard.js + charts.js` |
| FR-12 | Filters | Select and reset events | Inclusive dates, repeated values, empty results | `advanced_analytics.filter_events` |
| FR-13 | Groups | Compare status, cycles, volume, defects and rates | Group totals reconcile with the selection. | `advanced_analytics.calculate_analytics` |
| FR-14 | Coverage | Report issues and denominators | Expose 2 unknown counts and row references. | `analytics.metric_coverage` |
| FR-15 | Help | Explain indicators and navigation | Dialogs and 12 chapters in two languages in a separate manual | `contextual-help.js` |

<a id="en-3"></a>

## Information Requirements

All seven column headers are required. The requirement column below concerns individual **values**. ID patterns check syntax only. The source does not establish equipment inventories, sensor units or the number of pieces per event. See the [original profile](docs/data_analysis.md#english).

| Column | Description | Type | Unit | Value | Allowed | Validation | Usage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Timestamp | Event time | datetime | s precision, no zone | Required | YYYY-MM-DD HH:MM:SS | Valid calendar instant | Date filters |
| Machine ID | Equipment | string | — | Required | MC-000…MC-999 | Three ASCII digits after prefix | Grouping and model partition |
| Product ID | Product reference | string | — | Required | PRD-000…PRD-999 | Three ASCII digits after prefix | Filters and groups |
| Cycle Time | Duration | Float64 | Unspecified | Required for attempts | ≥ 0 | Finite. Warn on zero attempts or positive downtime. | Means and model |
| Production Status | Operating state | string | — | Required | Completed, Rejected, Downtime | Normalize capitalization and check membership | Shares and eligibility |
| Defect Count | Reported faults | Int64 | Defects | Required | 0…2⁶³−1 | Exact integer. Preserve negative integers as errors. | Sums and defect record rates |
| Temperature | Sensor reading | Float64 | Unspecified | Optional with warning | Finite number | No inferred physical bounds | Quality and model |

- The DataFrame uses nullable typed fields named `timestamp`, `machine_id`, `product_id`, `cycle_time`, `production_status`, `defect_count`, `temperature` plus flags `is_valid`, `has_data_error` and `is_duplicate`. The `source_row` index starts at 1 after the header. Keep the same CSV to look up issues and predictions.
- Public `output/results.json` contains `metrics`, `metric_coverage`, `data_quality` and `anomaly_detection`. Quality includes severity counts, missing totals by field, transformations and rule-to-row lists. Detection includes row references, both measured features and scores for evaluated events, plus status and defect count for flags.
- Private `output/results.json.events.json` holds `report_hash` and ordered `rows`. Each row keeps timestamp, both IDs, status, cycle, defects, validity, `has_data_error`, `numeric_issue` and `missing_downtime_cycle`. Temperature contributes to the issue flag but is omitted. Invalid or missing identifiers become `unassigned` or `unknown` for machine or product respectively. Unrecognized or blank statuses become `Unknown`.

<a id="en-4"></a>

## Non-Functional Requirements

| Attribute|Implemented evidence|Boundary or proposal|
|---|---|---|
|Maintainability and modularity|Separate processing, analytics, scoring, contracts and presentation|Recheck help text when rules change|
|Reproducibility|Fixed seed, byte comparison and npm lockfile|Pin Python versions for future runs|
|Usability and responsiveness|Keyboard dialogs, bilingual manual, four Chrome viewport sizes|Full accessibility audit pending|
|Portability|Relative paths and local dashboard assets, Windows QA|Linux/macOS instructions are unverified here|
|Integrity and error handling|Strict file checks, per-file replacement and sanitized HTTP errors|No multi-file transaction or writer lock|
|Testability|Temporary paths, application factory and browser suite|No coverage percentage measured|

<a id="en-5"></a>

## Software Architecture

This modular, layered application separates a batch command from an HTTP server. They exchange files. The browser is a client of the same origin. Layers describe responsibilities within one repository. Filtered requests reuse calculation functions without invoking the CLI. See [architecture](docs/architecture.md#english).

|Layer|Responsibility|
|---|---|
|Presentation|HTML, CSS and JS manage interaction, format numbers and render charts.|
|API|FastAPI routes validate inputs and Pydantic contracts constrain responses.|
|Business logic and analytics|Field eligibility, denominators, group summaries and Pareto|
|Machine learning|Machine-specific fitting, decisions and exclusions|
|Data processing|Schema, normalization, types and row issues|
|Storage|Source CSV and two coordinated JSON files|

### General system architecture

```mermaid
flowchart LR
 CSV["data/sample_data.csv"] --> CLI["python -m src.main"]
 CLI --> R["results.json"]
 CLI --> E["results.json.events.json"]
 R --> API["Uvicorn + FastAPI"]
 E --> API
 API <--> B["Browser / Navegador"]
```

### Components and dependencies

```mermaid
flowchart TD
 main --> pipeline
 pipeline --> processing
 pipeline --> analytics
 pipeline --> anomaly_detection
 pipeline --> advanced_analytics
 api --> advanced_analytics
 advanced_analytics --> analytics
 api --> schemas
 dashboard.js --> api.js
 dashboard.js --> production.js
 production.js --> api.js
 dashboard.js --> charts.js
 production.js --> charts.js
 dashboard.js --> contextual-help.js
 contextual-help.js --> help-content.js
```

### Data flow

```mermaid
flowchart LR
 C["CSV"] --> V["load_csv"] --> D["process_data"]
 D --> Q["data_quality"]
 D --> K["metrics + metric_coverage"]
 D --> A["anomaly_detection"]
 Q --> R["results.json"]
 K --> R
 A --> R
 R -. SHA-256 .-> P["report_hash + rows"]
 D --> P
```

### API request flow

```mermaid
sequenceDiagram
 participant UI
 participant API as FastAPI
 participant FS as JSON
 UI->>API: GET /api/v1/results
 API->>FS: results.json
 FS-->>API: ResultsResponse input
 API-->>UI: 200 / 503
 UI->>API: GET /api/v1/analytics?machine_id=MC-001
 API->>FS: load_events
 FS-->>API: DataFrame
 API->>API: filter_events + calculate_analytics
 API-->>UI: 200 / 422 / 503
```

### Machine learning workflow

```mermaid
flowchart TD
 D["DataFrame"] --> P["prepare_features"]
 P --> X["excluded_by_reason"]
 P --> G["machine_id ≥ 256 rows / filas"]
 G --> F["IsolationForest.fit"]
 F --> S["predict + decision_function"]
 S --> A["score < 0 : anomalies"]
 S --> N["score ≥ 0 : normal_points"]
 A --> J["generate_anomaly_summary"]
 N --> J
 X --> J
```

<a id="en-6"></a>

## Project Structure

```text
Production Dashboard/
├── README.md, DOCUMENTACION.md, requirements.txt, .gitignore
├── package.json, package-lock.json, tailwind.config.cjs
├── data/sample_data.csv
├── output/.gitkeep
├── src/
│   ├── __init__.py, main.py, pipeline.py, processing.py
│   ├── analytics.py, advanced_analytics.py, anomaly_detection.py
│   └── api.py, schemas.py
├── frontend/
│   ├── index.html, mark.svg, vendor/
│   ├── css/ (input.css, styles.css, help.css)
│   └── js/ (api.js, dashboard.js, production.js, charts.js,
│            contextual-help.js, help-content.js)
├── scripts/vendor.cjs
├── tests/
│   ├── __init__.py, dashboard.cjs, test_processing.py, test_analytics.py
│   ├── test_advanced_analytics.py, test_anomaly_detection.py
│   └── test_api.py, test_integration.py
└── docs/
    ├── architecture.md, data_analysis.md, data_processing.md
    └── analytics.md, anomaly_detection.md, testing.md, screenshots/
```

`main.py` parses arguments and reports CLI failures. `pipeline.py` coordinates one processing pass, metrics, detection and publication. `processing.py` prepares the typed batch. `analytics.py` owns the five measures and coverage. `advanced_analytics.py` prepares and caches private events and groups selections. `anomaly_detection.py` owns fitting and scoring. `api.py` builds the service and `schemas.py` defines public contracts. Sections 11–13 cover client modules, tests and build files. Generated files are ignored by Git.

<a id="en-7"></a>

## Data Processing and Validation

1. Read comma-separated UTF-8 with optional BOM. Preflight the complete file with a strict CSV reader before reading text with Pandas. Stop on missing or empty files, header-only data, malformed quoting, encoding problems or wrong record width.
2. Trim and lowercase headers and replace whitespace runs with underscores. Reject empty, repeated or missing required names. Compare all raw fields, including extra columns, before normalization. Mark only later exact copies. Keep each row in source order.
3. Select required columns, trim values and separate blanks from literal tokens like NA. Uppercase IDs and capitalize status. Parse datetime, finite floats and exact signed 64-bit counts. Failed conversions produce missing typed values and critical issues. Negative values remain visible. No imputation or clipping.
4. Apply the dictionary rules. Blank temperature and blank downtime duration are warnings. Present but unparseable readings are critical. Batch fences Q1 − 1.5 × IQR and Q3 + 1.5 × IQR flag unusual temperatures and positive cycles for review when IQR is defined and positive. Multiple rules can match. Count a row once by highest severity.
5. Reconcile 2,500 = 11 invalid + 2,489 valid (2,476 clean + 13 warning-only). The extra copy already belongs to those totals. Serialize strict JSON without NaN. Replace private then public files individually via temporary files. If the second write raises an OS error, attempt to restore the prior private file or remove the new orphan. See [validation rules](docs/data_processing.md#english).

<a id="en-8"></a>

## Production Metrics and Formulas

Read the table with these populations. Counts retain duplicates, downtime and flagged rows unless the rule specifically excludes them. One event cannot establish the physical quantity produced.

- S = selected events (entire batch for assessment results), N = size of S. G = one machine, product or observed pair within S, n = size of G. Use G = S for selection totals. Missing IDs stay in fallback groups.
- C collects finite, nonnegative cycles including zero. A restricts C to Completed and Rejected attempts. D collects nonnegative integer defect counts, excluding missing, invalid and negative counts. E counts rows with positive Defect Count, once even for multiple defects. These collections retain repeated values.
- The first five rows map to `src/analytics.py` via FR-03–07. Group and status measures use `calculate_analytics`, `_group` and `_active_cycles` in `src/advanced_analytics.py`. The final rate uses `generate_anomaly_summary` in `src/anomaly_detection.py`.

| Measure | Fields or rule | Formula | Result field |
| --- | --- | --- | --- |
| Input events | All rows | N | `original_records` |
| Assessment cycle mean | Cycle Time, all statuses | Σ C(S) / len(C(S)) | `average_cycle_time` |
| Known defects | Defect Count | Σ D(S) | `total_defects` |
| Machine count | Machine ID, including unassigned | n per machine | `production_count_by_machine` |
| Data errors | All seven fields | 100 × records_with_data_errors / N | `error_percentage` |
| Defect Count and percentage | Defect Count | E(S), 100 × E(S) / N | `records_with_defects`, `defect_record_percentage` |
| Completed % | Production Status | 100 × count(Completed) / N | `statuses` |
| Rejected % | Production Status | 100 × count(Rejected) / N | `statuses` |
| Downtime % | Production Status | 100 × count(Downtime) / N | `statuses` |
| Unknown % | Missing or unrecognized status | 100 × count(Unknown) / N | `statuses` |
| Numeric issues | Cycle Time, Temperature, Defect Count | 100 × numeric_issue_records / N | `numeric_issue_percentage` |
| Critical quality errors | All seven fields | 100 × count(is_valid = false) / N | `critical_error_percentage` |
| Active cycle mean | Cycle Time, Production Status | Σ A(G) / len(A(G)) | `active_average_cycle_time` |
| Group defects | Defect Count | Σ D(G) | `total_defects` |
| Defect distribution | Defect Count | 100 × Σ D(G) / Σ D(S) | `defect_share` |
| Volume and share | Machine ID, Product ID | n, 100 × n / N | `records, production_share` |
| Group defect record percentage | Defect Count | 100 × E(G) / n | `defect_record_percentage` |
| Group error rate | All seven fields | 100 × records_with_data_errors in G / n | `error_percentage` |
| Cumulative Pareto | Machine ID, Defect Count | 100 × Σ D(first k machines) / Σ D(S) | `cumulative_percentage` |
| Anomaly rate | Cycle Time, Temperature, Machine ID | 100 × total_anomalies / evaluated_records | `anomaly_percentage` |

**Error Percentage** counts unique rows with at least one critical validation error, a blank in any of the seven input columns (including Downtime), or an extreme temperature. The batch uses finite readings and linear quartiles. With Q1 = 41.10, Q3 = 48.70 and IQR = 7.60, the outer fences Q1 − 3 × IQR and Q3 + 3 × IQR are 18.30 and 71.50. Only readings strictly outside count. Skip this rule for zero or undefined IQR. These are exploratory limits, not equipment tolerances. The 1.5 × IQR warnings, duplicate status, positive defects and Isolation Forest flags alone do not qualify.

The sample has 11 critical rows, three additional missing temperatures, one additional missing downtime duration and two additional readings of 145. The union gives **17 / 2,500 = 0.68%**. The batch fixes `has_data_error` before filtering. Divide its sum by the selected or grouped event count and multiply by 100. An empty denominator gives null. The separate `is_valid` flag continues to govern critical validation and model eligibility.

The five cards show event count, cycle mean, total known defects (383), Defect Count (234 rows, 9.36%) and Error Percentage. Defect Analysis includes counts and rates of affected records. Error Rate Analysis shows data quality by machine, product and pair. The API exposes source references in `data_quality.data_error_rows`. The analytics field `quality_error_percentage` mirrors `metrics.error_percentage`. Regenerate both files before starting the updated API. Clients using the former positive-count rate must read `defect_record_percentage`.

**Denominators and coverage.** A zero denominator yields null. If D is empty the defect sum and defect record rate are null. Otherwise unknown counts remain in the defect record denominator and the confirmed rate and sum are lower bounds. Zero known defects yield zero positive records and no defined distribution. Pareto sorts machines with known counts by descending defect totals. Group totals use raw rows, never an unweighted mean of rates.

`metric_coverage` counts len(C), N − len(D) and E. Known counts equal len(D). Active cycles used equal len(A). Count distinct rows with missing, invalid or negative cycle, missing or invalid temperature or unknown defects as numeric issues. Exempt only blank downtime cycles for the cycle check. Count allowed blanks and unusable timestamps separately. The numeric percentage measures **issues**. Critical quality uses all validation rules marked as errors.

**Example.** The original mean includes 114 downtime zeros and gives 57.87349238171611 across 2,494 values. Active production gives 60.64558403361344 across 2,380. Status counts are 2,218 Completed (88.72%), 167 Rejected (6.68%), 115 Downtime (4.60%) and 0 Unknown. Numeric issues affect 10 (0.40%) and critical errors 11 (0.44%). One downtime time is blank and two timestamps are invalid. MC-001 contributes 46/383 known defects but its defect record rate is 30/312 (9.62%) and its data error rate is 3/312 (0.96%). The [batch rules](docs/analytics.md#english) explain why 67 completed rows also report defects.

<a id="en-9"></a>

## REST API Documentation

Run the server in section 13. Each first cell below is an example HTTP request relative to `http://127.0.0.1:8000`. Response cells are **excerpts** of successful responses. Use [Swagger UI](http://127.0.0.1:8000/docs) to execute calls and [OpenAPI](http://127.0.0.1:8000/openapi.json) for complete models. `/static/{path}` maps to frontend files. The Swagger redirect helper does not implement application authentication.

| Method and example URL | Purpose | Response | HTTP | Example excerpt |
| --- | --- | --- | --- | --- |
| `GET /health` | Service liveness independent of reports | HealthResponse · status | 200 | `{"status":"ok"}` |
| `GET /api/v1/metrics` | Five batch measures | MetricsResponse · total_records, average_cycle_time, total_defects, production_count_by_machine, records_with_defects, defect_record_percentage, records_with_data_errors, error_percentage | 200, 503 | `{"total_records":2500,"total_defects":383,"records_with_defects":234,"defect_record_percentage":9.36,"records_with_data_errors":17,"error_percentage":0.68}` |
| `GET /api/v1/machines` | Machine counts | MachineProductionResponse · production_count_by_machine | 200, 503 | `{"production_count_by_machine":{"MC-001":312,"unassigned":2}}` |
| `GET /api/v1/data-quality` | Validation and coverage | DataQualityResponse · data_quality, metric_coverage | 200, 503 | `{"data_quality":{"invalid_records":11},"metric_coverage":{"unknown_defect_records":2}}` |
| `GET /api/v1/anomalies` | Batch predictions | AnomalyResponse · model, features, counts, anomaly_percentage, excluded_by_reason, anomalies_by_machine, anomalies, normal_points | 200, 503 | `{"evaluated_records":2371,"total_anomalies":433}` |
| `GET /api/v1/results` | Complete public report | ResultsResponse · metrics, data_quality, metric_coverage, anomaly_detection | 200, 503 | `{"metrics":{"total_records":2500},"anomaly_detection":{"normal_records":1938}}` |
| `GET /api/v1/filter-options` | Observed choices and bounds | FilterOptions · machines, products, production_statuses, min_timestamp, max_timestamp | 200, 503 | `{"min_timestamp":"2026-11-02T06:00:00","max_timestamp":"2026-11-07T10:57:00"}` |
| `GET /api/v1/analytics?machine_id=MC-001` | Selection and groups | AnalyticsResponse · metrics, metric_coverage, statuses, by_machine, by_product, by_machine_product, pareto | 200, 422, 503 | `{"metrics":{"total_records":312,"total_defects":46},"active_cycle_records":290}` |
| `GET /` | Dashboard shell | HTML | 200 | `<title>Production Dashboard</title>` |
| `GET /static/js/dashboard.js` | Static asset example | JavaScript | 200, 404 | `import { checkHealth, fetchResults } from "./api.js";` |
| `GET /docs` | Interactive reference | HTML | 200 | `<title>Manufacturing Intelligence API - Swagger UI</title>` |
| `GET /docs/oauth2-redirect` | Swagger helper page | HTML | 200 | `<title>Swagger UI: OAuth2 Redirect</title>` |
| `GET /redoc` | Reference viewer | HTML | 200 | `<title>Manufacturing Intelligence API - ReDoc</title>` |
| `GET /openapi.json` | API specification | JSON · openapi, info, paths, components | 200 | `{"openapi":"3.1.0"}` |

Only analytics declares query parameters. Supply optional repeatable strings `machine_id`, `product_id`, `production_status` and optional dates `date_from`, `date_to` (YYYY-MM-DD). Match any value in a field and all fields together. Dates include both source calendar days. Either limit removes undated rows. Unknown IDs yield 200 with zero events, empty groups and null means and rates. Other routes require no query parameters.

```bash
curl "http://127.0.0.1:8000/api/v1/analytics?machine_id=MC-001&machine_id=MC-002&product_id=PRD-001&production_status=Completed&date_from=2026-11-03&date_to=2026-11-05"
```

Analytics also returns active cycle mean and count, known defect count, numeric issue count and percentage, missing downtime cycles, quality error percentage and undated count. The batch routes use strict Pydantic models in [schemas.py](src/schemas.py) to reject nonfinite numbers, invalid counts and inconsistent populations and omit undeclared fields. Earlier reports can omit detection. Only the dedicated anomaly route then requires a refreshed report.

FastAPI maps invalid or reversed dates to 422. For example, `GET /api/v1/analytics?date_from=wrong` returns `{"detail":"Invalid request parameters."}`. Unknown paths return 404. Missing or invalid required reports and inconsistent event pairs yield 503 on affected routes. Unexpected application errors use 500 with a generic detail. A healthy service does not guarantee a current report.

<a id="en-10"></a>

## AI Engineering and Machine Learning

The question is whether a production attempt has unusual duration and temperature for its machine. Without verified labels, Isolation Forest uses random feature splits. Shorter isolation paths tend to signal unusual observations. Independent forests account for differences in machine baselines. Product and timestamp are contextual. Defects and status are excluded from the feature vector to avoid directly encoding process outcomes.

`prepare_features` assigns the first applicable exclusion. In order, 11 critical errors, one extra copy, 115 non-production rows, two unusable measurements and zero rows from machines below 256 eligible attempts. Keep valid Completed and Rejected attempts with finite positive `cycle_time` and finite `temperature`. No scaling, clipping or imputation. Excluded rows receive no label.

```python
IsolationForest(n_estimators=100, max_samples=256, contamination="auto", random_state=42)
```

Fit and score each machine on the same batch. `decision_function` below zero means −1 (flag), otherwise +1 (normal). Lower scores indicate stronger isolation within a model. Scores are not failure probabilities or verified causes. With scikit-learn 1.10.0, 2,371 evaluated = 1,938 normal + 433 flags (18.2623%). Of 433 flags, 44 have positive defect counts. Exclusions total 129. Validation covers a controlled extreme, signed decisions, repeatability and source rows. See [machine results](docs/anomaly_detection.md#english).

<a id="en-11"></a>

## Frontend Architecture

`frontend/index.html` contains six hash-addressed sections. `dashboard.js` handles routing, refresh, batch KPIs, quality rules, retry and the sidebar. A compact desktop rail persists in localStorage. At 1080 px and below it becomes a menu. Tailwind and custom styles use Steel & Cyan with sidebar #E3EBF1, text #15283B and primary #007F9E. `charts.js` manages Chart.js instances, mobile bars, scatter plots and a score histogram with bins of width 0.025.

1. `api.js` uses same-origin Fetch with a 15-second timeout and checks status and JSON content type. Refresh requests health and results, then filter options and analytics. Loading, empty, error and retry states distinguish unavailable reports from empty selections. Failure to initialize detailed analytics falls back to batch volume.
2. In Production Overview choose machines, products, statuses or dates and press Apply Filters. `production.js` reuses the response across Status, Cycles, Defects, Volume and Errors. Reset Filters restores all events. Machine Breakdown pairs selected production counts with full-batch flags. Review opens the anomaly table with its own machine selector, score order and ten-row pages. Quality and detection stay global.
3. Select **i** or press Enter or Space on it. Close with Escape, × or an outside click. `contextual-help.js` renders English dialogs and a standalone [User Manual](http://127.0.0.1:8000/#manual) from `help-content.js`. Change between English and Español without losing the chapter. The 12-topic index covers overview, metrics, filters, statuses, cycles, defects, volume, errors, quality, anomalies, FAQs and limitations. [Technical Documentation](http://127.0.0.1:8000/#documentation) lists API and project references separately.

<a id="en-12"></a>

## Testing and Quality Assurance

[Phase 8 QA](docs/testing.md#english) recorded 106/106 passing tests in 22.97 s locally and 23.06 s in a clean installation. Each run had zero failed, skipped or errored tests and one Starlette HTTPX deprecation warning. Unit tests cover types and formulas. Temporary integration reports check repeatability, failed writes and corrupt data. TestClient checks contracts and error handling. ML tests include a synthetic outlier and insufficient history. Chrome regression covered 1440×1000, 1280×800, 820×1050 and 390×844. Later UI regression also checked both manual languages and separation from technical documentation. No code coverage figure was measured.

### Traceability matrix

| ID | Implementation | Automated evidence |
| --- | --- | --- |
| FR-01 | `processing.load_csv` | [test_processing.py](tests/test_processing.py) · `test_structural_errors` |
| FR-02 | `processing.process_data` | [test_processing.py](tests/test_processing.py) · `test_original_sample_matches_exploratory_analysis` |
| FR-03 | `analytics.calculate_total_records` | [test_integration.py](tests/test_integration.py) · `test_csv_metrics_and_coverage` |
| FR-04 | `analytics.calculate_average_cycle_time` | [test_analytics.py](tests/test_analytics.py) · `test_field_eligibility_and_original_denominator` |
| FR-05 | `analytics.calculate_total_defects` | [test_analytics.py](tests/test_analytics.py) · `test_real_report_against_independent_csv_totals` |
| FR-06 | `analytics.calculate_production_by_machine` | [test_api.py](tests/test_api.py) · `test_machines_include_unassigned` |
| FR-07 | `analytics.record_metrics` | [test_integration.py](tests/test_integration.py) · `test_independent_data_errors` |
| FR-08 | `pipeline.run_pipeline` | [test_integration.py](tests/test_integration.py) · `test_repeatable_public_and_private_files` |
| FR-09 | `api.create_app` | [test_integration.py](tests/test_integration.py) · `test_read_only_endpoints` |
| FR-10 | `anomaly_detection.detect_anomalies` | [test_integration.py](tests/test_integration.py) · `test_source_row_partition_and_predictions` |
| FR-11 | `dashboard.js + charts.js` | [dashboard.cjs](tests/dashboard.cjs) |
| FR-12 | `advanced_analytics.filter_events` | [test_advanced_analytics.py](tests/test_advanced_analytics.py) · `test_filter_options_and_queries` |
| FR-13 | `advanced_analytics.calculate_analytics` | [test_integration.py](tests/test_integration.py) · `test_real_combined_filter_denominators` |
| FR-14 | `analytics.metric_coverage` | [test_api.py](tests/test_api.py) · `test_quality_includes_coverage` |
| FR-15 | `contextual-help.js` | [dashboard.cjs](tests/dashboard.cjs) |

<a id="en-13"></a>

## Installation and Execution

Start in the repository root with Python 3.14 on PATH. The commands below include optional asset rebuilding and checks. Use Node.js and npm for these steps. For normal use the compiled CSS, Chart.js and Inter font are included. Dependencies are declared in [requirements.txt](requirements.txt) and [package.json](package.json).

**Windows PowerShell**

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

The randomized pytest base directory avoids Windows temporary directory permissions. If activation is blocked, replace subsequent `python` calls with `.\.venv\Scripts\python.exe`.

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
npm ci
python -m src.main
npm run build
python -m pytest -v --tb=short
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

With the server running open [Production Dashboard](http://127.0.0.1:8000/) and [Swagger UI](http://127.0.0.1:8000/docs). In a second terminal with Chrome installed run `npm.cmd run test:ui` on Windows or `npm run test:ui` on Unix. Stop Uvicorn with Ctrl+C.

The CLI accepts `--input` and `--output` relative to the working directory. Successful runs replace the target pair. To use a custom report set `RESULTS_PATH` before server startup. Relative server paths resolve from the repository root. The explicit `create_app(results_path=...)` argument takes priority. Keep outputs outside `frontend/`. To save the optional standalone quality report after running the batch use the following command.

```bash
python -c "import json, pathlib; from src.processing import process_data; data, report = process_data(); pathlib.Path('output/quality_report.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')"
```

<a id="en-14"></a>

## Technical Decisions

|Technology|Reason and trade-off|
|---|---|
|Python + Pandas|Python connects the CLI, statistical tools and service. Pandas supports nullable columns and grouped operations within available memory.|
|FastAPI + Pydantic|Typed contracts generate OpenAPI and validate responses, adding parsing work per report request.|
|Isolation Forest|Explores joint measurements without labels. It needs contextual review and sufficient history per machine.|
|HTML + JavaScript|Native navigation and Fetch support a small same-origin client. Modules handle state explicitly.|
|Tailwind CSS + Chart.js|Tailwind provides reusable layout utilities with a build step. Chart.js supports local interactive plots that require lifecycle management.|
|CSV + JSON|Match the supplied input and simplify batch exchange. Files do not provide database transactions or history.|
|Modular layers|Shared calculations limit duplication and support isolated tests. File and HTTP contracts must evolve together.|

<a id="en-15"></a>

## Known Limitations and Future Improvements

**Current scope.** Roughly five days, unspecified physical units and time zone, one duplicate, incomplete measurements and no verified failure labels. The business meaning of −1 remains open. Same-batch scoring cannot establish future performance. One trusted writer is assumed. Dynamic reads check the public SHA-256 digest, population and private schema on cache misses. Each process holds up to four cached frames. Large snapshots, synchronous aggregation and report parsing consume memory and CPU. A crash between writes may require regeneration. No authentication, automatic scheduling, historical database or public deployment is provided.

**Proposed work.** Confirm sensor definitions and count corrections, review alerts with operators, evaluate on later labeled periods and test load and recovery. Before hosting, decide access controls, durable storage and batch publication procedures. The Azure workflow on `origin/main` runs `python -m src.main` before artifact upload and checks that `output/results.json` is nonempty. The companion event file is generated in the same directory. Remote deployment was not executed here.

<a id="en-16"></a>

## Conclusion

The five required measures reconcile with the supplied CSV. The API, anomaly analysis and dashboard demonstrate traceable data processing, typed service contracts and integrated testing. Local evidence supports exploratory use within the documented limits.

---

<a id="espanol"></a>

**Versión en español** · [English](#english) · [Índice](#contents)

<a id="es-1"></a>

## Descripción general del proyecto

Production Dashboard convierte un CSV de eventos de máquinas en un informe reproducible y una herramienta interactiva de revisión. El assessment exige cinco métricas. Las extensiones ofrecen una API REST de lectura, detección no supervisada y comparaciones filtradas. El personal puede distinguir defectos registrados, problemas de entrada y alertas estadísticas. El alcance excluye el control en vivo y el diagnóstico confirmado de fallas.

<a id="es-2"></a>

## Requisitos funcionales

Los valores de aceptación corresponden a la muestra suministrada. Las referencias Python parten de `src/` y las de JavaScript de `frontend/js/`.

| ID | Requisito | Descripción | Criterios de aceptación | Implementación |
| --- | --- | --- | --- | --- |
| FR-01 | CSV | Cargar eventos | Rechazar anchos incorrectos antes de convertir. Conservar el orden. | `processing.load_csv` |
| FR-02 | Validación | Clasificar filas | Conservar 11 filas inválidas y una copia adicional. | `processing.process_data` |
| FR-03 | Total de entrada | Contar eventos | 2,500 con duplicados | `analytics.calculate_total_records` |
| FR-04 | Media de ciclo | Promediar tiempos utilizables | 57.873492 (n = 2,494) | `analytics.calculate_average_cycle_time` |
| FR-05 | Defectos | Sumar conteos conocidos | 383, excluyendo ambos −1 | `analytics.calculate_total_defects` |
| FR-06 | Máquinas | Agrupar eventos por máquina | 2,498 asignados + 2 sin asignar | `analytics.calculate_production_by_machine` |
| FR-07 | Error Percentage | Contar filas distintas con errores de datos | 17 / 2,500 = 0.68% | `analytics.record_metrics` |
| FR-08 | Publicación | Escribir dos JSON vinculados | Repeticiones idénticas byte a byte. | `pipeline.run_pipeline` |
| FR-09 | REST API | Servir informes validados | GET coincide con los archivos sin entrenar. | `api.create_app` |
| FR-10 | Detección | Evaluar intentos elegibles | Cada fila es normal, anómala o excluida. | `anomaly_detection.detect_anomalies` |
| FR-11 | Dashboard | Mostrar indicadores y gráficos | La interfaz coincide con la API. | `dashboard.js + charts.js` |
| FR-12 | Filtros | Seleccionar y restablecer eventos | Fechas inclusivas, valores repetidos, resultados vacíos | `advanced_analytics.filter_events` |
| FR-13 | Grupos | Comparar estados, ciclos, volumen, defectos y tasas | Los grupos concilian con la selección. | `advanced_analytics.calculate_analytics` |
| FR-14 | Cobertura | Informar incidencias y denominadores | Mostrar 2 conteos desconocidos y referencias de fila. | `analytics.metric_coverage` |
| FR-15 | Ayuda | Explicar indicadores y navegación | Diálogos y 12 capítulos bilingües en un manual independiente | `contextual-help.js` |

<a id="es-3"></a>

## Requisitos de información

Las siete columnas son obligatorias. El requisito de la tabla se refiere a cada **valor**. Los patrones de identificadores solo validan sintaxis. La fuente no establece inventarios de equipos, unidades de sensores ni cantidad de piezas por evento. Consulta el [perfil original](docs/data_analysis.md#espanol).

| Columna | Descripción | Tipo | Unidad | Valor | Admitidos | Validación | Uso |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Timestamp | Fecha del evento | datetime | Precisión de s, sin zona | Obligatorio | YYYY-MM-DD HH:MM:SS | Fecha y hora válidas | Filtros temporales |
| Machine ID | Equipo | string | — | Obligatorio | MC-000…MC-999 | Tres dígitos ASCII tras el prefijo | Grupos y partición del modelo |
| Product ID | Referencia de producto | string | — | Obligatorio | PRD-000…PRD-999 | Tres dígitos ASCII tras el prefijo | Filtros y grupos |
| Cycle Time | Duración | Float64 | Sin especificar | Obligatorio en intentos | ≥ 0 | Finito. Aviso ante cero en intentos o paro positivo. | Medias y modelo |
| Production Status | Estado operativo | string | — | Obligatorio | Completed, Rejected, Downtime | Normalizar mayúsculas y comprobar pertenencia | Cuotas y elegibilidad |
| Defect Count | Defectos registrados | Int64 | Defectos | Obligatorio | 0…2⁶³−1 | Entero exacto. Conservar enteros negativos como errores. | Sumas y tasas de registros con defectos |
| Temperature | Lectura del sensor | Float64 | Sin especificar | Opcional con aviso | Número finito | Sin límites físicos inferidos | Calidad y modelo |

- El DataFrame contiene campos tipados anulables `timestamp`, `machine_id`, `product_id`, `cycle_time`, `production_status`, `defect_count`, `temperature` y marcas `is_valid`, `has_data_error` e `is_duplicate`. El índice `source_row` comienza en 1 tras el encabezado. Conserva el mismo CSV para localizar incidencias y predicciones.
- El archivo público `output/results.json` contiene `metrics`, `metric_coverage`, `data_quality` y `anomaly_detection`. Calidad incluye conteos por gravedad, ausencias por campo, transformaciones y listas de filas por regla. Detección incluye referencias de fila, ambas mediciones y puntuaciones para eventos evaluados, además de estado y defectos para alertas.
- El archivo privado `output/results.json.events.json` guarda `report_hash` y `rows` en orden. Cada fila conserva fecha, ambos identificadores, estado, ciclo, defectos, validez, `has_data_error`, `numeric_issue` y `missing_downtime_cycle`. La temperatura contribuye al indicador y se omite. Los identificadores inválidos o ausentes pasan a `unassigned` para máquina o `unknown` para producto. Los estados vacíos o sin reconocer pasan a `Unknown`.

<a id="es-4"></a>

## Requisitos no funcionales

|Atributo|Evidencia implementada|Límite o propuesta|
|---|---|---|
|Mantenibilidad y modularidad|Separación de procesamiento, analítica, evaluación, contratos y presentación|Revisar la ayuda al cambiar reglas|
|Reproducibilidad|Semilla fija, comparación de bytes y bloqueo npm|Fijar versiones Python para futuras ejecuciones|
|Usabilidad y adaptabilidad|Diálogos con teclado, manual bilingüe, cuatro tamaños en Chrome|Auditoría completa de accesibilidad pendiente|
|Portabilidad|Rutas relativas y recursos locales, QA en Windows|Pasos Linux/macOS sin verificar aquí|
|Integridad y gestión de errores|Validación estricta, sustitución por archivo y errores HTTP sin detalles internos|Sin transacción entre archivos ni bloqueo de escritores|
|Facilidad de prueba|Rutas temporales, fábrica de aplicación y pruebas de navegador|Sin porcentaje de cobertura medido|

<a id="es-5"></a>

## Arquitectura de software

La aplicación modular por capas separa el comando por lotes del servidor HTTP. Ambos intercambian archivos. El navegador es cliente del mismo origen. Las capas describen responsabilidades dentro de un repositorio. Las consultas filtradas reutilizan cálculos sin invocar la CLI. Consulta la [arquitectura](docs/architecture.md#espanol).

|Capa|Responsabilidad|
|---|---|
|Presentación|HTML, CSS y JS gestionan interacción, formato y gráficas.|
|API|Las rutas FastAPI validan entradas y los contratos Pydantic restringen respuestas.|
|Negocio y analítica|Elegibilidad por campo, denominadores, grupos y Pareto|
|Aprendizaje automático|Entrenamiento, decisiones y exclusiones por máquina|
|Procesamiento de datos|Esquema, normalización, tipos e incidencias por fila|
|Almacenamiento|CSV de origen y dos archivos JSON coordinados|

### Arquitectura general del sistema

```mermaid
flowchart LR
 CSV["data/sample_data.csv"] --> CLI["python -m src.main"]
 CLI --> R["results.json"]
 CLI --> E["results.json.events.json"]
 R --> API["Uvicorn + FastAPI"]
 E --> API
 API <--> B["Browser / Navegador"]
```

### Componentes y dependencias

```mermaid
flowchart TD
 main --> pipeline
 pipeline --> processing
 pipeline --> analytics
 pipeline --> anomaly_detection
 pipeline --> advanced_analytics
 api --> advanced_analytics
 advanced_analytics --> analytics
 api --> schemas
 dashboard.js --> api.js
 dashboard.js --> production.js
 production.js --> api.js
 dashboard.js --> charts.js
 production.js --> charts.js
 dashboard.js --> contextual-help.js
 contextual-help.js --> help-content.js
```

### Flujo de datos

```mermaid
flowchart LR
 C["CSV"] --> V["load_csv"] --> D["process_data"]
 D --> Q["data_quality"]
 D --> K["metrics + metric_coverage"]
 D --> A["anomaly_detection"]
 Q --> R["results.json"]
 K --> R
 A --> R
 R -. SHA-256 .-> P["report_hash + rows"]
 D --> P
```

### Flujo de peticiones a la API

```mermaid
sequenceDiagram
 participant UI
 participant API as FastAPI
 participant FS as JSON
 UI->>API: GET /api/v1/results
 API->>FS: results.json
 FS-->>API: ResultsResponse input
 API-->>UI: 200 / 503
 UI->>API: GET /api/v1/analytics?machine_id=MC-001
 API->>FS: load_events
 FS-->>API: DataFrame
 API->>API: filter_events + calculate_analytics
 API-->>UI: 200 / 422 / 503
```

### Flujo de aprendizaje automático

```mermaid
flowchart TD
 D["DataFrame"] --> P["prepare_features"]
 P --> X["excluded_by_reason"]
 P --> G["machine_id ≥ 256 rows / filas"]
 G --> F["IsolationForest.fit"]
 F --> S["predict + decision_function"]
 S --> A["score < 0 : anomalies"]
 S --> N["score ≥ 0 : normal_points"]
 A --> J["generate_anomaly_summary"]
 N --> J
 X --> J
```

<a id="es-6"></a>

## Estructura del proyecto

```text
Production Dashboard/
├── README.md, DOCUMENTACION.md, requirements.txt, .gitignore
├── package.json, package-lock.json, tailwind.config.cjs
├── data/sample_data.csv
├── output/.gitkeep
├── src/
│   ├── __init__.py, main.py, pipeline.py, processing.py
│   ├── analytics.py, advanced_analytics.py, anomaly_detection.py
│   └── api.py, schemas.py
├── frontend/
│   ├── index.html, mark.svg, vendor/
│   ├── css/ (input.css, styles.css, help.css)
│   └── js/ (api.js, dashboard.js, production.js, charts.js,
│            contextual-help.js, help-content.js)
├── scripts/vendor.cjs
├── tests/
│   ├── __init__.py, dashboard.cjs, test_processing.py, test_analytics.py
│   ├── test_advanced_analytics.py, test_anomaly_detection.py
│   └── test_api.py, test_integration.py
└── docs/
    ├── architecture.md, data_analysis.md, data_processing.md
    └── analytics.md, anomaly_detection.md, testing.md, screenshots/
```

`main.py` interpreta argumentos e informa fallos de la CLI. `pipeline.py` coordina una llamada al procesamiento, métricas, detección y publicación. `processing.py` prepara el lote tipado. `analytics.py` contiene las cinco medidas y su cobertura. `advanced_analytics.py` prepara y almacena en caché los eventos privados y agrupa selecciones. `anomaly_detection.py` gestiona entrenamiento y puntuación. `api.py` crea el servicio y `schemas.py` define contratos públicos. Las secciones 11–13 cubren cliente, pruebas y compilación. Git ignora los informes generados.

<a id="es-7"></a>

## Procesamiento y validación de datos

1. Lee UTF-8 separado por comas con BOM opcional. Revisa todo el archivo con un lector CSV estricto antes de cargar texto con Pandas. Detén el lote ante archivos ausentes, vacíos, sin filas, comillas incorrectas, problemas de codificación o ancho incorrecto.
2. Recorta encabezados, pasa a minúsculas y sustituye secuencias de espacios por guiones bajos. Rechaza nombres vacíos, repetidos o requeridos ausentes. Compara los campos originales, incluso columnas extra, antes de normalizar. Marca solo copias exactas posteriores. Conserva el orden.
3. Selecciona columnas obligatorias, recorta valores y distingue vacíos de textos como NA. Normaliza identificadores a mayúsculas y estados a mayúscula inicial. Convierte fechas, decimales finitos y conteos exactos con signo de 64 bits. Los fallos generan valores tipados ausentes e incidencias críticas. Conserva negativos sin imputar ni recortar.
4. Aplica el diccionario. Temperatura vacía y tiempo vacío en paro generan advertencias. Lecturas presentes que no se pueden convertir son críticas. Los límites del lote Q1 − 1.5 × IQR y Q3 + 1.5 × IQR señalan temperaturas y ciclos positivos inusuales si el IQR está definido y es positivo. Pueden coincidir varias reglas. Cuenta la fila una vez según la gravedad máxima.
5. Concilia 2,500 = 11 inválidas + 2,489 válidas (2,476 limpias + 13 solo con advertencias). La copia ya está incluida. Serializa JSON estricto sin NaN. Sustituye individualmente el archivo privado y después el público mediante temporales. Ante un error del sistema al escribir el segundo, intenta restaurar el privado anterior o retirar el nuevo huérfano. Consulta las [reglas de validación](docs/data_processing.md#espanol).

<a id="es-8"></a>

## Métricas de producción y fórmulas

La tabla usa las siguientes poblaciones. Los conteos conservan duplicados, paros y filas marcadas salvo exclusión explícita. Un evento no determina la cantidad física producida.

- S = eventos seleccionados (lote completo para el assessment), N = tamaño de S. G = una máquina, producto o par observado dentro de S, n = tamaño de G. Usa G = S para totales de selección. Los identificadores ausentes conservan sus grupos de reserva.
- C reúne tiempos finitos no negativos incluido cero. A restringe C a intentos Completed y Rejected. D reúne conteos enteros no negativos y excluye ausentes, inválidos y negativos. E cuenta filas con Defect Count positivo una sola vez aunque haya varios defectos. Se conservan valores repetidos.
- Las primeras cinco filas corresponden a `src/analytics.py` mediante FR-03–07. Los grupos y estados usan `calculate_analytics`, `_group` y `_active_cycles` de `src/advanced_analytics.py`. La última tasa usa `generate_anomaly_summary` de `src/anomaly_detection.py`.

| Medida | Campos o regla | Fórmula | Campo de resultado |
| --- | --- | --- | --- |
| Eventos de entrada | Todas las filas | N | `original_records` |
| Media de ciclo del assessment | Cycle Time, todos los estados | Σ C(S) / len(C(S)) | `average_cycle_time` |
| Defectos conocidos | Defect Count | Σ D(S) | `total_defects` |
| Conteo por máquina | Machine ID, incluido unassigned | n por máquina | `production_count_by_machine` |
| Errores de datos | Siete campos | 100 × records_with_data_errors / N | `error_percentage` |
| Defect Count y porcentaje | Defect Count | E(S), 100 × E(S) / N | `records_with_defects`, `defect_record_percentage` |
| Completed % | Production Status | 100 × count(Completed) / N | `statuses` |
| Rejected % | Production Status | 100 × count(Rejected) / N | `statuses` |
| Downtime % | Production Status | 100 × count(Downtime) / N | `statuses` |
| Unknown % | Estado ausente o no reconocido | 100 × count(Unknown) / N | `statuses` |
| Incidencias numéricas | Cycle Time, Temperature, Defect Count | 100 × numeric_issue_records / N | `numeric_issue_percentage` |
| Errores críticos de calidad | Siete campos | 100 × count(is_valid = false) / N | `critical_error_percentage` |
| Media de ciclo activo | Cycle Time, Production Status | Σ A(G) / len(A(G)) | `active_average_cycle_time` |
| Defectos del grupo | Defect Count | Σ D(G) | `total_defects` |
| Distribución de defectos | Defect Count | 100 × Σ D(G) / Σ D(S) | `defect_share` |
| Volumen y participación | Machine ID, Product ID | n, 100 × n / N | `records, production_share` |
| Registros con defectos por grupo | Defect Count | 100 × E(G) / n | `defect_record_percentage` |
| Tasa de error del grupo | Siete campos | 100 × records_with_data_errors en G / n | `error_percentage` |
| Pareto acumulado | Machine ID, Defect Count | 100 × Σ D(primeras k máquinas) / Σ D(S) | `cumulative_percentage` |
| Tasa de anomalías | Cycle Time, Temperature, Machine ID | 100 × total_anomalies / evaluated_records | `anomaly_percentage` |

**Error Percentage** cuenta filas únicas con algún error crítico de validación, un campo vacío en cualquiera de las siete columnas (incluso en Downtime) o temperatura extrema. El lote usa lecturas finitas y cuartiles lineales. Con Q1 = 41.10, Q3 = 48.70 e IQR = 7.60, los límites exteriores Q1 − 3 × IQR y Q3 + 3 × IQR son 18.30 y 71.50. Solo cuentan lecturas estrictamente fuera del intervalo. Se omite la regla con IQR cero o indefinido. Son límites exploratorios sin carácter de tolerancia física. Las advertencias a 1.5 × IQR, los duplicados, los defectos positivos y las alertas de Isolation Forest por sí solos no califican.

La muestra tiene 11 filas críticas, tres temperaturas ausentes adicionales, un tiempo de paro ausente adicional y dos lecturas adicionales de 145. La unión da **17 / 2,500 = 0.68%**. El lote fija `has_data_error` antes de filtrar. Divide su suma entre los eventos de la selección o grupo y multiplica por 100. Sin eventos la tasa es nula. La marca independiente `is_valid` sigue determinando la validación crítica y la elegibilidad del modelo.

Las cinco tarjetas muestran eventos, media de ciclo, defectos conocidos (383), Defect Count (234 filas, 9.36%) y Error Percentage. Defect Analysis incluye conteos y tasas de registros con defectos. Error Rate Analysis muestra calidad de datos por máquina, producto y par. La API expone referencias en `data_quality.data_error_rows`. El campo analítico `quality_error_percentage` refleja `metrics.error_percentage`. Regenera ambos archivos antes de iniciar la API actualizada. Los clientes que usaban la tasa anterior de conteos positivos deben leer `defect_record_percentage`.

**Denominadores y cobertura.** Un denominador cero da null. Si D está vacío, la suma y la tasa de registros con defectos son nulas. En otro caso los desconocidos siguen en el denominador de registros con defectos y la tasa confirmada y la suma son límites inferiores. Con defectos conocidos que suman cero hay cero registros con defectos y distribución indefinida. Pareto ordena máquinas con conteos conocidos por suma descendente. Los totales se recalculan con filas individuales sin promediar tasas de grupos.

`metric_coverage` cuenta len(C), N − len(D) y E. Los conocidos son len(D). Los ciclos activos usados son len(A). Las incidencias numéricas cuentan filas distintas con tiempo ausente, inválido o negativo, temperatura ausente o inválida o defectos desconocidos. Solo se exceptúa el ciclo vacío en paro para la comprobación de tiempo. Los vacíos permitidos y las fechas inutilizables se cuentan aparte. El porcentaje numérico mide **incidencias**. La calidad crítica usa todas las reglas marcadas como errores.

**Ejemplo.** La media original incluye 114 ceros de paros y da 57.87349238171611 sobre 2,494 valores. La activa da 60.64558403361344 sobre 2,380. Hay 2,218 Completed (88.72%), 167 Rejected (6.68%), 115 Downtime (4.60%) y 0 Unknown. Las incidencias numéricas afectan a 10 (0.40%) y los errores críticos a 11 (0.44%). Falta un tiempo de paro y dos fechas son inválidas. MC-001 aporta 46/383 defectos conocidos y su tasa de registros con defectos es 30/312 (9.62%) y la de errores de datos es 3/312 (0.96%). Las [reglas del lote](docs/analytics.md#espanol) explican por qué 67 filas completadas también registran defectos.

<a id="es-9"></a>

## Documentación de la API REST

Inicia el servidor de la sección 13. La primera celda de cada fila es una petición HTTP de ejemplo relativa a `http://127.0.0.1:8000`. Las respuestas son **extractos** de resultados correctos. Usa [Swagger UI](http://127.0.0.1:8000/docs) para ejecutar llamadas y [OpenAPI](http://127.0.0.1:8000/openapi.json) para consultar modelos completos. `/static/{path}` corresponde a archivos del frontend. La página auxiliar de Swagger no implementa autenticación de la aplicación.

| Método y URL de ejemplo | Finalidad | Respuesta | HTTP | Extracto de ejemplo |
| --- | --- | --- | --- | --- |
| `GET /health` | Disponibilidad independiente del informe | HealthResponse · status | 200 | `{"status":"ok"}` |
| `GET /api/v1/metrics` | Cinco métricas del lote | MetricsResponse · total_records, average_cycle_time, total_defects, production_count_by_machine, records_with_defects, defect_record_percentage, records_with_data_errors, error_percentage | 200, 503 | `{"total_records":2500,"total_defects":383,"records_with_defects":234,"defect_record_percentage":9.36,"records_with_data_errors":17,"error_percentage":0.68}` |
| `GET /api/v1/machines` | Conteos por máquina | MachineProductionResponse · production_count_by_machine | 200, 503 | `{"production_count_by_machine":{"MC-001":312,"unassigned":2}}` |
| `GET /api/v1/data-quality` | Validación y cobertura | DataQualityResponse · data_quality, metric_coverage | 200, 503 | `{"data_quality":{"invalid_records":11},"metric_coverage":{"unknown_defect_records":2}}` |
| `GET /api/v1/anomalies` | Predicciones del lote | AnomalyResponse · model, features, conteos, anomaly_percentage, excluded_by_reason, anomalies_by_machine, anomalies, normal_points | 200, 503 | `{"evaluated_records":2371,"total_anomalies":433}` |
| `GET /api/v1/results` | Informe público completo | ResultsResponse · metrics, data_quality, metric_coverage, anomaly_detection | 200, 503 | `{"metrics":{"total_records":2500},"anomaly_detection":{"normal_records":1938}}` |
| `GET /api/v1/filter-options` | Opciones observadas y límites | FilterOptions · machines, products, production_statuses, min_timestamp, max_timestamp | 200, 503 | `{"min_timestamp":"2026-11-02T06:00:00","max_timestamp":"2026-11-07T10:57:00"}` |
| `GET /api/v1/analytics?machine_id=MC-001` | Selección y grupos | AnalyticsResponse · metrics, metric_coverage, statuses, by_machine, by_product, by_machine_product, pareto | 200, 422, 503 | `{"metrics":{"total_records":312,"total_defects":46},"active_cycle_records":290}` |
| `GET /` | Estructura web | HTML | 200 | `<title>Production Dashboard</title>` |
| `GET /static/js/dashboard.js` | Ejemplo de recurso estático | JavaScript | 200, 404 | `import { checkHealth, fetchResults } from "./api.js";` |
| `GET /docs` | Referencia interactiva | HTML | 200 | `<title>Manufacturing Intelligence API - Swagger UI</title>` |
| `GET /docs/oauth2-redirect` | Página auxiliar de Swagger | HTML | 200 | `<title>Swagger UI: OAuth2 Redirect</title>` |
| `GET /redoc` | Visor de referencia | HTML | 200 | `<title>Manufacturing Intelligence API - ReDoc</title>` |
| `GET /openapi.json` | Especificación de la API | JSON · openapi, info, paths, components | 200 | `{"openapi":"3.1.0"}` |

Solo analytics declara parámetros de consulta. Admite cadenas opcionales repetibles `machine_id`, `product_id`, `production_status` y fechas opcionales `date_from`, `date_to` (YYYY-MM-DD). Se acepta cualquier valor dentro del campo y se exige coincidencia entre campos. Las fechas incluyen ambos días del calendario original. Cualquier límite retira filas sin fecha. Identificadores sin coincidencias dan 200 con cero eventos, grupos vacíos y medias y tasas nulas. Las demás rutas no requieren parámetros de consulta.

```bash
curl "http://127.0.0.1:8000/api/v1/analytics?machine_id=MC-001&machine_id=MC-002&product_id=PRD-001&production_status=Completed&date_from=2026-11-03&date_to=2026-11-05"
```

Analytics devuelve además media y conteo activos, conteos conocidos, cantidad y porcentaje de incidencias numéricas, ciclos ausentes en paros, porcentaje de errores de calidad y cantidad sin fecha. Las rutas del lote usan modelos Pydantic estrictos de [schemas.py](src/schemas.py) para rechazar números no finitos, conteos inválidos y poblaciones incoherentes y omitir campos no declarados. Los informes antiguos pueden omitir detección. En ese caso solo la ruta específica de anomalías exige renovar el informe.

FastAPI devuelve 422 para fechas inválidas o invertidas. Por ejemplo, `GET /api/v1/analytics?date_from=wrong` devuelve `{"detail":"Invalid request parameters."}`. Las rutas desconocidas producen 404. Informes necesarios ausentes o inválidos y pares incoherentes producen 503 en las rutas afectadas. Los errores inesperados usan 500 con detalle genérico. Un servidor activo no garantiza un informe actualizado.

<a id="es-10"></a>

## Ingeniería de IA y aprendizaje automático

La pregunta es si duración y temperatura de un intento son inusuales para su máquina. Sin etiquetas verificadas, Isolation Forest aplica cortes aleatorios sobre variables. Los recorridos más cortos suelen identificar observaciones inusuales. Bosques independientes contemplan diferencias entre máquinas. Producto y fecha aportan contexto. Defectos y estado se excluyen del vector para evitar codificar directamente el resultado del proceso.

`prepare_features` asigna el primer motivo aplicable. En orden, 11 errores críticos, una copia, 115 eventos ajenos a producción, dos mediciones no utilizables y cero filas de máquinas con menos de 256 intentos elegibles. Conserva intentos válidos Completed y Rejected con `cycle_time` finito positivo y `temperature` finita. Sin escalado, recortes ni imputación. Las filas excluidas quedan sin etiqueta.

```python
IsolationForest(n_estimators=100, max_samples=256, contamination="auto", random_state=42)
```

Se entrena y evalúa por máquina en el mismo lote. Una `decision_function` negativa significa −1 (alerta) y las demás +1 (normal). Una puntuación menor señala mayor aislamiento dentro del modelo. Los valores no son probabilidades de falla ni causas demostradas. Con scikit-learn 1.10.0, 2,371 evaluados = 1,938 normales + 433 alertas (18.2623%). De las 433 alertas, 44 tienen defectos positivos. Hay 129 exclusiones. Se validan un extremo controlado, signos, repetibilidad y filas de origen. Consulta los [resultados por máquina](docs/anomaly_detection.md#espanol).

<a id="es-11"></a>

## Arquitectura del frontend

`frontend/index.html` contiene seis secciones por fragmento de URL. `dashboard.js` gestiona navegación, actualización, indicadores del lote, reglas de calidad, reintento y barra lateral. El modo compacto de escritorio persiste en localStorage. A 1080 px o menos se transforma en menú. Tailwind y estilos propios usan Steel & Cyan con barra #E3EBF1, texto #15283B y primario #007F9E. `charts.js` gestiona instancias Chart.js, barras móviles, dispersión e histograma de puntuaciones con intervalos de 0.025.

1. `api.js` usa Fetch del mismo origen con límite de 15 segundos y verifica estado y contenido JSON. Refresh solicita salud y resultados y luego opciones y analítica. Los estados de carga, vacío, error y reintento distinguen informes indisponibles de selecciones vacías. Si falla la inicialización detallada, queda la vista de volumen del lote.
2. En Production Overview elige máquinas, productos, estados o fechas y pulsa Apply Filters. `production.js` reutiliza la respuesta para estados, ciclos, defectos, volumen y errores. Reset Filters recupera todos los eventos. Machine Breakdown combina conteos filtrados y alertas del lote. Review abre la tabla de anomalías con selector de máquina propio, orden por puntuación y páginas de diez filas. Calidad y detección siguen globales.
3. Pulsa **i** o usa Enter o Espacio con el botón enfocado. Cierra con Escape, × o un clic fuera. `contextual-help.js` presenta diálogos en inglés y un [User Manual](http://127.0.0.1:8000/#manual) independiente desde `help-content.js`. Cambia entre English y Español sin perder el capítulo. El índice de 12 temas cubre vista general, métricas, filtros, estados, ciclos, defectos, volumen, errores, calidad, anomalías, preguntas y limitaciones. [Technical Documentation](http://127.0.0.1:8000/#documentation) reúne aparte la API y referencias del proyecto.

<a id="es-12"></a>

## Pruebas y aseguramiento de calidad

[QA de fase 8](docs/testing.md#espanol) registró 106/106 pruebas superadas en 22.97 s localmente y 23.06 s en instalación limpia. Cada ejecución tuvo cero fallos, omisiones o errores y una advertencia de obsolescencia de HTTPX en Starlette. Las unitarias cubren tipos y fórmulas. Informes temporales comprueban repetibilidad, fallos de escritura y corrupción. TestClient verifica contratos y errores. Las pruebas de ML incluyen un extremo sintético e historial insuficiente. La regresión Chrome cubrió 1440×1000, 1280×800, 820×1050 y 390×844. La regresión posterior también verificó ambos idiomas y la separación de la documentación técnica. No se midió cobertura de código.

### Matriz de trazabilidad

| ID | Implementación | Evidencia automática |
| --- | --- | --- |
| FR-01 | `processing.load_csv` | [test_processing.py](tests/test_processing.py) · `test_structural_errors` |
| FR-02 | `processing.process_data` | [test_processing.py](tests/test_processing.py) · `test_original_sample_matches_exploratory_analysis` |
| FR-03 | `analytics.calculate_total_records` | [test_integration.py](tests/test_integration.py) · `test_csv_metrics_and_coverage` |
| FR-04 | `analytics.calculate_average_cycle_time` | [test_analytics.py](tests/test_analytics.py) · `test_field_eligibility_and_original_denominator` |
| FR-05 | `analytics.calculate_total_defects` | [test_analytics.py](tests/test_analytics.py) · `test_real_report_against_independent_csv_totals` |
| FR-06 | `analytics.calculate_production_by_machine` | [test_api.py](tests/test_api.py) · `test_machines_include_unassigned` |
| FR-07 | `analytics.record_metrics` | [test_integration.py](tests/test_integration.py) · `test_independent_data_errors` |
| FR-08 | `pipeline.run_pipeline` | [test_integration.py](tests/test_integration.py) · `test_repeatable_public_and_private_files` |
| FR-09 | `api.create_app` | [test_integration.py](tests/test_integration.py) · `test_read_only_endpoints` |
| FR-10 | `anomaly_detection.detect_anomalies` | [test_integration.py](tests/test_integration.py) · `test_source_row_partition_and_predictions` |
| FR-11 | `dashboard.js + charts.js` | [dashboard.cjs](tests/dashboard.cjs) |
| FR-12 | `advanced_analytics.filter_events` | [test_advanced_analytics.py](tests/test_advanced_analytics.py) · `test_filter_options_and_queries` |
| FR-13 | `advanced_analytics.calculate_analytics` | [test_integration.py](tests/test_integration.py) · `test_real_combined_filter_denominators` |
| FR-14 | `analytics.metric_coverage` | [test_api.py](tests/test_api.py) · `test_quality_includes_coverage` |
| FR-15 | `contextual-help.js` | [dashboard.cjs](tests/dashboard.cjs) |

<a id="es-13"></a>

## Instalación y ejecución

Comienza en la raíz del repositorio con Python 3.14 en PATH. Los comandos incluyen recompilación y pruebas opcionales. Usa Node.js y npm para estos pasos. Para el uso habitual se incluyen CSS compilado, Chart.js y la fuente Inter. Consulta [requirements.txt](requirements.txt) y [package.json](package.json).

**Windows PowerShell**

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

El directorio aleatorio de pytest evita problemas de permisos temporales de Windows. Si se bloquea la activación, sustituye las llamadas posteriores a `python` por `.\.venv\Scripts\python.exe`.

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
npm ci
python -m src.main
npm run build
python -m pytest -v --tb=short
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Con el servidor activo abre [Production Dashboard](http://127.0.0.1:8000/) y [Swagger UI](http://127.0.0.1:8000/docs). En otra terminal con Chrome instalado ejecuta `npm.cmd run test:ui` en Windows o `npm run test:ui` en Unix. Detén Uvicorn con Ctrl+C.

La CLI admite `--input` y `--output` relativos al directorio de trabajo. Cada ejecución correcta sustituye el par de destino. Para servir otro informe define `RESULTS_PATH` antes de iniciar el servidor. Sus rutas relativas parten de la raíz. El argumento explícito `create_app(results_path=...)` tiene prioridad. Mantén las salidas fuera de `frontend/`. Para guardar el informe de calidad independiente opcional después de generar el lote usa el siguiente comando.

```bash
python -c "import json, pathlib; from src.processing import process_data; data, report = process_data(); pathlib.Path('output/quality_report.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')"
```

<a id="es-14"></a>

## Decisiones técnicas

|Tecnología|Motivo y contrapartida|
|---|---|
|Python + Pandas|Python conecta CLI, herramientas estadísticas y servicio. Pandas ofrece columnas anulables y agrupaciones limitadas por la memoria disponible.|
|FastAPI + Pydantic|Los contratos tipados generan OpenAPI y validan respuestas con un costo de lectura por petición de informe.|
|Isolation Forest|Explora mediciones conjuntas sin etiquetas. Exige revisión contextual e historial suficiente por máquina.|
|HTML + JavaScript|La navegación nativa y Fetch permiten un cliente pequeño del mismo origen. Los módulos gestionan el estado explícitamente.|
|Tailwind CSS + Chart.js|Tailwind aporta utilidades de diseño reutilizables con compilación. Chart.js ofrece gráficos interactivos locales cuyo ciclo de vida debe gestionarse.|
|CSV + JSON|Respetan la entrada suministrada y simplifican el intercambio. Los archivos carecen de transacciones de base de datos e historial.|
|Capas modulares|Los cálculos comunes reducen duplicación y permiten pruebas aisladas. Los contratos de archivos y HTTP deben evolucionar juntos.|

<a id="es-15"></a>

## Limitaciones conocidas y mejoras futuras

**Alcance actual.** Unos cinco días, unidades físicas y zona horaria desconocidas, un duplicado, mediciones incompletas y ausencia de etiquetas verificadas de fallas. Sigue pendiente el significado de −1. Evaluar el lote de entrenamiento no establece rendimiento futuro. Se presupone un escritor de confianza. Al faltar la entrada en caché, las lecturas dinámicas comprueban SHA-256 del informe público, población y esquema privado. Cada proceso conserva hasta cuatro tablas en caché. Las instantáneas grandes, agregaciones síncronas y lectura de informes consumen memoria y CPU. Una interrupción entre escrituras puede exigir regeneración. No hay autenticación, planificación automática, base histórica ni despliegue público.

**Propuestas.** Confirmar definiciones de sensores y correcciones de conteos, revisar alertas con operadores, evaluar periodos posteriores etiquetados y probar carga y recuperación. Antes de alojar el servicio, definir controles de acceso, almacenamiento persistente y publicación de lotes. El workflow de Azure en `origin/main` ejecuta `python -m src.main` antes de subir el artefacto y comprueba que `output/results.json` no esté vacío. El archivo de eventos se genera en el mismo directorio. Aquí no se ejecutó el despliegue remoto.

<a id="es-16"></a>

## Conclusión

Las cinco métricas obligatorias concilian con el CSV suministrado. La API, el análisis de anomalías y el dashboard demuestran procesamiento trazable, contratos tipados y pruebas integradas. La evidencia local respalda el uso exploratorio dentro de los límites documentados.

[↑ Table of Contents · Índice](#contents)
