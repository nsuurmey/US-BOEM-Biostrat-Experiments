# BOEM paleo dump (GEPALDMP, 01-Sep-2026)
- Fixed-width, CRLF, read with encoding="cp1252". Slice by position only (MD/TVD touch).
- Use gepaldmp_Header.txt and gepaldmp_Paleo.txt. Ignore the _part files.
- Base grain: report = API12 + PALEO REPORT ID (unique in header; 100% join, no orphans).
- Keep API, block, lease, ecozone as TEXT.
- Never Read the .txt files or the explorer HTML whole. Aggregate first (distinct values + counts), then reason.
- Outputs go to out/<task>/; return a short summary + file paths.
- out/ref/explorer_stats.json is the answer key (the explorer's counts).
- Zero-sample rule: reports with HIGH SAMPLE = LOW SAMPLE = 0 (3,872 reports) have no recorded sample range, probably a "no samples" convention. Do not treat their picks as out-of-range errors and do not drop them; flag them separately (AMBIG_ZERO_SAMPLE_RANGE) and count them apart from other reports.
- Single chronostratigraphic table: out/age/age_map.csv (from age-parser) is the only source of stage/epoch ages. No agent or script may type ages from memory or keep its own stage list. If age_map.csv is missing, stop and say so; if it changes, rerun the work that used it. Only kind == stage_pick rows with ages take part in order and hiatus tests.
