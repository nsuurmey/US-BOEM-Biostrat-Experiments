# PALEO AGE string mapping

Source: `out/parsed/paleo.parquet`, column `paleo_age`. Only trailing padding is stripped. Built by `build_age_map.py` (run it with `out/parsed/venv/bin/python`).

Files:
- `distinct_ages.csv` has one row per distinct string: `age_string, row_count, report_count`. A report is API12 + report_id.
- `age_map.csv` has one row per distinct string with the parsed fields.
- `ambiguous.csv` lists the strings that could not be mapped with confidence.
- `taxon_synonyms.csv` (`chart_name, dump_name, reason, status`): dump-to-chart taxon synonyms. Only status ACCEPTED rows (user rulings 2026-12-12) can produce CHART_SYNONYM; PROPOSED rows are never used.
- `chronozone_boundary_markers.csv` (`age_string, chronozone, neighbour_zone, distance_pt`): tagged strings whose chart marker sits within one text line of its chronozone row edge.
- `chronozone_pdf_rows.json`: the chronozone row edges (pt) derived from the chart PDF and the text-line pitch used for the boundary test.
- `build_chronozone.py` adds the chronozone columns. Run it **after** `build_age_map.py`, which rewrites age_map.csv with the 13 base columns only: `out/parsed/venv/bin/python -I out/age/build_chronozone.py`. Checks: `out/chronozone/check_age_map_chronozone.py` -> `out/chronozone/age_map_coverage.md`.

## Age reference
The ages come from the ICS International Chronostratigraphic Chart **v2024/12** (https://stratigraphy.org/ICSchart/ChronostratChart2024-12.pdf, downloaded 2026-12-06). `ics_base_ma` and `ics_top_ma` give the span of the named stage. When no stage is named, they give the span of the named series or epoch. The ± uncertainties are dropped.

## Rules applied
- **Formal stage named**: the row gets that stage's ICS span. Confidence is high, or medium if the taxon spelling looks wrong.
- **Ionian**: an informal name, now formally Chibanian. These rows get the Middle Pleistocene span, 0.774-0.129 Ma (medium).
- **Tarantian**: an informal name. These rows get the Upper Pleistocene span, 0.129-0.0117 Ma (medium).
- **Series or epoch with no stage**: the row gets the full series or epoch span (medium). The ICS chart does not split Paleogene epochs into Lower/Middle/Upper, so those series use stage equivalence. Lower Oligocene = Rupelian. Lower Eocene = Ypresian. Middle Eocene = Lutetian + Bartonian. Lower Paleocene = Danian. Upper Paleocene = Selandian + Thanetian, which is how this dump uses the term (Selandian always appears under "Upper Paleocene").
- **Formations, Groups/Provincial Stages and mixed ranges** (Wilcox, Frio, Smackover, "Lower Eocene-Upper Paleocene ..."): formation/member names (35 strings) have kind lithostratigraphic_unit and Group/Provincial Stage names (13 strings, 139 rows) have kind provincial_unit; the 4 mixed ranges and 1 series/stage conflict stay stage_pick. Epoch and series are parsed, ages are left blank and confidence is low. All of these are listed in ambiguous.csv. (Changed after review: these were originally typed stage_pick; the provincial ones were then split from the formations.)
- **Series/stage conflict**: "Upper Paleocene (Danian) ..." gets blank ages and low confidence, and is listed as ambiguous.
- **Taxon that looks like a typo**: the stage age is still filled, because the stage is unambiguous. Confidence drops to medium, the likely correct spelling goes in notes, and the string is listed in ambiguous.csv with why = taxon typo. Variant spellings are never merged.
- **No age**: local markers, lithology/fauna, structures/surfaces, sample boundaries/gaps and the placeholder all have blank ages.
- **event**: taken only from explicit qualifiers: acme [label], increase, decrease, decline, flood, coil-change, FAD, base of acme, consistent, very rare, climbing, maximum, crisis, local marker. A pick with no qualifier has a blank event. By Gulf of Mexico convention such picks are usually tops, but the string does not say so, so it is not encoded.
- **Labels**: the author's informal labels (A, B, 1, "/ 43") stay in `taxon`. Morphotype words (large, giant, thick-rim, variety) also stay in `taxon`. "(ostracod)", "(dinoflagellate)", "(downdip)" and "(updip)" are moved to notes.

## BOEM chronozone columns (added 2026-12-12)
Three columns are appended after `notes`; the 13 original columns are byte-identical to the previous file (proof in `out/chronozone/age_map_coverage.md`).
- `chronozone`: one zone code from `out/ref/boem_chronozones.csv` (kind zone, never a group), or blank.
- `chronozone_source`: CHART_EXACT | CHART_SYNONYM | NONE.
- `chronozone_note`: the chart marker matched, the synonym used, and flags (BOUNDARY_MARKER, TAXON_MATCH_EVENT_DIFFERS, SYNONYM_NOT_APPLIED, PROPOSED synonym only).

Rules:
- Only `kind == stage_pick` rows can get a chronozone. A chronozone is **never** inferred from the ICS stage or age, and ages printed on the BOEM chart are never used. Chronozones carry no ages; `ics_base_ma`/`ics_top_ma` are unchanged.
- Marker source: `data/biostrat_chart_extract.md` section 4 (465 markers, 27 zones; BOEM chart, Witrock et al. 2003).
- CHART_EXACT: `taxon` + `event` equals a chart marker after normalisation (lower case, punctuation stripped). Events are put in chart wording (coil-change -> coiling change, first occurrence (FAD) -> FAD). A row with an event matches only a chart marker carrying that event (e.g. "Trimosina A acme" -> PLL, not the PLM top of Trimosina A); a row whose taxon is on the chart but whose event is not stays NONE with TAXON_MATCH_EVENT_DIFFERS. Also accepted as exact: the ostracod tag "(O)" ignored, and single parts of chart lines joined by "=" or by commas between capitalised names (legend: synchronous LADs, e.g. "Robulus 54B = Cristellaria 54"). Lines joined by "/" are never split.
- CHART_SYNONYM: through the 17 ACCEPTED rows of `taxon_synonyms.csv`, for rows without an event. One of them, Menardella miocenica -> Gyroidina miocenica [MMM], is **held** (not applied, note SYNONYM_NOT_APPLIED): Menardella miocenica is the planktic Globorotalia miocenica (chart PU), Gyroidina miocenica is a different benthic species with its own dump string, and the dump string is Gelasian. It awaits user confirmation; a PROPOSED row to Globorotalia miocenica [PU] is listed.
- BOUNDARY_MARKER: the matched marker's text line on the chart PDF (`pdftotext -bbox-layout`) has its centre within one text-line pitch (14.4 pt) of its chronozone row edge (row edges from the code-column colour runs of a 72-dpi render). The extract's zone is kept (user ruling); every PDF position agreed with the extract's zone.

Counts (2026-12-12): of 767 stage_pick strings (114,968 rows), CHART_EXACT 371 strings / 80,785 rows, CHART_SYNONYM 16 / 9,827, NONE 380 / 24,356; 387 strings / 90,612 rows (78.8%) carry a chronozone. 59 tagged strings are BOUNDARY_MARKER. Per-zone counts and the ICS order check are in `out/chronozone/age_map_coverage.md`.

## Checks (vs out/ref/explorer_stats.json)
| check | ours | key |
|---|---|---|
| distinct strings (G.distinct_ages) | 906 | 906 |
| sum of row_count (G.rows) | 197059 | 197059 |
| placeholder `- - - - -` rows (G.placeholder) | 21038 | 21038 |

All three match.
