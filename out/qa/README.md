# QA README: GEPALDMP depth and stratigraphy flags (run 2, age_map-driven)

Flags only. Nothing in the parsed data is edited or corrected. DATA_ flags may be recording errors. GEO_ flags are geological observations for a geologist to read, never errors. AMBIG_ flags are cases where the record could be either.

## Files
- `depth_qa.py`: the whole check (thresholds at the top of the script).
- `flags/<CODE>.csv`: one file per code. Columns: api12, report_id, code, md_a, md_b, value_a, value_b, note. GEO_ files (except GEO_SALT_OR_STRUCTURE_CONTEXT) add `corroborated_by`, listing structure markers within 500 ft of the flagged depths.
- `summary.csv`: counts per code and scope, PASS/FAIL against the key where a key exists, and old-vs-new columns against the previous run.
- `summary_fallback_run.csv`: copy of the previous run's summary, kept for comparison only.
- `geo_observations.csv`: one line per report with any GEO_ flag. This is the first list for a geologist.

`stage_order_used.csv` from run 1 is obsolete and has been deleted. Order checks now use `out/age/age_map.csv`.

## Rerun
From the repo root:
```
out/parsed/venv/bin/python -I out/qa/depth_qa.py
```
The script needs `out/parsed/header.parquet`, `out/parsed/paleo.parquet`, `out/ref/explorer_stats.json`, `out/age/age_map.csv` and `out/age/ambiguous.csv`. It reads `out/qa/summary_fallback_run.csv` only to fill the old-count columns.

## Thresholds (top of depth_qa.py)
| name | value | used for |
|---|---|---|
| HIATUS_AGE_MA | 5.0 | GEO_HIATUS_*: difference in ics_base_ma between two non-overlapping dated picks |
| HIATUS_SKIP_STAGES | 3 | GEO_HIATUS_*: formal stages lying wholly in the gap between two picks |
| REVERSAL_MIN_RANK_GAP | 2 | GEO_AGE_REVERSAL: stage-vs-stage pairs must be at least this many stage ranks apart |
| MIXED_MIN_REVERSALS | 3 | GEO_MIXED_SECTION (or reversal plus repeat) |
| ECOZONE_JUMP_MIN | 3 | GEO_ECOZONE_JUMP |
| CORROB_FT | 500 | corroborated_by and markers_nearby |
| SAMPLE_SPACING_FT | 30 | AMBIG_SAMPLE_BOUNDARY_ODD (assumed, the data has no spacing field) |
| ZERO_SAMPLE | (0, 0) | HIGH and LOW SAMPLE both zero, routed to AMBIG_ZERO_SAMPLE_RANGE |

## How the age checks work
- Only `age_map.csv` rows with kind == stage_pick and non-blank ics_base_ma and ics_top_ma take part. Epoch/series-only picks (for example "Middle Eocene") take part with their own span. Lithostratigraphic units, markers, lithology, boundaries and the placeholder do not. Five dated-looking rows have blank ages and are excluded.
- Stage ranks come from the age_map stage spans, oldest first. Stage spans are taken as given; they were not checked against the ICS chart.
- Pairs are tested on their age intervals, in file (depth) order, for consecutive dated picks only.
  - Overlapping intervals: no order or gap test. A broad epoch pick therefore never triggers a reversal or hiatus against a stage that falls inside it.
  - Normal order: the shallower pick is younger than or touching the deeper pick.
  - Reversed: the shallower pick is older than or touching the deeper pick. It is flagged as GEO_AGE_REVERSAL only when both picks are formal stages at least 2 ranks apart, or when an epoch pick is involved and the ranges do not touch.
- GEO_HIATUS_*: non-overlapping pairs with |ics_base difference| > 5 Ma, or 3 or more formal stages lying wholly in the gap. The gap is "sampled" when a `sample gap` / `poor sample interval` marker lies between the two picks.
- GEO_REPEATED_SECTION: A, B, A in consecutive dated picks, with A-B and B-A both non-overlapping. Identity is the stage name, or the epoch/series label for epoch picks.
- GEO_MIXED_SECTION: 3 or more reversals in a report, or at least one reversal together with at least one repeat.
- GEO_SALT_OR_STRUCTURE_CONTEXT: one row per structure marker (exact string or with qualifier) with its MD.
- GEO_ECOZONE_JUMP: digits are not interpreted; the jump is only the numeric change.

## Ambiguous rule (AMBIG_AGE_ORDER_UNCERTAIN)
Any hiatus, reversal or repeat that involves a pick whose string is in `out/age/ambiguous.csv` or whose age_map confidence is low becomes AMBIG_AGE_ORDER_UNCERTAIN. So does one where every pick involved is POS (possible) or IN (in-place uncertain). The note starts with "would-be GEO_..." so the original type can be recovered. These strings are never sent to GEO_ files.

## Sample checks
- DATA_PICK_OUTSIDE_SAMPLED is now limited to reports where HIGH and LOW SAMPLE are not both zero.
- Reports where HIGH and LOW SAMPLE are both zero (3,872) are written to AMBIG_ZERO_SAMPLE_RANGE instead. That is a likely no-sample convention. Every pick in those reports falls outside a zero range, so these rows are not evidence of error.
- DATA_BAD_DATE_OR_DEPTH is unchanged. It still fires on the zero HIGH/LOW values, as before.
- AMBIG_SAMPLE_BOUNDARY_ODD is unchanged. It still applies to reports with a non-zero HIGH or LOW SAMPLE.

## Assumptions
- Depths are feet. The layout does not say so.
- Keys are text: API12 and PALEO REPORT ID. Dates are MMDDYYYY, converted before comparison.
- A report is API12 + report_id. Every paleo report has a header row (0 skipped).
- Blank public release dates are not flagged (0 in this dump).
- File order equals depth order for picks (DATA_MD_NOT_ASCENDING is 0).

## Key comparison (run 2)
| code | flagged | key | status |
|---|---|---|---|
| DATA_LOW_BELOW_TD | 420 | 420 | PASS |
| DATA_HIGH_BELOW_LOW | 4 | 4 | PASS |
| DATA_REPORT_COUNT_MISMATCH | 105 | 105 | PASS |
| DATA_RELEASE_BEFORE_WRITTEN | 822 | 822 | PASS |

The other codes have no key and show NO-KEY.

## Observations to check
- The age_map stage spans for some Cretaceous and Jurassic stages (for example Barremian 125.77-121.4, Berriasian 143.1-137.05) differ from the ICS chart values I recall. This was not verified, and no value was changed. Worth a check against the chart before the GEO_ counts are read as stratigraphy.
