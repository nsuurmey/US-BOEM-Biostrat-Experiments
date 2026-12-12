"""Build the static data files for the well-centred atlas (out/atlas/).

Run from the repo root:
    out/parsed/venv/bin/python -I out/atlas/build.py

Inputs (all existing workflow outputs, nothing re-parsed from the raw text):
    out/parsed/header.parquet, out/parsed/paleo.parquet
    out/age/age_map.csv            (only source of ages; CLAUDE.md single-table rule)
    out/ref/ics_series.csv         (series bands for colour bins and chart bands)
    out/ref/ics_colors.csv         (official ICS chart colours, read from the chart PDF)
    out/ecozone/ecozone_intervals.parquet
    out/qa/flags/*.csv
    out/names/operator_map.csv, out/names/reporter_map.csv
    out/ref/explorer_stats.json    (answer key)

Outputs (out/atlas/data/):
    wells.geojson      one point per well (API10), short keys, see META["keys"]
    ages.json          distinct PALEO AGE strings -> age_map fields (picks refer by index)
    meta.json          bins, flag code descriptions, operator list, build counts
    detail/NN.json     per-well detail, sharded by the last two digits of API10
and out/atlas/build_report.md (counts vs answer key).

Line numbers: parquet row order equals source line order (checked on 2,000 random
paleo rows and all header rows on 2026-12-11), so line = row index + 1.
"""
import json, glob, math, os, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from depth_rules import pick_table, reversed_spans, last_pick_md, age_at, eco_at

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out/atlas"
DATA = OUT / "data"

AGE_MAP = ROOT / "out/age/age_map.csv"
if not AGE_MAP.exists():
    sys.exit("STOP: out/age/age_map.csv is missing (CLAUDE.md: it is the only source of ages).")

def nn(v):
    """JSON-safe scalar: NaN/NA -> None, numpy -> python."""
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v

def read_csv_commented(p):
    return pd.read_csv(p, comment="#", dtype={"series": str, "system": str})

# ---------------------------------------------------------------- load
h = pd.read_parquet(ROOT / "out/parsed/header.parquet")
p = pd.read_parquet(ROOT / "out/parsed/paleo.parquet")
h["line"] = h.index + 1
p["line"] = p.index + 1
age = pd.read_csv(AGE_MAP, dtype={"age_string": str}, keep_default_na=False, na_values=[""])
series = read_csv_commented(ROOT / "out/ref/ics_series.csv")
eco = pd.read_parquet(ROOT / "out/ecozone/ecozone_intervals.parquet")
opmap = pd.read_csv(ROOT / "out/names/operator_map.csv", dtype=str, keep_default_na=False)
repmap = pd.read_csv(ROOT / "out/names/reporter_map.csv", dtype=str, keep_default_na=False)
key = json.load(open(ROOT / "out/ref/explorer_stats.json"))["G"]

h["api10"] = h.api12.str[:10]
p["api10"] = p.api12.str[:10]
h["operator"] = h.drilling_operator.map(dict(zip(opmap.raw_name, opmap.canonical_name))).fillna(h.drilling_operator)
h["reporter"] = h.paleo_reporter.map(dict(zip(repmap.raw_name, repmap.canonical_name))).fillna(h.paleo_reporter)
h["eff"] = pd.to_datetime(h.paleo_effective_date, format="%m%d%Y", errors="coerce")
h["zero_sample"] = (h.high_sample == 0) & (h.low_sample == 0)

# ---------------------------------------------------------------- ages
age = age.reset_index(drop=True)
age_idx = {s: i for i, s in enumerate(age.age_string)}
p["paleo_age"] = p.paleo_age.fillna("")
missing_age = sorted(set(p.paleo_age) - set(age_idx))
p["ai"] = p.paleo_age.map(age_idx)
dated = (age.kind == "stage_pick") & age.ics_base_ma.notna() & age.ics_top_ma.notna()

# Colour bins: series rows of ics_series.csv, Quaternary merged and pre-Cretaceous merged.
def band(names):
    s = series[series.series.isin(names)]
    return float(s.top_ma.min()), float(s.base_ma.max())
# Bins in stratigraphic order (youngest first). Third field = the unit in
# out/ref/ics_colors.csv whose official ICS chart colour the bin takes.
BIN_DEF = [
    ("Pleistocene–Holocene", ["Holocene", "Upper Pleistocene", "Middle Pleistocene", "Lower Pleistocene"], "Pleistocene"),
    ("Pliocene", ["Pliocene"], "Pliocene"),
    ("Miocene", ["Miocene"], "Miocene"),
    ("Oligocene", ["Oligocene"], "Oligocene"),
    ("Eocene", ["Eocene"], "Eocene"),
    ("Paleocene", ["Paleocene"], "Paleocene"),
    ("Cretaceous", [s for s in series.series if s.endswith("Cretaceous")], "Cretaceous"),
    ("Jurassic", [s for s in series.series if s.endswith("Jurassic")], "Jurassic"),
    ("Triassic", [s for s in series.series if s.endswith("Triassic")], "Triassic"),
]
import io
_cl = [l for l in (ROOT / "out/ref/ics_colors.csv").read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
colors = pd.read_csv(io.StringIO("\n".join(_cl)), dtype=str).set_index("unit")["hex"].to_dict()  # '#' starts hex values, so no comment= here
missing_colour = [u for u in [c for *_, c in BIN_DEF] + list(series.series) if u not in colors]
if missing_colour:
    sys.exit(f"STOP: no colour in out/ref/ics_colors.csv for {missing_colour}")
series["color"] = series.series.map(colors)
BINS = []
for name, members, cunit in BIN_DEF:
    top, base = band(members)
    BINS.append({"name": name, "top_ma": top, "base_ma": base, "color": colors[cunit]})

def bin_of(mid):
    for i, b in enumerate(BINS):
        if b["top_ma"] <= mid < b["base_ma"] or (i == len(BINS) - 1 and mid >= b["top_ma"]):
            return i
    return None

age["mid_ma"] = (age.ics_base_ma + age.ics_top_ma) / 2
age["bin"] = [bin_of(m) if d else None for m, d in zip(age.mid_ma, dated)]

# ---------------------------------------------------------------- flags
FLAG_FILES = sorted(glob.glob(str(ROOT / "out/qa/flags/*.csv")))
fl = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in FLAG_FILES], ignore_index=True)
# Optional: BOEM Sands Atlas 2023 (data/atlas_2023/) and its cross-check outputs (out/qa/sand_age/).
SANDS_DIR = ROOT / "data/atlas_2023"
SAND_CHK = ROOT / "out/qa/sand_age/sand_age_check.csv"
SAND_XCHK = ROOT / "out/qa/sand_age/XCHK_SAND_AGE.csv"
SANDS_LOADED = (SANDS_DIR / "sands.csv").exists()
if SANDS_LOADED:
    if not (SAND_CHK.exists() and SAND_XCHK.exists()):
        sys.exit("STOP: data/atlas_2023/ exists but out/qa/sand_age/ outputs are missing; run out/qa/sand_age/sand_vs_paleo.py first.")
    fl = pd.concat([fl, pd.read_csv(SAND_XCHK, dtype=str, keep_default_na=False)], ignore_index=True)
fl = fl.fillna("")  # files without corroborated_by give NaN after concat
fl["group"] = fl.code.str.split("_").str[0]
flag_rows_in = len(fl)
# Zero-sample rule (CLAUDE.md): DATA_BAD_DATE_OR_DEPTH rows that only say HIGH/LOW SAMPLE
# is zero, on zero-sample reports, are the same fact as AMBIG_ZERO_SAMPLE_RANGE.
# They are not shown as data errors.
zs = set(zip(h.api12[h.zero_sample], h.report_id[h.zero_sample]))
is_zero_dup = (fl.code == "DATA_BAD_DATE_OR_DEPTH") \
    & fl.note.isin(["high_sample zero or negative", "low_sample zero or negative"]) \
    & pd.Series([k in zs for k in zip(fl.api12, fl.report_id)])
zero_dup_removed = int(is_zero_dup.sum())
fl = fl[~is_zero_dup]
codes = sorted(fl.code.unique())
flag_counts_by_code = fl.code.value_counts().to_dict()

FLAG_TEXT = {
    "DATA_LOW_BELOW_TD": "LOW SAMPLE is deeper than total depth",
    "DATA_HIGH_BELOW_LOW": "HIGH SAMPLE is deeper than LOW SAMPLE",
    "DATA_REPORT_COUNT_MISMATCH": "TOTAL REPORTS does not match the reports present",
    "DATA_RELEASE_BEFORE_WRITTEN": "Public release date is before the paleo effective date",
    "DATA_TVD_GT_MD": "TVD greater than MD",
    "DATA_PICK_OUTSIDE_SAMPLED": "Pick lies outside the HIGH–LOW sample range",
    "DATA_PICK_BELOW_TD": "Pick is deeper than total depth",
    "DATA_MD_NOT_ASCENDING": "MD does not increase down the report",
    "DATA_BAD_DATE_OR_DEPTH": "Unreadable date or depth",
    "GEO_HIATUS_LARGE": "Large age gap between consecutive dated picks (possible hiatus)",
    "GEO_HIATUS_SAMPLED_GAP": "Age gap across a sample-gap marker",
    "GEO_AGE_REVERSAL": "Older pick above a younger one (reversed section)",
    "GEO_REPEATED_SECTION": "Same age repeated after younger picks (repeated section)",
    "GEO_MIXED_SECTION": "Several reversals or repeats (mixed section)",
    "GEO_SALT_OR_STRUCTURE_CONTEXT": "Salt, fault or unconformity marker in the report",
    "GEO_ECOZONE_JUMP": "Ecozone code jumps by 3 or more between intervals",
    "AMBIG_AGE_ORDER_UNCERTAIN": "Age order unclear (low-confidence or ambiguous age string)",
    "AMBIG_SAMPLE_BOUNDARY_ODD": "Sample boundary marker in an odd position",
    "AMBIG_ZERO_SAMPLE_RANGE": "No sample range recorded (HIGH = LOW = 0); pick not checked against it",
    "XCHK_SAND_AGE_CONFLICT": "BOEM Sands Atlas chronozone disagrees with the paleo age above the sand top (cross-check, not an error)",
    "XCHK_SAND_AGE_CONVENTION": "Sands Atlas says Pliocene, paleo pick is Gelasian (Pleistocene in ICS): chart convention (cross-check)",
}

# ---------------------------------------------------------------- per report
p = p.sort_values(["api12", "report_id", "line"])
picks_by_rep = {k: g for k, g in p.groupby(["api12", "report_id"], sort=False)}
eco_by_rep = {k: g for k, g in eco.groupby(["api12", "report_id"], sort=False)}
fl_by_rep = {k: g for k, g in fl.groupby(["api12", "report_id"], sort=False)}

def oldest_pick(g):
    """Oldest dated stage_pick; DEF picks preferred, POS used only if no DEF pick is dated."""
    d = g[g.ai.map(lambda i: bool(dated[i]) if pd.notna(i) else False)]
    if d.empty:
        return None
    for want in ("DEF", "POS"):
        dd = d[d.age_def_pos == want]
        if not dd.empty:
            a = age.loc[dd.ai.astype(int)]
            j = a.ics_base_ma.values.argmax()
            return {"ai": int(dd.ai.iloc[j]), "md": nn(dd.md.iloc[j]), "dp": want,
                    "base": float(a.ics_base_ma.iloc[j]), "bin": nn(a.bin.iloc[j])}
    return None

reports = {}
for r in h.itertuples(index=False):
    k = (r.api12, r.report_id)
    g = picks_by_rep.get(k)
    picks = [] if g is None else [
        [int(x.line), nn(x.md), nn(x.tvd), x.age_def_pos, x.age_at_in, nn(x.ai), x.ecozone, x.eco_def_pos, x.eco_at_in]
        for x in g.itertuples(index=False)]
    e = eco_by_rep.get(k)
    ecos = [] if e is None else [
        [x.ecozone, nn(x.top_md), nn(x.base_md), nn(x.top_tvd), nn(x.base_tvd), x.open_conf, nn(x.n_rows), x.flags]
        for x in e.itertuples(index=False)]
    f = fl_by_rep.get(k)
    flags = [] if f is None else [
        [x.code, x.md_a, x.md_b, x.value_a, x.value_b, x.note, x.corroborated_by]
        for x in f.itertuples(index=False)]
    reports[k] = {
        "api12": r.api12, "rid": r.report_id, "line": int(r.line),
        "hdr": {
            "total_reports": nn(r.total_reports), "well_name": r.well_name,
            "area": r.area, "block": r.block, "lease": r.lease,
            "operator": r.operator, "operator_raw": r.drilling_operator,
            "reporter": r.reporter, "source": r.paleo_report_source,
            "effective": r.paleo_effective_date, "release": r.public_release_date,
            "public_info": r.public_info_code,
            "high_sample": nn(r.high_sample), "low_sample": nn(r.low_sample),
            "first_sample": r.first_sample_examined, "ecozone_eq_mms": r.ecozone_eq_mms,
            "md": nn(r.borehole_md), "tvd": nn(r.borehole_tvd), "rkb": nn(r.rkb_elevation),
            "water_depth": nn(r.water_depth), "lat": nn(r.surface_lat), "lon": nn(r.surface_lon),
            "x": nn(r.surface_x), "y": nn(r.surface_y), "remark": r.remark,
        },
        "zero_sample": bool(r.zero_sample),
        "oldest": oldest_pick(g) if g is not None else None,
        "picks": picks, "eco": ecos, "flags": flags,
    }


# ---------------------------------------------------------------- IHL (optional input)
IHL_DIR = ROOT / "data/ihl_bbg3"
IHL_SRC = [  # category, csv name, top col, base col, type col
    ("PRODUCED", "ihl_produced.csv", "PERF_TOP_MD", "PERF_BASE_MD", "PRODUCT_CODE"),
    ("NPQ", "ihl_not_produced_qualified.csv", "TOP_MD", "BASE_MD", "HYDROCARBON_TYPE"),
    ("NPNQ", "ihl_not_produced_non_qualified.csv", "TOP_MD", "BASE_MD", "HYDROCARBON_TYPE"),
]
IHL_LOADED = all((IHL_DIR / s[1]).exists() for s in IHL_SRC)
IHL_CAVEAT = ("IHL lists only wells on tracts unleased at BOEM lease sale BBG3 (July 2026). Absence from the IHL does not mean no hydrocarbons. "
              "Records are producing perforations and pay or producibility intervals, not shows.")
IHL_COLORS = {"O": "#008a17", "G": "#ec4647", "C": "#f2a600", "B": "#6a4ce2"}   # validated, see build_report.md
IHL_TYPES = {"O": "Oil", "G": "Gas", "C": "Condensate", "B": "Oil and gas (or mixed codes)"}
IHL_CATS = {"PRODUCED": "Produced (perforations)", "NPQ": "Not produced, qualified (pay)", "NPNQ": "Not produced, non-qualified (pay)"}
ihl_stats = {"loaded": IHL_LOADED}
api12_in_dump = set(h.api12)
api10_in_dump = set(h.api10)

def ihl_num(s):
    s = str(s).strip().rstrip(".")
    if s == "":
        return None
    v = float(s)
    return int(v) if v.is_integer() else v

if IHL_LOADED:
    _gl = pd.read_csv(ROOT / "out/gde/ecozone_legend.csv", dtype=str, keep_default_na=False) if (ROOT / "out/gde/ecozone_legend.csv").exists() else None
    if _gl is not None:
        ECO_LABELS = dict(zip(_gl.code, _gl.label)); ECO_LABEL_SRC = "out/gde/ecozone_legend.csv"
    else:  # TODO: switch to out/gde/ecozone_legend.csv when it exists
        ECO_LABELS = {"1": "Transitional – Inner Shelf", "2": "Middle Shelf", "3": "Outer Shelf", "4": "Upper Slope", "5": "Middle Slope",
                      "6": "Lower Slope", "7": "Abyssal", "0": "Terrestrial (land)"}
        ECO_LABEL_SRC = "out/gde/PLAN.md section 1 (TODO: legend CSV missing)"
    grouped = {}      # (api12, cat, top, base) -> dict
    bh_by_api12 = {}
    for cat, fname, tc, bc, typec in IHL_SRC:
        df = pd.read_csv(IHL_DIR / fname, dtype=str, keep_default_na=False)
        df["srcline"] = df.index + 2
        st = {"rows": len(df), "wellbores": df.API_WELL_NUMBER.nunique(), "matched_rows": 0, "matched_wellbores": set(), "intervals": 0}
        for r in df.itertuples(index=False):
            api12 = r.API_WELL_NUMBER
            if api12 not in api12_in_dump:
                continue
            st["matched_rows"] += 1; st["matched_wellbores"].add(api12)
            top, base = ihl_num(getattr(r, tc)), ihl_num(getattr(r, bc))
            k = (api12, cat, top, base)
            g = grouped.setdefault(k, {"codes": set(), "oil": None, "gas": None, "wtr": None, "n": 0, "lines": []})
            code = getattr(r, typec).strip()
            if code:
                g["codes"].add(code)
            if cat == "PRODUCED":
                for vk, col in (("oil", "SumOfMON_O_PROD_VOL"), ("gas", "SumOfMON_G_PROD_VOL"), ("wtr", "SumOfMON_WTR_PROD_VOL")):
                    v = ihl_num(getattr(r, col))
                    if v is not None:
                        g[vk] = (g[vk] or 0) + v
            g["n"] += 1; g["lines"].append(int(r.srcline))
            g["file"] = fname
            if api12 not in bh_by_api12 and r.BOTM_LATITUDE and r.BOTM_LONGITUDE:
                bh_by_api12[api12] = [round(float(r.BOTM_LATITUDE), 6), round(float(r.BOTM_LONGITUDE), 6)]
        ihl_stats[cat] = st
    # unmatched-by-API12 intervals that share an API10 with a well in the dump (other bores), counted per API10
    ihl_other_by_api10 = {}
    ihl_unmatched = {}
    for cat, fname, tc, bc, typec in IHL_SRC:
        df = pd.read_csv(IHL_DIR / fname, dtype=str, keep_default_na=False, usecols=["API_WELL_NUMBER", tc, bc])
        um = df[~df.API_WELL_NUMBER.isin(api12_in_dump)]
        ihl_unmatched[cat] = {"rows": len(um), "wellbores": um.API_WELL_NUMBER.nunique()}
        um = um[um.API_WELL_NUMBER.str[:10].isin(api10_in_dump)].drop_duplicates(["API_WELL_NUMBER", tc, bc])
        for a in um.API_WELL_NUMBER:
            ihl_other_by_api10[a[:10]] = ihl_other_by_api10.get(a[:10], 0) + 1
        ihl_stats[cat]["api10_matched_wells"] = len({a[:10] for a in pd.read_csv(IHL_DIR / fname, dtype=str, keep_default_na=False, usecols=["API_WELL_NUMBER"]).API_WELL_NUMBER if a[:10] in api10_in_dump})
    ihl_stats["groups"] = len(grouped)
    ihl_stats["dup_groups"] = sum(1 for g in grouped.values() if g["n"] > 1)
    ihl_stats["rows_in_dup_groups"] = sum(g["n"] for g in grouped.values() if g["n"] > 1)

    # ---- age and ecozone at each interval, from the report's own picks and ecozone intervals
    iv_by_api12 = {}
    for (api12, cat, top, base), g in grouped.items():
        iv_by_api12.setdefault(api12, []).append((cat, top, base, g))
    age_flag_counts, no_eco = {}, 0
    n_age_ok = 0
    ihl_rows_out = 0
    for (a12, r_id), R in reports.items():
        R["ihl"] = []
        R["bh"] = bh_by_api12.get(a12) if a12 in iv_by_api12 else None
        if a12 not in iv_by_api12:
            continue
        pk = pick_table(R, dated, age.ics_base_ma, age.ics_top_ma)
        rev = reversed_spans(R)
        last_md = last_pick_md(R)
        for cat, top, base, g in sorted(iv_by_api12[a12], key=lambda x: (x[1] if x[1] is not None else 0, x[0])):
            ai, pick_md, flags = age_at(pk, rev, top, last_md)
            if g["n"] > 1:
                flags.append("MULTI_ROW_INTERVAL")
            if ai is not None:
                n_age_ok += 1
            ez = eco_at(R["eco"], top)
            if ez == "":
                no_eco += 1
            for f_ in flags:
                age_flag_counts[f_] = age_flag_counts.get(f_, 0) + 1
            R["ihl"].append([cat, top, base, ",".join(sorted(g["codes"])), g["oil"], g["gas"], g["wtr"], g["n"], ai, ";".join(flags), ez, g["file"],
                             g["lines"], pick_md])
            ihl_rows_out += 1
    ihl_stats.update({"age_flag_counts": age_flag_counts, "no_eco": no_eco, "n_age_ok": n_age_ok, "report_intervals_written": ihl_rows_out})


# ---------------------------------------------------------------- Sands Atlas 2023 (optional input)
SANDS_CAVEAT = ("BOEM Sands Atlas 2023 update. A sand has depth only at its discovery well (the cross-reference has no depth); other wellbores are listed without depth. "
                "SS (subsea) is assumed to be feet, positive down, and is converted to MD with the report's own RKB and TVD/MD pairs. "
                "Volume units are not confirmed and none are shown. Coordinates are NAD27. PIC codes are shown raw.")
SD_TYPES = {"O": "Oil", "G": "Gas", "B": "Oil and gas"}
sands_stats = {"loaded": SANDS_LOADED}
SAND_COLS = ["field", "sand", "sand_name", "chronozone", "play_name", "play_type", "sd_type", "is_discovery", "top_md", "thk", "por", "perm", "sw",
             "orig_boe", "cum_boe", "res_boe", "pic", "oper_res", "n_rows", "age", "age_flag", "eco", "xchk", "src_rows", "pick_md", "depth_flag", "flag"]
if SANDS_LOADED:
    sys.path.insert(0, str(ROOT / "out/sands"))
    import sands_lib as sl
    SD = sl.load_sands()
    sd_df, xr_raw, xr_g, pl_df, cz_df = SD["sands"], SD["xref_raw"], SD["xref"], SD["plays"], SD["chronozones"]
    chk = pd.read_csv(SAND_CHK, dtype=str, keep_default_na=False)
    chk_by = {(r["sand_name"], r["api12"], r["report_id"]): r for r in chk.to_dict("records")}
    # play descriptions come from plays.csv only (join on PLAY code, then on play number)
    pd_num = dict(zip(pl_df.PLAY_NUMBER, pl_df.PLAY_NAME_DESCRIPTION)); pd_code = dict(zip(pl_df.PLAY, pl_df.PLAY_NAME_DESCRIPTION))
    play_desc = {}
    for r in sd_df.drop_duplicates("PLAY_NAME").to_dict("records"):
        if r["PLAY_NAME"]:
            play_desc[r["PLAY_NAME"]] = pd_code.get(r["PLAY_NAME"]) or pd_num.get(r["PLAY_NUM"]) or ""
    sd_recs = sd_df.to_dict("records")
    sd_by_key = {(r["BOEM_FIELD"], r["SAND"]): r for r in sd_recs}
    assert len(sd_by_key) == len(sd_recs), "(BOEM_FIELD, SAND) is not unique in sands.csv"
    entries = {}     # api12 -> {(field, sand): {"sd": sands row | None, "x": grouped xref row | None}}
    for r in xr_g[xr_g.api12.isin(api12_in_dump)].to_dict("records"):
        entries.setdefault(r["api12"], {})[(r["BOEM_FIELD"], r["SAND"])] = {"sd": sd_by_key.get((r["BOEM_FIELD"], r["SAND"])), "x": r}
    n_xref_wellbores = len(entries)
    for r in sd_recs:
        if r["WELLAPI"] in api12_in_dump:
            entries.setdefault(r["WELLAPI"], {}).setdefault((r["BOEM_FIELD"], r["SAND"]), {"sd": r, "x": None})["sd"] = r
    N = sl.num
    def rnd(v, k=3):
        return None if v is None else (int(v) if float(v).is_integer() else round(v, k))
    n_sand_rows = n_disc_rows = n_md = n_age_ok_s = n_age_mismatch = 0
    s_flag_counts = {}
    for (a12, r_id), R in reports.items():
        R["sands"] = []
        ent = entries.get(a12)
        if not ent:
            continue
        pk = pick_table(R, dated, age.ics_base_ma, age.ics_top_ma)
        rev, last_md = reversed_spans(R), last_pick_md(R)
        rows = []
        for (fld, snd), e in ent.items():
            r, x = e["sd"], e["x"]
            is_disc = bool(r is not None and r["WELLAPI"] == a12)
            top = ai = pick_md = None; dflag = aflag = ez = xc = ""
            if is_disc:
                c = chk_by.get((r["SAND_NAME"], a12, r_id))
                if c is None:
                    sys.exit(f"STOP: sand_age_check.csv has no row for {r['SAND_NAME']} {a12} report {r_id}; rerun sand_vs_paleo.py")
                top, dflag, xc = N(c["sand_md"]), c["depth_flag"], c["class"]
                if top is not None:
                    ai, pick_md, af = age_at(pk, rev, top, last_md)
                    aflag, ez = ";".join(af), eco_at(R["eco"], top)
                    n_md += 1
                    n_age_ok_s += ai is not None
                    n_age_mismatch += (age.age_string[ai] if ai is not None else "") != c["pick_age"]
                    for f_ in af:
                        s_flag_counts[f_] = s_flag_counts.get(f_, 0) + 1
                n_disc_rows += 1
            if x is not None and x["flag"]:
                s_flag_counts[x["flag"]] = s_flag_counts.get(x["flag"], 0) + 1
            g = (lambda k: r[k]) if r is not None else (lambda k: "")
            rows.append([fld, snd, g("SAND_NAME"), g("CHRONOZONE"), g("PLAY_NAME"), g("PLAY_TYPE"), g("SD_TYPE"), is_disc, rnd(top, 1),
                         rnd(N(g("THK")), 2), rnd(N(g("POROSITY"))), rnd(N(g("PERMEABILITY")), 1), rnd(N(g("SW"))),
                         rnd(N(g("ORIGINAL BOE")), 1), rnd(N(g("CUM BOE")), 1), rnd(N(g("BOE RESERVES")), 1),
                         x["pic_set"] if x else "", x["oper_res_set"] if x else "", int(x["n_rows"]) if x else 0,
                         nn(ai), aflag, ez, xc, x["src_rows"] if x else "", nn(pick_md), dflag, x["flag"] if x else ""])
        rows.sort(key=lambda t: (t[8] is None, t[8] or 0, t[0], t[1]))
        R["sands"] = rows
        n_sand_rows += len(rows)
    sands_stats.update({"report_rows": n_sand_rows, "discovery_report_rows": n_disc_rows, "with_md": n_md, "age_ok": n_age_ok_s,
                        "age_mismatch": n_age_mismatch, "flag_counts": s_flag_counts, "xref_wellbores": n_xref_wellbores,
                        "discovery_sands": int(sd_df.WELLAPI.isin(api12_in_dump).sum()),
                        "depth_flags": {k: int(v) for k, v in chk.depth_flag.replace("", "ok").value_counts().items()},
                        "xref_rows_in": int(xr_raw.WELL_API.isin(api12_in_dump).sum()),
                        "xref_rows_out": int((~xr_raw.WELL_API.isin(api12_in_dump)).sum()),
                        "xref_groups_in": int(xr_g.api12.isin(api12_in_dump).sum()),
                        "xref_dup_rows_in": int(xr_g[xr_g.api12.isin(api12_in_dump)].n_rows.sub(1).sum()),
                        "xref_not_in_sands": int((xr_g.api12.isin(api12_in_dump) & (xr_g.flag != "")).sum())})

# ---------------------------------------------------------------- per well
ops = sorted(h.operator.dropna().unique())
op_i = {o: i for i, o in enumerate(ops)}
features, shards = [], {}
multi_coord_wells = 0
for api10, g in h.sort_values(["api12", "report_id"]).groupby("api10", sort=True):
    reps = [reports[(a, r)] for a, r in zip(g.api12, g.report_id)]
    coords = g[["surface_lon", "surface_lat"]].round(6).drop_duplicates()
    if len(coords) > 1:
        multi_coord_wells += 1
    latest = g.sort_values("eff", na_position="first").iloc[-1]
    olds = [x["oldest"] for x in reps if x["oldest"]]
    old = None
    if olds:
        defs = [o for o in olds if o["dp"] == "DEF"] or olds
        old = max(defs, key=lambda o: o["base"])
    nflag = {"DATA": 0, "GEO": 0, "AMBIG": 0}
    for x in reps:
        for fr in x["flags"]:
            grp = fr[0].split("_")[0]
            nflag[grp] = nflag.get(grp, 0) + 1     # XCHK and any future prefix count here without crashing
    props = {
        "a": api10,
        "n": g.well_name.mode().iloc[0],
        "ar": latest.area, "b": latest.block, "l": latest.lease,
        "o": op_i.get(latest.operator, -1),
        "r": len(g), "wb": g.api12.nunique(),
        "w12": " ".join(sorted(g.api12.unique())),
        "td": nn(g.borehole_md.max()), "wd": nn(g.water_depth.max()),
        "s": old["bin"] if old else -1,
        "sa": old["ai"] if old else -1,
        "fd": nflag["DATA"], "fg": nflag["GEO"], "fa": nflag["AMBIG"],
        "z": int(g.zero_sample.sum()),
        "y": nn(latest.eff.year) if pd.notna(latest.eff) else None,
        "mc": len(coords),
    }
    props["hi"], props["ht"] = 0, ""
    if IHL_LOADED:
        seen12 = {}
        for x in reps:
            if x["ihl"] and x["api12"] not in seen12:
                seen12[x["api12"]] = x["ihl"]
        props["hi"] = sum(len(v) for v in seen12.values())
        props["ht"] = "".join(sorted({c for v in seen12.values() for iv_ in v for c in ("B" if len(iv_[3].split(",")) > 1 else iv_[3]) if c in "OGBC"}))
    if SANDS_LOADED:
        props["fx"] = nflag.get("XCHK", 0)
        seen12 = {}
        for x in reps:
            if x["sands"] and x["api12"] not in seen12:
                seen12[x["api12"]] = x["sands"]
        props["sn"] = sum(len(v) for v in seen12.values())
        pts_ = sorted({t[5] for v in seen12.values() for t in v if t[5]})
        props["sp"] = ("|" + "|".join(pts_) + "|") if pts_ else ""
    lon, lat = float(g.surface_lon.iloc[0]), float(g.surface_lat.iloc[0])
    features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
                     "properties": props})
    shards.setdefault(api10[-2:], {})[api10] = {"api10": api10, "reports": reps, "ihl_other": ihl_other_by_api10.get(api10, 0) if IHL_LOADED else 0}

# ---------------------------------------------------------------- write
(DATA / "detail").mkdir(parents=True, exist_ok=True)
for f in (DATA / "detail").glob("*.json"):
    f.unlink()
dump = lambda obj, path: path.write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False), encoding="utf-8")
dump({"type": "FeatureCollection", "features": features}, DATA / "wells.geojson")
ages_out = [[s, k, nn(ep), nn(st), nn(tx), nn(b), nn(t), nn(c), nn(nt), nn(bi)] for s, k, ep, st, tx, b, t, c, nt, bi in zip(
    age.age_string, age.kind, age.epoch, age.stage, age.taxon, age.ics_base_ma, age.ics_top_ma, age.confidence, age.notes, age.bin)]
dump({"cols": ["age_string", "kind", "epoch", "stage", "taxon", "base_ma", "top_ma", "confidence", "notes", "bin"],
      "rows": ages_out}, DATA / "ages.json")
for s, obj in shards.items():
    dump(obj, DATA / "detail" / f"{s}.json")

n_picks_out = sum(len(r["picks"]) for r in reports.values())
n_eco_out = sum(len(r["eco"]) for r in reports.values())
n_flag_out = sum(len(r["flags"]) for r in reports.values())
wells_by_bin = pd.Series([f["properties"]["s"] for f in features]).value_counts().to_dict()

checks = [
    ("Reports (header rows)", len(reports), key["reports"]),
    ("Wellbores (distinct API12)", h.api12.nunique(), key["apis"]),
    ("Wells (distinct API10) = map points", len(features), key["api10"]),
    ("Paleo rows written as picks", n_picks_out, key["rows"]),
    ("Distinct leases", h.lease.nunique(), key["lease_n"]),
    ("Distinct area+block", (h.area + h.block).nunique(), key["blocks_n"]),
    ("Distinct PALEO AGE strings in age_map", len(age), key["distinct_ages"]),
    ("Wells with more than one surface coordinate (lat/lon to 6 decimals)", multi_coord_wells, key["multi_coord"]),
    ("Zero-sample reports", int(h.zero_sample.sum()), 3872),
    ("Ecozone intervals written", n_eco_out, len(eco)),
    ("Flag rows written", n_flag_out, flag_rows_in - zero_dup_removed),
]
meta = {
    "built": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
    "source": "BOEM GEPALDMP paleo dump, 01-Sep-2026 (gepaldmp_Header.txt, gepaldmp_Paleo.txt)",
    "bins": BINS,
    "series": series[["series", "base_ma", "top_ma", "color"]].to_dict("records"),
    "operators": ops,
    "flag_text": FLAG_TEXT,
    "flag_counts": flag_counts_by_code,
    "zero_dup_removed": zero_dup_removed,
    "pick_cols": ["line", "md", "tvd", "def_pos", "at_in", "age", "ecozone", "eco_def_pos", "eco_at_in"],
    "eco_cols": ["ecozone", "top_md", "base_md", "top_tvd", "base_tvd", "open_conf", "n_rows", "flags"],
    "flag_cols": ["code", "md_a", "md_b", "value_a", "value_b", "note", "corroborated_by"],
    "keys": {"a": "API10", "n": "well name", "ar": "area", "b": "block", "l": "lease",
             "o": "operator index (latest report)", "r": "reports", "wb": "wellbores", "w12": "API12 list",
             "td": "max borehole MD (ft)", "wd": "water depth (ft)", "s": "colour bin of oldest dated pick (-1 none)",
             "sa": "age index of that pick", "fd": "DATA flag rows", "fg": "GEO flag rows", "fa": "AMBIG flag rows",
             "z": "zero-sample reports", "y": "latest paleo effective year", "mc": "distinct surface coordinates"},
    "counts": {"wells": len(features), "reports": len(reports), "picks": n_picks_out,
               "wells_by_bin": {str(k): v for k, v in wells_by_bin.items()},
               "multi_coord_wells": multi_coord_wells, "missing_age_strings": len(missing_age)},
}
if IHL_LOADED:
    meta["ihl"] = {"loaded": True, "caveat": IHL_CAVEAT, "colors": IHL_COLORS, "types": IHL_TYPES, "cats": IHL_CATS,
                   "eco_labels": ECO_LABELS, "eco_label_source": ECO_LABEL_SRC,
                   "source": "BOEM Indicated Hydrocarbon List, lease sale BBG3, database dated 2026-07-06 (https://www.boem.gov/oil-gas-energy/resource-evaluation/indicated-hydrocarbon-list)",
                   "cols": ["cat", "top_md", "base_md", "codes", "oil", "gas", "water", "n_rows", "age", "flags", "eco", "file", "lines", "pick_md"],
                   "counts": {k: ({kk: (len(vv) if isinstance(vv, set) else vv) for kk, vv in v.items()} if isinstance(v, dict) else v) for k, v in ihl_stats.items()},
                   "wells_with_ihl": sum(1 for f in features if f["properties"]["hi"] > 0)}
    meta["keys"]["hi"] = "matched IHL intervals (grouped) on the well's bores in the dump"
    meta["keys"]["ht"] = "IHL hydrocarbon types present (O oil, G gas, C condensate, B = IHL 'both', or more than one product code on the interval; the oil and gas filters count B under both)"
else:
    meta["ihl"] = {"loaded": False}
if SANDS_LOADED:
    ptypes = sorted({r for r in sd_df.PLAY_TYPE if r})
    meta["sands"] = {"loaded": True, "caveat": SANDS_CAVEAT, "colors": IHL_COLORS, "sd_types": SD_TYPES, "cols": SAND_COLS,
                     "source": "BOEM Gulf of America Gas and Oil Sands Atlas, 2023 update (data/atlas_2023/)",
                     "play_types": ptypes, "plays": play_desc,
                     "play_type_plays": {t: sorted({r["PLAY_NAME"] for r in sd_recs if r["PLAY_TYPE"] == t}) for t in ptypes},
                     "chrono": {c: [d, k] for c, d, k in zip(cz_df.code, cz_df.description, cz_df.kind)},
                     "xchk_classes": {"AGREE_SERIES": "same epoch and series", "AGREE_EPOCH": "same epoch, different series",
                                      "CONVENTION_GELASIAN": "paleo Gelasian vs atlas Pliocene (chart convention)",
                                      "NEAR_PICK": "sand top within 200 ft of a pick whose epoch matches", "CONFLICT": "chronozone and paleo age disagree",
                                      "NOT_TESTABLE": "no depth, no pick above, or a group chronozone"},
                     "counts": sands_stats, "wells_with_sands": sum(1 for f in features if f["properties"]["sn"] > 0)}
    meta["keys"]["sn"] = "Sands Atlas sands listed on the well's bores in the dump (discovery or cross-reference)"
    meta["keys"]["sp"] = "Sands Atlas play types present, '|'-delimited"
    meta["keys"]["fx"] = "XCHK (cross-check) flag rows"
else:
    meta["sands"] = {"loaded": False}
dump(meta, DATA / "meta.json")

# ---------------------------------------------------------------- report
size = lambda f: os.path.getsize(f) / 1e6
shard_sizes = [size(f) for f in (DATA / "detail").glob("*.json")]
lines = ["# Atlas build report", "", f"Built {meta['built']} by `out/atlas/build.py`.", "",
         "## Counts vs answer key (`out/ref/explorer_stats.json` unless noted)", "",
         "| Check | Built | Expected | Status |", "|---|---|---|---|"]
fails = 0
for name, got, exp in checks:
    ok = got == exp
    fails += not ok
    lines.append(f"| {name} | {got:,} | {exp:,} | {'PASS' if ok else 'FAIL'} |")
lines += ["", "Zero-sample reports: 3,872 is the CLAUDE.md figure. Ecozone and flag rows are checked against their source files.", "",
          "## Decisions applied", "",
          "- One map point per well (API10), at the surface location of its first API12 in sort order. "
          f"{multi_coord_wells} wells have more than one distinct surface coordinate across their reports; the panel lists each report's own coordinates.",
          "- Well name, area, block, lease and operator on the point come from the report with the latest paleo effective date.",
          "- Point colour = series bin of the oldest dated pick (age_map kind == stage_pick with both ages). DEF picks are used when the well has any dated DEF pick, otherwise POS. "
          "The bin is chosen by the pick's span midpoint against `out/ref/ics_series.csv`.",
          f"- {zero_dup_removed:,} DATA_BAD_DATE_OR_DEPTH rows were left out: they only restate that HIGH and LOW SAMPLE are 0 on zero-sample reports, "
          "which AMBIG_ZERO_SAMPLE_RANGE already records (CLAUDE.md zero-sample rule).",
          "- QA flags are shown as they stand in `out/qa/flags/` (current ambiguity rule). Ecozone last interval ends at the last sample (BASE_LAST_SAMPLE).",
          "- Operator names use `out/names/operator_map.csv` canonical names; the raw name is kept in the detail.",
          "",
          "## Wells by colour bin", "", "| Bin | Wells |", "|---|---|"]
for i, b in enumerate(BINS):
    lines.append(f"| {b['name']} ({b['top_ma']}–{b['base_ma']} Ma) | {wells_by_bin.get(i, 0):,} |")
lines.append(f"| No dated stage pick | {wells_by_bin.get(-1, 0):,} |")
lines += ["", "## Flag rows shown, by code", "", "| Code | Rows |", "|---|---|"]
for c in codes:
    lines.append(f"| {c} | {flag_counts_by_code[c]:,} |")

if IHL_LOADED:
    S = ihl_stats
    expect = {"PRODUCED": (3805, 9318), "NPQ": (146, 303), "NPNQ": (146, 218)}
    lines += ["", "## IHL hydrocarbon intervals", "",
              "Input: `data/ihl_bbg3/*.csv` (BOEM Indicated Hydrocarbon List, sale BBG3). Join: API_WELL_NUMBER = paleo api12. " + IHL_CAVEAT, "",
              "| Table | Rows | Wellbores | Matched wellbores | Matched rows | Expected (plan) | Status | Grouped intervals | Duplicate groups | Rows in dup groups | Unmatched rows | Unmatched wellbores | Matched wells (API10, any bore) |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    ihl_fail = 0
    for cat, fname, *_ in IHL_SRC:
        st = S[cat]; ex = expect[cat]
        mw, mr = len(st["matched_wellbores"]), st["matched_rows"]
        ng = sum(1 for k in grouped if k[1] == cat)
        nd = sum(1 for k, g in grouped.items() if k[1] == cat and g["n"] > 1)
        rd = sum(g["n"] for k, g in grouped.items() if k[1] == cat and g["n"] > 1)
        rows_in_groups = sum(g["n"] for k, g in grouped.items() if k[1] == cat)
        ok = (mw, mr) == ex and rows_in_groups == mr and mr + ihl_unmatched[cat]["rows"] == st["rows"]
        ihl_fail += not ok
        lines.append(f"| {IHL_CATS[cat]} | {st['rows']:,} | {st['wellbores']:,} | {mw:,} | {mr:,} | {ex[0]:,} / {ex[1]:,} | {'PASS' if ok else 'FAIL'} | {ng:,} | {nd:,} | {rd:,} | {ihl_unmatched[cat]['rows']:,} | {ihl_unmatched[cat]['wellbores']:,} | {st['api10_matched_wells']:,} |")
    lines += ["", "Closure (each row of the table above): rows = matched rows + unmatched rows, and the sum of rows over grouped intervals = matched rows. "
              "'IHL wellbores not in paleo dump' are the unmatched wellbores; they stay in the CSVs and are not dropped.", "",
              f"- Intervals written to report tabs: {S['report_intervals_written']:,} (an interval repeats on every report tab of its wellbore). "
              f"Map points with IHL intervals: {meta['ihl']['wells_with_ihl']:,} wells.",
              f"- Intervals with an age from a pick in the same report: {S['n_age_ok']:,}. Age flags (an interval can carry several): "
              + ", ".join(f"{k} {v:,}" for k, v in sorted(S['age_flag_counts'].items())) + ".",
              f"- Intervals with no ecozone covering the top: {S['no_eco']:,}.",
              "- Ecozone rule at an interval top: the first ecozone interval of the report with top_md <= interval top < base_md; if none, the first with top_md <= interval top <= base_md. "
              "The second pass is inclusive on purpose so that a zero-thickness ecozone interval (top = base, 150 exist because the last AT sits at the last sample) or an interval top exactly at a base still gets a label. The plan does not state this rule; an independent re-derivation without the second pass differs in 3 of 9,986 report-intervals.",
              "- Flag BELOW_LAST_SAMPLE: interval top deeper than the deepest paleo row in that report (not the header HIGH/LOW SAMPLE range).",
              f"- Ecozone labels from {ECO_LABEL_SRC}. Ages only from age_map.csv via picks (no ages typed in build.py).",
              "", "### Hydrocarbon colour validation (dataviz `validate_palette.py`, categorical, all pairs, surface #ffffff)", "",
              "Oil #008a17 · Gas #ec4647 · Condensate #f2a600 · Both #6a4ce2 (first choice, condensate blue, failed the normal-vision floor: purple vs blue dE 12.4).", "", "```"]
    lines += [l for l in (ROOT / "out/atlas/ihl_palette.txt").read_text().splitlines() if l.strip()] if (ROOT / "out/atlas/ihl_palette.txt").exists() else ["(palette output file missing)"]
    lines += ["```", "", "The amber contrast WARN (2.05:1 on white) is covered by the legend, tooltips and table, which always name the type; pay intervals are outlined, perforations solid."]
    fails += ihl_fail
else:
    lines += ["", "## IHL hydrocarbon intervals", "", "IHL not loaded (`data/ihl_bbg3/` missing)."]
if SANDS_LOADED:
    S2 = sands_stats
    sc = [("Discovery sands whose WELLAPI is in the dump", S2["discovery_sands"], 4852),
          ("Xref wellbores (API12) in the dump", S2["xref_wellbores"], 4887),
          ("Xref rows: in dump + not in dump = total", S2["xref_rows_in"] + S2["xref_rows_out"], len(xr_raw)),
          ("Xref rows in dump = grouped rows + duplicate rows", S2["xref_groups_in"] + S2["xref_dup_rows_in"], S2["xref_rows_in"]),
          ("Discovery sand x report rows in check file = in atlas", S2["discovery_report_rows"], int(chk.api12.isin(api12_in_dump).sum())),
          ("Atlas age at sand top vs sand_age_check.csv pick (mismatches)", S2["age_mismatch"], 0)]
    sfail = 0
    lines += ["", "## BOEM Sands Atlas 2023", "",
              "Input: `data/atlas_2023/*.csv` via `out/sands/sands_lib.py`; discovery-well depth and cross-check class from `out/qa/sand_age/sand_age_check.csv` "
              "(`sand_vs_paleo.py`); age and ecozone at the sand top from `out/atlas/depth_rules.py`. " + SANDS_CAVEAT, "",
              "| Check | Built | Expected | Status |", "|---|---|---|---|"]
    for name, got, exp in sc:
        ok_ = got == exp; sfail += not ok_
        lines.append(f"| {name} | {got:,} | {exp:,} | {'PASS' if ok_ else 'FAIL'} |")
    fails += sfail
    lines += ["", f"- Sand rows written to report tabs: {S2['report_rows']:,} (a sand repeats on every report tab of its wellbore); discovery rows {S2['discovery_report_rows']:,}, "
              f"of which {S2['with_md']:,} have a converted MD and {S2['age_ok']:,} an age at the top. Map points with sands: {meta['sands']['wells_with_sands']:,} wells.",
              f"- Flags (an interval can carry several): " + ", ".join(f"{k} {v:,}" for k, v in sorted(S2["flag_counts"].items())) + ".",
              f"- Xref rows whose (BOEM_FIELD, SAND) is not in the sands table: {S2['xref_not_in_sands']:,} grouped rows in the dump (listed, with flag SAND_NOT_IN_SANDS_TABLE and no sand attributes).",
              f"- Play types: {len(ptypes)}; descriptions come from plays.csv (play level), none invented."]
else:
    lines += ["", "## BOEM Sands Atlas 2023", "", "Sands atlas not loaded (`data/atlas_2023/` missing)."]
lines += ["", "## Files", "",
          f"- `data/wells.geojson`: {size(DATA / 'wells.geojson'):.1f} MB",
          f"- `data/ages.json`: {size(DATA / 'ages.json'):.2f} MB",
          f"- `data/detail/*.json`: {len(shard_sizes)} shards, {sum(shard_sizes):.1f} MB total, largest {max(shard_sizes):.2f} MB",
          f"- PALEO AGE strings missing from age_map: {len(missing_age)}"]
(OUT / "build_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
sys.exit(1 if fails or missing_age else 0)
