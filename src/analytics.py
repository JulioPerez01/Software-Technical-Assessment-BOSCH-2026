"""Compute event-level metrics from the typed, unfiltered processing output."""

from collections.abc import Mapping
from typing import Any

import pandas as pd


def calculate_total_records(quality: Mapping[str, Any]) -> int:
    """Use the ingestion count, including duplicates and flagged records."""
    return int(quality["original_records"])


def calculate_average_cycle_time(data: pd.DataFrame) -> float | None:
    """Average available nonnegative durations, including downtime zeros."""
    cycles = data["cycle_time"]
    eligible = cycles[cycles.ge(0)]
    return float(eligible.mean()) if not eligible.empty else None


def calculate_total_defects(data: pd.DataFrame) -> int | None:
    """Sum reported nonnegative counts without treating missing counts as zero."""
    counts = data["defect_count"]
    eligible = counts[counts.ge(0)]
    return sum(map(int, eligible)) if not eligible.empty else None


def calculate_production_by_machine(
    data: pd.DataFrame, quality: Mapping[str, Any]
) -> dict[str, int]:
    """Count all events and reconcile missing or malformed IDs in one group."""
    invalid = quality["errors"].get("invalid_machine_id", [])
    machines = data["machine_id"].mask(data.index.isin(invalid)).fillna("unassigned")
    return {str(key): int(n) for key, n in machines.value_counts().sort_index().items()}


def calculate_defect_record_percentage(data: pd.DataFrame, total_records: int) -> float | None:
    """Count positive defect rows once against the original input population."""
    counts = data["defect_count"]
    if not total_records or not counts.ge(0).any():
        return None
    return int(counts.gt(0).sum()) * 100 / total_records


def record_metrics(data: pd.DataFrame) -> dict[str, int | float | None]:
    """Count affected events once, using the current population for both rates."""
    total = len(data)
    errors = int(data["has_data_error"].sum())
    return {
        "records_with_defects": int(data.defect_count.gt(0).sum()),
        "defect_record_percentage": calculate_defect_record_percentage(data, total),
        "records_with_data_errors": errors,
        "error_percentage": 100 * errors / total if total else None,
    }


def calculate_metrics(data: pd.DataFrame, quality: Mapping[str, Any]) -> dict[str, Any]:
    """Compute all five metrics from the same complete batch."""
    total = calculate_total_records(quality)
    if len(data) != total:
        raise ValueError("Processed rows do not match the original record count")
    return {
        "total_records": total,
        "average_cycle_time": calculate_average_cycle_time(data),
        "total_defects": calculate_total_defects(data),
        "production_count_by_machine": calculate_production_by_machine(data, quality),
        **record_metrics(data),
    }


def metric_coverage(data: pd.DataFrame) -> dict[str, int]:
    """Expose denominators and unknown counts for interpreting partial results."""
    counts = data["defect_count"]
    return {
        "cycle_time_records_used": int(data["cycle_time"].ge(0).sum()),
        "unknown_defect_records": len(data) - int(counts.ge(0).sum()),
        "records_with_defects": int(counts.gt(0).sum()),
    }
