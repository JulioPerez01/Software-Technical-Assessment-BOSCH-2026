"""Exercise CSV ingestion, field validation and the quality report."""

import csv
import json
from pathlib import Path

import pandas as pd
import pytest

from src.processing import DEFAULT_CSV, load_csv, process_data

HEADER = "Timestamp,Machine ID,Product ID,Cycle Time,Production Status,Defect Count,Temperature"
EVENT = ["2026-11-02 06:00:00", "MC-001", "PRD-001", "47.72", "Completed", "0", "42.16"]


@pytest.fixture
def write_csv(tmp_path):
    """Write test-only events to a temporary UTF-8 CSV."""
    def write(*events, header=HEADER):
        path = tmp_path / "events.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header.split(","))
            writer.writerows(events)
        return path

    return write


@pytest.mark.parametrize("field", range(len(EVENT)))
def test_each_blank_counts_once_even_during_downtime(write_csv, field):
    row = EVENT.copy()
    row[3:5] = ["0", "Downtime"]
    row[field] = " "
    data, quality = process_data(write_csv(row, ["bad", "", "bad", "-2", "", "-1", ""]))
    assert data.has_data_error.tolist() == [True, True]
    assert quality["data_error_rows"] == [1, 2]


def test_temperature_outer_fences_and_warning_only_values(write_csv):
    # Q1 = 40, Q3 = 50. Inclusive outer limits are 10 and 80.
    values = [9, 10, 20, 40, 41, 42, 43, 44, 45, 50, 70, 80, 81]
    data, report = process_data(write_csv(*[EVENT[:-1] + [t] for t in values]))
    assert report["data_error_rows"] == [1, 13]
    assert data.is_valid.all()
    assert report["warnings"]["unusual_temperature"] == [1, 2, 3, 11, 12, 13]


def test_normalization_and_types(write_csv, monkeypatch):
    event = [" 2026-11-02 06:00:00 ", " mc-001 ", "prd-001", " 47.72 ", " REJECTED ", "1", "42"]
    path = write_csv(event, header=HEADER.replace("Machine ID", " MACHINE   id "))
    monkeypatch.chdir(path.parent)
    data, report = process_data(Path(path.name))
    assert data.loc[1, "machine_id"] == "MC-001"
    assert data.loc[1, "product_id"] == "PRD-001"
    assert data.loc[1, "production_status"] == "Rejected"
    assert data.loc[1, "timestamp"] == pd.Timestamp(EVENT[0])
    assert data.loc[1, "cycle_time"] == 47.72
    assert str(data.defect_count.dtype) == "Int64"
    assert report["clean_records"] == 1
    assert not report["errors"] and not report["warnings"]


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_csv(tmp_path / "absent.csv")


@pytest.mark.parametrize("content,match", [
    ("", "Empty"),
    (HEADER, "no data"),
    ("Timestamp,Machine ID", "Missing required"),
    (HEADER + ",machine_id", "duplicate"),
    (HEADER + "\nshort,row", "field count"),
    (HEADER + "\n" + ",".join(EVENT) + ",extra", "field count"),
    (HEADER + '\n"unclosed', "Cannot parse"),
])
def test_structural_errors(tmp_path, content, match):
    path = tmp_path / "broken.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=match):
        process_data(path)


def test_invalid_encoding(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_bytes(b"\xff\xff")
    with pytest.raises(ValueError, match="Cannot parse"):
        process_data(path)


@pytest.mark.parametrize("column,value,code", [
    (0, "2026-02-30 06:00:00", "invalid_timestamp"),
    (0, "2026-1-01 06:00:00", "invalid_timestamp"),
    (1, "MC-12", "invalid_machine_id"),
    (2, "OTHER", "invalid_product_id"),
    (3, "-5", "negative_cycle_time"),
    (3, "NA", "invalid_cycle_time"),
    (3, "inf", "invalid_cycle_time"),
    (4, "unknown", "unknown_status"),
    (5, "-1", "negative_defect_count"),
    (5, "1.5", "invalid_defect_count"),
    (5, "NaN", "invalid_defect_count"),
    (6, "hot", "invalid_temperature"),
    (6, "-inf", "invalid_temperature"),
])
def test_invalid_field_is_not_a_blank(write_csv, column, value, code):
    event = EVENT.copy()
    event[column] = value
    data, report = process_data(write_csv(event))
    assert report["errors"] == {code: [1]}
    assert not any(report["missing_by_column"].values())
    assert not data.loc[1, "is_valid"]


def test_defects_are_distinct_from_quality_errors(write_csv):
    events = [EVENT[:5] + [count, EVENT[6]] for count in ("1", "-1")]
    data, report = process_data(write_csv(*events))
    assert data.defect_count.tolist() == [1, -1]
    assert data.is_valid.tolist() == [True, False]
    assert report["errors"] == {"negative_defect_count": [2]}


def test_missing_fields_and_overlapping_rules(write_csv):
    data, report = process_data(write_csv([" "] * 7, EVENT))
    assert set(report["missing_by_column"].values()) == {1}
    assert report["invalid_records"] == 1
    assert report["warning_only_records"] == 0
    assert report["warnings"]["missing_temperature"] == [1]
    assert data.is_valid.tolist() == [False, True]


def test_cycle_validation_depends_on_status(write_csv):
    events = []
    for status, cycle in [("Downtime", "0"), ("Downtime", ""), ("Downtime", "12"),
                          ("Completed", "0"), ("Rejected", "")]:
        event = EVENT.copy()
        event[3:5] = [cycle, status]
        events.append(event)
    data, report = process_data(write_csv(*events))
    assert report["errors"] == {"missing_attempt_cycle": [5]}
    assert report["warnings"]["missing_downtime_cycle"] == [2]
    assert report["warnings"]["positive_downtime_cycle"] == [3]
    assert report["warnings"]["zero_attempt_cycle"] == [4]
    assert data.is_valid.tolist() == [True, True, True, True, False]


def test_exact_duplicates_and_failed_conversions(write_csv):
    first = ["bad", *EVENT[1:]]
    second = ["invalid", *EVENT[1:]]
    data, report = process_data(write_csv(first, second, first, EVENT, EVENT))
    assert data.index.tolist() == [1, 2, 3, 4, 5]
    assert data.is_duplicate.tolist() == [False, False, True, False, True]
    assert report["duplicate_records"] == 2
    assert report["original_records"] == len(data) == 5
    assert report["invalid_records"] == 3
    assert report["warning_only_records"] == 1


def test_original_sample_matches_exploratory_analysis():
    before = DEFAULT_CSV.read_bytes()
    data, report = process_data()
    assert DEFAULT_CSV.read_bytes() == before
    assert json.loads(json.dumps(report, allow_nan=False)) == report
    assert data.index.name == "source_row"
    assert len(data) == report["original_records"] == 2500
    assert report["valid_records"] == data.is_valid.sum() == 2489
    assert report["invalid_records"] == 11
    assert report["warning_only_records"] == 13
    assert report["clean_records"] == 2476
    assert sum(report["missing_by_column"].values()) == 9
    assert report["warnings"]["duplicate"] == [2401]
    assert report["errors"]["invalid_timestamp"] == [421, 1721]
    assert 667 in report["warnings"]["unusual_temperature"]
    assert data.loc[667, "is_valid"] and data.loc[667, "temperature"] == 145
