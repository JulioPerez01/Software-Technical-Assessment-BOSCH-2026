# Manufacturing Intelligence Dashboard architecture

Phase 1 defines the module boundaries. The diagram shows the planned flow.

```mermaid
flowchart TD
    CSV["data/sample_data.csv"] --> Processing["processing.py"]
    Pipeline["pipeline.py"] -. coordinates .-> Processing
    Processing -->|Validated records| Analytics["analytics.py"]
    Processing -->|Validated records| Detection["anomaly_detection.py"]
    Analytics -->|Metrics| Pipeline
    Detection -->|Flagged records| Pipeline
    Pipeline -->|Write| JSON["output/results.json"]
    JSON -->|Read| API["api.py · FastAPI"]
    Main["main.py · Uvicorn entry point"] --> API
    Schemas["schemas.py · Pydantic"] -->|Response validation| API
    API -->|HTML, CSS and JavaScript| Browser["Browser"]
    Browser -->|Fetch via api.js| API
    API -->|JSON response| Dashboard["dashboard.js"]
    Dashboard --> Charts["charts.js · Chart.js"]
```

## Batch processing

The pipeline will load the CSV through `processing.py` and pass the validated
records to two independent modules. It will preserve the original row count
before cleaning so that input volume remains measurable.

- `analytics.py` will calculate the input count, average cycle time, sum of
  Defect Count, production count by machine, and percentage of records with errors.
- `anomaly_detection.py` will prepare features and use Isolation Forest to flag
  unusual observations. Model flags will remain separate from recorded errors.

The pipeline will combine both outputs in `output/results.json`. A new batch
run will refresh this file. This keeps model training outside HTTP requests.

## Web application

Uvicorn will load the application through `main.py`. FastAPI will serve the
frontend and REST endpoints from the same origin. The endpoints will read
the latest report and validate responses against `schemas.py`.

In the browser, `api.js` will handle Fetch requests. `dashboard.js` will manage
interactions and pass chart data to `charts.js`. The HTML and CSS files will
define the layout and presentation.

## Verification and open questions

Pytest will cover CSV validation, metric calculations, feature preparation,
anomaly detection, and API responses. API tests will use a separate report
so they can run independently of model training.

The supplied CSV contains Timestamp, Machine ID, Product ID, Cycle Time,
Production Status, Defect Count, and Temperature. Confirm cycle time units,
which status values indicate errors, and how invalid rows affect metric
denominators before implementing the calculations. Feature selection and
model settings remain open.
