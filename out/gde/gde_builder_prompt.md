# Prompt: build Gross Depositional Environment (GDE) maps from GEPALDMP ecozones

You are a new Claude instance working in /home/nate/projects/BOEM-biostrat. Read CLAUDE.md first and obey it. Build time-sliced Gross Depositional Environment (GDE) maps of the Gulf of Mexico from the BOEM paleo dump, using ecozone as the primary environment signal and age as the time framework.

## 1. What a GDE map is (background, from research)
- A GDE map shows, for one time-equivalent interval (a time slice), where the environments were: coastal plain / shoreline, inner-middle-outer shelf (neritic), shelf edge, slope and basin floor (bathyal, abyssal). Typical output is polygons or contours of environment, often with paleo-water-depth contours.
- Standard workflow in industry and academic work (Galloway-style GBDS regional syntheses, play-fairway studies):
  1. Define time-equivalent intervals (sequence-stratigraphic or biostratigraphic surfaces).
  2. At each well, pick the paleo-environment (paleobathymetry) inside each interval from the fossil assemblage.
  3. Map those well picks across the basin and contour them. Put shoreline, shelf edge and slope trends between wells with more shallow-water picks and wells with deeper-water picks.
  4. Where wells are sparse, use seismic, analogs and conceptual models (not available here, so say so on every map).
- Paleo-water depth classes, as used with benthic foraminifera (IODP Exp. 308 citing Poag 1981 and van Morkhoven 1986): neritic 0-200 m; upper bathyal 200-600 m; middle bathyal 600-1000 m; lower bathyal 1000-2000 m; abyssal >2000 m. Other Gulf zonations differ at the boundaries (e.g. Breard et al. use bathyal = 200-2000 m).
- Known pitfalls to handle or flag: displaced fauna (shallow fossils carried into deep water by slumps or turbidity currents, so a shallow ecozone in a deep setting is possible), caving (cuttings fall down the hole, so tops are more reliable than bases), erratic well distribution, and gridding choices that invent structure where there are no wells. Salt movement can repeat or reverse section (see the geo-observation flags in out/qa/).

## 2. The ecozone problem (read before doing anything)
- The data PDF (gepaldmp.pdf) gives NO code table for ECOZONE. It is one character, values 0-7, blank on about 30% of rows. out/ecozone/README.md says the codes are NOT labelled and that meaning must come from BOEM's Biostratigraphic Chart of the Gulf of Mexico Offshore Region.
- The chart URL is https://www.data.bsee.gov/Paleo/Files/biochart.pdf. A plain curl returned a JavaScript page, not the PDF, so the legend is unverified. Try a browser-style fetch or ask the user for the file.
- HYPOTHESIS ONLY (not verified, do not present as fact): the eight codes 0-7 may be an ordered depth sequence, roughly 0 = non-marine / marginal, 1 = inner neritic, 2 = middle neritic, 3 = outer neritic, 4 = upper bathyal, 5 = middle bathyal, 6 = lower bathyal, 7 = abyssal. The interval counts (4 = 7,789 and 3 = 6,673 most common; 0 = 237 and 7 = 83 rare) are consistent with that, but consistency is not proof.
- Required first step: test the hypothesis from the data, then get the user's confirmation. For example, check whether code rises with depth below sea floor in typical wells, or with distance from shore. Check whether the header field ECOZONE EQ MMS = Y (reports whose ecozones match the former MMS scheme) behaves differently from other reports. Write the mapping to out/gde/ecozone_legend.csv with columns code, label, water_depth_m_low, water_depth_m_high, source, status (VERIFIED or HYPOTHESIS). Until the status is VERIFIED, every map title and legend must say "ecozone code (unverified labels)".

## 3. Inputs (use these, do not re-parse raw files)
- out/ecozone/ecozone_intervals.parquet and .csv: one row per ecozone interval per report (report = API12 + PALEO REPORT ID). Carry-forward rules and flags (EXTENDED_SAME_AT, IN_CONFLICT, POS, BASE_LAST_SAMPLE, LEAD_IN_ROWS_BEFORE_FIRST_AT) are in out/ecozone/README.md. Read that README fully.
- out/parsed/header.parquet and paleo.parquet: header gives latitude and longitude, block, lease, water depth if present, and total depth. Check schema.json for field names. Keep API, block, lease as TEXT.
- out/age/age_map.csv: the ONLY source of stage and epoch ages. Never type ages from memory and never keep your own stage list. If the file is missing, stop and say so. Only kind == stage_pick rows with ages take part in order tests. If it changes, rerun your work.
- out/qa/flags and out/qa/geo_observations.csv: depth and order flags. Exclude likely data errors from maps. Show salt or hiatus observations as observations, never as errors.
- out/names/: normalized operator, reporter and lease tables.
- out/ref/explorer_stats.json is the answer key for counts. Reconcile your totals against it (14,732 reports; 197,059 paleo rows; 28,321 ecozone intervals).
- Never Read the .txt files or explorer HTML whole. Aggregate first (distinct values and counts), then reason.

## 4. Method to implement
1. Time slices. Choose slices from age_map.csv stage_pick rows (for example Pleistocene, Pliocene, Late/Middle/Early Miocene, Oligocene). Justify the choice by how many wells have picks. Report the slice list with ICS ages taken from the file.
2. Place each ecozone interval in time. Ecozone intervals have depths, not ages. For each report, assign the age of a depth by carrying the nearest age pick (stage_pick, kind rules above) from the same report. Where an ecozone interval spans more than one slice, split it at the age-pick depth and say so. If a report has no usable age picks, do not guess. Count and list those reports as UNDATED.
3. One call per well per slice. Within a slice, a well may have several ecozone intervals. Report the thickness-weighted dominant code, the shallowest and deepest code, and the number of intervals. Do not average codes unless the legend is VERIFIED as ordinal.
4. Location. Use header latitude and longitude. Sidetracks share a surface or bottom-hole position, so check which coordinate the header gives and note whether it is surface or bottom hole.
5. Zero-sample rule from CLAUDE.md: reports with HIGH SAMPLE = LOW SAMPLE = 0 (3,872) get flag AMBIG_ZERO_SAMPLE_RANGE. Keep them, but count them separately. Show them in a separate marker style, and run the maps both with and without them to show the difference.
6. Gridding. Well points first (colored by code). Then, only as a clearly labelled second layer, an interpolated surface (nearest-neighbour or indicator kriging by class, not smooth averaging of category codes). Mask the interpolation beyond a set distance from the nearest well (state the distance) so it does not invent environments in empty areas. Draw approximate shelf-edge and shoreline trends as the boundary between neritic-or-shallower and bathyal codes only when the legend is VERIFIED.
7. Sanity checks. In each slice, shallower codes should sit toward the northern coast, deeper codes toward the basin. Report the share of wells that agree. Flag possible displaced fauna: a shallow code interval sandwiched between deep codes, within a short thickness.
8. Coverage. Report how many of the 14,732 reports contribute to each slice. Roughly 49% of reports (7,220) have no ecozone interval. Show the coverage map so no one reads empty areas as "no deposition".

## 5. Outputs (to out/gde/)
- ecozone_legend.csv (see section 2)
- gde_well_picks.parquet and .csv: report key, API12, lat, lon, slice, dominant code, shallow code, deep code, n_intervals, thickness, flags, AMBIG_ZERO_SAMPLE_RANGE, UNDATED
- gde_maps/: one PNG per slice plus one interactive HTML (use the dataviz skill before writing chart code), with a legend, well count, and the "unverified labels" caveat when it applies
- coverage.csv: per slice counts and exclusions, with reconciliation against explorer_stats.json
- README.md: method, assumptions, open questions, and how to rerun. Follow the pattern in out/ecozone/README.md.
- Short final summary in chat: counts, file paths, and the unresolved questions below. Do not claim the maps are geologically correct unless the legend is VERIFIED.

## 6. Open questions to put to the user, not to decide silently
- Is the 0-7 ecozone hypothesis correct, and can they supply the BOEM biochart or MMS ecozone definitions?
- Which time slices matter to them?
- Is lat/lon surface or bottom hole?
- Should zero-sample reports be shown in the main maps or only separately?

## 7. Independent check
When finished, ask the paleo-qa-reviewer agent to re-derive your counts from source data and compare them with out/ref/explorer_stats.json before you report done.

## Sources used in the research
- Gulf Basin Depositional Synthesis (UT Austin): https://gbds.ig.utexas.edu/
- Galloway, paleobathymetry for 13 Cenozoic time steps: https://searchanddiscovery.com/documents/2003/galloway/index.htm
- The Gulf of Mexico Sedimentary Basin (Cambridge, 2019): https://www.cambridge.org/core/product/4403A0C6D535043229F1FB0FEE2D2468/core-reader
- IODP Exp. 308 paleobathymetry classes: https://iodp.tamu.edu/publications/exp308/102/102_3.htm
- BOEM paleo data page: https://www.data.boem.gov/Main/Paleo.aspx
- BOEM biostratigraphic chart: https://www.data.bsee.gov/Paleo/Files/biochart.pdf (not retrieved)
- TGS IMAGE 2022 Mexican GoM environment and facies maps: https://www.tgs.com/hubfs/IMAGE-2022-MGOM_20220315a.pdf
