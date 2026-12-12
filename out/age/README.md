# PALEO AGE string mapping

Source: `out/parsed/paleo.parquet`, column `paleo_age`. Only trailing padding is stripped. Built by `build_age_map.py` (run it with `out/parsed/venv/bin/python`).

Files:
- `distinct_ages.csv` has one row per distinct string: `age_string, row_count, report_count`. A report is API12 + report_id.
- `age_map.csv` has one row per distinct string with the parsed fields.
- `ambiguous.csv` lists the strings that could not be mapped with confidence.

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

## Checks (vs out/ref/explorer_stats.json)
| check | ours | key |
|---|---|---|
| distinct strings (G.distinct_ages) | 906 | 906 |
| sum of row_count (G.rows) | 197059 | 197059 |
| placeholder `- - - - -` rows (G.placeholder) | 21038 | 21038 |

All three match.
