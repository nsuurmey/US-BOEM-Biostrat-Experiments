# GDE maps: ecozone by time slice

Built 2026-12-11 from `PLAN.md` (revision 3). Script: `build_gde.py`. Time-sliced maps of the Gulf of Mexico showing each well's ecozone, placed in time with its own age picks. These are **well-pick maps with a masked nearest-well surface, not interpreted GDE maps**: there is no seismic, analog or outcrop control, no coastline layer, and no shoreline line.

## Rerun
```
out/parsed/venv/bin/python -I out/gde/build_gde.py      # about 5 min
```
Needs `matplotlib`, `scipy` and `pymupdf`, installed into `out/parsed/venv` for this build (`pip install matplotlib scipy pymupdf`). Stops if `out/age/age_map.csv` is missing. If `age_map.csv` changes, rerun.

## Caption (on every PNG and in the HTML)
> Ecozone labels: BOEM Biostratigraphic Chart (Witrock et al. 2003); link to the GEPALDMP ECOZONE field inferred, not stated in the dump documentation. Code 0 = Terrestrial (not on the chart; per data owner).

## Legend (Gate 0, `ecozone_legend.csv`)
Re-read from the PDF text layer (`data/petgeo2018-008_si_003.pdf`, lower-right table): the seven codes, zone names and depth limits match PLAN section 1 exactly (the script stops if they do not). Chart fill colours were read from the PDF vector drawing (`out/ref/boem_ecozone_colors.csv`, with the PDF sha256), not typed; the maps use a ramp instead (see Palette).

| Code | Zone | Water depth (m) | Chart colour | Status |
|---|---|---|---|---|
| 0 | Terrestrial (land) | above sea level | #C8B48A (chosen here) | USER_STATED |
| 1 | Transitional – Inner Shelf | 0–20 | #7FC31C | VERIFIED_CHART |
| 2 | Middle Shelf | 20–100 | #33CCCC | VERIFIED_CHART |
| 3 | Outer Shelf | 100–200 | #CCFFFF | VERIFIED_CHART |
| 4 | Upper Slope | 200–500 | #CCECFF | VERIFIED_CHART |
| 5 | Middle Slope | 500–1000 | #99CCFF | VERIFIED_CHART |
| 6 | Lower Slope | 1000–2000 | #00CCFF | VERIFIED_CHART |
| 7 | Abyssal | >2000 | #CCCCFF | VERIFIED_CHART |

The link between the chart's zone numbers and the dump's ECOZONE field is **inferred, not stated** (same agency, same 1–7 numbering, ordinal order, data tests in `legend_tests.md`). The data tests reproduce PLAN section 1 exactly: the modal code rises with present-day water depth (code 2 at ≤100 ft, 3–4 at 100–2000 ft, 5 beyond 2000 ft), and 63.9% of downhole transitions go deeper.

**One thing PLAN section 1 got wrong:** it said ECOZONE EQ MMS "shows almost the same code mix in each group". Y and blank do, but **N does not** (168 reports): 58% of its intervals are codes 1–2 against 21% for Y. Reports marked N may use a different ecozone scheme. They are kept in the maps, not separated; this is an open question.

### Palette (changed 2026-12-11 on your decision: sequential ramp)
The chart's own colours failed the dataviz validator with four hard FAILs (lightness band, chroma, CVD separation, normal-vision ΔE 5 between codes 3 and 4), so the maps now use a one-hue blue ramp, light = shallow, dark = deep. The validator passes only **5 steps** (`--ordinal --pairs all`, surface #F4F2EC: lightness monotone, adjacent ΔL ≥ 0.06, light end 2.15:1, single hue): #6aabf1, #338ced, #2370cd, #1757ac, #0e3d7e. Seven codes cannot get seven validated steps, so codes are grouped in colour: **1–2** (0–100 m), **3**, **4**, **5**, **6–7** (>1000 m). The shelf edge (3|4) is unaffected. The exact code is in the popup, the CSVs and the legend text. Code 0 stays tan (#C8B48A, chosen here). `ecozone_legend.csv` has `color_hex` (map ramp) and `chart_color_hex` (chart fill, from the PDF); `out/ref/boem_ecozone_colors.csv` keeps the chart fills.

## Method (as built)
1. **Inputs reconciled**: 14,732 reports, 197,059 paleo rows, 28,321 ecozone intervals, 10,620 wells (API10), all matching `explorer_stats.json`. Every well has surface coordinates.
2. **Slices from `age_map.csv`** (`slice_spans.csv`, `age_string_slice.csv`): stage_pick rows with both ages, grouped by epoch (+ series for Miocene and older); slice top/base = min top / max base of the group. They tile with no gaps. A pick belongs to the slice holding its span midpoint; a span sticking out of its slice gets SPAN_CROSSES_SLICE. Only 4 strings do (epoch-only "Miocene", "Paleocene", "Eocene", "Cretaceous"); they put 11 wells in Middle Miocene, 2 in Middle Eocene and 5 in Upper Paleocene on the map, flagged. Gelasian sits in the Pleistocene (age_map/ICS), not in the Pliocene as the chart has it.
3. **Picks** (`dated` stage_pick rows, 114,838): 103 dropped at DATA_PICK_BELOW_TD and 202 at DATA_PICK_OUTSIDE_SAMPLED. One pick per report and MD (AT over IN, DEF over POS, narrower span). **POS picks are all kept** (your decision 2026-12-11): 512 POS picks disagree with the bracketing DEF picks (`pos_picks_dropped_disagree` in `reconciliation.csv` now means "would have been dropped"); 460 reports have no DEF pick at all. 114,533 picks used.
4. **Carry downward**: the section from a pick to the next pick takes that pick's slice; the section above the first pick is UNDATED_ABOVE_FIRST_PICK; reports with no usable pick are UNDATED_NO_PICKS. Segments between picks flagged GEO_AGE_REVERSAL or GEO_REPEATED_SECTION get no slice (AGE_ORDER_REVERSED, counted as observations). GEO_MIXED_SECTION is not used separately: it requires a reversal or repeat, which are already handled.
5. **Pieces** (`gde_pieces.parquet`): each ecozone interval is cut at the segment boundaries; 40,235 pieces. MD thickness closes exactly per interval. Thickness uses TVD when both interval TVDs are > 0, else MD (THICK_MD).
6. **Well calls** (`gde_well_picks.*`): one row per well × slice. `dominant_code` by thickness (ties: more intervals, then shallower); `median_code` thickness-weighted over codes 0–7, excluding POSSIBLE_TRANSPORTED_TERRESTRIAL pieces; `grid_code` = dominant code without those pieces (this is what the surface uses). Pseudo-slices UNDATED, AGE_ORDER_REVERSED and OTHER_UNSLICED keep their rows but are not mapped.
7. **Flags**: POSSIBLE_DISPLACED_FAUNA (codes 1–7, ≥ 2 codes shallower than both neighbouring intervals and < 300 ft; stays in the vote) and POSSIBLE_TRANSPORTED_TERRESTRIAL (code 0 with codes ≥ 4 above and below; left out of median and grid, still listed). REPORTS_DISAGREE when reports of one well give different dominant codes.
8. **Surface**: class-wise nearest neighbour on a 2 km grid in a local equirectangular km projection (scipy `cKDTree`), masked beyond **10 km** of a well with a call; 25 km area is reported as a check. Approximate shelf edge = edge between grid class ≤ 3 and ≥ 4 inside the mask. No shoreline line.
9. **Zero-sample reports** (3,872 reports) are kept and shown with a diamond marker (wells only in zero-sample reports). Each slice is also drawn without them (`*_without_zero_sample.png`), and `coverage.csv` gives the change: at most 0.8% of grid cells change class.

## Results
| Slice | Ma (age_map) | Wells | Reports | Zero-sample-only wells | Spearman code vs lat | % wells at/deeper than wells to the north |
|---|---|---|---|---|---|---|
| Pleistocene | 0.0117–2.58 | 3,397 | 4,006 | 57 | -0.46 | 84 |
| Pliocene | 2.58–5.333 | 2,713 | 3,224 | 38 | -0.55 | 81 |
| Upper Miocene | 5.333–11.63 | 2,400 | 2,917 | 33 | -0.46 | 77 |
| Middle Miocene | 11.63–15.98 | 1,347 | 1,615 | 22 | -0.23 | 78 |
| Lower Miocene | 15.98–23.04 | 860 | 1,049 | 17 | -0.33 | 70 |
| Oligocene | 23.04–33.9 | 272 | 325 | 0 | -0.33 | 78 |
| Upper Eocene | 33.9–37.71 | 167 | 198 | 0 | -0.27 | 73 |
| Middle Eocene | 37.71–48.07 | 181 | 211 | 0 | -0.33 | 72 |
| Lower Eocene | 48.07–56 | 167 | 195 | 0 | -0.38 | 70 |
| Upper Paleocene | 56–61.66 | 118 | 134 | 0 | -0.41 | 68 |
| Upper Cretaceous | 66–100.5 | 113 | 133 | 0 | -0.44 | 74 |

Slices below Oligocene were mapped only because they reach ≥ 100 wells (PLAN 2.5). Lower Paleocene (68), Lower Cretaceous (74), Upper Jurassic (30) and Middle Jurassic (4) did not and are not mapped. The sanity checks are reported, not "fixed": every slice has the expected negative correlation, and the weakest agreement is in the Lower Miocene and older slices.

Coverage and exclusions (`coverage.csv`, `reconciliation.csv`):
- 7,512 reports have ≥ 1 ecozone interval; **7,220 (49.0%) have none** and cannot contribute. Of the 7,512, 7,316 have dated picks after the DATA_ drops (PLAN said 7,328; the 12 difference is those DATA_ drops) and 196 have none. 129 of the 7,316 are zero-sample reports.
- Pieces with no slice: 6,585 UNDATED_ABOVE_FIRST_PICK, 308 UNDATED_NO_PICKS (4,349 wells have undated rows), 830 AGE_ORDER_REVERSED (433 wells), 47 in strings outside any slice (30 wells: Holocene, Triassic, Paleozoic and a Jurassic string with no series).
- Code 0: 1–5 wells per slice have code 0 as the dominant code (20 wells in the Pleistocene have any code-0 piece). 53 intervals sit between codes ≥ 4 and are flagged as possibly transported terrestrial material. With so few code-0 wells, no shoreline is drawn.
- Area within 10 km of a well with a call: 152,624 km² (Pleistocene) down to 26,768 km² (Upper Cretaceous); within 25 km: 263,600 and 110,188 km².
- Reconciliation closes: 28,321 intervals, 40,235 pieces, MD thickness exact per interval (asserted in the script).

## Files
| File | Contents |
|---|---|
| `ecozone_legend.csv`, `legend_tests.md`, `out/ref/boem_ecozone_colors.csv` | Gate 0 |
| `build_gde.py` | The whole build |
| `gde_pieces.parquet` | One row per interval piece (audit trail) |
| `gde_well_picks.parquet` / `.csv` | One row per well × slice, plus UNDATED / AGE_ORDER_REVERSED / OTHER_UNSLICED rows |
| `coverage.csv`, `reconciliation.csv`, `wells_per_slice.csv`, `slice_spans.csv`, `age_string_slice.csv` | Counts and the slice definition |
| `gde_maps/<slice>.png`, `<slice>_without_zero_sample.png` | Static maps with legend, caption and coverage layer (grey dots = wells with no call in the slice) |
| `gde_maps/index.html` + `data/` | Slice selector (MapLibre 4.7, OpenFreeMap positron); wells link to `../../atlas/index.html#w=<api10>`. Needs network for the basemap |
| `build_log.txt` | Console log of the last run |

## Checks done
- Gate 0 text and colours verified against the PDF by the script.
- `grep` of `build_gde.py` finds no typed Ma values; slice ages come from `age_map.csv` only (the legend CSV holds metres, not ages).
- HTML opened in headless Chromium (Playwright, request interception, no server): 2,711 Pliocene wells rendered, no console errors, tabs switch.
- Independent re-derivation: see "Independent review" below.

## Independent review (`paleo-qa-reviewer`, current build, 2026-12-11)
All seven items PASS, re-derived from source without importing `build_gde.py`: reconciliation (14,732 / 197,059 / 28,321 / 10,620 wells); wells per slice for all 15 slices; undated (4,349 wells), reversed (433), other-unsliced (30); picks used 114,533; code-0 (237 intervals / 189 reports) and the 53 transported-terrestrial intervals (54 pieces); 20 of 20 random pieces traced (seed 123) and MD thickness closes for all 28,321 intervals; zero-sample = 3,872 flagged not dropped; no typed ages; legend codes, depths and the five ramp colours match. One difference: the reviewer gets 40,367 pieces against 40,372 here (5 reports where this build keeps a same-slice split inside an interval); not an error. `pos_picks_dropped_disagree` in `reconciliation.csv` is a would-have-been-dropped counter.
Not checked by the reviewer: PNG/HTML rendering, interpolation and masked areas, Spearman and agreement columns, median/dominant codes and the displaced-fauna and REPORTS_DISAGREE flags, `legend_tests.md`, PDF colours and sha256, and the validator run itself.

## EQ MMS = N reports
Decision 2026-12-11: note it on the maps, otherwise ignore. Every PNG caption and the HTML footer say that the 168 reports with ECOZONE EQ MMS = N have a markedly shallower code mix and are kept, not separated.

## Open questions
1. A shoreline once enough code-0 wells exist. (BOEM chronozone slices and the sands overlay are done: see v2 below.)


## v2 (2026-12-12): BOEM chronozone slices and the sands overlay
Plan: `out/chronozone/PLAN.md` with the user rulings of 2026-12-12 (one PR; 100-well minimum; keep boundary markers in the extract's zone; play classes A Progradational, B Fan, C Carbonate, Other; reproject NAD27; sands with no converted MD are left out of the environment table).

### Rerun
```
out/parsed/venv/bin/python -I out/gde/build_gde.py                          # epoch slicing, outputs in out/gde/ (unchanged)
out/parsed/venv/bin/python -I out/gde/build_gde.py --slicing chronozone     # outputs in out/gde/chronozone/
```
Each run ends with `sands_overlay.py` (skipped, with a message, if `data/atlas_2023/` is missing). Needs `pyproj` (installed into `out/parsed/venv`). Run the two slicings one after the other, not together (a parallel run stalled here). **Rerun rule:** `age_map.csv` gained three columns (`chronozone`, `chronozone_source`, `chronozone_note`), so `depth_qa.py`, the epoch `build_gde.py`, `out/atlas/build.py` and `sand_vs_paleo.py` were rerun on 2026-12-12: every tracked output is byte-identical (the atlas differs only in its build timestamp).

### Chronozone slicing (`--slicing chronozone`)
- A slice is one BOEM chronozone (code-list order from `out/ref/boem_chronozones.csv`, name = code + description). Only `stage_pick` rows with ICS ages **and** a chronozone in `age_map.csv` take part (CHART_EXACT and CHART_SYNONYM rows; 387 strings, 90,612 rows). Other picks are ignored. Everything else follows the epoch method unchanged (carry downward, UNDATED, AGE_ORDER_REVERSED, pieces, calls, flags, zero-sample handling, 10 km mask, shelf edge, ramp).
- A slice's age label is **derived** (min top, max base of its tagged age_map rows, ICS) and always shown as "approx., from tagged markers". Spans overlap between neighbouring zones because rows carry whole-stage spans. The chart's printed ages are never used. (`slice_spans_chronozone.csv`)
- Reconciliation closes as in the epoch run: 14,732 reports, 197,059 rows, 28,321 intervals (46,574 pieces). Drop-out is in `coverage_chronozone.csv`: 24,226 of 114,838 dated stage-pick rows are ignored (no chronozone), and 361 of 14,419 reports with dated picks have no tagged pick at all.
- 17 zones have ≥ 100 wells and are mapped (wells): PLM 1,495 · PLL 2,608 · PU 2,554 · PL 2,049 · MUU 1,994 · MLU 1,259 · MUM 999 · MMM 1,013 · MLM 743 · MUL 544 · MML 603 · MLL 390 · OU 239 · OL 154 · EU 133 · EM 158 · EL 134. Not mapped: PLU 18, LU 82, LL 3, KUU 86, KLU 63, KUL 43, KML 36, KLL 36, JU 19, JM 4 (`wells_per_slice.csv`).
- The viewer `gde_maps/index.html` has an Epoch | BOEM chronozone switch (`?slicing=chronozone`).

### Sands overlay (both slicings)
- **Source:** BOEM Sands Atlas 2023 (`data/atlas_2023/`), all 13,434 sands. A sand's slice is its CHRONOZONE (chronozone mode) or the epoch + series read from its chronozone description text (epoch mode). Counts close: `sands_slice_counts.csv` (chronozone mode: 13,392 in mapped slices, 41 in unmapped slices, 1 blank chronozone; epoch mode: 13,405 / 28 / 1). No sand has a group chronozone.
- **Datum:** sand LAT/LONG are NAD27 and are **reprojected to WGS 84** with PROJ (`pyproj`, approximate Helmert transform, no grid files: median shift 32 m, max 47 m). The paleo header lat/lon (the GDE wells) has no stated datum and is used as is, so the two layers can differ by that order.
- **Play classes** (`play_classes.csv`, from `make_play_classes.py`): the user's grouping of the 37 play types, with the `plays.csv` descriptions beside each type. A = P1 (8,735 sands), B = F1, F2, X2, F3, X5 (3,019), C = B1, B2–B7, BC1, BC6 (15), Other = the rest (1,664) plus the one sand with a blank play type. Marks: shape per class (circle, triangle, square, cross), outline colour from the first three validated categorical slots, Other neutral grey. Palette validation (`--pairs all`, surface #F4F2EC):
```
Palette (light, surface #F4F2EC, categorical): 3 slots
  [PASS] Lightness band         all 3 inside L 0.43–0.78
  [PASS] Chroma floor           all 3 >= 0.1
  [PASS] CVD separation         worst all-pairs #00b894↔#f47230 ΔE 12.6 (deutan) · tritan 10.8
  [PASS] Normal-vision floor    worst all-pairs #00b894↔#257de0 ΔE 23.0 (normal)
  [WARN] Contrast vs surface    below 3:1 — relief required (visible labels or table view): [["#f47230",2.57],["#00b894",2.26]]

  → ALL CHECKS PASS  (CVD in the 6–8 floor band is legal ONLY with secondary encoding: direct labels, gaps, or texture)
  scope: categorical palettes only. For a lone status/text color check text contrast with this script's apca() or contrast(); for a sequential ramp, lightness monotonicity.
```
  The contrast WARN is covered by the legend and popup labels; blue circles (class A) are low-contrast on the blue ramp.
- **Files:** `gde_maps/<slice>_sands.png` (same caption plus the sands note), `gde_maps/data/<slice>_sands.json` (popup fields: sand, field, play, type, class, SD_TYPE, thickness, volumes as reported with no units, discovery well; discovery wells link to `../../atlas/index.html#w=<api10>`), `sands_meta.json`.
- **Viewer:** "BOEM sands" toggle per slice with class checkboxes.

### Reservoir environment table (`sands_environment.csv`, `sands_environment_crosstabs.md`)
- One row per discovery-well sand with a converted MD (3,540 of 4,852; `SS_BELOW_TD` sands, 146, are inspected in `out/chronozone/ss_below_td_inspect.md` and stay without depth). Ecozone at the sand top comes from `out/atlas/depth_rules.py` (first report with an ecozone; `REPORTS_DISAGREE_ECOZONE` when reports differ); 2,037 sands have an ecozone because 49% of reports have no ecozone intervals.
- Signed distance to the approximate shelf edge of the sand's slice (km, positive basinward; sign from the class of the nearest well with a call; flag BEYOND_MASK_NEAREST_WELL). Share basinward by play class (chronozone slices): A 29.8%, B 80.2%, Other 20.9% (epoch slices: A 30.9%, B 80.8%, Other 22.5%). Crosstabs: play class x ecozone, chronozone x ecozone, original BOE (as reported, no unit) by ecozone.

### Validation
- `out/chronozone/sand_chronozone_validation.md`: sand's chronozone vs the age_map chronozone of the pick above its top: 68.4% the same zone and 97.7% the same or an adjacent zone (3,292 testable rows; 579 rows drop out because the pick above has no chronozone). `out/chronozone/age_map_coverage.md`: coverage, order sanity and the byte-identity check of the original age_map columns.
- Held synonym: of the 17 accepted synonyms, "Menardella miocenica = Gyroidina miocenica [MMM]" is not applied (see `out/age/taxon_synonyms.csv`).
