"""Public contracts for the read-only manufacturing API."""

from collections import Counter
from datetime import datetime
from math import isclose
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt, model_validator

MachineKey = Annotated[str, Field(pattern=r"^(MC-[0-9]{3}|unassigned)$")]
RuleName = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
# Only publish the known processing descriptions, never arbitrary log messages.
Transformation = Literal[
    "Normalize headers to snake_case and select required columns",
    "Trim whitespace and mark blank fields as missing",
    "Uppercase identifiers and normalize status capitalization",
    "Parse timestamps, continuous measurements and integer counts",
]


class PublicModel(BaseModel):
    """Reject invalid types and nonfinite numbers and omit undeclared fields."""

    model_config = ConfigDict(strict=True, allow_inf_nan=False, extra="ignore")


class HealthResponse(PublicModel):
    status: Literal["ok"]


class ErrorResponse(PublicModel):
    detail: str


class MachineProductionResponse(PublicModel):
    production_count_by_machine: dict[MachineKey, NonNegativeInt]


class MetricsResponse(MachineProductionResponse):
    total_records: NonNegativeInt
    average_cycle_time: Annotated[float, Field(ge=0)] | None
    total_defects: NonNegativeInt | None
    error_percentage: Annotated[float, Field(ge=0, le=100)] | None


class MetricCoverage(PublicModel):
    cycle_time_records_used: NonNegativeInt
    unknown_defect_records: NonNegativeInt = Field(
        description="Unknown counts limit the reported defect sum and error percentage."
    )
    records_with_errors: NonNegativeInt = Field(description="Rows with Defect Count > 0.")


class FilterOptions(PublicModel):
    machines: list[str]
    products: list[str]
    production_statuses: list[str]
    min_timestamp: datetime | None
    max_timestamp: datetime | None


class StatusSummary(PublicModel):
    status: str
    records: NonNegativeInt
    percentage: float | None


class CycleSummary(PublicModel):
    active_average_cycle_time: float | None
    active_cycle_records: NonNegativeInt


class GroupSummary(CycleSummary):
    records: NonNegativeInt
    production_share: float | None
    total_defects: NonNegativeInt | None
    defect_share: float | None
    records_with_errors: NonNegativeInt
    known_defect_records: NonNegativeInt
    unknown_defect_records: NonNegativeInt
    error_percentage: float | None


class MachineProductSummary(GroupSummary):
    machine_id: str
    product_id: str


class ParetoPoint(PublicModel):
    machine_id: str
    defects: NonNegativeInt
    cumulative_percentage: float | None


class AnalyticsResponse(CycleSummary):
    metrics: MetricsResponse
    metric_coverage: MetricCoverage
    known_defect_records: NonNegativeInt
    statuses: list[StatusSummary]
    numeric_issue_records: NonNegativeInt
    numeric_issue_percentage: float | None
    missing_downtime_cycles: NonNegativeInt
    quality_error_percentage: float | None
    undated_records: NonNegativeInt
    by_machine: dict[str, GroupSummary]
    by_product: dict[str, GroupSummary]
    by_machine_product: list[MachineProductSummary]
    pareto: list[ParetoPoint]


class QualityReport(PublicModel):
    original_records: NonNegativeInt
    valid_records: NonNegativeInt
    invalid_records: NonNegativeInt
    warning_only_records: NonNegativeInt
    clean_records: NonNegativeInt
    duplicate_records: NonNegativeInt
    missing_by_column: dict[RuleName, NonNegativeInt]
    transformations: list[Transformation]
    errors: dict[RuleName, list[PositiveInt]]
    warnings: dict[RuleName, list[PositiveInt]]


class DataQualityResponse(PublicModel):
    data_quality: QualityReport
    metric_coverage: MetricCoverage


class ScatterPoint(PublicModel):
    source_row: PositiveInt
    machine_id: Annotated[str, Field(pattern=r"^MC-[0-9]{3}$")]
    cycle_time: Annotated[float, Field(gt=0)]
    temperature: float
    anomaly_score: float = Field(description="Signed decision margin, not a failure probability.")


class AnomalyRecord(ScatterPoint):
    defect_count: NonNegativeInt
    production_status: Literal["Completed", "Rejected"]


class AnomalyResponse(PublicModel):
    """Retrospective per-machine results. Excluded rows have no prediction."""

    model: Literal["Isolation Forest"]
    features: list[Literal["cycle_time", "temperature"]]
    evaluated_records: NonNegativeInt
    excluded_records: NonNegativeInt
    excluded_by_reason: dict[RuleName, list[PositiveInt]]
    normal_records: NonNegativeInt
    total_anomalies: NonNegativeInt
    anomaly_percentage: Annotated[float, Field(ge=0, le=100)] | None
    anomalies_by_machine: dict[MachineKey, NonNegativeInt]
    anomalies: list[AnomalyRecord]
    normal_points: list[ScatterPoint]

    @model_validator(mode="after")
    def check_classifications(self) -> "AnomalyResponse":
        """Ensure every source row belongs to exactly one classification."""
        excluded = [row for rows in self.excluded_by_reason.values() for row in rows]
        points = self.anomalies + self.normal_points
        rows = excluded + [point.source_row for point in points]
        counts = Counter(point.machine_id for point in self.anomalies)
        if (
            self.total_anomalies != len(self.anomalies)
            or self.normal_records != len(self.normal_points)
            or self.evaluated_records != len(points)
            or self.excluded_records != len(excluded)
            or (self.anomaly_percentage is None) != (self.evaluated_records == 0)
            or (self.evaluated_records > 0 and not isclose(
                self.anomaly_percentage, 100 * self.total_anomalies / self.evaluated_records
            ))
            or len(set(rows)) != len(rows) or max(rows, default=0) != len(rows)
            or any(point.anomaly_score >= 0 for point in self.anomalies)
            or any(point.anomaly_score < 0 for point in self.normal_points)
            or counts != Counter(self.anomalies_by_machine)
        ):
            raise ValueError("Inconsistent anomaly classifications")
        return self


class ResultsResponse(DataQualityResponse):
    metrics: MetricsResponse
    anomaly_detection: AnomalyResponse | None = None

    @model_validator(mode="after")
    def check_population(self) -> "ResultsResponse":
        """Reject conflicting populations without recomputing production metrics."""
        total = self.metrics.total_records
        quality = self.data_quality
        coverage = self.metric_coverage
        detection = self.anomaly_detection
        if detection and detection.evaluated_records + detection.excluded_records != total:
            raise ValueError("Anomaly population does not match the batch")
        if (
            quality.original_records != total
            or quality.valid_records + quality.invalid_records != total
            or quality.clean_records + quality.warning_only_records != quality.valid_records
            or sum(self.metrics.production_count_by_machine.values()) != total
            or coverage.cycle_time_records_used > total
            or coverage.records_with_errors + coverage.unknown_defect_records > total
        ):
            raise ValueError("Inconsistent report populations")
        return self
