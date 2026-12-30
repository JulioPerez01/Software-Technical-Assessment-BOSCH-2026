"""Batch-only, machine-specific detection of unusual production measurements."""

from typing import Any

import pandas as pd
from sklearn.ensemble import IsolationForest

FEATURES = ["cycle_time", "temperature"]
MIN_RECORDS = 256
N_ESTIMATORS = 100
RANDOM_STATE = 42


def prepare_features(data: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, list[int]]]:
    """Select comparable events and assign one exclusion reason per source row."""
    measurements = data[FEATURES].astype("float64")
    finite = measurements.abs().lt(float("inf")).all(axis=1)
    candidates = pd.Series(True, index=data.index)
    exclusions = {}
    for reason, mask in (
        ("quality_error", ~data["is_valid"] | data["machine_id"].isna()),
        ("duplicate", data["is_duplicate"]),
        ("non_production", ~data["production_status"].isin(["Completed", "Rejected"])),
        ("missing_or_invalid_measurement", ~finite | measurements["cycle_time"].le(0)),
    ):
        excluded = candidates & mask
        if excluded.any():
            exclusions[reason] = data.index[excluded].tolist()
        candidates &= ~excluded

    features = measurements.loc[candidates]
    sizes = features.groupby(data.loc[features.index, "machine_id"])["cycle_time"].transform("size")
    insufficient = sizes.lt(MIN_RECORDS)
    if insufficient.any():
        exclusions["insufficient_history"] = features.index[insufficient].tolist()
    return features.loc[~insufficient], exclusions


def train_model(features: pd.DataFrame) -> IsolationForest:
    """Train on one machine with at least one full 256-observation sample."""
    if len(features) < MIN_RECORDS:
        raise ValueError(f"At least {MIN_RECORDS} eligible records are required per machine")
    return IsolationForest(
        n_estimators=N_ESTIMATORS,
        max_samples=MIN_RECORDS,
        contamination="auto",
        random_state=RANDOM_STATE,
    ).fit(features)


def predict_anomalies(model: IsolationForest, features: pd.DataFrame) -> pd.DataFrame:
    """Keep source indices, signed decisions and the estimator's original labels."""
    return pd.DataFrame(
        {"prediction": model.predict(features), "anomaly_score": model.decision_function(features)},
        index=features.index,
    )


def generate_anomaly_summary(
    evaluated: pd.DataFrame, exclusions: dict[str, list[int]]
) -> dict[str, Any]:
    """Provide detailed flags and minimal normal points for a two-series scatter plot."""
    flagged = evaluated["prediction"].eq(-1)
    total = len(evaluated)
    count = int(flagged.sum())
    by_machine = flagged.groupby(evaluated["machine_id"]).sum()
    points = ["source_row", "machine_id", *FEATURES, "anomaly_score"]
    records = evaluated.rename_axis("source_row").reset_index()
    details = points + ["defect_count", "production_status"]
    return {
        "model": "Isolation Forest",
        "features": FEATURES.copy(),
        "evaluated_records": total,
        "excluded_records": sum(map(len, exclusions.values())),
        "excluded_by_reason": exclusions,
        "normal_records": total - count,
        "total_anomalies": count,
        "anomaly_percentage": 100 * count / total if total else None,
        "anomalies_by_machine": by_machine.astype(int).to_dict(),
        "anomalies": records.loc[records.prediction.eq(-1), details].to_dict("records"),
        "normal_points": records.loc[records.prediction.eq(1), points].to_dict("records"),
    }


def detect_anomalies(data: pd.DataFrame) -> dict[str, Any]:
    """Train and score each eligible machine in the same retrospective batch."""
    features, exclusions = prepare_features(data)
    groups = features.groupby(data.loc[features.index, "machine_id"], sort=True)
    predictions = [predict_anomalies(train_model(group), group) for _, group in groups]
    evaluated = data.loc[features.index].copy()
    if predictions:
        evaluated = evaluated.join(pd.concat(predictions))
    else:
        evaluated = evaluated.assign(prediction=pd.Series(dtype=int), anomaly_score=pd.Series(dtype=float))
    return generate_anomaly_summary(evaluated, exclusions)
