"""Load production events without dropping rows or changing the source file."""

import csv
import logging
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

LOGGER = logging.getLogger(__name__)
DEFAULT_CSV = Path(__file__).resolve().parents[1] / "data" / "sample_data.csv"
COLUMNS = (
    "timestamp", "machine_id", "product_id", "cycle_time",
    "production_status", "defect_count", "temperature",
)
STATUSES = ("Completed", "Rejected", "Downtime")
Issues = dict[str, list[int]]


def _column_name(name: str) -> str:
    return re.sub(r"\s+", "_", name.strip().lower())


def validate_schema(columns: list[str]) -> None:
    """Reject ambiguous headers and missing required fields before Pandas renames them."""
    names = [_column_name(name) for name in columns]
    if "" in names or len(set(names)) != len(names):
        raise ValueError("Empty or duplicate column names after normalization")
    missing = sorted(set(COLUMNS) - set(names))
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")


def load_csv(path: str | Path = DEFAULT_CSV) -> pd.DataFrame:
    """Read UTF-8 CSV fields as text, indexed by one-based logical record number."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"CSV file not found: {source}")
    try:
        with source.open(encoding="utf-8-sig", newline="") as stream:
            # Pandas may silently pad short rows or infer an index from excess fields.
            reader = csv.reader(stream, strict=True)
            header = next(reader, None)
            if not header:
                raise ValueError(f"Empty CSV: {source}")
            validate_schema(header)
            for number, row in enumerate(reader, 1):
                if len(row) != len(header):
                    raise ValueError(f"Wrong field count at record {number}")
            stream.seek(0)
            raw = pd.read_csv(stream, dtype="string", na_filter=False, engine="python")
    except (csv.Error, UnicodeError, pd.errors.ParserError) as exc:
        raise ValueError(f"Cannot parse CSV {source}: {exc}") from exc
    except OSError as exc:
        raise OSError(f"Cannot read CSV {source}: {exc}") from exc
    if raw.empty:
        raise ValueError(f"CSV has no data records: {source}")
    raw.index = pd.RangeIndex(1, len(raw) + 1, name="source_row")
    return raw


def _normalize(raw: pd.DataFrame) -> pd.DataFrame:
    """Trim required fields and preserve literal tokens such as NA for validation."""
    fields = raw.rename(columns=_column_name)[list(COLUMNS)].astype("string")
    return fields.apply(lambda column: column.str.strip()).replace("", pd.NA)


def _integer(value: str) -> int | None:
    """Accept exact signed 64-bit integers without rounding fractional counts."""
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if (number.is_finite() and -(2**63) <= number < 2**63
            and number == number.to_integral_value() and "_" not in value):
        return int(number)
    return None


def clean_data(fields: pd.DataFrame) -> pd.DataFrame:
    """Convert normalized fields to nullable types without mutating the input."""
    data = fields.copy()
    for name in ("machine_id", "product_id"):
        data[name] = fields[name].str.upper()
    data["production_status"] = fields["production_status"].str.capitalize()
    times = fields["timestamp"]
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}"
    data["timestamp"] = pd.to_datetime(
        times.where(times.str.fullmatch(pattern)),
        format="%Y-%m-%d %H:%M:%S", errors="coerce",
    )
    for name in ("cycle_time", "temperature"):
        values = pd.to_numeric(fields[name], errors="coerce").astype("Float64")
        data[name] = values.mask(values.abs().eq(float("inf")))
    data["defect_count"] = pd.array(
        [None if pd.isna(value) else _integer(value) for value in fields["defect_count"]],
        dtype="Int64",
    )
    return data


def _outside_fences(values: pd.Series, multiplier: float = 1.5) -> pd.Series:
    """Use batch IQR fences for review only, skipping undefined or zero spreads."""
    lower, upper = values.quantile([0.25, 0.75])
    if pd.isna(lower) or upper <= lower:
        return pd.Series(False, index=values.index)
    margin = multiplier * (upper - lower)
    return ~values.between(lower - margin, upper + margin)


def _row_numbers(checks: dict[str, pd.Series]) -> Issues:
    """Keep source row numbers for each triggered rule."""
    return {
        code: mask.index[mask.fillna(False)].tolist()
        for code, mask in checks.items() if mask.any()
    }


def validate_records(
    fields: pd.DataFrame, data: pd.DataFrame, duplicates: pd.Series
) -> tuple[Issues, Issues]:
    """Distinguish missing input, failed conversions and review-only conditions."""
    status = data["production_status"]
    downtime = status.eq("Downtime")
    attempt = status.isin(["Completed", "Rejected"])
    cycle = data["cycle_time"]
    errors = {
        f"missing_{name}": fields[name].isna()
        for name in ("timestamp", "machine_id", "product_id", "production_status", "defect_count")
    }
    for name in ("timestamp", "cycle_time", "temperature", "defect_count"):
        errors[f"invalid_{name}"] = fields[name].notna() & data[name].isna()
    for name, pattern in (("machine_id", r"MC-[0-9]{3}"), ("product_id", r"PRD-[0-9]{3}")):
        errors[f"invalid_{name}"] = ~data[name].str.fullmatch(pattern)
    errors.update(
        unknown_status=status.notna() & ~status.isin(STATUSES),
        missing_attempt_cycle=attempt & fields["cycle_time"].isna(),
        negative_cycle_time=cycle.lt(0),
        negative_defect_count=data["defect_count"].lt(0),
    )
    warnings = {
        "duplicate": duplicates,
        "missing_temperature": fields["temperature"].isna(),
        "missing_downtime_cycle": downtime & fields["cycle_time"].isna(),
        "zero_attempt_cycle": attempt & cycle.eq(0),
        "positive_downtime_cycle": downtime & cycle.gt(0),
        "unusual_cycle_time": cycle.gt(0) & _outside_fences(cycle),
        "unusual_temperature": _outside_fences(data["temperature"]),
    }
    return _row_numbers(errors), _row_numbers(warnings)


def generate_quality_report(
    fields: pd.DataFrame, errors: Issues, warnings: Issues
) -> dict[str, object]:
    """Count distinct records by severity while retaining all rule matches."""
    invalid = {row for rows in errors.values() for row in rows}
    review = {row for rows in warnings.values() for row in rows} - invalid
    return {
        "original_records": len(fields),
        "valid_records": len(fields) - len(invalid),
        "invalid_records": len(invalid),
        "warning_only_records": len(review),
        "clean_records": len(fields) - len(invalid) - len(review),
        "duplicate_records": len(warnings.get("duplicate", [])),
        "missing_by_column": fields.isna().sum().to_dict(),
        "transformations": [
            "Normalize headers to snake_case and select required columns",
            "Trim whitespace and mark blank fields as missing",
            "Uppercase identifiers and normalize status capitalization",
            "Parse timestamps, continuous measurements and integer counts",
        ],
        "errors": errors,
        "warnings": warnings,
    }


def process_data(path: str | Path = DEFAULT_CSV) -> tuple[pd.DataFrame, dict[str, object]]:
    """Return typed records and a JSON-compatible audit report without filtering."""
    raw = load_csv(path)
    duplicates = raw.duplicated(keep="first")
    fields = _normalize(raw)
    data = clean_data(fields)
    errors, warnings = validate_records(fields, data, duplicates)
    report = generate_quality_report(fields, errors, warnings)
    data["is_duplicate"] = duplicates
    data["is_valid"] = ~data.index.isin([row for rows in errors.values() for row in rows])
    LOGGER.info("Processed %d records from %s, %d invalid", len(raw), path, report["invalid_records"])
    # Freeze the outer temperature fences at batch scope, before any filtering.
    # Keep critical validation separate because it determines model eligibility.
    data["has_data_error"] = (
        ~data["is_valid"] | fields.isna().any(axis=1)
        | _outside_fences(data["temperature"], multiplier=3.0)
    ).fillna(False)
    report["data_error_rows"] = data.index[data["has_data_error"]].tolist()
    return data, report
