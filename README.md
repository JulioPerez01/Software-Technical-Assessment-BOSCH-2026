# Software Technical-Assessment-BOSCH-2026
Julio César Pérez Rodríguez

## Production Dashboard

The dashboard supports dynamic production filters and five detailed analysis views.

![Production Overview with batch metrics, machine counts and anomaly rate](docs/screenshots/overview.png)

[Anomaly detection](docs/screenshots/anomalies.png) · [Tablet](docs/screenshots/tablet.png) · [Mobile](docs/screenshots/mobile.png)

## Contextual Help and User Manual

Select the **i** beside a metric, chart, table or processing step to see its
meaning, calculation and scope in English. Use Tab and Enter or Space to open
the explanation. Press Escape, click outside or use the close button to return.

Open **User Manual** from the sidebar. Its
12-topic index covers filters, production analysis, data quality, model results,
FAQs and limitations. Switch between English and Español without losing your
chapter. The language selector applies only to the manual.

Production filters update the overview. Quality and model results always refer
to the full batch. The anomaly table has its own machine selector. Opening help
does not request data, apply filters or train a model.

See the [Spanish user guide](DOCUMENTACION.md). Run `npm.cmd run test:ui` with
the local server running to check the dialogs and both manual languages.

## Problem Description

Production teams need to summarize CSV records and identify unusual observations.
The dashboard reports the total input record count, average cycle time,
total defects (sum of Defect Count), production count by machine, and the
percentage of records with errors.

## Solution Architecture

The Python pipeline validates the CSV, calculates metrics, fits the models and writes a JSON
report and a private event projection. FastAPI serves batch results and computes
filtered summaries from cached events. See the [architecture diagram](docs/architecture.md).

## Technologies Used

- Python, Pandas, and scikit-learn (Isolation Forest) for data processing and analysis.
- FastAPI, Uvicorn, and Pydantic for HTTP services and response validation.
- HTML5, JavaScript (Fetch API), Tailwind CSS, and Chart.js for the dashboard.
- CSV and JSON for storage, Pytest and HTTPX for testing, and Git for version control.
- Render is a future deployment target.

## Installation Instructions

Use PowerShell from the repository root. For a per-user Python 3.14 installation,
run the following commands. Adjust the first path if Python is installed elsewhere.

```powershell
$python = "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe"
& $python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is restricted, run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`
directly after creating the environment. The compiled CSS, Chart.js and Inter
font are included in the project. Running the dashboard requires only Python
and the installed Python dependencies.

## Run Instructions

Run from the repository root with the virtual environment activated. The first
command reads `data/sample_data.csv` and writes `output/results.json`. The
second demonstrates explicit paths. Successful runs replace the target file.

```powershell
python -m src.main
python -m src.main --input data/sample_data.csv --output output/custom.json
```

To save a separate quality-only report, run the following command.

```powershell
python -c "import json, pathlib; from src.processing import process_data; data, report = process_data(); pathlib.Path('output/quality_report.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')"
```

See [data processing](docs/data_processing.md) for the Python interface,
validation rules and interpretation of the report.

## Dashboard

With the virtual environment activated, run these commands from the repository root.
The batch is required on a fresh checkout because generated reports are ignored by Git.

```powershell
python -m src.main
python -m uvicorn src.api:app --reload
```

Open [Production Dashboard](http://127.0.0.1:8000/). Use the sidebar button to
switch between the 240 px navigation panel and a 72 px icon rail. The browser
remembers this preference when local storage is available. On smaller screens,
open the menu from the header and close it with Escape or a tap outside.
[View the compact sidebar](docs/screenshots/compact.png).

Refresh reads the
current report without retraining the model. Run the batch once after upgrading
to generate the private `output/results.json.events.json` file. Keep both files
together outside the frontend directory. They are ignored by Git.

| View | What to explore |
|---|---|
| Production Overview | Filtered KPIs, five analysis views and links to full-batch anomaly review |
| Anomaly Detection | Machine counts, scatter plot, score histogram and a filterable, sortable, paginated table |
| Data Quality | Validation rules, affected source rows, missing fields, metric coverage and exclusions |
| System Architecture | Processing, analytics, model and API responsibilities |
| Technical Documentation | Endpoint directory, Swagger UI, repository, tests and limitations |
| User Manual | Bilingual guide to filters, metrics, charts and interpretation |

### Dynamic filtering

In Production Overview, select machines, products, dates and statuses, then
choose **Apply Filters**. Multiple choices within one field are alternatives.
Different fields must all match. Both date bounds include the entire day in
source time. A date filter excludes undated records, even when both dates
span the whole batch. **Reset Filters** restores all events including the two
unparseable timestamps in the supplied batch. The full-batch anomaly and data
quality pages are independent of these controls.

### Advanced production analytics

| View | Definitions and displays |
|---|---|
| Production Status | Status count / selected events, including an Unknown category. Numeric issues count each affected row once. An allowed missing downtime cycle is shown separately. |
| Cycle Time Analysis | The assessment mean includes nonnegative downtime cycles. The active mean uses individual nonnegative Completed and Rejected durations. Tables include sample sizes. |
| Defect Analysis | Sum of valid nonnegative counts. Defect distribution is group defects / selected known defects. The Pareto line accumulates this share in descending order. |
| Production Volume | Every row is one event. Group share is group events / selected events. The matrix preserves unassigned machines and unknown products. |
| Error Rate Analysis | Rows with positive defect counts / all rows in the same group. The heatmap includes group sizes. Unknown counts make the confirmed rate a lower bound. |

All percentages multiply the corresponding fraction by 100. Data quality error
percentage uses rows with critical validation failures / selected events.
Anomaly percentage uses statistically flagged events / evaluated events across
the full batch. Neither changes the definition of a production error.

For the original batch the active mean is 60.64558403361344 across 2,380 cycles,
compared with the assessment mean of 57.87349238171611 across 2,494 values.
Ten rows (0.40%) have numeric issues and 11 (0.44%) have critical validation
failures. These sets overlap. [View cycle analysis](docs/screenshots/cycles.png).

### Rebuilding frontend assets

Only UI development needs Node.js and npm. From the project root run:

```powershell
npm ci
npm run build
```

The lockfile pins the toolchain. Edit `frontend/css/input.css`, then rebuild
after CSS or Tailwind class changes. Keep the generated `frontend/css/styles.css`
and `frontend/vendor/` files together with their license notices. FastAPI serves
the assets without a separate Node.js server.

## REST API

Generate the report with `python -m src.main` if needed. From the repository
root, start the service using the activated environment.

```powershell
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Set `$env:RESULTS_PATH = "output/custom.json"` before startup to select a
different report. Relative paths resolve from the project root. The API
does not run the pipeline. Refresh the file by running the batch separately.

Open [Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc)
or the [OpenAPI specification](http://127.0.0.1:8000/openapi.json).

| Method | Path | Response |
|---|---|---|
| GET | /health | Service liveness, even without a report |
| GET | /api/v1/filter-options | Observed machine, product and status choices plus timestamp bounds |
| GET | /api/v1/analytics | Filtered metrics, coverage, status counts, group summaries and Pareto data |
| GET | /api/v1/metrics | Five production metrics |
| GET | /api/v1/machines | Event counts including unassigned records |
| GET | /api/v1/data-quality | Quality findings and metric coverage |
| GET | /api/v1/anomalies | Machine-level flags, exclusions, scores and scatter points |
| GET | /api/v1/results | Complete public report including available anomaly results |

Example requests from a second PowerShell terminal:

```powershell
curl.exe http://127.0.0.1:8000/health
curl.exe http://127.0.0.1:8000/api/v1/metrics
curl.exe http://127.0.0.1:8000/api/v1/filter-options
curl.exe "http://127.0.0.1:8000/api/v1/analytics?machine_id=MC-001&machine_id=MC-002&product_id=PRD-001&date_from=2026-11-02&date_to=2026-11-07&production_status=Completed"
```

Health returns `{"status":"ok"}`. The supplied batch returns these metrics:

```json
{
  "total_records": 2500,
  "average_cycle_time": 57.87349238171611,
  "total_defects": 383,
  "production_count_by_machine": {
    "MC-001": 312, "MC-002": 313, "MC-003": 313, "MC-004": 313,
    "MC-005": 310, "MC-006": 312, "MC-007": 312, "MC-008": 313,
    "unassigned": 2
  },
  "error_percentage": 9.36
}
```

Missing or invalid reports return HTTP 503 with
`{"detail":"Production report is unavailable."}`. Unknown routes return 404.
Unavailable metrics remain null. See the quality endpoint for coverage.

## Sample Results

| Metric | Formula | Sample result |
|---|---|---|
| Input records | Original row count excluding the header | 2,500 |
| Average cycle time | Sum of nonnegative durations / count of those durations | 57.87349238171611 across 2,494 values |
| Total defects | Sum of known nonnegative counts | 383 |
| Production by machine | Count all events grouped by machine ID | MC-001 through MC-008 in order: 312, 313, 313, 313, 310, 312, 312, 313. Unassigned: 2 |
| Error percentage | 100 × rows with `Defect Count > 0` / original rows | 100 × 234 / 2,500 = 9.36% |

The operational definition of a production error is **Defect Count > 0**.
Two negative counts are unknown. The defect total and rate reflect known
positive counts. See [analytics decisions](docs/analytics.md) for coverage,
limitations and the JSON contract.

All 2,500 sample records were retained. Of these, 2,476 had no issues,
13 had warnings only and 11 had critical data quality errors.

## Anomaly Detection

Run `python -m src.main` to refresh the report before querying
[anomalies](http://127.0.0.1:8000/api/v1/anomalies). Training runs only in
the batch. The endpoint returns 503 for a report created before Phase 6.

Separate Isolation Forest models use positive cycle times and finite
temperatures for production attempts on machines with at least 256 eligible
events. The sample produced 433 statistical flags among 2,371 evaluated
events (18.26%), 1,938 normal predictions and 129 excluded rows. Negative
scores indicate unusual observations. The rate measures in-sample flags,
not future performance or confirmed failure probability.
See [model design and results](docs/anomaly_detection.md).

## Tests Performed

On 2026-12-30 all 106 tests passed in the project environment (22.97 s)
and in a clean installation (23.06 s). Each run had zero failures, errors
or skips and one Starlette TestClient deprecation warning. Independent CSV
calculations verified all five required metrics. Integration tests checked
repeatable batch files, recovery after publication failure, model predictions,
API contracts, corrupted data, filter combinations and group denominators.
See [Integration QA](docs/testing.md) for traceability and pending manual checks.

If the Windows temporary folder is restricted, use a dedicated test directory:

```powershell
python -m pytest -v --tb=short --basetemp=".pytest_tmp_$(Get-Random)" -p no:cacheprovider
```

### Browser checks

With the server running locally and npm dependencies installed, use
`npm run test:ui` to repeat the browser checks in installed Chrome. Override
`DASHBOARD_URL` for another local port or set `BROWSER_CHANNEL=msedge` for Edge.
Chrome passed at 1440×1000, 1280×800, 820×1050 and 390×844, covering charts,
navigation, sorting, filtering, pagination, console errors, null values,
loading, unavailable reports and retry. Mobile tables scroll horizontally.

## Known Limitations

Cycle time and temperature units still require confirmation. Machine counts
describe events, with no verified conversion to physical units. The service
reads the full report on batch routes. Dynamic analytics caches the event
projection per worker and computes summaries per selection. It targets batches
that fit in memory. A missing or mismatched pair disables dynamic analytics.
The dashboard displays a batch snapshot and refreshes on demand. Authentication
and deployment are outside this phase.

## AI Tools Used and Their Purpose

OpenAI Codex assisted with repository inspection, project scaffolding,
dependency selection, documentation, CSV processing, analytics, API development
and automated tests.
