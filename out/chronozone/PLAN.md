# Plan B: BOEM chronozones in age_map → chronozone GDE slices + sands on the GDE maps

Written 2026-12-12 for a separate Claude instance; sections 0, 1 and 6 re-checked against the repo later the same day (09:40 MST, branch `sands-atlas-ingest`). Covers two ideas:
- (4) add a BOEM chronozone to `out/age/age_map.csv`, which unlocks GDE v2 (chronozone time slices);
- (5) put reservoir sands and plays on the GDE maps, with a reservoir-environment table.

Read `CLAUDE.md` first; it overrides this plan. **Plan A** (`out/sands/PLAN.md`) ingests the Sands Atlas and must ship its step 1 before this plan starts; see section 6.

## 0. Gate (check before anything else; stop if it fails)
- `data/atlas_2023/README.md`, `sands.csv` (13,434 rows), `xref.csv` (69,800), `plays.csv` (119), `chronozones.csv` (50) and `out/ref/boem_chronozones.csv` exist (Plan A step 1).
- `out/sands/sands_lib.py` exists with `load_sands()`. `sand_top_md()` is needed only for 5c; if it is not there yet, do 4 and 5a–5b and leave 5c for later.
- `out/age/age_map.csv` exists (CLAUDE.md: stop if missing).
- **State at the 09:40 re-check (all of the above exist, but not all are merged):**
  - Plan A step 1 (data ingest, `load_sands()`) is committed on `sands-atlas-ingest` (c9dde86), **not merged to `main`**.
  - `sand_top_md()` in `sands_lib.py`, `out/atlas/depth_rules.py` and `out/qa/sand_age/` (script, `sand_age_check.csv`, `XCHK_SAND_AGE.csv`, `summary.md`) exist only as **uncommitted working-tree changes** on that branch. Do not start until the owner has committed or merged them; a branch off `main` today would not contain them.
  - `out/chronozone/` itself is untracked.

## 1. Facts already checked (2026-12-12)

- **Chronozone codes:** `2023chronozones` lists 31 single codes from youngest to oldest, from PLU "Upper Pleistocene" to TRL "Lower Triassic", plus 19 group ranges such as "MML-OU". **No ages.** Plan A writes them to `out/ref/boem_chronozones.csv`, the only chronozone code list.
- **Marker definitions:** BOEM chronozones are defined by marker LADs on the BOEM biostratigraphic chart (Witrock et al. 2003; `data/petgeo2018-008_si_003.pdf`). `data/biostrat_chart_extract.md` lists the markers per chronozone (465 names, 27 zones).
  - Caveat from the extract: marker-to-zone assignment came from row positions in a render, so markers near a row boundary can belong to the neighbour.
- **Match to age_map:** 371 of 767 `stage_pick` strings have a `taxon` that exactly matches a chart marker after normalisation (lower case, punctuation stripped). They cover 77,674 of 114,968 stage-pick rows (68%).
  - Most misses are renamed genera or spellings, e.g. Menardella vs Globorotalia miocenica, Dentoglobigerina vs Globoquadrina altispira, Fohsella vs Globorotalia fohsi, Hyalinea baltica vs balthica.
- **Time scale:** the chart uses an older scale (Gelasian in the Pliocene, Aquitanian base 23.80). Its printed ages are never used; ages stay ICS v2024/12 from age_map.
- **Sands atlas:**
  - 13,434 sands with CHRONOZONE (19 codes), PLAY_NAME/PLAY_TYPE, SD_TYPE (G/O/B), discovery WELLAPI, SS (subsea), THK, LAT/LONG in NAD27.
  - PLAY_TYPE values: P1 8,735, F1 1,967, A1 1,149, F2 992, R1 204, S1 191, …
  - `plays.csv` has PLAY_NAME_DESCRIPTION for all 119 plays; use it, never guess what a play type means.
- **Sand–paleo agreement** (superseded the earlier rough 78.5% of 3,854; now measured by `out/qa/sand_age/summary.md`, the validation reference for this plan):
  - 4,852 sands have a discovery well in the dump (2,633 wellbores); **3,540** have a converted sand-top MD in at least one report. Depth flags: SS_BELOW_TD 178 (no MD), NO_TVD_PAIRS 745, DEPTH_OUT_OF_RANGE 615, MD_EXTRAPOLATED 364 (rows, not sands).
  - Per sand, best class: AGREE_SERIES 2,519; AGREE_EPOCH 381; CONVENTION_GELASIAN 223; NEAR_PICK 8; CONFLICT 175; NOT_TESTABLE 1,546.
  - Epoch-level agreement, first testable report per sand: **87.1%** of 3,306 sands; **94.0%** if the Gelasian/Pliocene convention counts as agreement.
  - These are cross-check observations, not errors. Zero-sample reports (AMBIG_ZERO_SAMPLE_RANGE) are kept and counted apart there, as CLAUDE.md requires.
  - So 5c can cover at most about 3,540 sands, not all 13,434, and the sand overlay in 5b (all 13,434 at LAT/LONG) is a larger set than the ecozone-at-top table.
- **Current GDE** (`out/gde/README.md`):
  - epoch (+ series) slices from age_map;
  - masked nearest-well surface;
  - approximate shelf edge per slice in `out/gde/gde_maps/data/<slice>_shelf.json`;
  - colour ramp of 5 steps (user decision 2026-12-11), code 0 tan;
  - viewer `out/gde/gde_maps/index.html` with search and filters.

## 2. Idea 4: chronozone column in age_map (via the `age-parser` agent)

Run this through the **age-parser** agent, which owns `out/age/`. Other agents must not edit age_map.

1. Add these columns to `age_map.csv`, **appended at the end; every existing column and row stays byte-identical**:
   - `chronozone`: a single code from `out/ref/boem_chronozones.csv`, or blank;
   - `chronozone_source`: CHART_EXACT | CHART_SYNONYM | NONE;
   - `chronozone_note`.
2. Rules:
   - Only `kind == stage_pick` rows can get a chronozone.
   - A row gets one only if its taxon (and event such as "acme", "coiling change" where the chart lists one) matches a chart marker in `biostrat_chart_extract.md` (CHART_EXACT), or matches through a synonym (CHART_SYNONYM).
   - Otherwise leave it blank with NONE. **Never infer a chronozone from the ICS age or stage.** Chronozones are marker-defined, and an age-based fill would be a second chronostratigraphic table, which CLAUDE.md forbids.
3. **Synonyms:** `out/age/taxon_synonyms.csv` with `chart_name, dump_name, reason, status`.
   - `reason` states the nomenclature change, e.g. "genus Menardella for Globorotalia menardii group".
   - Every row starts as `status = PROPOSED`. Present the list to the user and use only rows they mark ACCEPTED. Until then, CHART_SYNONYM rows are written with the synonym status in `chronozone_note`.
4. **Boundary markers:** for each matched marker, check its position on the chart PDF itself (text layer y-coordinates vs the derived row boundaries). If within one text line of a boundary, add "BOUNDARY_MARKER" to `chronozone_note`. Do not move markers between zones on your own; list them for the user.
5. **Documentation:**
   - Update `out/age/README.md` (new columns, rules, counts).
   - Update `.claude/agents/age-parser.md` to list the new columns, and while there the kinds `lithostratigraphic_unit` (35 strings in age_map) and `provincial_unit` (13). Confirmed 2026-12-12: line 20 of the agent file lists only stage_pick | local_marker | sample_boundary | sample_gap | lithology_fauna | structure_surface | placeholder | other, so the age_map already uses two kinds the agent does not document.
6. **Checks:**
   - Diff all original columns against the previous age_map: identical.
   - Report coverage: strings and rows with a chronozone, by source, and per chronozone.
   - **Order sanity check:** for each chronozone, the min top and max base of its tagged rows' ICS ages should follow the code-list order (youngest first). List overlaps as observations; don't fix them. These derived spans are for checking only, never stored as ages.
   - **Validation against the sands:** for the 3,540 discovery-well sands with a converted MD (`sands_lib.sand_top_md`, flags as in `out/qa/sand_age/sand_age_check.csv`), compare the sand's chronozone with the chronozone of the paleo pick above it (via `depth_rules.py`, not a re-implementation). Report the agreement rate next to the epoch-level 87.1% / 94.0% in `out/qa/sand_age/summary.md`. Only picks with a chronozone can be tested, so report how many sands drop out for that reason, separately from NOT_TESTABLE. This tests the mapping against BOEM's own assignments. Write results to `out/chronozone/`, not into `out/qa/sand_age/` (not ours to edit).
7. **Rerun rule (CLAUDE.md):** age_map changed, so rerun `out/qa/depth_qa.py`, `out/gde/build_gde.py`, `out/atlas/build.py` and, if present, `out/qa/sand_age/sand_vs_paleo.py`.
   - Their outputs must be identical apart from timestamps, because no age changed. Prove it with diffs.
   - Do **not** edit the atlas or sand QA code. If Plan A's PR is open, say in this PR that it needs a rerun after merge.

## 3. Idea 5: chronozone slices and sands on the GDE maps (`out/gde/`)

### 5a. Chronozone slicing mode
1. `build_gde.py --slicing chronozone`. The default stays `epoch`; the current outputs are unchanged.
2. **Age framework in this mode:**
   - only picks whose age_map row has a chronozone take part; the slice of a segment is that chronozone;
   - picks without one are ignored. Report how many picks and reports drop out, per slice, in `coverage_chronozone.csv`.
   - Everything else follows the existing GDE method unchanged: carry downward, UNDATED, AGE_ORDER_REVERSED, pieces, well calls, flags, zero-sample handling, the 10 km mask, the shelf edge and the ramp palette.
3. **Slices:**
   - order = code-list order; names = chronozone code + description;
   - map only zones with ≥ 100 wells, listing the rest with counts;
   - a slice's age label, if shown, is the derived min top – max base of its tagged age_map rows, labelled "approx., from tagged markers (ICS)". Never use the chart's printed ages.
4. **Outputs** in `out/gde/chronozone/`: same file set as the epoch run, plus `slice_spans_chronozone.csv`. The viewer gets a slicing switch (epoch | chronozone).

### 5b. Sands overlay (works in both modes)
1. **Assigning sands to a slice:**
   - in chronozone mode, a sand's slice is its CHRONOZONE;
   - in epoch mode, translate CHRONOZONE description text to epoch + series (same text rule as Plan A step 2), then to the GDE epoch slice;
   - group chronozones (with "-") never occur in sands; if one appears, leave it unassigned and count it.
2. Points at sand LAT/LONG (NAD27; GDE wells use header surface lat/lon with datum unstated, so state the mismatch in README; no reprojection in v1).
3. **Play classes:**
   - group play types into **at most 3 classes plus "Other"**, the dataviz all-pairs cap for scatter forms;
   - base the grouping on `plays.csv` PLAY_NAME_DESCRIPTION text and write it to `out/gde/play_classes.csv` (play_type → class, with the description that justified it);
   - mark encoding: shape per class, outline colour from the first three validated categorical slots. Run the validator `--pairs all` against the map surface and paste the output in README. The ecozone ramp stays as is.
4. **Viewer:**
   - toggle "BOEM sands" per slice;
   - popup with sand, field, play, type, THK, volumes (as reported, no units) and discovery well;
   - discovery wells link to `../../atlas/index.html#w=<api10>`.
5. **PNGs:** an extra version per slice, `<slice>_sands.png`, with the same caption plus "Sands: BOEM Sands Atlas 2023, discovery-well locations".

### 5c. Reservoir environment table (needs `sands_lib.sand_top_md`)
1. For each discovery-well sand with a converted MD, take the ecozone at the sand top, using `out/atlas/depth_rules.py` from Plan A, not a re-implementation.
2. Write `out/gde/sands_environment.csv` with one row per sand: chronozone, play class, SD_TYPE, MD, ecozone code + label, and flags.
3. Add crosstabs to README: play class × ecozone, chronozone × ecozone, and BOE (original, as reported) summed by ecozone.
4. **Shelf-edge position:** for sands in a slice with a shelf-edge line, record the signed distance to the line (landward or basinward, km) in `sands_environment.csv`. Report the share of each play class that sits basinward.

## 4. Acceptance checks
- age_map: original columns byte-identical; new columns documented; synonym rows all PROPOSED or ACCEPTED by the user, none silently used.
- No typed ages; no chronozone inferred from age; no chart-printed ages (grep build_gde.py and any age-parser script).
- Downstream reruns identical (diffs attached or summarised).
- Chronozone-mode reconciliation closes like the epoch run (14,732 reports / 197,059 rows / 28,321 intervals), and pick drop-out is reported.
- Sands overlay counts: total 13,434; assigned per slice; unassigned with reason.
- Palette validator output for play classes in README.
- Browser check of the viewer (slicing switch, sands toggle, popups, links). Playwright with cached Chromium `~/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome`, request interception, no background server.
- `paleo-qa-reviewer`: re-derive chronozone coverage from age_map + chart extract, wells per chronozone slice, sands per slice, and 20 random sands' ecozone at top.

## 5. Questions for the user (defaults in brackets; proceed on defaults except item 1)
1. **Synonym list:** review `out/age/taxon_synonyms.csv` and mark rows ACCEPTED. [Required before CHART_SYNONYM rows count. Until then only CHART_EXACT feeds chronozone slices.]
2. Boundary markers flagged near a chart row edge: keep the extract's zone [yes], or decide each one?
3. Minimum wells for a chronozone slice to be mapped: [100].
4. Play classes: derive ≤ 3 + Other from the play descriptions [yes], or do you have a preferred grouping?

## 6. Coordination with Plan A
- **Plan B owns:** `out/age/*` (through age-parser), `out/age/taxon_synonyms.csv`, `.claude/agents/age-parser.md`, `out/gde/*`, `out/chronozone/`.
- **Plan B does not edit:** `data/atlas_2023/`, `out/ref/boem_chronozones.csv`, `out/sands/`, `out/qa/sand_age/`, `out/atlas/*`. Read and import from them only.
- **Start after Plan A is committed and merged** (Gate 0). Idea 4 and 5a–5b need only step 1 (committed, unmerged); 5c and the step 6 validation need `sands_lib.sand_top_md`, `out/atlas/depth_rules.py` and `out/qa/sand_age/` (uncommitted today, so Plan A PR 2).
- Work on its own branch off `main` once those are in. If the owner wants to start earlier, branch off `sands-atlas-ingest` instead and say so in the PR, since the PR would then carry Plan A's commits. Two PRs: (i) age_map chronozone column with reruns; (ii) GDE chronozone mode + sands overlay.
- **Rerun list (step 7) now includes** `out/qa/sand_age/sand_vs_paleo.py`, which exists today; the "if present" no longer applies.
