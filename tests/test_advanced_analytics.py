"""Check filtered event populations, group denominators and private snapshot integrity."""

import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from src.advanced_analytics import calculate_analytics, event_path, filter_events, load_events
from src.api import create_app
from src.pipeline import run_pipeline


@pytest.fixture
def report(tmp_path):
    csv = tmp_path / "events.csv"
    csv.write_text(
        "Timestamp,Machine ID,Product ID,Cycle Time,Production Status,Defect Count,Temperature\n"
        "2026-01-01 00:00:00,MC-001,PRD-001,10,Completed,2,30\n"
        "2026-01-01 23:59:59,MC-001,PRD-002,20,Rejected,0,31\n"
        "2026-01-02 00:00:00,MC-002,PRD-001,0,Downtime,0,31\n"
        "2026-01-02 05:00:00,MC-002,PRD-001,60,Completed,3,30\n"
        "2026-01-02 05:30:00,MC-002,PRD-002,,Downtime,0,30\n"
        "bad,,,bad,Unknown,-1,broken\n"
        "2026-01-03 04:30:00,MC-001,PRD-001,-2,Completed,,30\n",
        encoding="utf-8",
    )
    path = tmp_path / "batch.json"
    run_pipeline(csv, path)
    return path


@pytest.fixture
def events(report):
    return load_events(report)


@pytest.mark.parametrize("filters,expected", [
    ({"machine_id": ["MC-001"]}, 3),
    ({"product_id": ["PRD-001"]}, 4),
    ({"production_status": ["Rejected", "Downtime"]}, 3),
    ({"date_from": date(2026, 1, 1), "date_to": date(2026, 1, 1)}, 2),
    ({"date_to": date(2026, 1, 3)}, 6),
    ({"machine_id": ["unassigned"], "product_id": ["unknown"]}, 1),
    ({"machine_id": ["MC-001", "MC-002"], "product_id": ["PRD-001","PRD-002"],
      "date_from": date(2026, 1, 2), "production_status": ["Completed", "Rejected"]}, 2),
])
def test_filter_population(events, filters, expected):
    assert len(filter_events(events, **filters)) == expected


def test_group_denominators_and_unknowns(events):
    result = calculate_analytics(events)
    assert result["metrics"]["average_cycle_time"] == 22.5
    assert result["active_average_cycle_time"] == 30
    assert result["active_cycle_records"] == 3
    assert result["numeric_issue_records"] == 2
    assert result["numeric_issue_percentage"] == pytest.approx(200 / 7)
    assert result["missing_downtime_cycles"] == 1
    assert result["metrics"]["total_defects"] == 5
    assert result["metrics"]["defect_record_percentage"] == pytest.approx(200 / 7)
    assert result["metrics"]["error_percentage"] == pytest.approx(300 / 7)
    assert result["metrics"]["records_with_data_errors"] == 3
    assert result["critical_error_percentage"] == pytest.approx(200 / 7)
    assert result["known_defect_records"] == 5
    assert result["statuses"][-1]["records"] == 1
    assert sum(s["percentage"] for s in result["statuses"]) == pytest.approx(100)
    assert result["by_machine"]["MC-001"]["defect_share"] == 40
    assert result["by_product"]["PRD-001"]["defect_share"] == 100
    assert result["by_machine"]["MC-002"]["production_share"] == pytest.approx(300 / 7)
    assert result["by_machine"]["unassigned"]["total_defects"] is None
    assert result["pareto"][0]["cumulative_percentage"] == 60
    pair = result["by_machine_product"][0]
    assert pair["records"] == 2 and pair["unknown_defect_records"] == 1
    assert pair["defect_record_percentage"] == 50
    assert pair["error_percentage"] == 50
    assert pair["active_average_cycle_time"] == 10


def test_zero_defects_and_empty_selection(events):
    result = calculate_analytics(filter_events(events, production_status=["Downtime"]))
    assert result["metrics"]["total_defects"] == 0
    assert result["by_machine"]["MC-002"]["defect_share"] is None
    assert result["active_average_cycle_time"] is None
    empty = calculate_analytics(filter_events(events, machine_id=["MC-999"]))
    assert empty["metrics"]["total_records"] == 0
    assert empty["metrics"]["error_percentage"] is None
    assert empty["by_machine_product"] == []
    assert empty["statuses"][0]["percentage"] is None
    json.dumps(empty, allow_nan=False)


def test_real_metrics_unchanged(tmp_path):
    path = tmp_path / "real.json"
    original = run_pipeline(output_path=path)
    result = calculate_analytics(load_events(path))
    assert result["metrics"] == original["metrics"]
    assert result["metric_coverage"] == original["metric_coverage"]
    assert result["numeric_issue_records"] == 10
    assert result["active_cycle_records"] == 2380
    assert result["active_average_cycle_time"] == pytest.approx(60.64558403361344)


def test_filter_options_and_queries(report, monkeypatch):
    def fail(*args):
        raise AssertionError("Requests must not process CSV or retrain the model")

    monkeypatch.setattr("src.pipeline.process_data", fail)
    monkeypatch.setattr("src.pipeline.detect_anomalies", fail)
    with TestClient(create_app(report)) as http:
        options = http.get("/api/v1/filter-options").json()
        assert options["machines"] == ["MC-001", "MC-002", "unassigned"]
        assert options["products"] == ["PRD-001", "PRD-002", "unknown"]
        assert options["min_timestamp"] == "2026-01-01T00:00:00"
        assert options["max_timestamp"] == "2026-01-03T04:30:00"
        response = http.get("/api/v1/analytics?machine_id=MC-001&machine_id=MC-002"
                            "&product_id=PRD-001&production_status=Completed&date_to=2026-01-02")
        assert response.status_code == 200
        assert response.json()["metrics"]["total_records"] == 2
        assert http.get("/api/v1/analytics?date_from=2026-01-03&date_to=2026-01-02").status_code == 422
        assert http.get("/api/v1/analytics?date_from=wrong").status_code == 422
        assert http.get("/api/v1/analytics?machine_id=absent").json()["metrics"]["total_records"] == 0
        assert http.get("/api/v1/analytics").json()["metrics"] == http.get("/api/v1/metrics").json()
        assert http.get("/output/batch.json.events.json").status_code == 404


def test_stale_or_missing_snapshot(report):
    assert load_events(report) is load_events(report)
    with TestClient(create_app(report)) as http:
        report.write_bytes(report.read_bytes() + b" ")
        assert http.get("/api/v1/analytics").status_code == 503
        event_path(report).unlink()
        assert http.get("/api/v1/filter-options").status_code == 503
        assert http.get("/api/v1/metrics").status_code == 200
