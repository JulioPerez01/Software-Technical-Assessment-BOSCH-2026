"""Test machine-level fitting, traceability and retrospective classification."""

import json
from random import Random

import pandas as pd
import pytest

from src.anomaly_detection import (
    MIN_RECORDS, detect_anomalies, predict_anomalies, prepare_features, train_model,
)


@pytest.fixture
def events():
    """Make a compact cluster with one clearly separated event."""
    rng = Random(13)
    data = pd.DataFrame({
        "machine_id": "MC-001",
        "product_id": "PRD-001",
        "cycle_time": [rng.gauss(50, 1) for _ in range(280)],
        "temperature": [rng.gauss(40, 1) for _ in range(280)],
        "is_valid": True,
        "is_duplicate": False,
        "defect_count": 0,
        "production_status": "Completed",
    }, index=pd.RangeIndex(1, 281, name="source_row"))
    data.loc[280, ["cycle_time", "temperature"]] = [150, 180]
    return data


def test_features_and_exclusions(events):
    events.loc[1, "temperature"] = None
    events.loc[2, "cycle_time"] = float("inf")
    events.loc[3, "cycle_time"] = -1
    events.loc[4, "is_valid"] = False
    events.loc[5, "production_status"] = "Downtime"
    events.loc[6, "is_duplicate"] = True
    events.loc[7, "cycle_time"] = 0
    events.loc[8, "production_status"] = "Rejected"
    features, excluded = prepare_features(events)
    assert list(features) == ["cycle_time", "temperature"]
    assert features.index.tolist() == list(range(8, 281))
    assert excluded == {
        "quality_error": [4], "duplicate": [6], "non_production": [5],
        "missing_or_invalid_measurement": [1, 2, 3, 7],
    }


def test_insufficient_history_is_not_normal(events):
    small = events.iloc[:MIN_RECORDS - 1]
    report = detect_anomalies(small)
    assert report["excluded_by_reason"]["insufficient_history"] == list(small.index)
    assert report["evaluated_records"] == report["normal_records"] == 0
    assert report["anomaly_percentage"] is None
    assert report["normal_points"] == report["anomalies"] == []
    with pytest.raises(ValueError, match="eligible"):
        train_model(small[["cycle_time", "temperature"]])


def test_independent_machine_threshold(events):
    events.loc[MIN_RECORDS + 1:, "machine_id"] = "MC-002"
    report = detect_anomalies(events)
    assert report["evaluated_records"] == MIN_RECORDS
    assert report["excluded_records"] == len(events) - MIN_RECORDS
    assert set(report["anomalies_by_machine"]) == {"MC-001"}


def test_predictions_and_scores(events):
    features, _ = prepare_features(events)
    model = train_model(features)
    result = predict_anomalies(model, features)
    assert set(result.prediction) == {-1, 1}
    assert result.index.equals(features.index)
    assert (result.anomaly_score.lt(0) == result.prediction.eq(-1)).all()
    assert result.loc[280, "prediction"] == -1
    assert result.anomaly_score.tolist() == pytest.approx(model.decision_function(features))


def test_reproducibility_and_context(events):
    before = events.copy()
    first = detect_anomalies(events)
    pd.testing.assert_frame_equal(events, before)
    assert first == detect_anomalies(events)
    events["defect_count"] = 3
    events["product_id"] = "PRD-007"
    events["production_status"] = "Rejected"
    second = detect_anomalies(events)
    for key in ("normal_points", "anomalies"):
        assert [(r["source_row"], r["anomaly_score"]) for r in first[key]] == [
            (r["source_row"], r["anomaly_score"]) for r in second[key]
        ]


def test_summary_population_and_json(events):
    events.loc[1, "is_valid"] = False
    result = detect_anomalies(events)
    assert json.loads(json.dumps(result, allow_nan=False)) == result
    count = result["total_anomalies"]
    assert count == len(result["anomalies"]) == sum(result["anomalies_by_machine"].values())
    assert result["normal_records"] + count == result["evaluated_records"] == 279
    assert result["anomaly_percentage"] == pytest.approx(count / 279 * 100)
    points = result["normal_points"] + result["anomalies"]
    assert sorted(point["source_row"] for point in points) == list(range(2, 281))
    assert any(row["source_row"] == 280 and row["defect_count"] == 0 for row in result["anomalies"])
