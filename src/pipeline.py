"""Coordinate the CSV batch and publish its metrics and quality report."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from .advanced_analytics import event_path, serialize_events
from .analytics import calculate_metrics, metric_coverage
from .anomaly_detection import detect_anomalies
from .processing import DEFAULT_CSV, process_data

DEFAULT_OUTPUT = DEFAULT_CSV.parents[1] / "output" / "results.json"


def run_pipeline(
    csv_path: str | Path = DEFAULT_CSV, output_path: str | Path = DEFAULT_OUTPUT
) -> dict[str, Any]:
    """Write a strict JSON report atomically and return the same results."""
    target = Path(output_path).resolve()
    if target in (Path(csv_path).resolve(), DEFAULT_CSV.resolve()):
        raise ValueError("Output must not overwrite the source CSV")
    data, quality = process_data(csv_path)
    results = {
        "metrics": calculate_metrics(data, quality),
        "data_quality": quality,
        "metric_coverage": metric_coverage(data),
        "anomaly_detection": detect_anomalies(data),
    }
    payload = json.dumps(results, indent=2, allow_nan=False) + "\n"
    private = event_path(target)
    if private.resolve() == Path(csv_path).resolve():
        raise ValueError("Event file must not overwrite the source CSV")
    target.parent.mkdir(parents=True, exist_ok=True)
    _publish(private, serialize_events(data, quality, payload))
    _publish(target, payload)
    return results


def _publish(target: Path, payload: str) -> None:
    """Replace each file atomically. Readers verify the pair before use."""
    stream = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=target.parent, delete=False
    )
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(payload)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
