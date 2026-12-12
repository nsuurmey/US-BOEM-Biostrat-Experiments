"""Shared loader for the BOEM Sands Atlas 2023 tables (data/atlas_2023/*.csv).

Used by out/qa/sand_age/sand_vs_paleo.py and out/atlas/build.py.
Run with out/parsed/venv/bin/python -I (add this folder to sys.path explicitly).
Everything is text; nothing is interpreted (PIC is kept raw, no ages anywhere).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/atlas_2023"
REF = ROOT / "out/ref"

FLAG_SAND_NOT_IN_SANDS_TABLE = "SAND_NOT_IN_SANDS_TABLE"


def _read(p, **kw):
    return pd.read_csv(p, dtype=str, keep_default_na=False, **kw)


def load_chronozones():
    """Single chronozone code list: code, description, kind (zone|group), order."""
    return _read(REF / "boem_chronozones.csv", comment="#")


def load_sands():
    """Return dict(sands, xref_raw, xref, plays, chronozones) as DataFrames.

    xref is grouped to one row per (api12, BOEM_FIELD, SAND): n_rows, pic_set,
    oper_res_set, oper_name_set (sorted, '|'-joined), src_rows (comma-joined),
    and flag SAND_NOT_IN_SANDS_TABLE when (BOEM_FIELD, SAND) has no sands row.
    """
    sands = _read(DATA / "sands.csv")
    xref_raw = _read(DATA / "xref.csv")
    plays = _read(DATA / "plays.csv")
    chrono = load_chronozones()

    keys = set(zip(sands.BOEM_FIELD, sands.SAND))
    x = xref_raw.rename(columns={"WELL_API": "api12"})
    j = lambda s: "|".join(sorted(set(v for v in s if v != "")))
    g = x.groupby(["api12", "BOEM_FIELD", "SAND"], sort=True).agg(
        n_rows=("src_row", "size"),
        pic_set=("PIC", j),
        oper_res_set=("OPER_RES", j),
        oper_name_set=("OPER_NAME", j),
        src_rows=("src_row", lambda s: ",".join(s)),
    ).reset_index()
    g["flag"] = [("" if (f, s) in keys else FLAG_SAND_NOT_IN_SANDS_TABLE)
                 for f, s in zip(g.BOEM_FIELD, g.SAND)]
    return dict(sands=sands, xref_raw=xref_raw, xref=g, plays=plays, chronozones=chrono)
