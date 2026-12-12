# Ecozone intervals

CAVEAT: The PDF layout gives no code table for ECOZONE. The field is one character, values 0-7 observed, blank on about 30% of rows (58,172 of 197,059). The codes are kept as text exactly as found and are NOT labelled (no inner neritic, bathyal, etc.). Their meaning must come from BOEM's Biostratigraphic Chart of the Gulf of Mexico Offshore Region.

## Rules (script: build.py)
- Report = API12 + PALEO REPORT ID. Rows sorted by MD (stable, file order breaks ties). File order was already MD-monotonic in every report.
- Blank-ecozone rows carry no call (they are ignored, but they still count for the report's last sample).
- AT row with a new code opens an interval at its MD/TVD. AT with the same code as the current interval extends it (flag EXTENDED_SAME_AT). The base of an interval is the MD/TVD of the next AT with a different code.
- IN rows never open an interval. They add to n_rows. If the code differs from the interval in force, the interval is flagged IN_CONFLICT.
- Final interval rule: base = MD/TVD of the report's last sample row (flag BASE_LAST_SAMPLE). Header total depth was not used. 150 intervals have zero thickness because the last AT sits at the last sample.
- IN rows before the first AT have no interval to join. They are skipped and the first interval gets LEAD_IN_ROWS_BEFORE_FIRST_AT.
- open_conf = DEF/POS flag of the opening row. POS flag on any row in the interval adds flag POS.
- Reports with no ecozone rows, or only IN rows, get no intervals.

## Counts
- Reports: 14,732. With intervals: 7,512. No ecozone rows: 6,686 (45.4%). Only IN rows: 534. Together, 7,220 reports (49.0%) have no interval.
- Intervals: 28,321. Opening DEF 26,600, POS 1,721.
- Reports with conflicting IN rows: 1,841 (3,144 intervals). Reports with a POS row in an interval: 2,304. Reports with same-code AT extension: 7,360. Reports with leading IN rows: 2,465.
- Non-monotonic reports: 0. AT conflicts at the same MD: 0.
- Interval counts by code: 4=7789, 3=6673, 5=5687, 2=4257, 6=1884, 1=1711, 0=237, 7=83.
- Checks against out/ref/explorer_stats.json: rows 197,059 = G.rows; blank ecozone rows 58,172 = G.eco_blank_rows; reports 14,732 = G.reports. All match.
