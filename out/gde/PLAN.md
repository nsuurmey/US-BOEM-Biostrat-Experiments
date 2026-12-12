# GDE maps: build plan

Written 2026-12-11 (revision 3: BOEM chart found; user answered the Gate 0 questions, recorded in section 7). This is the plan for a separate Claude instance. Read with `gde_builder_prompt.md` (the brief) and `CLAUDE.md` (rules that override both). Where this plan and the brief differ, this plan wins: the differences are listed in section 2.

**Goal:** time-sliced maps of Gulf of Mexico paleo-environment (GDE). Each well's ecozone code, placed in time with its own age picks, is mapped per slice, with coverage and caveats shown on every map.

## 1. Facts already checked (2026-12-11; recheck if inputs change)

| Fact | Value | Source |
|---|---|---|
| Reports | 14,732 | header.parquet, explorer_stats.json |
| Reports with ≥1 ecozone interval | 7,512 (7,220 = 49.0% have none) | ecozone_intervals.parquet |
| Ecozone intervals | 28,321 | same |
| Reports with intervals AND ≥1 dated stage pick | 7,328 | paleo.parquet × age_map.csv |
| Zero-sample reports among those 7,328 | 129 | header HIGH = LOW = 0 |
| Coordinates | **Surface** lat/lon (`surface_lat`, `surface_lon`); datum not stated; 82% of reports deviated | header, WHAT_NEXT.md |
| Code legend | **Found:** BOEM *Biostratigraphic Chart of the Gulf of Mexico Offshore Region, Jurassic to Quaternary* (Witrock et al. 2003), as `data/petgeo2018-008_si_003.pdf` (Petroleum Geoscience 2018 supplement). User's extract: `data/biostrat_chart_extract.md` | user, 2026-12-11 |
| Python env `out/parsed/venv` | has numpy, pandas, pyarrow, plotly. **No matplotlib, scipy, pyproj, geopandas** | pip list |

### Bathymetric zonation on the BOEM chart (printed table, lower right)

| Code | Zone | Water depth (m) |
|---|---|---|
| 1 | Transitional – Inner Shelf | 0–20 |
| 2 | Middle Shelf | 20–100 |
| 3 | Outer Shelf | 100–200 |
| 4 | Upper Slope | 200–500 |
| 5 | Middle Slope | 500–1000 |
| 6 | Lower Slope | 1000–2000 |
| 7 | Abyssal | >2000 |

- This **replaces the brief's §2 hypothesis**, which had different labels (0 = non-marine, 1 = inner neritic, … 7 = abyssal) and different depth limits (IODP/Poag classes such as upper bathyal 200–600 m). Neither the brief's hypothesis nor the IODP classes are used.
- **The link is inferred, not stated.** `gepaldmp.pdf` does not say that ECOZONE uses this chart's numbering. The inference rests on: same agency, same numbering 1–7, ordinal order, and the data tests below. The maps carry one caption line saying so (section 3).

### Code 0: Terrestrial (land), stated by the user 2026-12-11; not on the chart
- 237 intervals in 189 reports.
- Neighbouring codes: above it, 1 in 86 cases and 4–6 in 64; below it, 1 in 105 and 4–6 in 59. Present-day water depth median 114 ft, against 230 ft for all intervals. 65 are the first interval in their report and 58 the last.
- Meaning: **0 = Terrestrial (land)**, per the user. It is the shallowest step of the ordinal scale (above sea level), so it can enter medians, with no water depth.
- About a quarter of code-0 intervals sit inside slope sections (code 4–6 directly above and below). Land deposition there is implausible, so they are most likely transported or reworked terrestrial material. They get flag POSSIBLE_TRANSPORTED_TERRESTRIAL (build step 5) and are counted per slice.

### Data tests (corroborate the chart's order; rerun in Gate 0)
Shallowest interval per report vs present-day header water depth (stored units, assumed ft):

| Water depth (ft) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| ≤50 | 18 | 121 | 288 | 272 | 167 | 7 | 4 | 0 |
| 50–100 | 27 | 225 | 360 | 273 | 116 | 20 | 8 | 0 |
| 100–200 | 13 | 144 | 464 | 594 | 273 | 51 | 13 | 1 |
| 200–500 | 3 | 99 | 303 | 879 | 549 | 166 | 33 | 1 |
| 500–1000 | 1 | 9 | 22 | 49 | 114 | 75 | 20 | 0 |
| 1000–2000 | 0 | 2 | 11 | 46 | 130 | 123 | 28 | 1 |
| 2000–4000 | 1 | 2 | 12 | 23 | 207 | 333 | 72 | 0 |

- The modal code rises with water depth. Downhole, 13,288 transitions go to a higher code and 7,521 to a lower one (64% deepen downhole, as expected on a prograding margin).
- ECOZONE EQ MMS (Y 7,346 · N 168 · blank 7,218) shows almost the same code mix in each group, so it cannot separate schemes.
- Note the different units: the chart is in metres and header water depth is in feet. Convert at 0.3048 m/ft for any comparison.

### BOEM chronozones on the chart (relevant to time slices, v2)
- 27 chronozones from PLU (youngest) to JM, each defined by marker LADs: 465 marker names in the extract.
- 371 of 767 `stage_pick` age strings in age_map.csv have a taxon that exactly matches a chart marker. They cover 77,674 of 114,968 stage-pick rows (68%).
- Most misses are nomenclature, not absence: Menardella miocenica vs Globorotalia miocenica, Dentoglobigerina vs Globoquadrina altispira, Fohsella vs Globorotalia fohsi, "Hyalinea baltica" vs "balthica".
- The chart uses an older time scale (e.g. Aquitanian base 23.80, Gelasian placed in the Pliocene). **Its printed ages must not be used** (CLAUDE.md single-age-table rule); age_map.csv (ICS v2024/12) stays the only age source.
- The extract's own caveat: marker-to-chronozone assignment came from row positions in a render, so boundary markers may sit in the neighbouring zone.

## 2. Corrections and decisions relative to the brief

1. **Legend from the BOEM chart** (section 1) replaces the brief's §2. Codes 1–7 have status VERIFIED_CHART, accepted by the user. Code 0 = Terrestrial has status USER_STATED. The full scale 0–7 is ordinal, so the brief's "only when VERIFIED" items apply: a thickness-weighted median code is allowed alongside the dominant code, and shelf-edge lines can be drawn (rule 9).
2. **Coordinates are surface locations.** This answers brief §6 Q3. Label every map "surface locations; deviated wells may be offset".
3. **Age assignment carries downward, not "nearest".** GoM picks are tops (LADs; the chart legend confirms foram markers are extinction points). The section from a pick down to the next dated pick takes that pick's age. Section above the first dated pick is UNDATED_ABOVE_FIRST_PICK.
4. **Slice boundaries come from age_map.csv.** Group stage_pick rows (both ages present) by `epoch` + `series`. A slice's top = min `ics_top_ma` and base = max `ics_base_ma` of its group. A pick belongs to a slice by its span midpoint, as in `out/atlas/build.py`. A span that crosses a slice boundary gets flag SPAN_CROSSES_SLICE.
5. **Default slices:** Pleistocene, Pliocene, Upper Miocene, Middle Miocene, Lower Miocene, Oligocene. Add Eocene and older only if a slice reaches ≥ 100 wells; report counts either way. Gelasian sits in the Pleistocene, following age_map/ICS, not the chart's older convention; say so in README.
6. **BOEM chronozone slices are v2, not v1.** Adopting them means adding a `chronozone` column to `out/age/age_map.csv` through the `age-parser` agent, with a synonym list for renamed genera. No GDE script may hold its own marker-to-zone table (single-table rule). v1 only reports the potential (counts above) in README.
7. **Depth for joins = MD.** Thickness uses TVD when both top and base TVD are > 0, otherwise MD (flag THICK_MD).
8. **Reversed or repeated age order:** segments between picks flagged GEO_AGE_REVERSAL / GEO_REPEATED_SECTION get no slice and the flag AGE_ORDER_REVERSED. They are counted as observations, never errors.
9. **Shelf edge:** per slice, the boundary between wells with dominant code ≤ 3 (shelf, < 200 m) and ≥ 4 (slope), drawn from the masked class grid as a contour of P(code ≥ 4) = 0.5 or the edge between NN classes. Label it "approximate shelf edge (200 m, BOEM zones 3|4)".
   **No shoreline line in v1.** Code 0 is now land, but only 237 intervals carry it, so a 0|≥1 contour would mostly be invented between wells. Plot code-0 wells as land markers and report per slice how many wells are code 0. Draw a shoreline in v2 only if a slice has enough code-0 wells to bound it; state the threshold used.
10. **DATA_ flags exclude, GEO_ flags annotate.** Drop pick rows at DATA_PICK_BELOW_TD or DATA_PICK_OUTSIDE_SAMPLED depths. Zero-sample reports follow the CLAUDE.md rule (kept and flagged; only 129 contribute, so with/without will barely differ).
11. **Interpolation without scipy:**
    - class-wise nearest neighbour on a ~2 km grid in a local equirectangular km projection;
    - `cKDTree` if scipy installs, otherwise chunked numpy;
    - mask cells beyond **10 km** from the nearest contributing well, with 25 km as a sensitivity check;
    - no indicator kriging in v1.
12. **PNG output needs matplotlib.** Run `pip install matplotlib scipy` into `out/parsed/venv` and note it in README. Fallback order: plotly + kaleido, then HTML only, saying so.
13. **Colours: the chart's own zone colours**, matching the atlas's use of official ICS colours.
    - Read the seven fill colours from the bathymetric diagram in the PDF with PyMuPDF, using the method in the header of `out/ref/ics_colors.csv`, into `out/ref/boem_ecozone_colors.csv` with source and sha256. Never type them.
    - The chart's sequence (olive, teal, pale cyan, light blue, medium blue, bright cyan-blue, lavender) is not monotone in lightness. So points get a dark outline, and the legend, tooltip and captions always print the zone name.
    - Code 0 (Terrestrial) has no chart colour: use a muted tan (`#C8B48A`, chosen here, not from the chart) and say so in the legend CSV `source`. Blank is grey.
    - Run the dataviz validator on the set and paste its result in README, accepting the WARNs with that mitigation. If the user prefers, fall back to a validated sequential ramp (≤ 6 visible steps).

## 3. Gate 0: legend (do first; stop only if the PDF check fails)

1. **Verify the table against the PDF itself**, not only the extract: read the bathymetric zonation text from `data/petgeo2018-008_si_003.pdf` (text layer via PyMuPDF; the PDF is one page, so read just the lower-right region). Confirm the seven codes, zone names and depth limits match section 1.
2. Write `out/gde/ecozone_legend.csv` with columns `code,label,water_depth_m_low,water_depth_m_high,color_hex,source,status`:
   - rows 1–7: from the chart, status VERIFIED_CHART;
   - row 0: label "Terrestrial (land)", depths blank (above sea level), source "user, 2026-12-11", status USER_STATED;
   - blank code: not a row; counted in coverage.
3. Write `out/ref/boem_ecozone_colors.csv` (rule 13).
4. Write `out/gde/legend_tests.md`: the section 1 tests rerun from the data, the code-0 profile, and the Pleistocene north–south check (build step 6).
5. Caption on every map and the HTML: "Ecozone labels: BOEM Biostratigraphic Chart (Witrock et al. 2003); link to the GEPALDMP ECOZONE field inferred, not stated in the dump documentation. Code 0 = Terrestrial (not on the chart; per data owner)."
6. **Do not stop:** the user has answered the questions (section 7). Continue to the build unless step 1 finds a mismatch with the PDF; in that case stop and report it.

## 4. Build steps (`out/gde/build_gde.py`, run with `out/parsed/venv/bin/python -I`)

1. **Load and check inputs.** Stop if age_map.csv is missing. Reconcile 14,732 reports, 197,059 paleo rows and 28,321 intervals; fail loudly on mismatch.
2. **Age framework per report.** Use dated stage picks only, DEF preferred (POS only where no DEF pick lies between its neighbours). Sort by MD; segments [pick_i, pick_{i+1}) take pick_i's slice; the last runs to the last sample.
3. **Split ecozone intervals by segment.** Each piece keeps code, thickness, interval flags (IN_CONFLICT, POS, EXTENDED_SAME_AT, BASE_LAST_SAMPLE, LEAD_IN_ROWS_BEFORE_FIRST_AT) and SPLIT_AT_AGE_PICK if cut. Pieces with no segment get UNDATED_ABOVE_FIRST_PICK or UNDATED_NO_PICKS.
4. **One call per well (API10) per slice.** Fields:
   - dominant code (by thickness; ties go to more intervals, then the shallower code);
   - thickness-weighted median code (codes 0–7, excluding pieces flagged POSSIBLE_TRANSPORTED_TERRESTRIAL);
   - shallowest and deepest code;
   - n_intervals, thickness, dominant share;
   - code-0 thickness share;
   - flags.

   Several reports per well are combined by thickness. If they disagree on the dominant code, record REPORTS_DISAGREE.
5. **Displaced-fauna flags:**
   - codes 1–7: a piece ≥ 2 codes shallower than the pieces directly above and below, and < 300 ft thick, gets POSSIBLE_DISPLACED_FAUNA;
   - code 0: a piece with code ≥ 4 directly above and below (any thickness) gets POSSIBLE_TRANSPORTED_TERRESTRIAL.

   Count both per slice. Displaced-fauna pieces stay in the dominant-code vote. Transported-terrestrial pieces are left out of the median and of the shelf-edge grid, but stay listed.
6. **Sanity check per slice.** Two numbers, reported without "fixing" disagreeing wells:
   - Spearman rank correlation of median code with latitude (expect negative);
   - share of wells whose code is ≥ the median of wells to their north within 50 km.
7. **Grid.** Class-wise NN with the 10 km mask over codes 0–7, with and without zero-sample reports. Shelf edge per rule 9.
8. **Coverage.** Per slice: wells and reports contributing, exclusions by reason, undated, code-0 share, masked area at 10 and 25 km. Plus a coverage layer drawn on every map. The interval reconciliation must close.

## 5. Outputs (all in `out/gde/` unless noted)

| File | Contents |
|---|---|
| `ecozone_legend.csv`, `legend_tests.md`, `out/ref/boem_ecozone_colors.csv` | Gate 0 |
| `build_gde.py` | The whole build |
| `gde_pieces.parquet` | One row per interval piece (audit trail) |
| `gde_well_picks.parquet` + `.csv` | One row per well × slice. Columns: api10, api12_list, report_keys, lat, lon, slice, dominant_code, median_code, shallow_code, deep_code, n_intervals, thickness_ft, dominant_share, code0_share, flags, zero_sample, plus UNDATED rows |
| `coverage.csv` | Per-slice counts, exclusions, masked-area shares, Spearman, agreement share, displaced-fauna and code-0 counts; reconciliation row vs explorer_stats.json |
| `gde_maps/<slice>.png` | Well points by dominant code over the masked NN surface (lighter), approximate shelf edge, coverage outline, well count, slice name with age_map ages, caption (Gate 0 step 5) |
| `gde_maps/index.html` | Slice selector; same stack as `out/atlas/index.html` (MapLibre 4.7, OpenFreeMap positron, static JSON). Wells link to `../../atlas/index.html#w=<api10>` |
| `README.md` | Method, assumptions, legend source and inference, chronozone-slice potential (v2), flags, counts, open questions, rerun line; pattern of `out/ecozone/README.md` |

## 6. Acceptance checks

- Reconciliation closes exactly: 14,732 / 197,059 / 28,321.
- Legend codes, names and depths match the PDF text layer (Gate 0 step 1). Colours come from the PDF, not typed in.
- No slice age traces to anything but age_map.csv; grep build_gde.py for typed Ma numbers and the chart's printed ages.
- Code 0 is labelled Terrestrial with no water depth; POSSIBLE_TRANSPORTED_TERRESTRIAL pieces are excluded from medians and the shelf-edge grid. No shoreline line drawn (v1).
- Caption present on every PNG and in the HTML.
- Palette validator output in README.
- PNGs and HTML checked in a browser: Playwright with cached Chromium `~/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome`, files served via request interception, no background server (see the atlas test approach).
- `paleo-qa-reviewer` re-derives wells per slice, undated counts, reconciliation, code-0 counts, and traces 20 random pieces to their ecozone interval and age picks.

## 7. User decisions (answered 2026-12-11)

| # | Question | Answer |
|---|---|---|
| 1 | Accept the BOEM chart's bathymetric zones as ECOZONE codes 1–7? | **Yes** |
| 2 | Meaning of code 0 | **Terrestrial (land)** |
| 3 | Slices | **Epoch/series now**; BOEM chronozones in v2 via age-parser |
| 4 | Zero-sample reports | **Main maps, distinct marker** (plus the separate with/without run) |
| 5 | Mask distance | **10 km** (25 km reported as a check) |
| 6 | Colours | **Chart's own zone colours** (code 0: muted tan, not from the chart) |

## 8. Out of scope for v1
Bottom-hole positions, indicator kriging, paleo-water-depth contours beyond the shelf edge, shoreline lines, seismic or analog control, chronozone slices (v2) and a GDE layer in the atlas (easy v2 once `gde_well_picks` exists).
