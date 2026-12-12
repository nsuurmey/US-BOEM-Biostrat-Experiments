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


# ---------------------------------------------------------------- chronozone text -> epoch + series
def chrono_epoch_series(desc):
    """'Lower Upper Miocene' -> ('Miocene', 'Upper'); 'Upper Pleistocene' -> ('Pleistocene', 'Upper').
    Text only, no ages. The last word is the epoch (period for Mesozoic), the word before it the series."""
    w = desc.split()
    if not w:
        return "", ""
    return w[-1], (w[-2] if len(w) >= 2 else "")


def chrono_lookup(chronozones):
    """code -> (description, kind, epoch, series); group ranges and unknown codes get epoch ''. """
    out = {"": ("", "none", "", "")}
    for c, d, k in zip(chronozones.code, chronozones.description, chronozones.kind):
        ep, se = chrono_epoch_series(d) if k == "zone" else ("", "")
        out[c] = (d, k, ep, se)
    return out


# ---------------------------------------------------------------- SS -> MD
EXTRAP_FT = 500          # no depth more than this far outside a report's TVD range
FLAG_NO_TVD_PAIRS = "NO_TVD_PAIRS"
FLAG_DEPTH_OUT_OF_RANGE = "DEPTH_OUT_OF_RANGE"
FLAG_SS_BELOW_TD = "SS_BELOW_TD"          # SS deeper than the wellbore's header TVD - RKB: no depth
FLAG_EXTRAPOLATED = "MD_EXTRAPOLATED"      # within EXTRAP_FT outside the pair range (information)


def tvd_md_pairs(picks):
    """(tvd, md) pairs with both > 0 from atlas pick rows [line, md, tvd, ...], sorted by TVD,
    one per TVD (first by line order)."""
    d = {}
    for x in picks:
        md, tvd = x[1], x[2]
        if md and tvd and md > 0 and tvd > 0 and tvd not in d:
            d[tvd] = md
    return sorted(d.items())


def sand_top_md(ss, rkb, pairs):
    """MD of a sand top from SS (subsea ft, positive down; assumed, validated in sand_vs_paleo).
    TVD = SS + RKB (TVDSS = TVD - RKB). Linear interpolation between the report's own (TVD, MD)
    pairs. Outside the pair range: up to EXTRAP_FT, extend with the end-segment slope clipped to
    [1, 3] (flag MD_EXTRAPOLATED); beyond that no depth (DEPTH_OUT_OF_RANGE).
    Returns (md or None, tvd or None, flag or '')."""
    if ss is None or rkb is None:
        return None, None, FLAG_NO_TVD_PAIRS
    tvd = ss + rkb
    if len(pairs) < 2:
        return None, tvd, FLAG_NO_TVD_PAIRS
    lo, hi = pairs[0], pairs[-1]
    if tvd < lo[0] - EXTRAP_FT or tvd > hi[0] + EXTRAP_FT:
        return None, tvd, FLAG_DEPTH_OUT_OF_RANGE
    if tvd < lo[0] or tvd > hi[0]:
        (t0, m0), (t1, m1) = (pairs[0], pairs[1]) if tvd < lo[0] else (pairs[-2], pairs[-1])
        slope = (m1 - m0) / (t1 - t0) if t1 != t0 else 1.0
        slope = min(3.0, max(1.0, slope))
        base_t, base_m = (lo if tvd < lo[0] else hi)
        return base_m + (tvd - base_t) * slope, tvd, FLAG_EXTRAPOLATED
    import bisect
    ts = [t for t, _ in pairs]
    i = bisect.bisect_left(ts, tvd)
    if ts[i] == tvd:
        return pairs[i][1], tvd, ""
    (t0, m0), (t1, m1) = pairs[i - 1], pairs[i]
    return m0 + (tvd - t0) * (m1 - m0) / (t1 - t0), tvd, ""


def num(s):
    """Text -> float or None."""
    s = (s or "").strip().rstrip(".")
    try:
        return float(s)
    except ValueError:
        return None
