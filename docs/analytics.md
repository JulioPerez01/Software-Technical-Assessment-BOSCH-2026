# Phase 4 | Manufacturing analytics

Run `python -m src.main` from the project root. Use `--input` and `--output`
to override the default CSV and JSON paths. The command prints results and
the output location. A failed batch reports the error on stderr and returns
a nonzero exit code.

## Calculation rules

The pipeline calls `process_data` once. Analytics uses the complete typed
batch and checks its length against the quality report. A critical error in
one field does not invalidate unrelated measurements. Duplicate events remain
in all applicable calculations, including row 2401 in the sample.

| Property | Definition | Sample |
|---|---|---|
| total_records | Read original_records from the processing report, excluding the header | 2,500 |
| average_cycle_time | Sum of available nonnegative durations divided by their count | 57.87349238171611 |
| total_defects | Sum of known nonnegative integer defect counts | 383 |
| production_count_by_machine | Count input events by normalized machine ID | 2,498 assigned and 2 unassigned |
| error_percentage | 100 × number of rows with Defect Count > 0 divided by total_records | 9.36% |

The cycle mean includes 114 downtime zeros. Four missing and two negative
durations are excluded, leaving 2,494 observations. This is an all-event
mean in the original unspecified unit. No intermediate rounding is applied.

Machine counts include all statuses. MC-001 through MC-008 have 312, 313,
313, 313, 310, 312, 312 and 313 events respectively. Missing or malformed
IDs share the reserved `unassigned` bucket. No quantity field confirms
whether an event represents one physical unit.

**Approved business assumption.** A production error is defined by
`Defect Count > 0`. Each positive row contributes once regardless of its
status or number of defects. The sample has 234 such rows, including 67
completed events. Rejection, downtime and validation flags alone do not
determine this metric.

The two −1 entries remain provisional quality errors. Their counts are
unknown. They are excluded from the defect sum and cannot contribute known
positive events, but both remain in the required percentage denominator.
The reported total and percentage are therefore lower bounds assuming
nonnegative true counts. If no counts are usable, both measures are null.
An unavailable cycle mean is also null. The analytics functions handle a
zero denominator, while ingestion rejects empty and header-only files.

## Report and verification

- `metrics` holds the five results. Machine identifiers remain data keys.
- `data_quality` carries the original processing report unchanged.
- `metric_coverage` lists cycle observations used, unknown defect records
  and confirmed positive rows. A future anomaly section can be added alongside it.

The pipeline serializes strict JSON before replacing the destination via a
temporary file in the same directory. The output directory is ignored by Git.
Run `python -m pytest -q` to check small known batches, missing and negative
fields, one and multiple machines, duplicate retention, empty input behavior,
CLI failures and repeatable output. The sample integration test independently
reads the CSV with the standard library and uses decimal arithmetic to check
the cycle mean.
