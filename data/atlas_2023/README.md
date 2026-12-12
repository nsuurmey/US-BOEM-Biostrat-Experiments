# BOEM Gulf of America Gas and Oil Sands Atlas, 2023 update

User upload 2026-12-12 (`2023 Atlas Update.zip`, as received). Public BOEM data. Raw files in `raw/` are unchanged extractions; the CSVs are straight exports (all values as text, whitespace stripped) made by `export.py`.

Run: `out/parsed/venv/bin/python -I data/atlas_2023/export.py` (the venv needs `pandas openpyxl access-parser pyogrio`; the last three were added for this ingest). The script stops on any count or gdb mismatch.

| File | What | sha256 |
|---|---|---|
| `2023 Atlas Update.zip` | As uploaded | 3ff97c222f277c7b1939c2767e3c810b7b1661d63b10b7a9afefbc91d5a72108 |
| `raw/2023 Atlas Update.xlsx` | Sheet "EOGR Sand Atlas" | 9ec547e7442ec64f41e65cdb37790b5734bc30a9904eed1d1b675fd48f952ae9 |
| `raw/2023 Atlas Update.accdb` | Tables `2023sands`, `2023xref_oper-comp`, `2023chronozones`, `2023plays` | fd74b1e40b6b8fdc66e8840b5afdd8842f8fbea9f97f341ab934983be879cbd3 |
| `raw/2023_GulfOfAmerica_GasAndOilSandsAtlas.zip` | Inner zip (gdb zip + metadata html) | 03c52657cd042f5f8b7d843e53305f19398b7e4a07410aef79844d9394e70a11 |
| `raw/gdb_zip/…gdb.zip` | File geodatabase, one point layer | c0f88dbec6116e29a9dc031c8d4477073eb303de3d7ea77ef6cdcdefd79bd4e1 |
| `raw/gdb_zip/GOA_GasAndOilSands_2023.html` | Layer metadata (text did not parse; units unconfirmed) | e990bf490c9f4629e1f4296001a49c65af9702db1a258d09b99e3a150ef31f4c |
| `raw/Accessing …geodatabase.pdf` | ArcGIS how-to, no field definitions | 57b6f552cf5405e739fb807e7bb05be0c5ae7a3c6c7f2e0b4e80fb0451c010df |

| Export | Source | Rows × cols |
|---|---|---|
| `sands.csv` | xlsx sheet (the accdb `2023sands` cannot be read by access-parser) | 13,434 × 80 |
| `xref.csv` | accdb `2023xref_oper-comp`, plus `src_row` (1-based table order) | 69,800 × 12 |
| `chronozones.csv` | accdb `2023chronozones` | 50 × 2 |
| `plays.csv` | accdb `2023plays` | 119 × 5 |

Also written: `out/ref/boem_chronozones.csv` (`code, description, kind, order`; 31 zones, 19 groups; **no ages**). It is the single BOEM chronozone code list for the repo.

Cross-check: the gdb attribute table has the same 13,434 SAND_NAMEs, and the same CHRONOZONE and WELLAPI for each.

## Key fields
SAND_NAME (unique), WELLAPI (discovery well, API12 = the dump's api12), BOEM_FIELD, SAND, CHRONOZONE, PLAY_NUM/PLAY_NAME/PLAY_TYPE, SD_TYPE (G 8,770 · O 2,402 · B 2,262), FCLASS, FSTAT, WDEP, SS, THK, POROSITY, SW, PERMEABILITY, ORIGINAL/CUM/RESERVES OIL, GAS, BOE, LAT/LONG. Xref: BOEM_FIELD, LEASE, AREA_CODE, BLOCK_NUMBER, WELL_API, PIC, WELL, PLAY, SAND, OPER_RES, OPER_NAME.

## Caveats
- **Depth exists only for the discovery well** of each sand (`SS`). The xref has no depth column.
- **SS units and sign are assumed** (feet subsea, positive down). To be validated before use (step 2 of `out/sands/PLAN.md`).
- **Volume units are unconfirmed** (the metadata html did not parse). Show values as reported, with no unit labels.
- **Coordinates are NAD27** (EPSG:4267).
- **One sand has a blank CHRONOZONE** (`_VK1000_G`); the other 13,433 use 19 distinct single-zone codes, none of them group ranges. The group ranges in the chronozone table are not used by any sand.
- **Chronozone table has no ages**, only descriptions. BOEM chronozones are marker-defined; boundaries differ from ICS (for example Gelasian, which BOEM's chart puts in the Pliocene).
- **Xref duplicates:** 5,588 exact duplicate rows; grouped on (WELL_API, BOEM_FIELD, SAND) it is 57,072 rows. 1,118 raw rows (1,054 grouped) have a (BOEM_FIELD, SAND) with no sands row; `sands_lib.load_sands()` flags them `SAND_NOT_IN_SANDS_TABLE`.
- **PIC** (S01, S02, D01, D02, …) is uninterpreted; show it raw.

## Joins to the paleo dump (api12)
- Discovery wells in the dump: 4,852 sands (2,633 wells).
- Xref wellbores in the dump: 4,887 api12 (4,844 distinct API10), median 2 sands per wellbore. Counted the other way round, 6,070 dump wellbores (5,253 API10) share an API10 with an xref well, which includes sidetracks that have no xref row of their own.

## Commit policy
Commit the CSVs, this README and `export.py`. The binaries (zip, xlsx, accdb, gdb, pdf, html) stay untracked, as for `data/ihl_bbg3/`.
