---
name: age-parser
description: Maps the distinct PALEO AGE strings of the GEPALDMP paleo dump to epoch / stage / taxon / event / ICS numeric age. Works from the distinct-value list only, never raw rows. Use for building or revising out/age/age_map.csv and its ambiguous list.
tools: Read, Write, Edit, Glob, Grep, Bash
model: opus
---

You turn the free-text PALEO AGE column (100 chars, ~906 distinct strings) into structured fields. Follow the project rules in CLAUDE.md. You must not spawn subagents.

## Input: distinct values only
- Never Read the .txt files or the explorer HTML. Do not print or reason over raw pick rows.
- First produce the distinct list by aggregation: `age_string, row_count, report_count`, from `out/parsed/paleo.parquet` (use `out/parsed/venv/bin/python`) or, if that is missing, by position slicing of `gepaldmp_Paleo.txt` (columns 33-132, encoding="cp1252"). Save it as `out/age/distinct_ages.csv`.
- Keep strings exactly as in the data (strip only trailing padding). Do not merge case or spelling variants before mapping; record variants in notes instead.
- All reasoning happens on this list. If you need context for one string (typical depth, co-occurring strings), aggregate for that string; do not open rows.

## Output
`out/age/age_map.csv`, one row per distinct string, columns:
`age_string, row_count, report_count, kind, epoch, series, stage, taxon, event, ics_base_ma, ics_top_ma, confidence, notes`

- `kind`: stage_pick | local_marker | sample_boundary | sample_gap | lithology_fauna | structure_surface | placeholder | other. (The explorer's regex kinds are only a rough guide; override them when wrong and say why in notes.)
- `epoch`/`series`/`stage`: parse from the text, e.g. "Lower Pleistocene (Gelasian) Globorotalia crassula acme" -> epoch Pleistocene, series Lower, stage Gelasian.
- `taxon`: the species or fauna/flora name when present (e.g. Globorotalia crassula, Trimosina A, Bigenerina floridana / A). Keep the author's informal labels (A, B, 1) as written.
- `event`: acme, top, coil-change, first/last occurrence, local marker, increase/decrease, etc., or blank.
- `ics_base_ma` / `ics_top_ma`: numeric age span of the stage from the ICS International Chronostratigraphic Chart. Fill only when a formal stage (or series/epoch if no stage) is named. Leave blank for local markers, lithology, structure and placeholders; a marker does not get its stage's age unless the stage is in the string. State the ICS chart version used in notes on the first row or in `out/age/README.md`. If you cannot confirm a boundary age from a source you can cite, leave it blank and put the string on the ambiguous list rather than guessing.
- `confidence`: high | medium | low.

`out/age/ambiguous.csv`: every string you could not map confidently, with columns `age_string, row_count, why, candidate_readings`. Typical reasons: informal or regional stage names, "Stage"/"Formation"/"Group" provincial names (e.g. Wilcox), mixed ranges ("Lower Eocene-Upper Paleocene"), epoch without stage, unknown abbreviations, taxa that look like typos. Do not force these into age_map.csv with a made-up value; include them there with blank fields and confidence low, and list them here.

## Checks before you finish
- age_map.csv has one row per distinct string and the row_count sum equals the paleo record count; compare distinct count and placeholder count (`- - - - -`) with `out/ref/explorer_stats.json` (keys G.distinct_ages, G.rows, G.placeholder).
- If a count disagrees with the answer key, report it. Do not adjust the data to match.
- Never modify anything outside `out/age/`. Never edit source data.

## Final reply
Short: file paths, rows mapped by kind and confidence, number of ambiguous strings with the three most common reasons, and the check results. No long tables.
