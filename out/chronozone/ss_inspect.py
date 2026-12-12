"""Inspect the sands flagged SS_BELOW_TD (SS deeper than the wellbore's header TVD - RKB).

Run: out/parsed/venv/bin/python -I out/chronozone/ss_inspect.py
Writes out/chronozone/ss_below_td_inspect.csv and ss_below_td_inspect.md. Diagnostic only: it changes no depth or class.
Tests three explanations: (1) SS is really an MD-based depth (SS + RKB <= header MD), (2) another bore of the same well
(API10) reaches the sand depth, (3) a small overshoot (<= 100 ft, within what TD records can disagree by).
"""
import sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "out/sands")); import sands_lib as sl
s = sl.load_sands()["sands"]
h = pd.read_parquet(ROOT / "out/parsed/header.parquet"); h["api10"] = h.api12.str[:10]
chk = pd.read_csv(ROOT / "out/qa/sand_age/sand_age_check.csv", dtype=str, keep_default_na=False)
bad = set(chk[chk.depth_flag == "SS_BELOW_TD"].sand_name)
d = s[s.SAND_NAME.isin(bad)].copy()
d["ss"] = d.SS.astype(float)
g = h.groupby("api12").agg(rkb=("rkb_elevation", "first"), tvd=("borehole_tvd", "max"), md=("borehole_md", "max"), wd=("water_depth", "first")).reset_index()
d = d.merge(g, left_on="WELLAPI", right_on="api12", how="left")
d["td_ss"] = d.tvd - d.rkb
d["overshoot_ft"] = d.ss - d.td_ss
d["ss_plus_rkb_le_md"] = (d.ss + d.rkb) <= d.md
t10 = h.groupby("api10").agg(t10=("borehole_tvd", "max"), r10=("rkb_elevation", "first"))
d["api10"] = d.WELLAPI.str[:10]
d = d.join(t10, on="api10")
d["other_bore_reaches_ss"] = (d.t10 - d.r10) > d.ss
d["wdep_minus_water_depth"] = d.WDEP.astype(float) - d.wd
def cause(r):
    if r.other_bore_reaches_ss: return "OTHER_BORE_OF_WELL_REACHES_DEPTH"
    if r.overshoot_ft <= 100: return "SMALL_OVERSHOOT_LE_100FT"
    if r.ss_plus_rkb_le_md: return "FITS_IF_SS_WERE_MD"
    return "LARGE_OVERSHOOT_UNEXPLAINED"
d["category"] = d.apply(cause, axis=1)
cols = ["SAND_NAME", "WELLAPI", "BOEM_FIELD", "SAND", "CHRONOZONE", "ss", "rkb", "tvd", "md", "td_ss", "overshoot_ft", "ss_plus_rkb_le_md", "other_bore_reaches_ss", "category"]
d[cols].sort_values("overshoot_ft").to_csv(ROOT / "out/chronozone/ss_below_td_inspect.csv", index=False)
L = ["# SS_BELOW_TD inspection", "", f"{len(d)} sands (the {int((chk.depth_flag == 'SS_BELOW_TD').sum())} sand x report rows of `sand_age_check.csv`). Diagnostic only; nothing here changes a depth or class.", "",
     "| Category | Sands |", "|---|---|"] + [f"| {k} | {v} |" for k, v in d.category.value_counts().items()]
L += ["", f"Overshoot (SS - (TVD - RKB), ft): median {d.overshoot_ft.median():.0f}, quartiles {d.overshoot_ft.quantile(.25):.0f} / {d.overshoot_ft.quantile(.75):.0f}, max {d.overshoot_ft.max():.0f}.",
      f"If SS were an MD-based depth, {int(d.ss_plus_rkb_le_md.sum())} of {len(d)} would fit inside the header MD, so the MD-reading is not what separates them from the passing sands (the passing sands are checked against TVD).",
      f"WDEP (atlas water depth) minus header water depth: median {d.wdep_minus_water_depth.median():.1f} ft (datum check; near 0 means the two sources agree on the sea floor).", ""]
(ROOT / "out/chronozone/ss_below_td_inspect.md").write_text("\n".join(L))
print("\n".join(L))
