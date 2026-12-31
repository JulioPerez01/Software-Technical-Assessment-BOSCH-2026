"""Prepare a private event snapshot and aggregate filtered production events."""

import hashlib
import json
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, Field, TypeAdapter, field_validator

from .analytics import (
    calculate_average_cycle_time, calculate_metrics, record_metrics,
    calculate_total_defects, metric_coverage,
)
from .processing import STATUSES
from .schemas import MachineKey

DIMENSIONS = ["machine_id", "product_id", "production_status"]
FIELDS = ["timestamp", *DIMENSIONS, "cycle_time", "defect_count", "is_valid", "has_data_error"]


class _Event(BaseModel, strict=True, allow_inf_nan=False, extra="forbid"):
    """Check private fields before pandas can coerce malformed values."""

    timestamp: str | None
    machine_id: MachineKey
    product_id: str = Field(pattern=r"^(PRD-[0-9]{3}|unknown)$")
    production_status: Literal["Completed", "Rejected", "Downtime", "Unknown"]
    cycle_time: float | None
    defect_count: int | None = Field(ge=-(2**63), lt=2**63)
    is_valid: bool
    has_data_error: bool
    numeric_issue: bool
    missing_downtime_cycle: bool

    @field_validator("timestamp")
    @classmethod
    def check_timestamp(cls, value: str | None) -> str | None:
        if value is not None:
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%S")
        return value


_EVENTS = TypeAdapter(list[_Event])


def event_path(report: Path) -> Path:
    """Keep the event file next to the report and outside static assets."""
    return report.with_name(report.name + ".events.json")


def serialize_events(data: pd.DataFrame, quality: dict, report: str) -> str:
    """Project processed events without exposing raw text or changing batch metrics."""
    events = data[FIELDS].copy()
    errors = quality["errors"]
    for field, fallback in zip(DIMENSIONS, ("unassigned", "unknown", "Unknown")):
        code = "unknown_status" if field == "production_status" else "invalid_" + field
        events[field] = events[field].mask(data.index.isin(errors.get(code, []))).fillna(fallback)
    events["timestamp"] = events.timestamp.dt.strftime("%Y-%m-%dT%H:%M:%S").astype("string")
    allowed = data.index.isin(quality["warnings"].get("missing_downtime_cycle", []))
    events["missing_downtime_cycle"] = allowed
    events["numeric_issue"] = (
        (data.cycle_time.isna() & ~allowed) | data.cycle_time.lt(0)
        | data.temperature.isna() | data.defect_count.isna() | data.defect_count.lt(0)
    ).fillna(False)
    return json.dumps({
        "report_hash": hashlib.sha256(report.encode("utf-8")).hexdigest(),
        "rows": events.to_dict("records"),
    }, allow_nan=False, separators=(",", ":"))


def load_events(report: Path) -> pd.DataFrame:
    """Invalidate the per-worker cache whenever either batch file is replaced."""
    files = (report, event_path(report))
    versions = tuple((s.st_ino, s.st_size, s.st_mtime_ns) for s in map(Path.stat, files))
    return _read_snapshot(report, versions)


@lru_cache(maxsize=4)
def _read_snapshot(report: Path, versions: tuple) -> pd.DataFrame:
    """Verify the pair on cache miss. Callers must treat the frame as read-only."""
    snapshot = json.loads(event_path(report).read_bytes())
    payload = report.read_bytes()
    if snapshot["report_hash"] != hashlib.sha256(payload).hexdigest():
        raise ValueError("Mismatched batch files")
    rows = snapshot["rows"]
    if len(rows) != json.loads(payload)["metrics"]["total_records"]:
        raise ValueError("Incomplete event file")
    _EVENTS.validate_python(rows)
    return pd.DataFrame(rows, dtype=object).astype({
        "timestamp": "string", "cycle_time": "Float64", "defect_count": "Int64",
        "is_valid": bool, "has_data_error": bool, "numeric_issue": bool, "missing_downtime_cycle": bool,
    })


def filter_options(events: pd.DataFrame) -> dict[str, Any]:
    """Return only observed identifiers, statuses and parsed timestamp bounds."""
    times = events.timestamp.dropna()
    return {
        "machines": sorted(events.machine_id.unique()),
        "products": sorted(events.product_id.unique()),
        "production_statuses": sorted(events.production_status.unique()),
        "min_timestamp": times.min() if len(times) else None,
        "max_timestamp": times.max() if len(times) else None,
    }


def filter_events(
    events: pd.DataFrame, machine_id: list[str] | None = None,
    product_id: list[str] | None = None, production_status: list[str] | None = None,
    date_from: date | None = None, date_to: date | None = None,
) -> pd.DataFrame:
    """Match any selected value within a field and all fields across the selection."""
    if date_from and date_to and date_from > date_to:
        raise ValueError("Start date must not exceed end date")
    selected = pd.Series(True, index=events.index)
    for field, values in zip(DIMENSIONS, (machine_id, product_id, production_status)):
        if values:
            selected &= events[field].isin(values)
    if date_from or date_to:
        days = events.timestamp.str[:10]
        if date_from:
            selected &= days.ge(date_from.isoformat())
        if date_to:
            selected &= days.le(date_to.isoformat())
    return events.loc[selected]


def _percentage(count: int | None, total: int | None) -> float | None:
    return 100 * count / total if total and count is not None else None


def _active_cycles(group: pd.DataFrame) -> dict[str, Any]:
    attempts = group[group.production_status.isin(["Completed", "Rejected"])]
    return {
        "active_average_cycle_time": calculate_average_cycle_time(attempts),
        "active_cycle_records": int(attempts.cycle_time.ge(0).sum()),
    }


def _group(group: pd.DataFrame, population: int, total_defects: int | None) -> dict[str, Any]:
    coverage = metric_coverage(group)
    defects = calculate_total_defects(group)
    return {
        "records": len(group),
        "production_share": _percentage(len(group), population),
        **_active_cycles(group),
        "total_defects": defects,
        "defect_share": _percentage(defects, total_defects),
        **record_metrics(group),
        "known_defect_records": len(group) - coverage["unknown_defect_records"],
        "unknown_defect_records": coverage["unknown_defect_records"],
    }


def calculate_analytics(events: pd.DataFrame) -> dict[str, Any]:
    """Summarize one selection, keeping event, cycle and defect denominators separate."""
    total = len(events)
    metrics = calculate_metrics(events, {"original_records": total, "errors": {}})
    defects = metrics["total_defects"]
    coverage = metric_coverage(events)
    numeric = int(events.numeric_issue.sum())
    counts = events.production_status.value_counts()
    statuses = [
        {"status": status, "records": int(counts.get(status, 0)),
         "percentage": _percentage(int(counts.get(status, 0)), total)}
        for status in (*STATUSES, "Unknown")
    ]
    machines = {key: _group(group, total, defects) for key, group in events.groupby("machine_id")}
    products = {key: _group(group, total, defects) for key, group in events.groupby("product_id")}
    pairs = [
        {"machine_id": machine, "product_id": product, **_group(group, total, defects)}
        for (machine, product), group in events.groupby(["machine_id", "product_id"])
    ]
    pareto = []
    cumulative = 0
    for machine, stats in sorted(machines.items(), key=lambda item: -(item[1]["total_defects"] or 0)):
        if stats["total_defects"] is not None:
            cumulative += stats["total_defects"]
            pareto.append({"machine_id": machine, "defects": stats["total_defects"],
                           "cumulative_percentage": _percentage(cumulative, defects)})
    return {
        "metrics": metrics, "metric_coverage": coverage, "statuses": statuses,
        "known_defect_records": total - coverage["unknown_defect_records"],
        "numeric_issue_records": numeric, "numeric_issue_percentage": _percentage(numeric, total),
        "missing_downtime_cycles": int(events.missing_downtime_cycle.sum()),
        "quality_error_percentage": metrics["error_percentage"],
        "critical_error_percentage": _percentage(int((~events.is_valid).sum()), total),
        "undated_records": int(events.timestamp.isna().sum()),
        **_active_cycles(events), "by_machine": machines, "by_product": products,
        "by_machine_product": pairs, "pareto": pareto,
    }
