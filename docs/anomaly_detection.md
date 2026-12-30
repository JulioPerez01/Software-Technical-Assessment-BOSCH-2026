# Manufacturing anomaly detection

## Problem Description

Identify unusual combinations of cycle time and temperature for operator
review. Production errors are rows with `Defect Count > 0`. Data quality
issues describe unreliable or incomplete input. Statistical anomalies are
eligible observations isolated by the model. These categories can overlap.
An alert alone cannot establish a failure or its cause.

## Algorithm Selection

Isolation Forest can explore numeric measurements without labeled breakdowns.
It models combinations of readings without specifying a physical limit or a
target alert rate. This makes it useful for prioritizing investigation when
failure labels and sensor tolerances are unavailable.

We compared one pooled forest and separate forests using the same 2,371
eligible rows, two features and seed. The pooled forest flagged 114 of 289
events on MC-001 (39.45%) and 106 of 300 on MC-008 (35.33%), versus 31 of 297
on MC-005 (10.44%). Median cycle time spans 51.83 on MC-001 to 68.925 on
MC-008. Median temperature spans 38.36 to 51.37. The pooled model can isolate
machines at the edges of this range for ordinary operating conditions.
We selected separate forests to evaluate each event against its own machine.
The comparison is descriptive and cannot establish which flags are correct.

## Isolation Forest Explanation

Each tree repeatedly selects a feature and a random split. Observations that
require relatively few splits to isolate tend to be unusual. The forest
combines isolation depths across trees. Scikit-learn's `decision_function`
returns a signed margin relative to the decision threshold. A negative score
corresponds to prediction −1. A nonnegative score corresponds to prediction 1.
More negative values indicate stronger isolation within that model. Scores
are neither failure probabilities nor calibrated across machines.

## Feature Selection

| Field | Use and evidence |
|---|---|
| Cycle Time, Temperature | Continuous inputs in their original units. Random tree splits do not require standardization. |
| Defect Count | Retain on flagged events for interpretation. The eligible mean is 0.0304 for Completed and 1.8922 for Rejected. Using this sparse outcome could make the detector primarily identify known defects. |
| Machine ID | Partition training and scoring by machine. The identifier has no numeric ordering. |
| Product ID | Context only. Across five products, eligible cycle medians range from 59.89 to 61.12 and temperature medians from 44.385 to 45.25. Small pooled differences do not rule out interactions within a machine. Further splitting would reduce sample sizes. |
| Production Status | Separate downtime. Eligible Completed and Rejected medians are 60.78 and 59.27 for cycles, 44.975 and 44.09 for temperature. Both represent production attempts. |
| Timestamp | Retain in the source for investigation. The short window gives limited evidence of seasonality. Using raw time could isolate the beginning and end of the file. |

## Data Preparation

The batch reuses the typed DataFrame and its one-based source row index.
No values are imputed or clipped. The following rules apply in order and
assign each excluded row its first applicable reason.

| Reason | Sample rows | Rule |
|---|---:|---|
| quality_error | 11 | Exclude critical validation failures, including negative defect counts, and missing machine IDs. |
| duplicate | 1 | Keep the first observation and exclude later exact copies from fitting and scoring only. |
| non_production | 115 | Exclude downtime. Its 114 zeros and one missing cycle are unsuitable for this production baseline. |
| missing_or_invalid_measurement | 2 | Require finite values in both features and positive cycle duration. The remaining two exclusions are missing temperatures. |
| insufficient_history | 0 | Exclude entire machines with fewer than 256 eligible rows. |

Statistical warnings alone do not invalidate a reading. Both values of 145
remain available for review. Excluded rows have no score or normal label.
The five production metrics retain their separate field eligibility rules.

## Model Configuration

| Parameter | Value | Rationale |
|---|---|---|
| n_estimators | 100 | Initial ensemble size balancing random split variation and batch cost. |
| max_samples | 256 | Fixed observations per tree across machines. The same minimum ensures every fitted machine supports that sample size. |
| contamination | auto | Use the estimator's automatic decision threshold without imposing a quota. |
| random_state | 42 | Reproduce splits for the same input order and software environment. |

The 256-row minimum is an engineering choice, not a statistical guarantee.
All eight machines have 289–304 eligible observations. Small batches may
have no eligible machines. Fitting happens once per eligible machine on each
batch run. No serialized model is required by the HTTP service.

## Detection Results

Run `python -m src.main` to refresh `output/results.json`. The supplied CSV
with scikit-learn 1.10.0 produced 2,371 evaluations, 129 exclusions, 1,938
normal predictions and 433 statistical flags. The rate is
`100 × 433 / 2371 = 18.26233656684943%`. It is null when no rows are scored.
Of the 433 flags, 44 have positive defect counts.

| Machine | Evaluated | Flagged | Normal |
|---|---:|---:|---:|
| MC-001 | 289 | 41 | 248 |
| MC-002 | 300 | 77 | 223 |
| MC-003 | 292 | 37 | 255 |
| MC-004 | 292 | 52 | 240 |
| MC-005 | 297 | 49 | 248 |
| MC-006 | 297 | 57 | 240 |
| MC-007 | 304 | 66 | 238 |
| MC-008 | 300 | 54 | 246 |

Example flags from the original file, with display scores rounded to six decimals:

| Source row | Machine | Cycle | Temperature | Defects | Status | Score |
|---|---|---:|---:|---:|---|---:|
| 1889 | MC-001 | 59.26 | 145.0 | 1 | Completed | −0.344385 |
| 667 | MC-003 | 49.08 | 145.0 | 0 | Completed | −0.336840 |
| 864 | MC-008 | 57.18 | 60.54 | 0 | Completed | −0.212770 |

Use `GET /api/v1/anomalies` or the `anomaly_detection` field of
`GET /api/v1/results`. Plot `cycle_time` against `temperature` for the two
series `normal_points` and `anomalies`. Each point includes its machine,
source row and signed score. Only flags include defect count and status.
`excluded_by_reason` maps reasons to original row numbers for reconciliation.

## Validation Strategy

Run `python -m pytest -q`. Tests exercise feature isolation, missing and
nonfinite readings, minimum history, known extreme synthetic observations,
label and score agreement, reproducibility, JSON serialization and the API.
API tests prevent fitting during requests and check older batch reports.
Two runs on the source file produced identical JSON bytes. Metrics, quality
and coverage matched the previous report.

## Assumptions and Limitations

Training and scoring use the same CSV. This is retrospective exploration,
not validation of future performance. No verified labels support accuracy,
precision or recall estimates. The alert rate may create a high review load.
The short sample cannot establish long-term drift. A machine-wide shift
could become part of its own baseline. Review flagged and unflagged events
against sensor logs and operator findings, then evaluate a later time window
against a frozen baseline before using alerts operationally.
