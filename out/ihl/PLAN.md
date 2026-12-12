# Plan: add BOEM Indicated Hydrocarbon List (IHL) intervals to the atlas well views

Written 2026-12-11 for a separate Claude instance. Read `CLAUDE.md` first; it overrides this plan. Data and definitions are in `data/ihl_bbg3/README.md`. The atlas being extended is `out/atlas/` (`build.py`, `index.html`, `README.md`, `build_report.md`).

**Goal:** for wells in the paleo dump that the IHL also lists, show where hydrocarbons were produced or proven, in the same views as the biostratigraphy. That means intervals on the age-depth chart, a Hydrocarbons section in the well panel with the age and ecozone at each interval, a map filter, and the bottom-hole location.

## 1. Facts already checked (2026-12-11)

| Table | Rows | Wellbores (API12) | Matched to paleo dump (API12) | Matched wells (API10) | Interval inside the report's picked MD range | Within 500 ft |
|---|---|---|---|---|---|---|
| Produced (perforations) | 45,016 | 18,215 | 3,805 (9,318 rows) | 4,067 | 64% | 79% |
| Not produced, qualified (pay) | 395 | 203 | 146 (303 rows) | 135 | 87% | 91% |
| Not produced, non-qualified (pay) | 365 | 259 | 146 (218 rows) | 135 | 85% | 93% |

- **Join:** `API_WELL_NUMBER` = paleo `api12` exactly. API10 coverage is a little wider because other bores of the same well are in the IHL.
- **Depths** are MD from KB, the same reference as the paleo picks. Median interval thickness is 34 ft (perforations) and 63–70 ft (pay).
- **Bottom holes:** a median 0.74 km from our surface location (p90 1.7 km, max 4.8 km) for the producing wellbores. The IHL datum is NAD27 (shapefile .prj); our header datum is unstated.
- **Hydrocarbon types:** Produced PRODUCT_CODE G 28,326 · O 16,670. Pay tables: O, G, B (both), C (condensate).
- **Duplicates:** 4,100 Produced rows repeat (API12, PERF_TOP_MD, PERF_BASE_MD) with different volumes or product codes. Example: 177000001900 10005–10024 ft appears once as G and once as O, with different volumes.

## 2. Decisions

1. **Input = the CSVs in `data/ihl_bbg3/`**, not the .accdb. The IHL is an optional input: if the folder is missing, the atlas builds as before and says "IHL not loaded".
2. **Grain:** one interval = (api12, category, top_md, base_md). Categories are PRODUCED (perforations), NPQ (pay, qualified) and NPNQ (pay, non-qualified).
3. **Duplicate rows are grouped, not dropped.**
   - The interval keeps every row's product code (set) and the summed volumes, with `n_rows`.
   - Flag MULTI_ROW_INTERVAL when n_rows > 1. The panel says "volumes summed over n rows (separate completion or production records, as listed)".
   - Volume units are not stated in the IHL intro, so show them as reported, with no unit conversion and no unit label invented.
4. **Age at each interval:**
   - Use the dated stage pick directly above the interval top in the same report, with the same downward-carry rule as `out/gde/PLAN.md` §2.3. That means age_map.csv stage_pick rows with both ages, DEF preferred.
   - Show its stage and epoch and the ICS span from age_map.
   - Interval above the first dated pick: "above first dated pick". Interval below the last pick: carry the last pick, flagged BELOW_LAST_PICK. Interval in a reversed-order segment (GEO_AGE_REVERSAL / GEO_REPEATED_SECTION): AGE_ORDER_REVERSED, no age.
   - No age is typed or extrapolated (CLAUDE.md single-age-table rule).
5. **Ecozone at each interval:**
   - The ecozone interval from `out/ecozone/ecozone_intervals.parquet` covering the interval top, or "none".
   - Label it with `out/gde/ecozone_legend.csv` if it exists, otherwise from the BOEM chart codes recorded in `out/gde/PLAN.md` §1, with code 0 = Terrestrial (user decision 2026-12-11).
   - If the legend CSV does not exist yet, show code plus label from PLAN.md §1, and add a TODO in build_report to switch to the CSV.
6. **Report tabs:** IHL rows key on api12, so an interval is shown on every report tab of that wellbore. A well with several bores shows only the matching bore's intervals on each tab.
7. **Map:**
   - New chip "Has IHL hydrocarbons" plus a small type selector (any / oil / gas), with a live count. Point colours stay as they are (oldest dated pick, ICS colours).
   - For the selected well only, draw bottom-hole markers and a straight surface→BH line for each matched bore, labelled "IHL bottom hole (NAD27)".
   - Never replace the surface dot with the BH position: the paleo picks are not tied to it.
8. **Colours for hydrocarbons:**
   - Use the industry show convention, oil = green and gas = red. Condensate and both get two more distinguishable hues.
   - Perforations are solid bars; pay intervals are outlined or hatched bars.
   - Validate the four colours with the dataviz skill's `validate_palette.js` against the chart surface and paste the output in build_report. Legend and tooltips always name the type, so colour is never alone.
9. **Caveat text** (What to expect page and Hydrocarbons section): "IHL lists only wells on tracts unleased at BOEM lease sale BBG3 (July 2026). Absence from the IHL does not mean no hydrocarbons. Records are producing perforations and pay or producibility intervals, not shows."

## 3. Build changes (`out/atlas/build.py`)

1. Load the three CSVs. Normalise:
   - depths to numbers (strip the trailing ".");
   - api12 as text;
   - category column;
   - hydrocarbon/product code;
   - BH lat/lon.
2. Group duplicates (decision 3). Keep the source CSV name and row numbers (line = index + 2, after the header) for each interval as provenance.
3. Keep only api12 in the paleo dump. Count and report the rest as "IHL wellbores not in paleo dump", without dropping them from the CSVs.
4. For each matched interval, compute age (decision 4) and ecozone (decision 5) from the report's picks and intervals. Store them in the detail shard under each report as `ihl: [[cat, top, base, codes, oil, gas, water, n_rows, age_idx, age_flag, eco_code, src_file, src_lines], …]`, plus a per-api12 `bh: [lat, lon]`.
5. `wells.geojson`: add `hi` (matched IHL intervals, count) and `ht` (types present, e.g. "OG"). `meta.json`: add IHL counts, categories, code labels, caveat text and source/date.
6. `build_report.md`: new section with counts per table (rows, grouped intervals, matched rows, wellbores, wells), duplicate groups, intervals by age flag, intervals with no ecozone, and the palette validator output.
   - It must close: rows = matched rows + unmatched rows, and grouped intervals × rows per group = matched rows.
   - The existing 11 checks must still pass unchanged.

## 4. Front-end changes (`out/atlas/index.html`)

1. **Age-depth chart:**
   - a narrow track right of the flag markers with one bar per IHL interval at its MD (solid for perforations, outlined for pay), coloured by type;
   - tooltip with category, type, MD range, age at top (stage, ICS span), ecozone label, volumes, source CSV and line;
   - the chart's depth range expands to include the intervals.
2. **Hydrocarbons section** in the well panel, after Issues:
   - a table sorted by top MD: category · type · MD top–base · age at top · ecozone · volumes (Produced only) · flags · source;
   - the caveat (decision 9) on top;
   - "Not listed in the IHL" when a matched well has no interval on this bore, rather than an empty table.
3. **Map:** the chip and type selector, plus the BH line and markers for the selected well (decision 7). The overview page gets one line with the matched-well count.
4. **What to expect page:** an IHL subsection with the caveat, datum (NAD27 for BH), duplicate-row note and source link.
5. **Picks table:** rows whose MD falls inside an IHL interval get a small type marker, so the age, ecozone and hydrocarbons line up.

## 5. Acceptance checks

- Matched counts reproduce section 1: Produced 3,805 wellbores and 9,318 rows; NPQ 146 and 303; NPNQ 146 and 218. If the CSVs change, update the numbers and say why.
- The duplicate grouping closes, and every grouped interval lists its source lines.
- No typed ages (grep build.py). Every age shown comes from age_map via a pick in the same report.
- Browser test, extending `/tmp/…/test_atlas.py` or a copy under the project's scratch:
  - the chip filters and count;
  - a Produced well, an NPQ well and a multi-bore well render bars, tooltips and the table;
  - the BH line draws for the selected well;
  - no console errors.

  Use the cached Chromium at `~/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome` with request interception, no background server.
- `paleo-qa-reviewer`: re-derive the matched counts from the CSVs, check 20 random intervals' age and ecozone against the paleo rows and ecozone intervals, and check the duplicate grouping.

## 6. Open questions for the user (defaults in brackets; proceed on defaults unless told otherwise)

1. Duplicate Produced rows: group and sum volumes with a flag [yes], or show every row separately?
2. Oil green and gas red [yes], or another scheme?
3. Show the surface→BH line for the selected well only [yes], or for all matched wells?
4. Later: also tie IHL intervals into the GDE maps (environment of producing intervals per slice) [not in this task].
