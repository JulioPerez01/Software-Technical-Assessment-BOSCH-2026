"""Public contracts for the read-only manufacturing API."""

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


class ResultsResponse(DataQualityResponse):
    metrics: MetricsResponse

    @model_validator(mode="after")
    def check_population(self) -> "ResultsResponse":
        """Reject conflicting populations without recomputing production metrics."""
        total = self.metrics.total_records
        quality = self.data_quality
        coverage = self.metric_coverage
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
