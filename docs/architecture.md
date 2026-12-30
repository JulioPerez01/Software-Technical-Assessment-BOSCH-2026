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
error criterion is `Defect Count > 0`. See [analytics](analytics.md) for denominators
and [processing](data_processing.md) for field eligibility.

Uvicorn loads the ASGI app independently. Each full-batch request reads and validates
one snapshot in a synchronous FastAPI dependency. It never opens the CSV,
imports the batch pipeline or trains a model. The next request sees a replaced
report without restarting the service. A single results request keeps all
sections on the same snapshot across batch refreshes.

## Dynamic filtering and advanced production analytics

The pipeline writes a private sibling of the configured report, appending
`.events.json` to the filename. It contains normalized identifiers, status,
source timestamp, cycle duration, defect count, validity and numeric issue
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
| Error rate | Events with positive defect counts | All events in the same group |
| Data quality errors | Events with critical validation errors | Selected events |
| Numeric issues | Distinct events with invalid or missing cycle, temperature or defect values, except permitted downtime blanks | Selected events |
| Status or production share | Events with the given status or group | Selected events |
| Anomalies | Full-batch Isolation Forest flags | Evaluated batch events |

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
