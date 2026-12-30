# Software Technical-Assessment-BOSCH-2026
Julio César Pérez Rodríguez

## Manufacturing Intelligence Dashboard

**Phase 4** implements the CSV processing and analytics command-line pipeline.

## Problem Description

Production teams need to summarize CSV records and identify unusual observations.
The dashboard will report the total input record count, average cycle time,
total defects (sum of Defect Count), production count by machine, and the
percentage of records with errors.

## Solution Architecture

The Python pipeline validates the CSV, calculates metrics and writes a JSON
report. Anomaly detection is planned. FastAPI will expose the report through REST endpoints
and serve the dashboard. See the [architecture diagram](docs/architecture.md).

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

## Tests Performed

Run `python -m pytest -q` from the repository root. Processing tests cover
file handling, normalization, validation, traceability and the original sample.
The Phase 4 run passed 36 tests, including metric edge cases, command-line
paths, repeatable JSON and independent checks against the source CSV.

## Known Limitations

Cycle time and temperature units still require confirmation. Machine counts
describe events, with no verified conversion to physical units. Modeling,
API, frontend and deployment remain pending.

## AI Tools Used and Their Purpose

OpenAI Codex assisted with repository inspection, project scaffolding,
dependency selection, documentation, CSV processing, analytics and automated tests.
