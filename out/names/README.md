# Name normalization (GEPALDMP header)
Source: out/parsed/header.parquet (14,732 reports; drilling_operator, paleo_reporter, lease). No .txt files read. Script kept outside out/names.

## Rules
- Operators: canonical = raw, HTML entities decoded (E&amp;P -> E&P), uppercased ("BP Exploration Inc." becomes BP EXPLORATION INC.; no uppercase variant exists, so this is a case change, not a merge). The reduction from 369 raw to 367 canonical comes only from the two truncation expansions below (Pennzoil and Murphy).
- Truncation: 59 values are 29-30 chars. Expanded only when exactly one distinct value is a longer prefix match (PENNZOIL EXPLORATION AND PROD -> ...PRODUCTION COMPANY and MURPHY EXPLORATION & PRODUCTIO -> ...PRODUCTION COMPANY - USA, both medium; Murphy was initially left unresolved and expanded afterwards to apply the same rule consistently). 19 values cut mid-word at 29-30 characters with no unique expansion are left as-is, confidence low, on unresolved.csv, plus 3 odd fragments (CHERRYVILLE, TACCO, TEXAS, INC.). Values ending at a word boundary at 30 chars are kept (medium).
- Mergers/renames: canonical_name stays the entity in the data; parent_company is a successor/owner recorded from general knowledge (not web-verified), left blank when not confident. No BOEM company numbers used.
- Reporters: OPERATOR -> operator_submitted (not mapped to a company). Persons vs companies classified by name form. Fixed typo BIOSTRATIGRPHIC, and completed two 37-char truncations (medium). UNKNOWN -> unknown (listed on unresolved).
- Leases: OCS-<raw>. letter+5 digits and 5-digit numeric styles; none fit neither.

## Counts
- Operators: 369 distinct raw, 367 canonical; 22 low, 24 medium, 323 high confidence.
- Reporters: 61 raw, 61 canonical.
- Leases: 5,240 distinct; 216 numeric (661 reports).
- unresolved.csv: 23 rows (22 operator, 1 reporter).

## Checks vs out/ref/explorer_stats.json (G)
report_count sums = 14,732 in all three maps (reports 14,732 OK); ops 369 OK; reps 61 OK; lease_n 5,240 OK; lease_numeric 661 reports OK. No differences.

## Sources
No URLs fetched. Parent companies and the OCS format are from the data and general knowledge.
