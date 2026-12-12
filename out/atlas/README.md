# Well atlas (MVP)

A static, well-centred map of the GEPALDMP paleo dump: one dot per well (API10). Each well's panel shows its reports, an age-vs-depth chart, issues split into data errors, geological observations and ambiguous cases, the header facts, and every pick with its source line.

## Run
```
out/parsed/venv/bin/python -I out/atlas/build.py      # writes out/atlas/data/ and build_report.md; exits 1 on any FAIL
python3 -m http.server -d out/atlas 8000               # then open http://localhost:8000
```
The page must be served over HTTP: opening `index.html` as a file blocks the data fetches. MapLibre (unpkg) and the basemap (OpenFreeMap) load from the internet.

## Inputs
`out/parsed/*.parquet`, `out/age/age_map.csv` (only source of ages), `out/ref/ics_series.csv`, `out/ref/ics_colors.csv` (official ICS chart colours, read from the v2024/12 chart PDF), `out/ecozone/ecozone_intervals.parquet`, `out/qa/flags/*.csv`, `out/names/operator_map.csv`, `reporter_map.csv`, `out/ref/explorer_stats.json`. Optional: `data/atlas_2023/*.csv` and `out/qa/sand_age/` (BOEM Sands Atlas, see below), `data/ihl_bbg3/*.csv` (BOEM Indicated Hydrocarbon List) and `out/gde/ecozone_legend.csv` (ecozone labels); without the IHL folder the atlas builds as before and says "IHL not loaded". If any of these change, rerun `build.py`.

## Files
| Path | Contents |
|---|---|
| `build.py` | Builds everything in `data/`; decisions are listed in `build_report.md` |
| `depth_rules.py` | Shared depth rules: dated-pick table, age at top, ecozone at top (used by IHL, sands and `out/qa/sand_age/`) |
| `index.html` | The whole front end (plain JS, MapLibre GL 4.7) |
| `data/wells.geojson` | 10,620 points, short keys described in `meta.json` → `keys` |
| `data/ages.json` | The 906 age strings with age_map fields; picks refer to them by index |
| `data/meta.json` | Colour bins, ICS series, operators, flag descriptions, counts |
| `data/detail/NN.json` | Per-well detail, sharded by the last two digits of API10 |
| `build_report.md` | Counts vs the answer key, decisions applied, files |

URL state: `#w=<API10>&r=<report tab index>`, `#expect` for the caveats page.

## Hydrocarbons (IHL), added 2026-12-11
Plan: `out/ihl/PLAN.md`. Intervals from the IHL tables Produced (perforations), Not produced / Qualified and Non-Qualified (pay), joined on API12.
- **Grouping:** one interval = (api12, category, top MD, base MD). Duplicate rows are grouped, volumes summed, flag MULTI_ROW_INTERVAL, every source CSV line kept. No unit is shown for volumes (not stated in the IHL introduction).
- **Age at top:** the dated stage pick directly above the interval top in the same report, carried downward (one pick per MD: AT over IN, DEF over POS, narrower span; DATA_PICK_* rows dropped). Flags: ABOVE_FIRST_PICK (no age), BELOW_LAST_PICK (carried), AGE_ORDER_REVERSED (no age), NO_DATED_PICKS, and BELOW_LAST_SAMPLE (interval top deeper than the deepest paleo row in that report; it is not the header HIGH/LOW SAMPLE range, so it can appear on zero-sample reports). Ages come only from `age_map.csv`.
- **Ecozone at top:** the first ecozone interval of the report with top <= interval top < base; if none, the first with top <= interval top <= base. The second, inclusive pass is deliberate: it labels intervals whose top sits exactly at an ecozone base, and zero-thickness ecozone intervals (top = base; the plan does not state this rule). An exclusive-only rule would drop the label on 3 of 9,986 report-intervals. Labels come from `out/gde/ecozone_legend.csv`.
- **Views:** HC track on the age-depth chart (solid = perforations, outlined = pay; oil green, gas red, condensate amber, both purple), a Hydrocarbons section in the well panel, a coloured square in the picks table, the "Has IHL hydrocarbons" chip with an oil/gas selector, and the surface-to-bottom-hole line for the selected well (NAD27 in the IHL, drawn only for the selected well).
- **Type B** (purple, "Oil and gas (or mixed codes)") = the IHL says both, or the grouped interval carries more than one product code. `ht` on the map points holds the types present (O, G, C, B); the oil and gas selector counts B under both.
- **Data:** `wells.geojson` has `hi` (intervals) and `ht` (types); each detail report has `ihl` and `bh`; the shard has `ihl_other` (intervals on other bores of the well that are not in the paleo dump). Counts, closure checks and the palette validator output are in `build_report.md`.

## Reservoir sands (BOEM Sands Atlas 2023), added 2026-12-12
Plan: `out/sands/PLAN.md`. Data: `data/atlas_2023/` (README there); loader `out/sands/sands_lib.py`; cross-check `out/qa/sand_age/sand_vs_paleo.py` (run it before `build.py`; the build stops if its outputs are missing, and builds as before, saying "Sands atlas not loaded", if `data/atlas_2023/` is absent).
- **Rows per report:** discovery sands (WELLAPI = the bore's API12) plus the xref sands of that API12, grouped on (API12, field, sand) with row count, PIC set, operator set and source rows. Depth, age, ecozone and cross-check class only for discovery sands with a converted MD; the rest read "depth not in atlas for this well".
- **MD:** from `sand_age_check.csv` (SS + RKB -> TVD -> MD through the report's TVD/MD pairs). Sands whose SS is deeper than the wellbore's header TVD - RKB get SS_BELOW_TD and no depth (the 99 % SS check missed: 96.99 %, user decision 2026-12-12; see `out/qa/sand_age/summary.md`).
- **Views:** sands table after Hydrocarbons, an SD track on the age-depth chart (narrow, hatched bars; colour = SD_TYPE O/G/B in the IHL type colours), the "Has atlas sands" chip with a play-type selector, a fourth Issues group "Cross-checks with BOEM sands atlas" (XCHK_SAND_AGE_CONFLICT / _CONVENTION, observations not errors; not drawn on the chart), and a What to expect subsection.
- **Data:** `wells.geojson` has `sn`, `sp` (play types, `|`-delimited) and `fx`; each detail report has `sands` (columns in `meta.sands.cols`). Build report has closure checks (xref rows, discovery sands, age consistency with the check file).

## Not in the MVP
Statistics page, LAS logs, lease and block pages, dark mode, vector tiles.
