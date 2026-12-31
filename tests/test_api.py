"""Exercise the API against isolated reports without starting Uvicorn."""

import json

import pytest
from fastapi.testclient import TestClient

from src.api import create_app, read_report
from src.pipeline import run_pipeline
from src.schemas import ResultsResponse


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    """Generate an independent analytics reference outside the production output."""
    return run_pipeline(output_path=tmp_path_factory.mktemp("reference") / "sample.json")


@pytest.fixture
def path(tmp_path, sample):
    report = tmp_path / "private-report.json"
    report.write_text(json.dumps(sample), encoding="utf-8")
    return report


@pytest.fixture
def client(path):
    with TestClient(create_app(path), raise_server_exceptions=False) as http:
        yield http


def test_health_is_independent_of_report(client, path):
    path.unlink()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metrics_match_analytics(client, sample):
    response = client.get("/api/v1/metrics")
    assert response.status_code == 200
    assert response.json() == sample["metrics"]


def test_machines_include_unassigned(client, sample):
    response = client.get("/api/v1/machines")
    assert response.status_code == 200
    key = "production_count_by_machine"
    assert response.json() == {key: sample["metrics"][key]}
    assert "unassigned" in response.json()[key]


def test_quality_includes_coverage(client, sample):
    response = client.get("/api/v1/data-quality")
    assert response.status_code == 200
    assert response.json() == {key: sample[key] for key in ("data_quality", "metric_coverage")}


def test_public_results_and_latest_snapshot(client, sample, path):
    assert client.get("/api/v1/results").json() == sample
    report = json.loads(path.read_bytes())
    report["internal_path"] = str(path)
    report["data_quality"]["secret"] = "private"
    path.write_text(json.dumps(report), encoding="utf-8")
    response = client.get("/api/v1/results")
    assert response.status_code == 200
    assert ResultsResponse.model_validate(response.json()).model_dump() == sample
    assert response.json() == sample
    path.unlink()
    assert client.get("/api/v1/results").status_code == 503


def test_null_metrics_and_environment_override(tmp_path, monkeypatch):
    source = tmp_path / "measurements.csv"
    source.write_text(
        "Timestamp,Machine ID,Product ID,Cycle Time,Production Status,Defect Count,Temperature\n"
        "2026-11-02 06:00:00,MC-001,PRD-001,,Completed,-1,42\n",
        encoding="utf-8",
    )
    target = tmp_path / "unknown.json"
    run_pipeline(source, target)
    monkeypatch.setenv("RESULTS_PATH", str(target))
    with TestClient(create_app()) as http:
        metrics = http.get("/api/v1/metrics").json()
        for name in ("average_cycle_time", "defect_record_percentage", "total_defects"):
            assert metrics[name] is None
        assert metrics["error_percentage"] == 100


@pytest.mark.parametrize("endpoint", ["metrics", "machines", "data-quality", "results"])
@pytest.mark.parametrize("content", [None, b"{broken", b"{}", b"\xff"])
def test_unavailable_report(client, path, endpoint, content):
    if content is None:
        path.unlink()
    else:
        path.write_bytes(content)
    response = client.get(f"/api/v1/{endpoint}")
    assert response.status_code == 503
    assert response.json() == {"detail": "Production report is unavailable."}


@pytest.mark.parametrize("key,value", [
    ("total_records", "2500"), ("total_records", 1), ("error_percentage", 101),
    ("error_percentage", 9.36), ("defect_record_percentage", 0.68),
    ("average_cycle_time", float("inf")), ("total_defects", -1),
])
def test_schema_rejects_invalid_metrics(client, path, key, value):
    report = json.loads(path.read_bytes())
    report["metrics"][key] = value
    path.write_text(json.dumps(report), encoding="utf-8")
    assert client.get("/api/v1/metrics").status_code == 503


def test_missing_required_nullable_property(client, path):
    report = json.loads(path.read_bytes())
    del report["metrics"]["average_cycle_time"]
    path.write_text(json.dumps(report), encoding="utf-8")
    assert client.get("/api/v1/results").status_code == 503


def test_unexpected_error_is_sanitized(client):
    def fail():
        raise RuntimeError("private details")

    client.app.dependency_overrides[read_report] = fail
    response = client.get("/api/v1/results")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error."}


def test_batch_anomalies_are_served_without_training(client, sample, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("No fitting during HTTP requests")

    monkeypatch.setattr("src.anomaly_detection.IsolationForest.fit", fail)
    response = client.get("/api/v1/anomalies")
    assert response.status_code == 200
    assert response.json() == sample["anomaly_detection"]
    assert response.json() == client.get("/api/v1/results").json()["anomaly_detection"]


def test_legacy_report_preserves_existing_routes(client, sample, path):
    legacy = {key: value for key, value in sample.items() if key != "anomaly_detection"}
    path.write_text(json.dumps(legacy), encoding="utf-8")
    assert client.get("/api/v1/results").json() == legacy
    assert client.get("/api/v1/anomalies").status_code == 503


def test_inconsistent_anomaly_counts(client, path):
    report = json.loads(path.read_bytes())
    report["anomaly_detection"]["normal_records"] += 1
    path.write_text(json.dumps(report), encoding="utf-8")
    assert client.get("/api/v1/anomalies").status_code == 503


def test_dashboard_without_batch(client, path):
    path.unlink()
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Production Overview" in response.text
    assert "/static/js/dashboard.js" in response.text
    assert client.get("/api/v1/results").status_code == 503
    assert client.get("/static/output/results.json").status_code == 404


@pytest.mark.parametrize("asset,kind", [
    ("css/styles.css", "text/css"),
    ("js/api.js", "javascript"),
    ("js/charts.js", "javascript"),
    ("js/dashboard.js", "javascript"),
    ("vendor/chart.umd.js", "javascript"),
    ("vendor/inter.woff2", "woff2"),
    ("mark.svg", "image/svg+xml"),
])
def test_public_assets(client, asset, kind):
    response = client.get("/static/" + asset)
    assert response.status_code == 200
    assert kind in response.headers["content-type"]
    assert response.content


def test_unknown_endpoint(client):
    assert client.get("/api/v1/unknown").status_code == 404


def test_documentation_and_response_models(client):
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 200
    spec = client.get("/openapi.json").json()
    assert spec["info"]["title"] == "Manufacturing Intelligence API"
    assert spec["info"]["version"] == "1.0.0"
    models = {
        "/health": "HealthResponse",
        "/api/v1/metrics": "MetricsResponse",
        "/api/v1/machines": "MachineProductionResponse",
        "/api/v1/data-quality": "DataQualityResponse",
        "/api/v1/results": "ResultsResponse",
        "/api/v1/anomalies": "AnomalyResponse",
    }
    for path, model in models.items():
        responses = spec["paths"][path]["get"]["responses"]
        schema = responses["200"]["content"]["application/json"]["schema"]
        assert schema["$ref"].endswith("/" + model)
        assert "500" in responses
        if path != "/health":
            assert "503" in responses
