"""Verify the CSV, published files and HTTP responses as a single system."""

import csv
import json
import math
from statistics import quantiles
from collections import Counter
from datetime import datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from src import pipeline
from src.advanced_analytics import event_path
from src.api import create_app
from src.processing import DEFAULT_CSV


def test_independent_data_errors(batch, rows):
    """Use raw values and standard-library quartiles to audit this CSV."""
    target, report = batch
    values = [float(r["Temperature"]) for r in rows if r["Temperature"]]
    q1, _, q3 = quantiles(values, method="inclusive")
    margin = 3 * (q3 - q1)
    affected = []
    for number, row in enumerate(rows, 1):
        try:
            datetime.fromisoformat(row["Timestamp"])
            valid_timestamp = True
        except ValueError:
            valid_timestamp = False
        if (not all(row.values()) or not valid_timestamp
                or float(row["Cycle Time"]) < 0 or int(row["Defect Count"]) < 0
                or not q1 - margin <= float(row["Temperature"]) <= q3 + margin):
            affected.append(number)
    assert len(affected) == 17
    assert report["data_quality"]["data_error_rows"] == affected
    with TestClient(create_app(target)) as client:
        for params in ({}, {"machine_id": "MC-001"}, {"product_id": "PRD-003"},
                       {"production_status": "Downtime"},
                       {"date_from": "2026-11-04", "date_to": "2026-11-05"}):
            selected = [(i, r) for i, r in enumerate(rows, 1)
                        if all(r[field] == params.get(key, r[field]) for field, key in (
                            ("Machine ID", "machine_id"), ("Product ID", "product_id"),
                            ("Production Status", "production_status")))
                        and ("date_from" not in params or
                             params["date_from"] <= r["Timestamp"][:10] <= params["date_to"])]
            result = client.get("/api/v1/analytics", params=params).json()
            count = sum(i in affected for i, _ in selected)
            assert result["metrics"]["records_with_data_errors"] == count
            assert result["metrics"]["error_percentage"] == pytest.approx(100 * count / len(selected))
            for groups in (result["by_machine"].values(), result["by_product"].values(),
                           result["by_machine_product"]):
                assert sum(g["records_with_data_errors"] for g in groups) == count
                for group in groups:
                    assert group["error_percentage"] == pytest.approx(
                        100 * group["records_with_data_errors"] / group["records"])


@pytest.fixture(scope="module")
def batch(tmp_path_factory):
    target = tmp_path_factory.mktemp("batch") / "results.json"
    report = pipeline.run_pipeline(output_path=target)
    assert json.loads(target.read_bytes()) == report
    return target, report


@pytest.fixture(scope="module")
def rows():
    with DEFAULT_CSV.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_failed_report_replace_preserves_previous_batch(batch, tmp_path, monkeypatch):
    target, _ = batch
    output = tmp_path / target.name
    for path in (target, event_path(target)):
        (tmp_path / path.name).write_bytes(path.read_bytes())
    sample = tmp_path / "subset.csv"
    sample.write_bytes(b"".join(DEFAULT_CSV.read_bytes().splitlines(keepends=True)[:4]))
    publish = pipeline._publish

    def fail_report(path, payload):
        if path == output:
            raise PermissionError("Report locked")
        publish(path, payload)

    monkeypatch.setattr(pipeline, "_publish", fail_report)
    with pytest.raises(PermissionError):
        pipeline.run_pipeline(sample, output)
    assert output.read_bytes() == target.read_bytes()
    assert event_path(output).read_bytes() == event_path(target).read_bytes()


@pytest.mark.parametrize("field,value", [
    ("product_id", "private text"), ("is_valid", "false"), ("timestamp", "2026-02-31T00:00:00"),
])
def test_invalid_private_event_is_unavailable(batch, tmp_path, field, value):
    target, _ = batch
    output = tmp_path / target.name
    output.write_bytes(target.read_bytes())
    snapshot = json.loads(event_path(target).read_bytes())
    snapshot["rows"][0][field] = value
    event_path(output).write_text(json.dumps(snapshot), encoding="utf-8")
    with TestClient(create_app(output), raise_server_exceptions=False) as client:
        for route in ("filter-options", "analytics"):
            response = client.get("/api/v1/" + route)
            assert response.status_code == 503
            assert response.json() == {"detail": "Analytics snapshot unavailable."}


def test_inconsistent_anomaly_rate_is_unavailable(batch, tmp_path):
    target, _ = batch
    report = json.loads(target.read_bytes())
    report["anomaly_detection"]["anomaly_percentage"] = 99.0
    output = tmp_path / target.name
    output.write_text(json.dumps(report), encoding="utf-8")
    with TestClient(create_app(output)) as client:
        assert client.get("/api/v1/anomalies").status_code == 503


def test_repeatable_public_and_private_files(batch, tmp_path):
    target, _ = batch
    second = tmp_path / "repeat.json"
    pipeline.run_pipeline(output_path=second)
    assert second.read_bytes() == target.read_bytes()
    assert event_path(second).read_bytes() == event_path(target).read_bytes()


def test_csv_metrics_and_coverage(batch, rows):
    _, report = batch
    cycles = [Decimal(r["Cycle Time"]) for r in rows if r["Cycle Time"].strip()]
    defects = [int(r["Defect Count"]) for r in rows]
    machines = Counter(r["Machine ID"].strip() or "unassigned" for r in rows)
    usable = [c for c in cycles if c >= 0]
    errors = sum(d > 0 for d in defects)
    assert len(rows) == 2500
    assert len(usable) == 2494 and len(cycles) == 2496
    assert defects.count(-1) == machines["unassigned"] == 2
    assert sum(d > 1 for d in defects) == 102
    assert len(rows) - len({tuple(r.values()) for r in rows}) == 1
    assert report["metrics"] == {
        "total_records": len(rows),
        "average_cycle_time": pytest.approx(float(sum(usable) / len(usable))),
        "total_defects": sum(d for d in defects if d >= 0),
        "production_count_by_machine": machines,
        "defect_record_percentage": 100 * errors / len(rows),
        "records_with_defects": errors,
        "records_with_data_errors": 17, "error_percentage": 0.68,
    }
    assert report["metric_coverage"] == {
        "cycle_time_records_used": len(usable),
        "unknown_defect_records": sum(d < 0 for d in defects),
        "records_with_defects": errors,
    }


def test_source_row_partition_and_predictions(batch, rows):
    _, report = batch
    model = report["anomaly_detection"]
    assert model["features"] == ["cycle_time", "temperature"]
    excluded = [i for group in model["excluded_by_reason"].values() for i in group]
    seen = set()
    expected = []
    for i, row in enumerate(rows, 1):
        key = tuple(row.values())
        try:
            datetime.fromisoformat(row["Timestamp"])
        except ValueError:
            expected.append(i)
        else:
            if (key in seen or not row["Machine ID"].strip() or int(row["Defect Count"]) < 0
                    or row["Production Status"] not in {"Completed", "Rejected"}
                    or not row["Temperature"].strip() or float(row["Cycle Time"] or 0) <= 0):
                expected.append(i)
        seen.add(key)
    assert sorted(excluded) == expected
    flags, normal = model["anomalies"], model["normal_points"]
    assert Counter(excluded + [p["source_row"] for p in flags + normal]) == Counter(range(1, len(rows) + 1))
    assert model["evaluated_records"] == len(flags) + len(normal) == 2371
    assert model["total_anomalies"] == len(flags)
    assert model["normal_records"] == len(normal)
    assert model["anomaly_percentage"] == pytest.approx(100 * len(flags) / 2371)
    assert model["anomalies_by_machine"] == Counter(p["machine_id"] for p in flags)
    for points, flagged in ((flags, True), (normal, False)):
        for point in points:
            row = rows[point["source_row"] - 1]
            assert point["machine_id"] == row["Machine ID"]
            assert point["cycle_time"] == float(row["Cycle Time"])
            assert point["temperature"] == float(row["Temperature"])
            assert math.isfinite(point["anomaly_score"])
            assert (point["anomaly_score"] < 0) == flagged
            if flagged:
                assert point["defect_count"] == int(row["Defect Count"])
                assert point["production_status"] == row["Production Status"]


def test_read_only_endpoints(batch, monkeypatch):
    target, report = batch

    def forbidden(*args, **kwargs):
        pytest.fail("Request started batch work")

    for name in ("src.pipeline.run_pipeline", "src.pipeline.process_data",
                 "src.processing.load_csv", "sklearn.ensemble.IsolationForest.fit"):
        monkeypatch.setattr(name, forbidden)
    with TestClient(create_app(target)) as client:
        for path in ("/", "/docs", "/redoc", "/openapi.json", "/health"):
            assert client.get(path).status_code == 200
        for path in ("/data/sample_data.csv", "/output/results.json",
                     "/static/%2e%2e/data/sample_data.csv", "/static/results.json.events.json"):
            assert client.get(path).status_code == 404
        expected = {
            "results": report,
            "metrics": report["metrics"],
            "machines": {"production_count_by_machine": report["metrics"]["production_count_by_machine"]},
            "anomalies": report["anomaly_detection"],
            "data-quality": {key: report[key] for key in ("data_quality", "metric_coverage")},
        }
        paths = client.get("/openapi.json").json()["paths"]
        for route in (*expected, "analytics", "filter-options"):
            path = "/api/v1/" + route
            assert "application/json" in paths[path]["get"]["responses"]["200"]["content"]
            response = client.get(path)
            assert response.status_code == 200
            assert str(target.parent) not in str(response.json())
            if route in expected:
                assert response.json() == expected[route]
        assert client.get("/api/v1/analytics").json()["metrics"] == report["metrics"]


def test_real_combined_filter_denominators(batch, rows):
    target, _ = batch
    params = {
        "machine_id": ["MC-001", "MC-002"], "product_id": ["PRD-001", "PRD-002"],
        "production_status": ["Completed", "Rejected"],
        "date_from": "2026-11-03", "date_to": "2026-11-05",
    }
    selected = [r for r in rows if r["Machine ID"] in params["machine_id"]
                and r["Product ID"] in params["product_id"]
                and r["Production Status"] in params["production_status"]
                and params["date_from"] <= r["Timestamp"][:10] <= params["date_to"]]
    with TestClient(create_app(target)) as client:
        result = client.get("/api/v1/analytics", params=params).json()
    total = len(selected)
    defects = sum(max(0, int(r["Defect Count"])) for r in selected)
    assert result["metrics"]["total_records"] == total > 0
    assert result["metrics"]["total_defects"] == defects > 0
    for status in result["statuses"]:
        count = sum(r["Production Status"] == status["status"] for r in selected)
        assert status["records"] == count
        assert status["percentage"] == pytest.approx(100 * count / total)
    for key, field in (("by_machine", "Machine ID"), ("by_product", "Product ID")):
        assert set(result[key]) == {r[field] for r in selected}
        for name, group in result[key].items():
            subset = [r for r in selected if r[field] == name]
            counts = [int(r["Defect Count"]) for r in subset]
            cycles = [float(r["Cycle Time"]) for r in subset if float(r["Cycle Time"] or -1) >= 0]
            assert group["records"] == len(subset)
            assert group["production_share"] == pytest.approx(100 * len(subset) / total)
            assert group["active_cycle_records"] == len(cycles)
            assert group["active_average_cycle_time"] == pytest.approx(sum(cycles) / len(cycles))
            assert group["defect_share"] == pytest.approx(100 * sum(max(0, d) for d in counts) / defects)
            assert group["defect_record_percentage"] == pytest.approx(100 * sum(d > 0 for d in counts) / len(subset))
