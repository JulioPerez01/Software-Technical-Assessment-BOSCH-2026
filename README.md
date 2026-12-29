# Software Technical-Assessment-BOSCH-2026
Julio César Pérez Rodríguez

## Manufacturing Intelligence Dashboard

**Phase 1** covers the project structure and documentation. The application is not runnable yet.

## Problem Description

Production teams need to summarize CSV records and identify unusual observations.
The dashboard will report the total input record count, average cycle time,
total defects (sum of Defect Count), production count by machine, and the
percentage of records with errors.

## Solution Architecture

A Python pipeline will validate the CSV, calculate metrics, detect anomalies,
and write a JSON report. FastAPI will expose the report through REST endpoints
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

Phase 1 has no executable pipeline or web server. Once implemented, the intended
sequence is to process `data/sample_data.csv` with the pipeline, then start
Uvicorn and open the dashboard. Commands will be added
when the entry points exist.

## Sample Results

The CSV has not been processed. No report or sample metrics are available.

## Tests Performed

Phase 1 checks cover the file structure and Python syntax. The test modules
contain docstrings only. Once tests are implemented, run `python -m pytest`
from the repository root.

## Known Limitations

The original file is `data/SampleData1.csv`. Its byte-for-byte copy at
`data/sample_data.csv` is the planned input. These files are independent.
Cycle time units and the rule for identifying errors still need confirmation. The pipeline,
model, API, frontend, and deployment are pending implementation.

## AI Tools Used and Their Purpose

OpenAI Codex assisted with repository inspection, project scaffolding,
dependency selection, documentation, and structural verification.
