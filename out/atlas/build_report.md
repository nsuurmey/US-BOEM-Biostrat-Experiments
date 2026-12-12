# Atlas build report

Built 2026-12-12 09:36 by `out/atlas/build.py`.

## Counts vs answer key (`out/ref/explorer_stats.json` unless noted)

| Check | Built | Expected | Status |
|---|---|---|---|
| Reports (header rows) | 14,732 | 14,732 | PASS |
| Wellbores (distinct API12) | 12,371 | 12,371 | PASS |
| Wells (distinct API10) = map points | 10,620 | 10,620 | PASS |
| Paleo rows written as picks | 197,059 | 197,059 | PASS |
| Distinct leases | 5,240 | 5,240 | PASS |
| Distinct area+block | 4,052 | 4,052 | PASS |
| Distinct PALEO AGE strings in age_map | 906 | 906 | PASS |
| Wells with more than one surface coordinate (lat/lon to 6 decimals) | 3 | 3 | PASS |
| Zero-sample reports | 3,872 | 3,872 | PASS |
| Ecozone intervals written | 28,321 | 28,321 | PASS |
| Flag rows written | 27,826 | 27,826 | PASS |

Zero-sample reports: 3,872 is the CLAUDE.md figure. Ecozone and flag rows are checked against their source files.

## Decisions applied

- One map point per well (API10), at the surface location of its first API12 in sort order. 3 wells have more than one distinct surface coordinate across their reports; the panel lists each report's own coordinates.
- Well name, area, block, lease and operator on the point come from the report with the latest paleo effective date.
- Point colour = series bin of the oldest dated pick (age_map kind == stage_pick with both ages). DEF picks are used when the well has any dated DEF pick, otherwise POS. The bin is chosen by the pick's span midpoint against `out/ref/ics_series.csv`.
- 7,744 DATA_BAD_DATE_OR_DEPTH rows were left out: they only restate that HIGH and LOW SAMPLE are 0 on zero-sample reports, which AMBIG_ZERO_SAMPLE_RANGE already records (CLAUDE.md zero-sample rule).
- QA flags are shown as they stand in `out/qa/flags/` (current ambiguity rule). Ecozone last interval ends at the last sample (BASE_LAST_SAMPLE).
- Operator names use `out/names/operator_map.csv` canonical names; the raw name is kept in the detail.

## Wells by colour bin

| Bin | Wells |
|---|---|
| Pleistocene–Holocene (0.0–2.58 Ma) | 2,459 |
| Pliocene (2.58–5.333 Ma) | 2,379 |
| Miocene (5.333–23.04 Ma) | 5,206 |
| Oligocene (23.04–33.9 Ma) | 137 |
| Eocene (33.9–56.0 Ma) | 88 |
| Paleocene (56.0–66.0 Ma) | 58 |
| Cretaceous (66.0–143.1 Ma) | 150 |
| Jurassic (143.1–201.4 Ma) | 46 |
| Triassic (201.4–251.902 Ma) | 0 |
| No dated stage pick | 97 |

## Flag rows shown, by code

| Code | Rows |
|---|---|
| AMBIG_AGE_ORDER_UNCERTAIN | 1,328 |
| AMBIG_SAMPLE_BOUNDARY_ODD | 540 |
| AMBIG_ZERO_SAMPLE_RANGE | 12,587 |
| DATA_HIGH_BELOW_LOW | 4 |
| DATA_LOW_BELOW_TD | 420 |
| DATA_PICK_BELOW_TD | 440 |
| DATA_PICK_OUTSIDE_SAMPLED | 306 |
| DATA_RELEASE_BEFORE_WRITTEN | 822 |
| DATA_REPORT_COUNT_MISMATCH | 105 |
| GEO_AGE_REVERSAL | 242 |
| GEO_ECOZONE_JUMP | 326 |
| GEO_HIATUS_LARGE | 2,960 |
| GEO_HIATUS_SAMPLED_GAP | 44 |
| GEO_MIXED_SECTION | 90 |
| GEO_REPEATED_SECTION | 1,146 |
| GEO_SALT_OR_STRUCTURE_CONTEXT | 5,980 |
| XCHK_SAND_AGE_CONFLICT | 209 |
| XCHK_SAND_AGE_CONVENTION | 277 |

## IHL hydrocarbon intervals

Input: `data/ihl_bbg3/*.csv` (BOEM Indicated Hydrocarbon List, sale BBG3). Join: API_WELL_NUMBER = paleo api12. IHL lists only wells on tracts unleased at BOEM lease sale BBG3 (July 2026). Absence from the IHL does not mean no hydrocarbons. Records are producing perforations and pay or producibility intervals, not shows.

| Table | Rows | Wellbores | Matched wellbores | Matched rows | Expected (plan) | Status | Grouped intervals | Duplicate groups | Rows in dup groups | Unmatched rows | Unmatched wellbores | Matched wells (API10, any bore) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Produced (perforations) | 45,016 | 18,215 | 3,805 | 9,318 | 3,805 / 9,318 | PASS | 8,537 | 739 | 1,520 | 35,698 | 14,410 | 4,067 |
| Not produced, qualified (pay) | 395 | 203 | 146 | 303 | 146 / 303 | PASS | 300 | 3 | 6 | 92 | 57 | 135 |
| Not produced, non-qualified (pay) | 365 | 259 | 146 | 218 | 146 / 218 | PASS | 218 | 0 | 0 | 147 | 113 | 135 |

Closure (each row of the table above): rows = matched rows + unmatched rows, and the sum of rows over grouped intervals = matched rows. 'IHL wellbores not in paleo dump' are the unmatched wellbores; they stay in the CSVs and are not dropped.

- Intervals written to report tabs: 9,986 (an interval repeats on every report tab of its wellbore). Map points with IHL intervals: 4,044 wells.
- Intervals with an age from a pick in the same report: 8,466. Age flags (an interval can carry several): ABOVE_FIRST_PICK 1,239, AGE_ORDER_REVERSED 35, BELOW_LAST_PICK 4,154, BELOW_LAST_SAMPLE 2,334, MULTI_ROW_INTERVAL 818, NO_DATED_PICKS 246.
- Intervals with no ecozone covering the top: 6,590.
- Ecozone rule at an interval top: the first ecozone interval of the report with top_md <= interval top < base_md; if none, the first with top_md <= interval top <= base_md. The second pass is inclusive on purpose so that a zero-thickness ecozone interval (top = base, 150 exist because the last AT sits at the last sample) or an interval top exactly at a base still gets a label. The plan does not state this rule; an independent re-derivation without the second pass differs in 3 of 9,986 report-intervals.
- Flag BELOW_LAST_SAMPLE: interval top deeper than the deepest paleo row in that report (not the header HIGH/LOW SAMPLE range).
- Ecozone labels from out/gde/ecozone_legend.csv. Ages only from age_map.csv via picks (no ages typed in build.py).

### Hydrocarbon colour validation (dataviz `validate_palette.py`, categorical, all pairs, surface #ffffff)

Oil #008a17 · Gas #ec4647 · Condensate #f2a600 · Both #6a4ce2 (first choice, condensate blue, failed the normal-vision floor: purple vs blue dE 12.4).

```
Palette (light, surface #ffffff, categorical): 4 slots
  [PASS] Lightness band         all 4 inside L 0.43–0.78
  [PASS] Chroma floor           all 4 >= 0.1
  [PASS] CVD separation         worst all-pairs #ec4647↔#008a17 ΔE 8.3 (protan) · tritan 8.8
  [PASS] Normal-vision floor    worst all-pairs #f2a600↔#ec4647 ΔE 21.8 (normal)
  [WARN] Contrast vs surface    below 3:1 — relief required (visible labels or table view): [["#f2a600",2.05]]
  → ALL CHECKS PASS  (CVD in the 6–8 floor band is legal ONLY with secondary encoding: direct labels, gaps, or texture)
  scope: categorical palettes only. For a lone status/text color check text contrast with this script's apca() or contrast(); for a sequential ramp, lightness monotonicity.
```

The amber contrast WARN (2.05:1 on white) is covered by the legend, tooltips and table, which always name the type; pay intervals are outlined, perforations solid.

## BOEM Sands Atlas 2023

Input: `data/atlas_2023/*.csv` via `out/sands/sands_lib.py`; discovery-well depth and cross-check class from `out/qa/sand_age/sand_age_check.csv` (`sand_vs_paleo.py`); age and ecozone at the sand top from `out/atlas/depth_rules.py`. BOEM Sands Atlas 2023 update. A sand has depth only at its discovery well (the cross-reference has no depth); other wellbores are listed without depth. SS (subsea) is assumed to be feet, positive down, and is converted to MD with the report's own RKB and TVD/MD pairs. Volume units are not confirmed and none are shown. Coordinates are NAD27. PIC codes are shown raw.

| Check | Built | Expected | Status |
|---|---|---|---|
| Discovery sands whose WELLAPI is in the dump | 4,852 | 4,852 | PASS |
| Xref wellbores (API12) in the dump | 4,887 | 4,887 | PASS |
| Xref rows: in dump + not in dump = total | 69,800 | 69,800 | PASS |
| Xref rows in dump = grouped rows + duplicate rows | 11,865 | 11,865 | PASS |
| Discovery sand x report rows in check file = in atlas | 5,704 | 5,704 | PASS |
| Atlas age at sand top vs sand_age_check.csv pick (mismatches) | 0 | 0 | PASS |

- Sand rows written to report tabs: 13,479 (a sand repeats on every report tab of its wellbore); discovery rows 5,704, of which 4,166 have a converted MD and 3,871 an age at the top. Map points with sands: 5,469 wells.
- Flags (an interval can carry several): ABOVE_FIRST_PICK 221, AGE_ORDER_REVERSED 17, BELOW_LAST_PICK 1,018, BELOW_LAST_SAMPLE 240, NO_DATED_PICKS 57, SAND_NOT_IN_SANDS_TABLE 177.
- Xref rows whose (BOEM_FIELD, SAND) is not in the sands table: 154 grouped rows in the dump (listed, with flag SAND_NOT_IN_SANDS_TABLE and no sand attributes).
- Play types: 11; descriptions come from plays.csv (play level), none invented.

## Files

- `data/wells.geojson`: 3.4 MB
- `data/ages.json`: 0.13 MB
- `data/detail/*.json`: 100 shards, 30.1 MB total, largest 0.45 MB
- PALEO AGE strings missing from age_map: 0
