"""Serve the latest validated batch report without loading the analytics stack."""

import os
from datetime import date, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from .advanced_analytics import calculate_analytics, filter_events, filter_options, load_events
from .schemas import (
    AnalyticsResponse, FilterOptions,
    AnomalyResponse, DataQualityResponse, ErrorResponse, HealthResponse, MachineProductionResponse,
    MetricsResponse, ResultsResponse,
)

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
REPORT_UNAVAILABLE = "Production report is unavailable."
INTERNAL_ERROR = "Internal server error."


def read_report(request: Request) -> ResultsResponse:
    """Read one snapshot per request. Never return file or validation details."""
    try:
        return ResultsResponse.model_validate_json(request.app.state.results_path.read_bytes())
    except (OSError, ValidationError) as exc:
        raise HTTPException(status_code=503, detail=REPORT_UNAVAILABLE) from exc


Report = Annotated[ResultsResponse, Depends(read_report)]
router = APIRouter(
    prefix="/api/v1",
    responses={503: {"model": ErrorResponse, "description": REPORT_UNAVAILABLE}},
)


def batch_events(request: Request):
    """Read cached private events only when they match the published report."""
    try:
        return load_events(request.app.state.results_path)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=503, detail="Analytics snapshot unavailable.") from exc


@router.get("/filter-options", tags=["Production"], summary="List observed filter values")
def options(events=Depends(batch_events)) -> FilterOptions:
    """Return observed groups and timestamp bounds in source time."""
    values = filter_options(events)
    for key in ("min_timestamp", "max_timestamp"):
        if values[key]:
            values[key] = datetime.fromisoformat(values[key])
    return FilterOptions(**values)


@router.get("/analytics", tags=["Production"], summary="Analyze a production selection",
            responses={422: {"model": ErrorResponse, "description": "Invalid date range or parameter"}})
def analytics(
    machine_id: Annotated[list[str] | None, Query(description="Repeat for multiple machines")] = None,
    product_id: Annotated[list[str] | None, Query(description="Repeat for multiple products")] = None,
    production_status: Annotated[list[str] | None, Query(description="Repeat for multiple statuses")] = None,
    date_from: Annotated[date | None, Query(description="Inclusive first calendar day")] = None,
    date_to: Annotated[date | None, Query(description="Inclusive last calendar day")] = None,
    events=Depends(batch_events),
) -> AnalyticsResponse:
    """Combine fields with AND and repeated values with OR. Empty selections have null rates.

    Group rates use group event counts. Error Percentage measures data quality.
    Defect Record Percentage counts events with positive Defect Count.
    Temperature limits are fixed before filtering at Q1 - 3 IQR and Q3 + 3 IQR."""
    try:
        selected = filter_events(events, machine_id, product_id, production_status, date_from, date_to)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid date range.") from exc
    return AnalyticsResponse(**calculate_analytics(selected))


@router.get("/metrics", tags=["Production"], summary="Get production metrics")
def metrics(report: Report) -> MetricsResponse:
    """Return defect totals, affected records and data quality rates.

    Defect Count > 0 marks a record with defects. Error Percentage counts each
    row with missing, invalid or extreme data once, including downtime blanks.
    Model flags alone never count. Unavailable measurements remain null."""
    return report.metrics


@router.get("/machines", tags=["Production"], summary="Get production counts by machine")
def machines(report: Report) -> MachineProductionResponse:
    """Return event counts including the unassigned group when present."""
    return MachineProductionResponse(
        production_count_by_machine=report.metrics.production_count_by_machine
    )


@router.get("/data-quality", tags=["Quality"], summary="Get validation and metric coverage")
def data_quality(report: Report) -> DataQualityResponse:
    """Review issues and coverage. Unknown defect counts limit defect totals and defect record rates."""
    return DataQualityResponse(data_quality=report.data_quality, metric_coverage=report.metric_coverage)


@router.get("/anomalies", tags=["Detection"], summary="Get statistical anomalies by machine")
def anomalies(report: Report) -> AnomalyResponse:
    """Read batch scores and scatter points. Negative scores flag unusual events, not failures."""
    if report.anomaly_detection is None:
        raise HTTPException(status_code=503, detail="Anomaly report is unavailable.")
    return report.anomaly_detection


@router.get("/results", tags=["Reports"], summary="Get the complete public report",
            response_model_exclude_unset=True)
def results(report: Report) -> ResultsResponse:
    """Return metrics, quality, coverage and available anomaly results from one snapshot."""
    return report


def create_app(results_path: str | Path | None = None) -> FastAPI:
    """Build an app with an explicit, environment-provided or default report path."""
    app = FastAPI(
        title="Manufacturing Intelligence API",
        version="1.0.0",
        description="Read production metrics and quality findings from the latest batch report.",
        responses={500: {"model": ErrorResponse, "description": INTERNAL_ERROR}},
    )
    configured = results_path or os.getenv("RESULTS_PATH") or "output/results.json"
    app.state.results_path = ROOT / configured

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": "Invalid request parameters."})

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": INTERNAL_ERROR})

    @app.get("/health", tags=["Service"], summary="Check service liveness")
    def health() -> HealthResponse:
        """Check HTTP service availability independently of the batch report."""
        return HealthResponse(status="ok")

    @app.get("/", include_in_schema=False)
    def dashboard() -> FileResponse:
        """Serve the dashboard independently of batch availability."""
        return FileResponse(FRONTEND / "index.html")

    app.mount("/static", StaticFiles(directory=FRONTEND), name="static")
    app.include_router(router)
    return app


app = create_app()
