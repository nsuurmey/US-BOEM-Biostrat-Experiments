"""Parse GEPALDMP Header/Paleo by position using schema.json -> parquet.
Run with venv python: out/parsed/venv/bin/python out/parsed/parse.py
Dates kept as MMDDYYYY text. Text cols: api12, report_id, area, block, lease, well_name,
flags, ecozone, dates, first_sample_examined. Depths -> Int64, x/y/lat/lon -> float64."""
import json, pandas as pd
from pathlib import Path
here = Path(__file__).resolve().parent; root = here.parents[1]
schema = json.load(open(here/"schema.json"))
TEXT_NUM = {"report_id"}                       # identifier-like, keep text
FLOAT = {"surface_x","surface_y","surface_lat","surface_lon"}
def parse(txt, fields):
    rows = []
    with open(root/txt, encoding="cp1252", newline="") as fh:
        for line in fh:
            line = line.rstrip("\r\n")
            if not line.strip(): continue
            rows.append({f["name"]: (line[f["start"]-1:] if f["length"] is None
                         else line[f["start"]-1:f["start"]-1+f["length"]]).strip() for f in fields})
    df = pd.DataFrame(rows)
    for f in fields:
        n = f["name"]
        if f["type"] == "NUM" and n not in TEXT_NUM:
            s = pd.to_numeric(df[n].replace("", None), errors="coerce")
            df[n] = s.astype("float64") if n in FLOAT else s.astype("Int64")
    return df
for key, txt in (("header","gepaldmp_Header.txt"),("paleo","gepaldmp_Paleo.txt")):
    df = parse(txt, schema[key]); df.to_parquet(here/f"{key}.parquet", index=False)
    print(key, df.shape)
