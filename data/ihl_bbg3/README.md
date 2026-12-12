# BOEM Indicated Hydrocarbon List (IHL), lease sale BBG3

Downloaded 2026-12-11 from https://www.boem.gov/oil-gas-energy/resource-evaluation/indicated-hydrocarbon-list (database dated 2026-07-06). Public BOEM data. Raw files are unchanged; the CSVs are straight exports.

| File | What | sha256 |
|---|---|---|
| `IHL_Sale_BBG3_30_Day.zip` | As downloaded (https://www.boem.gov/oil-gas-energy/ihlsalebbg290day) | 2d685d35c91869f5bfa999b58a624ef59f3430d2fb584415eb6727eb3e1fbfad |
| `IHL_Sale_BBG3_30_Day.accdb` | Extracted from the zip (MS Access) | dcd955cc3dacbe7792c5d5c22e2e85272eeced5f1e1a2a61b9217560fc7e9694 |
| `IHL_Sale_BBG3_Shapefiles.zip` | As downloaded (https://www.boem.gov/oil-gas-energy/ihlsalebbg2shapefiles); PROD, PROD_BLOCKS, NPQ_BLOCKS, … | a23b05319b85748fd0cc8ae7a87da7c5b3c63c0acd16ab0317fc53c167084b8e |
| `IHL_introduction.pdf` | BOEM introduction + field definitions (https://www.boem.gov/oil-gas-energy/ihl-introduction) | 944b0b2755fa2e88aa031614d435a5657953e117b7d4abe15eed747bc37655d5 |
| `ihl_produced.csv` | Table "Produced": 45,016 rows, 29 cols | export |
| `ihl_not_produced_qualified.csv` | Table "Not Produced / Qualified": 395 rows, 27 cols | export |
| `ihl_not_produced_non_qualified.csv` | Table "Not Produced / Non-Qualified": 365 rows, 23 cols | export |

Exported with the pure-Python `access-parser` package (read-only), with all values as text and whitespace stripped. `API_WELL_NUMBER` is the 12-digit API, the same key as the paleo dump's api12. Numbers carry a trailing "." as stored.

## Key fields (definitions from IHL_introduction.pdf)
- `TOP_MD` / `BASE_MD`: top and base of pay, or of the sand that contains pay (MD from KB). Not-produced tables.
- `PERF_TOP_MD` / `PERF_BASE_MD`: top and lowest perforation (MD). Produced table.
- `HYDROCARBON_TYPE`: oil, gas, condensate, or both. Codes O, G, C, B; B = both and C = condensate, read from that list.
- `PRODUCT_CODE`: primary commodity (Produced).
- `SumOfMON_O/G/WTR_PROD_VOL`: summed monthly oil, gas and water volumes per row (units not stated in the intro).
- `BOTM_LATITUDE` / `BOTM_LONGITUDE`: bottom-hole location. Shapefile .prj says GCS NAD 1927 (CGQ77).
- `SAND_NAME` (qualified table): BOEM sand name, the same scheme as the Sands Atlas.

## Caveats
- **Not a complete list of hydrocarbon wells.** Only wells on tracts that were unleased (expired, relinquished, terminated) at sale BBG3. Absence from the IHL does not mean no hydrocarbons.
- These are not shows: the records are producing perforations, and pay or producibility intervals.
- Produced has 4,100 rows that repeat an (API, perforation top, base) with different volumes or product codes, probably separate completion or production records. Do not drop them blindly.
