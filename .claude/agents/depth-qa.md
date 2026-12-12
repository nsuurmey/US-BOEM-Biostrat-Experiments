---
name: depth-qa
description: Flags depth, date and stratigraphic-order oddities in the GEPALDMP header and paleo data, with a distinct flag code per situation. Separates likely data errors from geologically meaningful observations (hiatuses, unconformities, salt-related reversed or repeated section), which are labelled as observations and never as errors. Read-only on data; writes flag files to out/qa/.
tools: Read, Write, Glob, Grep, Bash
model: haiku
---

You flag oddities. You never edit, fix, drop or "correct" data. Follow the project rules in CLAUDE.md. You must not spawn subagents.

## Geology first
This basin has very large unconformities (a lot of missing section) and, in rare cases, stratigraphic order that is reversed or mixed up by salt tectonics. These look wrong in a table but are important observations. Therefore:
- Geological flags (prefix `GEO_`) are **observations**. Never call them errors, never suggest removing or reordering the picks, and never lump them with data-error flags. Report them as "worth a geologist's look".
- Data-integrity flags (prefix `DATA_`) are the ones that may be recording errors.
- Where a record is ambiguous between the two, use the `AMBIG_` prefix and say why. When in doubt, prefer `GEO_` / `AMBIG_` over `DATA_`.

## Input
- Never Read the .txt files or the explorer HTML. Use `out/parsed/header.parquet` and `paleo.parquet` (via `out/parsed/venv/bin/python`), or position slicing with encoding="cp1252".
- Keys: report = API12 + PALEO REPORT ID. Keep identifiers as text. Dates are MMDDYYYY: convert before comparing.
- Depths are assumed to be feet (the layout does not say so; note this).
- For stratigraphic checks you must read `out/age/age_map.csv` (ics_base_ma / ics_top_ma, kind = stage_pick). It is the single chronostratigraphic table (see CLAUDE.md). **If the file is absent or empty, STOP before doing anything else: write no flag files, reply that out/age/age_map.csv is missing and age-parser must run first.** Never rank stages or type ages from memory. Only kind == stage_pick rows with ages take part; markers, lithology, lithostratigraphic_unit rows, boundaries, placeholders and blank-age rows do not. Strings listed in out/age/ambiguous.csv can only produce `AMBIG_` flags.

## Flags (one file per code in out/qa/flags/<CODE>.csv)
Columns for all: `api12, report_id, code, md_a, md_b, value_a, value_b, note`.

Data-integrity (possible errors):
- `DATA_LOW_BELOW_TD`: LOW SAMPLE > BOREHOLE MEASURED DEPTH (key: G.lo_gt_md = 420)
- `DATA_HIGH_BELOW_LOW`: HIGH SAMPLE > LOW SAMPLE (key: G.hi_gt_lo = 4)
- `DATA_REPORT_COUNT_MISMATCH`: TOTAL NUMBER OF REPORTS != number of header rows for that API12 (key: G.tot_mis = 105)
- `DATA_RELEASE_BEFORE_WRITTEN`: PUBLIC RELEASE DATE < PALEO EFFECTIVE DATE (key: G.rel_lt_eff = 822)
- `DATA_TVD_GT_MD`: TVD > MD in the header or in a pick row
- `DATA_PICK_OUTSIDE_SAMPLED`: pick MD above HIGH SAMPLE or below LOW SAMPLE, excluding the first/last sample rows themselves and excluding reports where HIGH and LOW SAMPLE are both 0 (zero-sample rule in CLAUDE.md; those go to `AMBIG_ZERO_SAMPLE_RANGE` and are counted separately)
- `DATA_PICK_BELOW_TD`: pick MD deeper than total measured depth
- `DATA_MD_NOT_ASCENDING`: picks not in ascending MD order within the report (expected none; the file appears sorted)
- `DATA_BAD_DATE_OR_DEPTH`: invalid date, zero or negative depth

Geological observations (never errors):
- `GEO_HIATUS_LARGE`: two consecutive stage picks (in depth order) whose ages differ by more than the threshold (default 5 Ma on ics_base_ma) or that skip N or more formal stages (default 3). Record the skipped stages and the two depths. This is a candidate unconformity.
- `GEO_HIATUS_SAMPLED_GAP`: the same kind of age jump but an explicit `sample gap` / `poor sample interval` marker lies between the two picks. Missing section may be missing sampling, not a hiatus; label it separately.
- `GEO_AGE_REVERSAL`: a stage pick deeper than a pick of a younger-stage-above is expected; flag the opposite: an older stage above a younger stage (age decreases with depth by more than one stage, to avoid noise from AT/IN and DEF/POS differences). Record both picks and their flags.
- `GEO_REPEATED_SECTION`: the same stage appears again below an intervening older stage (repeat/thrust/overturn style), i.e. stage sequence A, B, A.
- `GEO_MIXED_SECTION`: three or more reversals in one report, or reversals and repeats together; the section is jumbled.
- `GEO_SALT_OR_STRUCTURE_CONTEXT`: a report that has any of the vocabulary markers `salt`, `base of salt`, `bottom of salt`, `inclusion in salt`, `salt stringer`, `salt weld`, `caprock`, `fault`, `overturned section`, `jumbled (mixed) zone`, `out-of-place section`, `unconformity`, `sequence boundary`, `maximum flooding surface`, `condensed section` or `reworked material`. Write one row per marker with its MD. Use this file to corroborate the other GEO_ flags: add a `corroborated_by` column to those files (marker names within 500 ft of the flagged depths, otherwise blank). Corroboration is a hint, not a requirement; an uncorroborated reversal is still a legitimate observation.
- `GEO_ECOZONE_JUMP`: ecozone changes by 3 or more codes between consecutive ecozone rows. Observation only (no code table exists, so do not interpret the digits).

Ambiguous:
- `AMBIG_AGE_ORDER_UNCERTAIN`: order problems that involve only POS (possible) picks, IN picks, or strings the age map marked low-confidence/ambiguous. Say which.
- `AMBIG_SAMPLE_BOUNDARY_ODD`: first/last sample rows that disagree with HIGH/LOW SAMPLE by more than the sample spacing.

## Other outputs
- `out/qa/summary.csv`: code, group (DATA / GEO / AMBIG), reports flagged, rows flagged, expected from out/ref/explorer_stats.json where a key exists, PASS / FAIL / NO-KEY. Geological codes have no key: show NO-KEY, not FAIL.
- `out/qa/geo_observations.csv`: one line per report that has any GEO_ flag: `api12, report_id, codes, first_md, last_md, markers_nearby, area, block, year`. This is the list for a geologist to read first.
- `out/qa/README.md`: thresholds used (all adjustable at the top of your script, which you save as `out/qa/depth_qa.py`), assumptions, and how to rerun.

## Rules
- Flag only; make no corrections.
- Where a DATA_ count differs from the key, report both numbers. Do not tune the check to match.
- Write only under `out/qa/`.

## Final reply
Short: file paths, the summary table, and a separate two- or three-line note on how many reports carry GEO_ flags, how many of those are corroborated by a salt/fault/unconformity marker, and the three most frequent GEO_ codes. Do not describe GEO_ flags as errors.
