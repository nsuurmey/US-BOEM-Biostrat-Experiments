# SS_BELOW_TD inspection

146 sands (the 178 sand x report rows of `sand_age_check.csv`). Diagnostic only; nothing here changes a depth or class.

| Category | Sands |
|---|---|
| LARGE_OVERSHOOT_UNEXPLAINED | 62 |
| FITS_IF_SS_WERE_MD | 44 |
| OTHER_BORE_OF_WELL_REACHES_DEPTH | 24 |
| SMALL_OVERSHOOT_LE_100FT | 16 |

Overshoot (SS - (TVD - RKB), ft): median 504, quartiles 184 / 1060, max 14016.
If SS were an MD-based depth, 60 of 146 would fit inside the header MD, so the MD-reading is not what separates them from the passing sands (the passing sands are checked against TVD).
WDEP (atlas water depth) minus header water depth: median 1.0 ft (datum check; near 0 means the two sources agree on the sea floor).
