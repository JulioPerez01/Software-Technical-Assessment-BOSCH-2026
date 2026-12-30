# Phase 3 | CSV processing and validation

## Interface

From the repository root with Pandas installed, call the function directly.

```python
from src.processing import process_data

data, report = process_data()  # Defaults to the repository sample
invalid = data.loc[~data["is_valid"]]
duplicates = data.loc[data["is_duplicate"]]
```

An optional string or Path selects another file. Relative paths resolve from
the working directory. The function returns a DataFrame and a JSON-compatible
dictionary without writing files. The [README](../README.md) shows how to
save the report under the ignored output directory.

## File and record handling

1. Read a comma-delimited UTF-8 file with an optional BOM. Check headers and
   record width with the CSV parser before Pandas can pad short rows or infer
   an index. This requires two passes over the file. Missing files raise
   FileNotFoundError. Other I/O failures raise OSError. Empty or header-only
   files, invalid UTF-8, malformed CSV, incorrect widths, blank or duplicate
   headers and missing required columns raise ValueError. A structural failure
   stops the batch to avoid silently shifting or dropping records.
2. Load fields as strings. Assign the one-based logical record number to the
   source_row index, excluding the header. Compare all original decoded fields
   for exact duplicates before normalization. Flag only subsequent copies.
   Extra columns participate in duplicate checks but are omitted from the typed output.
3. Lowercase headers and replace whitespace runs with underscores. Trim values.
   Count empty or whitespace-only fields as missing before conversion. Literal
   tokens such as NA remain distinguishable from blanks. Normalize identifier
   case to uppercase and status labels to initial uppercase.
4. Retain every record in input order. Failed conversions become missing typed
   values with a separate error code. Negative numbers remain visible.
   Use source_row to recover the original text from the unchanged input.

## Validation rules

| Required input | Output field | Rules |
|---|---|---|
| Timestamp | timestamp | Require a valid calendar timestamp in YYYY-MM-DD HH:MM:SS format. No timezone is inferred. |
| Machine ID | machine_id | Require MC- followed by three ASCII digits. |
| Product ID | product_id | Require PRD- followed by three ASCII digits. |
| Production Status | production_status | Require Completed, Rejected or Downtime after normalization. |
| Cycle Time | cycle_time | Use nullable Float64. Reject nonnumeric, nonfinite and negative values. Missing duration is critical for Completed or Rejected and a warning during Downtime. Accept zero during Downtime. Warn on zero during attempts and positive values during Downtime. |
| Defect Count | defect_count | Require a nonnegative integer representable as Int64. Preserve negative integers, including −1, as provisional quality errors. |
| Temperature | temperature | Use nullable Float64. Flag missing readings for review. Nonnumeric and nonfinite readings are critical. No physical bounds are assumed. |

An unknown status is critical. Status-dependent checks wait for a recognized
status. There is no equipment or product catalog for checking membership.
Timestamp gaps remain a dataset-level investigation until a cadence is agreed.

## Interpreting the report

The errors and warnings dictionaries map triggered rule names to source rows.
Multiple rules may identify the same row. The report counts each row once
in the most severe group. The original count includes all rows before cleaning.

| Sample result | Records | Interpretation |
|---|---:|---|
| original_records | 2,500 | All input rows |
| invalid_records | 11 | At least one critical error |
| valid_records | 2,489 | No critical error, including warnings |
| warning_only_records | 13 | Warnings without critical errors |
| clean_records | 2,476 | No issues, equivalent to the EDA valid group |
| duplicate_records | 1 | Later exact copies, already included in the totals |

The is_valid flag describes overall data quality. Check the specific fields
needed by each downstream task. A missing temperature can prevent model
scoring without affecting a defect count. No imputation or filtering occurs.

**Production errors.** The confirmed criterion for future analytics is
`Defect Count > 0`, including Completed events. Rejection alone is not a data
quality error. Phase 3 does not calculate a production error rate.

**Potential anomalies.** Recompute the exploratory 1.5 × IQR fences per
batch using available finite values, including downtime zeros and negative
cycles as in the [exploratory analysis](data_analysis.md). Warn only on
positive cycle outliers and temperature outliers. Skip undefined or zero
IQR. These global thresholds can reflect differences between machines and
are unstable in small batches. They are review aids, not physical limits
or model predictions. No readings are clipped.
