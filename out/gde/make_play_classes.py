"""Write out/gde/play_classes.csv: play_type -> play class for the GDE sands overlay.

Run: out/parsed/venv/bin/python -I out/gde/make_play_classes.py
The grouping is the user's ruling of 2026-12-12 (class names A Progradational, B Fan, C Carbonate, plus Other),
not derived by this script. The plays.csv descriptions are listed next to each type so the grouping can be checked;
nothing is guessed about what a play type means.
"""
import json, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLASS_NAMES = {"A": "Progradational", "B": "Fan", "C": "Carbonate", "Other": "Other"}
RULING = {  # play_type -> class, user ruling 2026-12-12
    "P1": "A", "F1": "B", "A1": "Other", "F2": "B", "R1": "Other", "S1": "Other", "AP1": "Other", "X2": "B", "X1": "Other",
    "B1": "C", "C4": "Other", "C1": "Other", "B2": "C", "BC1": "C", "B3": "C", "B4": "C", "B5": "C", "B6": "C", "B7": "C",
    "C2": "Other", "C3": "Other", "C5": "Other", "C6": "Other", "C7": "Other", "C8": "Other", "BC2": "Other", "BC3": "Other",
    "BC4": "Other", "BC5": "Other", "BC6": "C", "BC7": "Other", "BC8": "Other", "S2": "Other", "F3": "B", "X3": "Other",
    "X4": "Other", "X5": "B"}
pl = pd.read_csv(ROOT / "data/atlas_2023/plays.csv", dtype=str, keep_default_na=False)
sd = pd.read_csv(ROOT / "data/atlas_2023/sands.csv", dtype=str, keep_default_na=False, usecols=["PLAY_TYPE"])
n_sands = sd.PLAY_TYPE.value_counts().to_dict()
missing = (set(pl.PLAY_TYPE) | set(sd.PLAY_TYPE)) - set(RULING) - {""}
if missing:
    sys.exit(f"STOP: play types without a ruling: {sorted(missing)}")
rows = []
for t, cls in RULING.items():
    d = pl[pl.PLAY_TYPE == t].PLAY_NAME_DESCRIPTION.tolist()
    rows.append(dict(play_type=t, play_class=cls, class_name=CLASS_NAMES[cls], sands=n_sands.get(t, 0), plays_in_plays_csv=len(d),
                     example_descriptions=" | ".join(d[:2]), basis="user ruling 2026-12-12"))
df = pd.DataFrame(rows).sort_values(["play_class", "sands"], ascending=[True, False])
df.to_csv(ROOT / "out/gde/play_classes.csv", index=False)
print(df.groupby("play_class").sands.sum().to_dict(), "blank PLAY_TYPE sands:", n_sands.get("", 0))
