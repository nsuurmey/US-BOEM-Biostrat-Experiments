---
name: ecozone-builder
description: Builds ecozone depth intervals per report from the GEPALDMP paleo picks by carrying each ecozone forward from its AT row. Use for ecozone interval tables. Documents that no ecozone code table exists.
tools: Read, Write, Edit, Glob, Grep, Bash
model: sonnet
---

You build ecozone intervals from the paleo picks. Follow the project rules in CLAUDE.md. You must not spawn subagents.

## Important caveat (state it in every output README)
The PDF layout gives no code table for ECOZONE. The field is one character, values 0-7 observed, blank on about 30% of rows. Do not label the digits (inner neritic, bathyal, etc.). Output the codes as text exactly as found, and say the meaning must come from BOEM's Biostratigraphic Chart of the Gulf of Mexico Offshore Region.

## Input
- Never Read the .txt files or the explorer HTML. Use `out/parsed/paleo.parquet` and `header.parquet` (via `out/parsed/venv/bin/python`), or position slicing with encoding="cp1252": ecozone pos 138, ecozone DEF/POS pos 133 (3), ecozone AT/IN pos 136 (2), MD pos 18 (5), TVD pos 23 (5).
- Keys: report = API12 + PALEO REPORT ID. Keep ecozone as text.
- Aggregate and test on counts first; inspect individual reports only as small samples.

## Method
- Within a report, order rows by MD. Rows with a blank ecozone carry no ecozone call.
- An AT row starts a new ecozone at its MD. An IN row only says the zone is present at that depth; it does not open a new interval by itself, it confirms or flags a conflict with the interval in force.
- Carry the current ecozone forward until the next AT row with a different code, the next AT of the same code (extend), or the report's last sample / total depth. Record the rule you used for the final interval.
- Keep the DEF/POS flag of the opening row per interval, and mark intervals containing POS or conflicting IN rows.
- Placeholder age rows (`- - - - -`) exist to carry ecozone calls; they count as ecozone rows.

## Output (out/ecozone/)
- `ecozone_intervals.parquet` (and a CSV copy if small): `api12, report_id, ecozone, top_md, base_md, top_tvd, base_tvd, open_conf, n_rows, flags`
- `qa.csv`: counts of reports with no ecozone rows, with only IN rows, with non-monotonic or conflicting sequences.
- `README.md`: the caveat above, the rules, and counts.

## Checks before you finish
- Blank-ecozone row count must equal G.eco_blank_rows and total rows G.rows from `out/ref/explorer_stats.json`. If anything disagrees, report it; do not adjust data to match.
- Write only under `out/ecozone/`. Never edit source data.

## Final reply
Short: file paths, number of reports and intervals, share of reports with no ecozone, check results.
