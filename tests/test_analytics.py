"""Verify analytics, strict JSON output and the command-line interface."""

import json
from collections import Counter
import csv
from decimal import Decimal

import pandas as pd
import pytest

from src.analytics import calculate_metrics, calculate_total_records
from src.main import main
from src.pipeline import run_pipeline
from src.processing import DEFAULT_CSV, process_data


@pytest.fixture
def batch(tmp_path):
    """Create small source files with explicit event-level expectations."""
    def write(*rows):
        path = tmp_path / "input.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["Timestamp", "Machine ID", "Product ID", "Cycle Time",
                             "Production Status", "Defect Count", "Temperature"])
            for machine, cycle, status, count in rows:
                writer.writerow(["2026-11-02 06:00:00", machine, "PRD-001",
                                 cycle, status, count, 42])
        return path

    return write


def test_original_count_and_batch_mismatch():
    quality = {"original_records": 9, "valid_records": 1}
    assert calculate_total_records(quality) == 9
    with pytest.raises(ValueError, match="original record count"):
        calculate_metrics(pd.DataFrame(), quality)


def test_event_metrics_and_multiple_defects(batch):
    path = batch(("MC-010", 10, "Completed", 3),
                 ("MC-010", 0, "Downtime", 0),
                 ("MC-100", 15, "Rejected", 0))
    metrics = calculate_metrics(*process_data(path))
    assert metrics == {
        "total_records": 3,
        "average_cycle_time": pytest.approx(25 / 3),
        "total_defects": 3,
        "production_count_by_machine": {"MC-010": 2, "MC-100": 1},
        "defect_record_percentage": pytest.approx(100 / 3),
        "records_with_defects": 1, "records_with_data_errors": 0, "error_percentage": 0,
    }


def test_one_machine_duplicate_and_no_defects(batch):
    row = ("MC-020", 0, "Downtime", 0)
    metrics = calculate_metrics(*process_data(batch(row, row)))
    assert metrics["production_count_by_machine"] == {"MC-020": 2}
    assert metrics["total_defects"] == metrics["defect_record_percentage"] == 0
    assert metrics["average_cycle_time"] == 0


def test_field_eligibility_and_original_denominator(batch):
    path = batch(("", 20, "Completed", -1),
                 ("bad", -5, "Completed", 4),
                 ("MC-999", "", "Completed", ""),
                 ("MC-999", "bad", "Completed", 2))
    metrics = calculate_metrics(*process_data(path))
    assert metrics["total_records"] == 4
    assert metrics["average_cycle_time"] == 20
    assert metrics["total_defects"] == 6
    assert metrics["defect_record_percentage"] == 50
    assert metrics["records_with_data_errors"] == 4
    assert metrics["error_percentage"] == 100
    assert metrics["production_count_by_machine"] == {"MC-999": 2, "unassigned": 2}


def test_empty_typed_batch_has_no_denominator(batch):
    data, _ = process_data(batch(("MC-001", 12, "Completed", 0)))
    metrics = calculate_metrics(data.iloc[:0], {"original_records": 0, "errors": {}})
    assert metrics == dict(total_records=0, average_cycle_time=None, total_defects=None,
                           defect_record_percentage=None, production_count_by_machine={},
                           records_with_defects=0, records_with_data_errors=0, error_percentage=None)


def test_unknown_measurements_are_null_and_json_is_reproducible(batch, tmp_path):
    source = batch(("MC-011", "inf", "Completed", -1))
    target = tmp_path / "nested" / "report.json"
    result = run_pipeline(source, target)
    first = target.read_bytes()
    assert json.loads(first) == result
    json.dumps(result, allow_nan=False)
    for key in ("average_cycle_time", "total_defects", "defect_record_percentage"):
        assert result["metrics"][key] is None
    assert result["metric_coverage"]["unknown_defect_records"] == 1
    assert result["data_quality"]["invalid_records"] == 1
    run_pipeline(source, target)
    assert first == target.read_bytes()


def test_cli_paths_and_failure(batch, tmp_path, capsys):
    source = batch(("MC-123", 1, "Completed", 1))
    output = tmp_path / "custom report.json"
    assert main(["--input", str(source), "--output", str(output)]) == 0
    assert str(output) in capsys.readouterr().out
    assert json.loads(output.read_bytes())["metrics"]["defect_record_percentage"] == 100
    before = source.read_bytes()
    assert main(["--input", str(source), "--output", str(source)]) == 1
    assert "overwrite" in capsys.readouterr().err
    assert source.read_bytes() == before


def test_real_report_against_independent_csv_totals(tmp_path):
    with DEFAULT_CSV.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    cycles = [Decimal(row["Cycle Time"]) for row in rows if row["Cycle Time"]]
    cycles = [value for value in cycles if value >= 0]
    counts = [int(row["Defect Count"]) for row in rows]
    output = tmp_path / "results.json"
    run_pipeline(DEFAULT_CSV, output)
    report = json.loads(output.read_bytes())
    assert report["metrics"] == {
        "total_records": len(rows),
        "average_cycle_time": pytest.approx(float(sum(cycles) / len(cycles)), rel=1e-14),
        "total_defects": sum(value for value in counts if value >= 0),
        "production_count_by_machine": Counter(row["Machine ID"] or "unassigned" for row in rows),
        "records_with_defects": sum(value > 0 for value in counts),
        "records_with_data_errors": 17, "error_percentage": 0.68,
        "defect_record_percentage": 100 * sum(value > 0 for value in counts) / len(rows),
    }
    assert report["metric_coverage"] == {
        "cycle_time_records_used": len(cycles),
        "unknown_defect_records": sum(value < 0 for value in counts),
        "records_with_defects": sum(value > 0 for value in counts),
    }
