# Plan A: BOEM Sands Atlas 2023 → data source, atlas well views, sand-age cross-check

Written 2026-12-12 for a separate Claude instance. Covers three ideas: (1) ingest the atlas as a tidy data source, (2) show reservoir sands in the atlas well views, (3) check BOEM sand chronozones against the paleo picks. Read `CLAUDE.md` first; it overrides this plan. **Plan B** (`out/chronozone/PLAN.md`, chronozones in age_map + GDE) runs in parallel and depends on step 1 here; see section 6.

## 1. Facts already checked (2026-12-12)

Source: `data/2023 Atlas Update.zip` (16 MB, uploaded by the user). Contents:

| File in zip | What |
|---|---|
| `2023 Atlas Update.xlsx` | Sheet "EOGR Sand Atlas": **13,434 sands × 80 cols**, one row per sand, unique SAND_NAME |
| `2023 Atlas Update.accdb` | Tables `2023sands` (the same sands; **access-parser fails on it**, so use the xlsx), `2023xref_oper-comp` (69,800 × 11), `2023chronozones` (50 × 2), `2023plays` (119 × 5) |
| `2023_GulfOfAmerica_GasAndOilSandsAtlas.zip` | `…_2023.gdb.zip`: one point layer, 13,434 features, **EPSG:4267 (NAD27)**, same attributes as the sheet; plus `GOA_GasAndOilSands_2023.html` (metadata; its text did not parse, so units are unconfirmed) |
| `Accessing …geodatabase.pdf` | ArcGIS how-to only; no field definitions |

Sands sheet:
- **Key fields:** SAND_NAME, WELLAPI (discovery well, API12), BOEM_FIELD, SAND, CHRONOZONE, PLAY_NUM, PLAY_NAME, PLAY_TYPE, SD_TYPE, FCLASS, FSTAT, WDEP, SS, THK, POROSITY, SW, PERMEABILITY, ORIGINAL/CUM/RESERVES OIL, GAS and BOE, LAT and LONG, among others.
- **Value counts:**
  - SD_TYPE: G 8,770 · O 2,402 · B 2,262.
  - CHRONOZONE: 19 distinct codes, none of them group ranges.
  - SS: 664–30,759, median 8,490 (subsea, **assumed ft, positive down**).
  - THK median 17.9; POROSITY 0.10–0.40; SDYEAR 1947–2023.

Cross-reference table (`2023xref_oper-comp`):
- **Columns:** BOEM_FIELD, LEASE, AREA_CODE, BLOCK_NUMBER, WELL_API, PIC, WELL, PLAY, SAND, OPER_RES, OPER_NAME.
- **Size:** 28,432 wellbores. 98.4% of rows match a sands row on (BOEM_FIELD, SAND).
- **No depth column.**
- **Duplicates:** 5,588 exact duplicate rows; 12,728 duplicates on (WELL_API, BOEM_FIELD, SAND).
- **PIC** values S01, S02, D01, D02, S03… **meaning unknown**; show them raw, never interpret.

Chronozones table: 31 single codes (PLU … TRL, with descriptions such as "Lower Upper Miocene") and 19 group ranges ("MML-OU", described "05_Lower Miocene to Upper Oligocene"). **No ages.**

Joins to the paleo dump (`out/parsed/header.parquet`, api12):
- **Discovery wells:** 4,852 sands have their WELLAPI in the dump. 4,162 of them have ≥ 2 paleo rows with TVD > 0, so their depth can be converted to MD.
- **Cross-reference:** 4,887 dump wellbores (5,253 wells by API10) have ≥ 1 sand, median 2 per wellbore.

Rough test (DEF picks, TVDSS = TVD − RKB, epoch level):
- The sand's CHRONOZONE agrees with the paleo pick above the sand top in **78.5%** of 3,854 sands.
- Disagreements are almost all Pleistocene ↔ Pliocene (atlas Pleistocene under a paleo Pliocene pick: 337; atlas Pliocene under a paleo Pleistocene pick: 311).
- BOEM's chart puts the Gelasian in the Pliocene, while age_map (ICS) puts it in the Pleistocene, so part of this is convention.

Housekeeping: `data/IHL_Sale_BBG3_30_Day.accdb` and `data/IHL-Introduction_0.pdf` are byte-identical (sha256) to the copies in `data/ihl_bbg3/`.

## 2. Step 1: ingest (idea 1)

Create `data/atlas_2023/`, following the `data/ihl_bbg3/` pattern:

1. Move the zip into the folder unchanged (`data/atlas_2023/2023 Atlas Update.zip`). Extract into `data/atlas_2023/raw/`, including the inner gdb zip.
2. Script `data/atlas_2023/export.py`, run with `out/parsed/venv/bin/python -I`. Install `access-parser openpyxl pyogrio` into the venv and note it in the README. Export with all values as text and whitespace stripped:
   - `sands.csv` from the xlsx sheet (13,434 rows);
   - `xref.csv` from `2023xref_oper-comp` (69,800 rows, duplicates kept, plus a `src_row` column);
   - `chronozones.csv` (50);
   - `plays.csv` (119).

   Cross-check sands.csv against the gdb attribute table: same 13,434 SAND_NAMEs, same CHRONOZONE and WELLAPI per sand. Stop on mismatch.
3. Write `out/ref/boem_chronozones.csv` with `code, description, kind (zone|group), order` from the chronozones table:
   - `order` = table order for zones (youngest first, as listed);
   - groups keep their "NN_" prefix as the order;
   - comment header with source file and sha256.

   **No ages.** This is the single chronozone code list for the repo; Plan B extends usage, not this file.
4. `data/atlas_2023/README.md`: source (user upload 2026-12-12; BOEM Sands Atlas 2023 update), sha256 of every raw file, row counts, key fields, caveats.
   - Caveats: SS units and sign assumed; volume units unconfirmed; NAD27; xref duplicates; PIC uninterpreted; discovery-well-only depth.
   - Commit policy as for ihl_bbg3: commit CSVs + README + export.py; leave the binaries (zip, xlsx, accdb, gdb) untracked.
5. **Housekeeping (ask the user first; default: remove):** verify the two root-level IHL duplicates are hash-identical to `data/ihl_bbg3/`, then delete the root copies and say so in the summary.

## 3. Step 2: sand-age cross-check (idea 3); build it before the views

Shared helper module `out/sands/sands_lib.py`, imported by both this step and step 3:
- **`load_sands()`** returns sands, xref, plays, chronozones as DataFrames. The xref is grouped to one row per (api12, BOEM_FIELD, SAND), with `n_rows`, the set of PIC, OPER_RES, OPER_NAME and `src_rows`. Rows whose (field, sand) is not in sands get flag SAND_NOT_IN_SANDS_TABLE.
- **`sand_top_md(sand, report)`** converts SS to MD for the discovery well:
  - TVDSS = TVD − RKB, using the header `rkb_elevation`;
  - interpolate MD from the report's own (TVD, MD) pairs with TVD > 0, linear;
  - no extrapolation beyond 500 ft outside the pair range; else no depth, flag DEPTH_OUT_OF_RANGE;
  - fewer than 2 pairs → no depth, flag NO_TVD_PAIRS.

  First validate the sign and units: SS must be < header TVD − RKB for ≥ 99% of discovery-well sands. If not, stop and report: the units/sign assumption is wrong.
- **Age and ecozone at a depth:** reuse the atlas functions, don't re-implement them. That is the IHL "age at top" rule (dated stage pick directly above, carried down; one pick per MD: AT over IN, DEF over POS, narrower span; DATA_PICK_* rows dropped) and the "ecozone at top" rule, both documented in `out/atlas/README.md`. Factor them out of `out/atlas/build.py` into `out/atlas/depth_rules.py` and import them from both places. The atlas output must stay byte-identical; check by rebuilding and diffing `data/`.

Script `out/qa/sand_age/sand_vs_paleo.py`, writing to `out/qa/sand_age/`:
1. For every sand whose discovery well is in the dump, and each report of that wellbore, compute the sand top MD and the paleo age at that MD.
2. Translate the sand CHRONOZONE into an epoch + series label **from its description text** in `out/ref/boem_chronozones.csv`:
   - "Lower Upper Miocene" → epoch Miocene, series Upper;
   - "Upper Pleistocene" → Pleistocene, Upper.

   Text parsing only, no ages. Compare it with age_map's `epoch` and `series` of the pick above.
3. Classes, first match wins:
   - **NOT_TESTABLE**: no depth, no pick above, or a group chronozone;
   - **AGREE_SERIES**: same epoch and series;
   - **AGREE_EPOCH**: same epoch, different series;
   - **CONVENTION_GELASIAN**: the age_map stage of the pick is Gelasian and the chronozone is Pliocene (PU or PL);
   - **NEAR_PICK**: sand top within 200 ft below a pick whose epoch or series matches the chronozone (boundary placement);
   - **CONFLICT**: everything else.
4. Outputs:
   - `sand_age_check.csv`: one row per sand × report, with the sand, chronozone, description, MD, pick string and line, age_map epoch/series/stage, class, depth flags;
   - `summary.md`: counts per class, crosstab of atlas epoch vs paleo epoch, and the rough 78.5% figure re-derived;
   - `XCHK_SAND_AGE.csv` in the standard flag format (`api12, report_id, code, md_a, md_b, value_a, value_b, note`) for CONFLICT and CONVENTION_GELASIAN rows. Codes XCHK_SAND_AGE_CONFLICT and XCHK_SAND_AGE_CONVENTION.

   These are **cross-check observations, never data errors**; the note names the sand and chronozone.
5. Do not touch `out/qa/depth_qa.py`, `out/qa/flags/` or `out/age/`.

## 4. Step 3: sands in the atlas well views (idea 2)

Changes in `out/atlas/build.py` and `index.html`, following the IHL pattern (optional input; without `data/atlas_2023/` the atlas builds as before and says "Sands atlas not loaded"):

1. **Detail shards:** per report, `sands: [[field, sand, sand_name, chronozone, play_name, play_type, sd_type, is_discovery, top_md|null, thk, por, perm, sw, orig_boe, cum_boe, res_boe, pic_set, oper_res, n_rows, age_idx, age_flag, eco_code, xchk_class, src_rows], …]`.
   - Depth, age and ecozone only for discovery-well sands with a converted MD.
   - Other sands are listed with "depth not in atlas for this well".
2. **wells.geojson:** `sn` (sands count) and `sp` (play types present). **meta.json:** sands counts, play-type descriptions (from plays.csv, not invented), chronozone descriptions, caveats.
3. **Panel: "Reservoir sands (BOEM Sands Atlas 2023)"** section after Hydrocarbons.
   - Table sorted by MD, then field and sand: sand · chronozone (code + description) · play · type · MD/THK · porosity / perm / Sw · volumes (as reported, no unit labels) · age at top · ecozone · cross-check class · PIC (raw) · source.
   - Discovery sands are marked.
4. **Age-depth chart:** a sand track beside the HC track. Bars at top MD with height THK, using the IHL type colours for O/G/B (`meta.ihl.colors`) with a different mark (hatched or narrow) so sands and IHL intervals are distinguishable. Tooltip shows the fields above.
5. **Map:** chip "Has atlas sands" with a play-type selector (live count). Point colours unchanged.
6. **Issues:** a fourth group "Cross-checks with BOEM sands atlas", loaded from `out/qa/sand_age/XCHK_SAND_AGE.csv`. Extend the group handling so an unknown prefix can never crash the build (the current code keys flags on DATA/GEO/AMBIG).
7. **What to expect page:** a Sands Atlas subsection. Depth only at discovery wells; SS converted with RKB and TVD/MD pairs; units assumed; NAD27; xref duplicates grouped; PIC uninterpreted; BOEM chronozones are marker-defined, so boundaries differ from ICS (Gelasian).

## 5. Acceptance checks

- Ingest counts: 13,434 / 69,800 / 50 / 119. Sands match the gdb attributes.
- Matched counts reproduce section 1: 4,852 discovery sands in the dump; 4,887 wellbores / 5,253 wells with ≥ 1 sand. If they differ, explain why.
- SS sign/units check passes (≥ 99%), and the number of sands with converted MD is reported (expect ≈ 4,162 before range flags).
- The atlas rebuilt after the `depth_rules.py` refactor (before adding sands) is byte-identical to the current `out/atlas/data/`.
- The existing build_report checks (11 counts + IHL closure) still pass. New sands section: rows = grouped + duplicates; matched + unmatched = total.
- No typed ages anywhere (grep). Chronozone → epoch/series comes only from description text.
- Browser test, using the atlas Playwright approach (cached Chromium `~/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome`, request interception, no background server):
  - chip and count;
  - a discovery well with sand bars;
  - a non-discovery well with the sand list;
  - an XCHK conflict in Issues;
  - no console errors.
- `paleo-qa-reviewer`: re-derive ingest counts from the raw xlsx/accdb, the matched counts, the class counts, and 20 random sands (MD conversion and pick above).

## 6. Coordination with Plan B

- **Plan A owns:** `data/atlas_2023/`, `out/ref/boem_chronozones.csv`, `out/sands/`, `out/qa/sand_age/`, `out/atlas/*`. Plan A does **not** edit `out/age/` or `out/gde/`.
- **Step 1 ships first** as its own PR (ingest + `boem_chronozones.csv` + `sands_lib.load_sands`); Plan B is gated on it. Steps 2–3 follow in a second PR.
- If Plan B has changed `out/age/age_map.csv` by the time you build (it may add a `chronozone` column; existing columns must be unchanged), rerun the atlas build and sand_vs_paleo. Plan B is told not to edit atlas files.

## 7. Questions for the user (defaults in brackets; proceed on defaults)
1. Remove the root-level IHL duplicates in `data/` after the hash check? [yes]
2. Assume SS is feet subsea, positive down, and volume units unconfirmed (no unit labels)? [yes, verified by the sign check]
3. Show non-discovery sands without depth [yes], or hide them?
