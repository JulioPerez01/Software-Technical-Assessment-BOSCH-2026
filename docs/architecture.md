# Manufacturing Intelligence Dashboard architecture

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
    Server["Uvicorn"] --> API["src.api:app"]
    Client["HTTP client"] -->|GET| API
    JSON -->|Read one snapshot| API
    API --> Contract["schemas.py · Pydantic"]
    Contract -->|Public JSON| Client
```

The CLI runs the batch. Processing preserves source row numbers and validation
issues. Analytics computes the five metrics and their coverage. The pipeline
then fits and scores one Isolation Forest per eligible machine using the
same DataFrame. See [model design](anomaly_detection.md). The operational
error criterion is `Defect Count > 0`. See [analytics](analytics.md) for denominators
and [processing](data_processing.md) for field eligibility.

Uvicorn loads the ASGI app independently. Each data request reads and validates
one snapshot in a synchronous FastAPI dependency. It never opens the CSV,
imports the batch pipeline or trains a model. The next request sees a replaced
report without restarting the service. A single results request keeps all
sections on the same snapshot across batch refreshes.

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

## Error handling and limitations

Responses use a JSON `detail` string for errors. Unknown routes return 404.
Invalid declared request parameters return 422. The current GET routes have
no required parameters. Unreadable, missing, malformed or incompatible
reports return 503 across all data routes. Unexpected failures return 500.
Error bodies omit exception text and file paths.

Pydantic excludes undeclared properties, constrains machine IDs and limits
transformation text to known public descriptions. Update that list when
processing descriptions change. Nullable metrics retain JSON null. Unknown
defect counts limit the defect sum and percentage. Units remain unconfirmed.
The API reads the whole file per request and does not assess report age.
Reports from earlier batches without anomaly results still serve the original
routes. The anomaly endpoint returns 503 until a new batch is generated.
The full snapshot now includes scatter points, increasing response size.
There is no authentication or frontend in this phase.

## Verification

Run `python -m pytest -q`. FastAPI TestClient uses HTTPX against the ASGI
application with temporary pipeline reports. Tests compare analytics and API
responses, verify public fields, null handling, error sanitization, refreshed
files and OpenAPI contracts. No external server is needed.
