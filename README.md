# Software Technical-Assessment-BOSCH-2026
Julio César Pérez Rodríguez

## Manufacturing Intelligence Dashboard

**Phase 6** adds machine-specific Isolation Forest analysis to the batch and REST API.

## Problem Description

Production teams need to summarize CSV records and identify unusual observations.
The dashboard will report the total input record count, average cycle time,
total defects (sum of Defect Count), production count by machine, and the
percentage of records with errors.

## Solution Architecture

The Python pipeline validates the CSV, calculates metrics, fits the models and writes a JSON
report. FastAPI reads the latest file and validates it with Pydantic on each
data request. See the [architecture diagram](docs/architecture.md).

## Technologies Used

- Python, Pandas, and scikit-learn (Isolation Forest) for data processing and analysis.
- FastAPI, Uvicorn, and Pydantic for HTTP services and response validation.
- HTML5, JavaScript (Fetch API), Tailwind CSS, and Chart.js for the planned frontend.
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
directly after creating the environment. Frontend dependencies will be configured
when dashboard development begins.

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
| GET | /api/v1/metrics | Five production metrics |
| GET | /api/v1/machines | Event counts including unassigned records |
| GET | /api/v1/data-quality | Quality findings and metric coverage |
| GET | /api/v1/anomalies | Machine-level flags, exclusions, scores and scatter points |
| GET | /api/v1/results | Complete public report including available anomaly results |

Example requests from a second PowerShell terminal:

```powershell
curl.exe http://127.0.0.1:8000/health
curl.exe http://127.0.0.1:8000/api/v1/metrics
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

Run `python -m pytest -q` from the repository root. Processing tests cover
file handling, normalization, validation, traceability and the original sample.
Phase 6 passed 76 tests covering processing, analytics, anomaly detection and the API.
FastAPI TestClient and HTTPX exercise isolated report files without Uvicorn.
They verify analytics consistency, response filtering, nulls, errors and docs.
If the Windows temporary folder is restricted, use a dedicated test directory:

```powershell
python -m pytest -v --tb=short --basetemp=".pytest_tmp_$(Get-Random)" -p no:cacheprovider
```

## Known Limitations

Cycle time and temperature units still require confirmation. Machine counts
describe events, with no verified conversion to physical units. The service
reads the entire report per data request and does not check report age.
Authentication, frontend and deployment are outside this phase.

## AI Tools Used and Their Purpose

OpenAI Codex assisted with repository inspection, project scaffolding,
dependency selection, documentation, CSV processing, analytics, API development
and automated tests.
