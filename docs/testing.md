# Production Dashboard integration QA

## Testing Strategy

On 2026-12-30, branch `test/integration` started at `21255ef`. The review followed one
batch through processing, reporting, the API and the browser. Independent calculations
use Python's CSV reader, Decimal and Counter. Pytest writes to temporary paths.
SHA-256 checks before and after testing matched for the original CSV, quality report,
public report and private event file.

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

## Unit Testing

Processing tests cover file errors, column normalization, typing, missing fields,
duplicate marking and row references. Analytics tests isolate valid denominators,
negative counts, unknown totals and grouping. Detection tests exercise eligibility,
per-machine history, labels, signed scores and repeatability.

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
| Records with errors | 234 / 2,500 = 9.36%. Each of 102 multi-defect events counts once | test_integration.py · test_csv_metrics_and_coverage |
| Data quality and publication | Missing, invalid and duplicate rows, deterministic output and recovery | test_processing.py, test_integration.py |
| Filtered analysis | Group totals, inclusive bounds, statuses, cycle time, production and defect shares, error rates | test_advanced_analytics.py, test_integration.py · test_real_combined_filter_denominators |
| REST API | Schema, status, privacy and agreement across routes | test_api.py, test_integration.py · test_read_only_endpoints |
| Isolation Forest | Outlier, source row partition, signs, rates, grouping and repeatability | test_anomaly_detection.py, test_integration.py |
| Dashboard | API values, interaction, responsive layout and fallback states | dashboard.cjs |

Active cycle time uses only Completed and Rejected attempts with valid times.
Its unfiltered mean is 60.64558403361344 over 2,380 attempts. Group error rates use
group events. Production and defect shares use selected events and selected known
defects respectively. Unknown counts limit the reported defect sum and error rate.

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

## Test Results

| Final run | Collected | Passed | Failed | Errors | Skipped | Warnings | Pytest time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Project virtual environment | 106 | 106 | 0 | 0 | 0 | 1 | 22.97 s |
| Fresh virtual environment | 106 | 106 | 0 | 0 | 0 | 1 | 23.06 s |

Chrome passed separately. No coverage tool was installed in the project environment.
Starlette emitted a TestClient HTTPX deprecation warning. The frontend build
reported stale Browserslist data. Both completed successfully.

## Issues Identified and Resolved

Five regression cases failed before the fixes and passed afterward.

| Failure | Correction | Regression in test_integration.py |
| --- | --- | --- |
| A locked public report left new private events paired with the old report | Restore prior event bytes on report I/O failure or remove the new orphan on first publication | test_failed_report_replace_preserves_previous_batch |
| Invalid product text, a string boolean or an impossible timestamp could leak through filters, corrupt counts or produce 500 | Validate event fields on cache miss before pandas conversion and return a generic 503 | test_invalid_private_event_is_unavailable (three cases) |
| An in-range anomaly rate contradicted the counts | Compare the reported percentage with the evaluated population and anomaly count | test_inconsistent_anomaly_rate_is_unavailable |

## Known Limitations

- Each file replacement is atomic individually. Use one batch writer. A process kill or failed rollback can still require batch regeneration. Readers reject mismatched pairs.
- Python dependencies use version ranges. Reproducibility was checked on the tested stack.
- The browser test requires installed Chrome or a configured compatible browser.
- Local QA supports final documentation and deployment preparation. Hosted behavior and capacity remain unverified.

## Pending Manual Tests

- Open the external GitHub destination and exercise Swagger UI with its external assets available.
- Check full keyboard focus order, screen readers, zoom, physical mobile devices and other browsers.
- In a future authorized staging environment, verify startup, output persistence, permissions, concurrent requests and recovery after interruption.
