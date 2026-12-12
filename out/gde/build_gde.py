"""Build GDE (gross depositional environment) well picks, coverage and maps (out/gde/).

Run from the repo root:
    out/parsed/venv/bin/python -I out/gde/build_gde.py

Inputs (nothing re-parsed from the raw text):
    data/petgeo2018-008_si_003.pdf           BOEM biostratigraphic chart (legend + colours)
    out/parsed/header.parquet, paleo.parquet
    out/ecozone/ecozone_intervals.parquet
    out/age/age_map.csv                      ONLY source of ages (CLAUDE.md single-table rule)
    out/qa/flags/*.csv
    out/ref/explorer_stats.json              answer key
See out/gde/PLAN.md for the method and out/gde/README.md for results.
"""
import hashlib, json, math, os, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
# --slicing epoch (default, outputs in out/gde/) | chronozone (outputs in out/gde/chronozone/)
SLICING = "epoch"
if "--slicing" in sys.argv:
    SLICING = sys.argv[sys.argv.index("--slicing") + 1]
    if SLICING not in ("epoch", "chronozone"):
        sys.exit("STOP: --slicing must be epoch or chronozone")
OUT = ROOT / "out/gde" if SLICING == "epoch" else ROOT / "out/gde/chronozone"
MAPS = OUT / "gde_maps"
DATA = MAPS / "data"
for d in (OUT, MAPS, DATA):
    d.mkdir(parents=True, exist_ok=True)

AGE_MAP = ROOT / "out/age/age_map.csv"
if not AGE_MAP.exists():
    sys.exit("STOP: out/age/age_map.csv is missing (CLAUDE.md: it is the only source of ages).")

# ---------------------------------------------------------------- parameters
MASK_KM = 10.0           # plan rule 11 / decision 5
MASK_KM_CHECK = 25.0
CELL_KM = 2.0
DISPLACED_MAX_FT = 300   # plan step 5
DISPLACED_MIN_JUMP = 2
MIN_WELLS_EXTRA_SLICE = 100
CAPTION = ("Ecozone labels: BOEM Biostratigraphic Chart (Witrock et al. 2003); link to the GEPALDMP ECOZONE "
           "field inferred, not stated in the dump documentation. Code 0 = Terrestrial (not on the chart; per data owner).")
TAN0 = "#C8B48A"         # code 0 colour, chosen here, not from the chart (plan rule 13)
BLANK_GREY = "#B5B5B5"
# Sands overlay marks: shape per play class, outline = first three validated categorical slots (dataviz palette.md,
# `validate_palette.py --pairs all --surface #F4F2EC`: all checks pass; contrast WARN relieved by legend and popup labels). "Other" = neutral grey.
PLAY_STYLE = {"A": ("o", "#257de0"), "B": ("^", "#f47230"), "C": ("s", "#00b894"), "Other": ("x", "#555555")}
# Map colours (user decision 2026-12-11: sequential ramp instead of the chart colours, which fail the dataviz validator).
# One-hue blue ramp, steps 300/400/500/600/700 of out dataviz palette; the only 5-step selection that passed
# `validate_palette.py --ordinal --pairs all --surface #F4F2EC`. 7 codes cannot get 7 validated steps, so codes are grouped.
RAMP = {1: "#6aabf1", 2: "#6aabf1", 3: "#338ced", 4: "#2370cd", 5: "#1757ac", 6: "#0e3d7e", 7: "#0e3d7e"}
MAP_CLASS = {1: "A inner+middle shelf (0-100 m)", 2: "A inner+middle shelf (0-100 m)", 3: "B outer shelf (100-200 m)",
             4: "C upper slope (200-500 m)", 5: "D middle slope (500-1000 m)", 6: "E lower slope+abyssal (>1000 m)", 7: "E lower slope+abyssal (>1000 m)"}
EQ_N_NOTE = ("168 reports with ECOZONE EQ MMS = N have a markedly shallower code mix; kept, not separated. "
             "Colours are a one-hue ramp grouping codes 1-2 and 6-7 (exact code in popup/CSV).")
# default slices (plan section 2.5), in young-to-old order. group = how age_map rows are grouped.
DEFAULT_SLICES = ["Pleistocene", "Pliocene", "Upper Miocene", "Middle Miocene", "Lower Miocene", "Oligocene"] if SLICING == "epoch" else []
LOG = []
def log(*a):
    s = " ".join(str(x) for x in a)
    print(s); LOG.append(s)

# ======================================================================
# GATE 0: legend from the PDF itself
# ======================================================================
def gate0_legend():
    import warnings; warnings.filterwarnings("ignore")
    import pymupdf
    pdf = ROOT / "data/petgeo2018-008_si_003.pdf"
    sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    page = pymupdf.open(pdf)[0]
    clip = pymupdf.Rect(1700, 2940, 2400, 3200)
    words = [w for w in page.get_text("words", clip=clip)]
    expect = {  # what plan section 1 says; the PDF text must agree
        1: ("Transitional – Inner Shelf", 0, 20), 2: ("Middle Shelf", 20, 100), 3: ("Outer Shelf", 100, 200),
        4: ("Upper Slope", 200, 500), 5: ("Middle Slope", 500, 1000), 6: ("Lower Slope", 1000, 2000),
        7: ("Abyssal", 2000, None)}
    # rows: code digits in the Code column at x ~1809-1814
    rows = {}
    for w in words:
        if 1805 < w[0] < 1818 and re.fullmatch(r"[1-7]", w[4]) and 3075 < w[1] < 3190:
            rows[int(w[4])] = (w[1] + w[3]) / 2
    assert sorted(rows) == list(range(1, 8)), f"legend rows not found: {rows}"
    got = {}
    for code, yc in rows.items():
        zone = " ".join(w[4] for w in sorted(words, key=lambda w: w[0]) if 1830 < w[0] < 1960 and abs((w[1]+w[3])/2 - yc) < 4)
        dep = " ".join(w[4] for w in sorted(words, key=lambda w: w[0]) if 1960 < w[0] < 2060 and abs((w[1]+w[3])/2 - yc) < 5)
        if code == 7:  # ">2000" sits in the zone column because the cell is wide
            dep = " ".join(w[4] for w in words if abs((w[1]+w[3])/2 - yc) < 5 and w[4].startswith(">"))
        got[code] = (zone.replace("Slope Lower", "Lower Slope"), dep)
    problems = []
    for code, (name, lo, hi) in expect.items():
        zname, dep = got[code]
        zname_clean = re.sub(r"\s*>2000\s*", "", zname).strip()
        nums = [int(n) for n in re.findall(r"\d+", dep)]
        want = [hi] if code == 7 else [lo, hi]
        if code == 1: want = [20]  # '0' sits in a separate text block above the '– 20' cell
        if zname_clean != name: problems.append((code, "name", zname_clean, name))
        if code == 1:
            ok = 20 in nums
        elif code == 7:
            ok = 2000 in nums
        else:
            ok = sorted(nums) == sorted(want)
        if not ok: problems.append((code, "depth", dep, want))
    if problems:
        sys.exit(f"STOP: legend does not match the PDF text layer: {problems}")
    # colours: seven filled zone rectangles in the bathymetric diagram, left to right = codes 1..7
    fills = []
    for d in page.get_drawings():
        f = d.get("fill")
        if not f: continue
        rgb = tuple(round(c * 255) for c in f)
        if rgb in ((255, 255, 255), (0, 0, 0), (193, 193, 193)): continue
        r = d["rect"]
        if r.y0 > 2960 and r.y0 < 2990 and r.x0 > 1700 and r.x1 < 2500:
            fills.append((r.x0, rgb))
    fills.sort()
    assert len(fills) == 7, fills
    colors = {c: "#%02X%02X%02X" % fills[c - 1][1] for c in range(1, 8)}
    leg = []
    leg.append(dict(code="0", label="Terrestrial (land)", water_depth_m_low="", water_depth_m_high="", color_hex=TAN0,
                    source="user, 2026-12-11; colour chosen here (muted tan), not from the chart", status="USER_STATED"))
    for c in range(1, 8):
        name, lo, hi = expect[c]
        leg.append(dict(code=str(c), label=name, water_depth_m_low=lo, water_depth_m_high="" if hi is None else hi,
                        color_hex=colors[c],
                        source="BOEM Biostratigraphic Chart (Witrock et al. 2003) as data/petgeo2018-008_si_003.pdf; "
                               "text layer and fill colour read with PyMuPDF; code 7 is >2000 m",
                        status="VERIFIED_CHART"))
    for r in leg:
        r["chart_color_hex"] = r["color_hex"]
        r["map_class"] = "land" if r["code"] == "0" else MAP_CLASS[int(r["code"])]
        if r["code"] != "0": r["color_hex"] = RAMP[int(r["code"])]
        r["source"] = r["source"] + ("; color_hex = map colour (sequential ramp, user decision 2026-12-11), chart_color_hex = chart fill" if r["code"] != "0" else "")
    legdf = pd.DataFrame(leg)
    legdf.to_csv(OUT / "ecozone_legend.csv", index=False)
    with open(ROOT / "out/ref/boem_ecozone_colors.csv" if SLICING == "epoch" else os.devnull, "w") as f:
        f.write("# Source: data/petgeo2018-008_si_003.pdf (BOEM Biostratigraphic Chart of the Gulf of Mexico Offshore Region, "
                "Jurassic to Quaternary, Witrock et al. 2003; Petroleum Geoscience 2018 supplement)\n")
        f.write(f"# PDF sha256 {sha}\n")
        f.write("# Method: fill colour of the seven filled rectangles of the Bathymetric Zonation diagram (page 1, y 2975-3185 pt), "
                "ordered by x position = codes 1..7, read from the PDF vector drawing with PyMuPDF (get_drawings). No values typed.\n")
        f.write("# Code 0 is not on the chart: muted tan chosen in build_gde.py. Blank ecozone = neutral grey, also chosen there.\n")
        f.write("code,hex,source\n")
        f.write(f"0,{TAN0},chosen (not from chart)\n")
        for c in range(1, 8):
            f.write(f"{c},{colors[c]},chart PDF\n")
    log("Gate 0: legend text matches PDF (codes 1-7); chart colours", colors)
    return legdf, dict(RAMP), sha

# ======================================================================
# load + age framework
# ======================================================================
def load_inputs():
    h = pd.read_parquet(ROOT / "out/parsed/header.parquet")
    p = pd.read_parquet(ROOT / "out/parsed/paleo.parquet")
    iv = pd.read_parquet(ROOT / "out/ecozone/ecozone_intervals.parquet")
    key = json.load(open(ROOT / "out/ref/explorer_stats.json"))["G"]
    assert len(h) == key["reports"] == 14732, len(h)
    assert len(p) == key["rows"] == 197059, len(p)
    assert len(iv) == 28321, len(iv)
    h["rkey"] = h.api12 + "|" + h.report_id
    p["rkey"] = p.api12 + "|" + p.report_id
    iv["rkey"] = iv.api12 + "|" + iv.report_id
    assert h.rkey.is_unique and set(p.rkey) <= set(h.rkey) and set(iv.rkey) <= set(h.rkey)
    log("Reconciled: reports", len(h), "paleo rows", len(p), "ecozone intervals", len(iv))
    return h, p, iv, key

def build_slices_chronozone():
    """Chronozone slices: one slice per BOEM chronozone (code-list order). Only stage_pick rows that have
    ICS ages AND a chronozone in age_map.csv take part; picks without one are ignored. A slice's age span is
    DERIVED (min top / max base of its tagged age_map rows, ICS) and only labelled 'approx.'; the chart's own ages are never used."""
    a = pd.read_csv(AGE_MAP, dtype=str, keep_default_na=False)
    if "chronozone" not in a.columns:
        sys.exit("STOP: out/age/age_map.csv has no chronozone column (age-parser chronozone step not done).")
    cz = pd.read_csv(ROOT / "out/ref/boem_chronozones.csv", comment="#", dtype=str, keep_default_na=False)
    zones = cz[cz.kind == "zone"].copy(); zones["order"] = zones.order.astype(int)
    zones["slice"] = zones.code + " " + zones.description
    s = a[(a.kind == "stage_pick") & (a.ics_base_ma != "") & (a.ics_top_ma != "") & (a.chronozone != "")].copy()
    bad = set(s.chronozone) - set(zones.code)
    if bad:
        sys.exit(f"STOP: age_map chronozone codes not in out/ref/boem_chronozones.csv zones: {sorted(bad)}")
    s["base"] = s.ics_base_ma.astype(float); s["top"] = s.ics_top_ma.astype(float); s["mid"] = (s.base + s.top) / 2
    s["group"] = s.chronozone.map(dict(zip(zones.code, zones.slice)))
    s["zrank"] = s.chronozone.map(dict(zip(zones.code, zones.order)))
    g = s.groupby("group").agg(top=("top", "min"), base=("base", "max"), n_strings=("age_string", "size"), code=("chronozone", "first"))
    spans = g.reset_index().rename(columns={"group": "slice"})
    spans = spans.merge(zones[["slice", "description", "order"]], on="slice").sort_values("order").reset_index(drop=True)
    spans["span_label"] = "approx., from tagged markers (ICS)"
    spans["next_top_minus_base"] = np.nan
    return s, spans

def build_slices():
    if SLICING == "chronozone":
        return build_slices_chronozone()
    a = pd.read_csv(AGE_MAP, dtype=str, keep_default_na=False)
    s = a[(a.kind == "stage_pick") & (a.ics_base_ma != "") & (a.ics_top_ma != "")].copy()
    s["base"] = s.ics_base_ma.astype(float); s["top"] = s.ics_top_ma.astype(float)
    s["mid"] = (s.base + s.top) / 2
    # slice groups: whole epoch for Pleistocene/Pliocene/Oligocene, otherwise epoch+series
    def grp(r):
        e, se = r.epoch, r.series
        if "-" in e or "-" in se: return None
        if e in ("Pleistocene", "Pliocene", "Oligocene"): return e
        if se in ("Lower", "Middle", "Upper") and e in ("Miocene", "Eocene", "Paleocene", "Cretaceous", "Jurassic"):
            return f"{se} {e}"
        return None
    s["group"] = s.apply(grp, axis=1)
    g = s[s.group.notna() & ~((s.series == "") & s.epoch.isin(["Pleistocene", "Pliocene", "Oligocene"]) & False)]
    # series-only/epoch-only whole-epoch rows (blank series) are NOT used to define slice spans
    g = g[~((g.series == "") & ~g.epoch.isin(["Pleistocene", "Pliocene", "Oligocene"]))]
    spans = g.groupby("group").agg(top=("top", "min"), base=("base", "max"), n_strings=("age_string", "size")).sort_values("top")
    spans = spans.reset_index().rename(columns={"group": "slice"})
    # order check: spans should tile without large overlaps
    spans["next_top_minus_base"] = spans.top.shift(-1) - spans.base
    return s, spans

def assign_pick_slice(s, spans):
    """each dated string -> slice by span midpoint; SPAN_CROSSES_SLICE if the string's span sticks out of the slice."""
    if SLICING == "chronozone":
        s = s.copy(); s["slice"] = s.group; s["crosses"] = False
        return s
    names = []; cross = []
    for _, r in s.iterrows():
        hit = spans[(spans.top <= r.mid) & (r.mid < spans.base)]
        if len(hit) == 0:
            names.append(None); cross.append(False); continue
        sp = hit.iloc[0]
        names.append(sp["slice"])
        cross.append(bool(r.top < sp.top - 1e-9 or r.base > sp.base + 1e-9))
    s = s.copy(); s["slice"] = names; s["crosses"] = cross
    return s

# ======================================================================
# ======================================================================
# picks -> segments -> pieces
# ======================================================================
def slice_rank_table(s, spans):
    tops = spans.top.values
    def rank(mid):
        if mid < tops.min(): return -1
        i = np.searchsorted(spans.top.values, mid, side="right") - 1
        return int(i) if mid < spans.base.values[i] else 99
    return rank

def load_picks(p, s, spans):
    info = s.set_index("age_string")
    rank = slice_rank_table(s, spans)
    d = p[p.paleo_age.isin(info.index)].copy()
    d["md"] = d.md.astype("int64")
    d["slice"] = d.paleo_age.map(info.slice).fillna("OTHER_UNSLICED")
    d["crosses"] = d.paleo_age.map(info.crosses).astype(bool)
    d["mid"] = d.paleo_age.map(info.mid)
    d["span"] = d.paleo_age.map(info.base - info.top)
    d["rank"] = d.paleo_age.map(info.zrank) if SLICING == "chronozone" else d.mid.map(rank)
    d["is_def"] = d.age_def_pos.eq("DEF")
    d["is_at"] = d.age_at_in.eq("AT")
    n_dated = len(d)
    # DATA_ flags: drop the pick rows
    drop_keys = {}
    for code in ("DATA_PICK_BELOW_TD", "DATA_PICK_OUTSIDE_SAMPLED"):
        f = pd.read_csv(ROOT / f"out/qa/flags/{code}.csv", dtype=str)
        f["rkey"] = f.api12 + "|" + f.report_id
        drop_keys[code] = set(zip(f.rkey, f.md_a.astype(int)))
    d["drop"] = ""
    for code, ks in drop_keys.items():
        m = pd.Series(list(zip(d.rkey, d.md)), index=d.index).isin(ks)
        d.loc[m & (d["drop"] == ""), "drop"] = code
    n_drop = {k: v for k, v in d["drop"].value_counts().to_dict().items() if k}
    d = d[d["drop"] == ""].copy()
    # one pick per report+MD: AT over IN, DEF over POS, narrower span, then file order
    d["_ord"] = np.arange(len(d))
    d = d.sort_values(["rkey", "md", "is_at", "is_def", "span", "_ord"], ascending=[True, True, False, False, True, True])
    d = d.drop_duplicates(["rkey", "md"], keep="first").sort_values(["rkey", "md"])
    # POS picks are all kept (user decision 2026-12-11); the 512 that disagree with bracketing DEF picks are only counted
    d["def_rank"] = d["rank"].where(d.is_def)
    g = d.groupby("rkey", sort=False)["def_rank"]
    d["prev_def"] = g.ffill(); d["next_def"] = g.bfill()
    has_def = g.transform(lambda x: x.notna().any())
    bad = (~d.is_def) & has_def & ((d["rank"] < d.prev_def) | (d["rank"] > d.next_def))
    pos_only = (~has_def)
    n_pos_dropped = int(bad.sum())
    # user decision 2026-12-11: keep POS picks even where they disagree with bracketing DEF picks (they are only counted)
    d = d.copy()
    d["pos_only_report"] = pos_only.loc[d.index]
    return d, dict(n_dated_rows=n_dated, dropped=n_drop, n_pos_dropped=n_pos_dropped,
                   reports_pos_only=int(d[d.pos_only_report].rkey.nunique()), picks_used=len(d), reports_with_picks=int(d.rkey.nunique()))

def build_segments(d):
    rev = []
    for code in ("GEO_AGE_REVERSAL", "GEO_REPEATED_SECTION"):
        f = pd.read_csv(ROOT / f"out/qa/flags/{code}.csv", dtype=str)
        f["rkey"] = f.api12 + "|" + f.report_id
        f["a"] = f.md_a.astype(int); f["b"] = f.md_b.astype(int)
        rev.append(f[["rkey", "a", "b"]])
    rev = pd.concat(rev)
    revmap = {k: list(zip(x.a, x.b)) for k, x in rev.groupby("rkey")}
    segs = {}
    for k, x in d.groupby("rkey", sort=False):
        mds = x.md.values; sl = x.slice.values; cr = x.crosses.values
        rg = revmap.get(k, [])
        out = []
        for i in range(len(mds)):
            start = int(mds[i]); end = int(mds[i + 1]) if i + 1 < len(mds) else None
            isrev = any(a <= start < b for a, b in rg)
            lab = "AGE_ORDER_REVERSED" if isrev else sl[i]
            fl = ("SPAN_CROSSES_SLICE" if (cr[i] and not isrev) else "")
            if out and out[-1][2] == lab and out[-1][3] == fl:
                out[-1][1] = end
            else:
                out.append([start, end, lab, fl])
        segs[k] = out
    return segs

def piece_thickness(r, a, b):
    """thickness (ft) of MD sub-range [a,b) of interval r; TVD when both interval TVDs >0, else MD."""
    md_len = r.base_md - r.top_md
    part = b - a
    if r.top_tvd > 0 and r.base_tvd > 0 and r.base_tvd >= r.top_tvd and md_len > 0:
        return part * (r.base_tvd - r.top_tvd) / md_len, ""
    return float(part), "THICK_MD"

def make_pieces(iv, segs):
    iv = iv.copy().reset_index(drop=True)
    iv["ivid"] = np.arange(len(iv))
    iv = iv.sort_values(["rkey", "top_md"]).reset_index(drop=True)
    iv["code"] = iv.ecozone.astype(int)
    iv["thick_iv"] = [piece_thickness(r, r.top_md, r.base_md)[0] for r in iv.itertuples()]
    # interval-level flags
    prev = iv.groupby("rkey").code.shift(1); nxt = iv.groupby("rkey").code.shift(-1)
    disp = (iv.code >= 1) & prev.notna() & nxt.notna() & (iv.code <= prev - DISPLACED_MIN_JUMP) & (iv.code <= nxt - DISPLACED_MIN_JUMP) & (iv.thick_iv < DISPLACED_MAX_FT)
    tt = (iv.code == 0) & prev.notna() & nxt.notna() & (prev >= 4) & (nxt >= 4)
    iv["iv_flags"] = iv["flags"].fillna("")
    iv.loc[disp, "iv_flags"] = iv.loc[disp, "iv_flags"].map(lambda x: (x + ";" if x else "") + "POSSIBLE_DISPLACED_FAUNA")
    iv.loc[tt, "iv_flags"] = iv.loc[tt, "iv_flags"].map(lambda x: (x + ";" if x else "") + "POSSIBLE_TRANSPORTED_TERRESTRIAL")
    rows = []
    for r in iv.itertuples():
        sg = segs.get(r.rkey)
        t, b = r.top_md, r.base_md
        parts = []
        if not sg:
            parts.append((t, b, "UNDATED", "UNDATED_NO_PICKS"))
        else:
            first = sg[0][0]
            if t == b:
                lab = None
                if t < first: parts.append((t, b, "UNDATED", "UNDATED_ABOVE_FIRST_PICK"))
                else:
                    for st, en, sl, fl in sg:
                        if st <= t and (en is None or t < en):
                            parts.append((t, b, sl, fl)); break
                    else:
                        parts.append((t, b, sg[-1][2], sg[-1][3]))
            else:
                if t < first:
                    parts.append((t, min(b, first), "UNDATED", "UNDATED_ABOVE_FIRST_PICK"))
                for st, en, sl, fl in sg:
                    a = max(t, st); e = b if en is None else min(b, en)
                    if e > a: parts.append((a, e, sl, fl))
        split = len(parts) > 1
        for a, e, sl, fl in parts:
            thk, tf = piece_thickness(r, a, e)
            f = [x for x in (r.iv_flags, fl, tf, "SPLIT_AT_AGE_PICK" if split else "") if x]
            rows.append((r.ivid, r.rkey, r.api12, r.report_id, r.api12[:10], r.code, a, e, thk, sl, ";".join(f)))
    pc = pd.DataFrame(rows, columns=["ivid", "rkey", "api12", "report_id", "api10", "code", "top_md", "base_md", "thickness_ft", "slice", "flags"])
    # slices that are not mapped slices
    return iv, pc

# ======================================================================
# well calls
# ======================================================================
def weighted_median(codes, w):
    if len(codes) == 0: return np.nan
    o = np.argsort(codes, kind="stable"); c = np.asarray(codes)[o]; ww = np.asarray(w, float)[o]
    if ww.sum() <= 0: ww = np.ones_like(ww)
    cum = np.cumsum(ww)
    return float(c[np.searchsorted(cum, 0.5 * cum[-1])])

def dominant(df):
    g = df.groupby("code").agg(t=("thickness_ft", "sum"), n=("ivid", "nunique")).reset_index()
    g = g.sort_values(["t", "n", "code"], ascending=[False, False, True])
    return int(g.code.iloc[0]), g

def well_calls(pc, hh):
    zs = hh.set_index("rkey").zero_sample
    pc = pc.copy()
    pc["tt"] = pc["flags"].str.contains("POSSIBLE_TRANSPORTED_TERRESTRIAL")
    pc["disp"] = pc["flags"].str.contains("POSSIBLE_DISPLACED_FAUNA")
    pc["zs"] = pc.rkey.map(zs)
    rows = []
    for (api10, sl), df in pc.groupby(["api10", "slice"], sort=False):
        dom, g = dominant(df)
        keep = df[~df.tt]
        med = weighted_median(keep.code.values, keep.thickness_ft.values)
        gdom = dominant(keep)[0] if len(keep) else np.nan
        tot = df.thickness_ft.sum()
        share = float(g.t.iloc[0] / tot) if tot > 0 else np.nan
        c0 = float(df.loc[df.code == 0, "thickness_ft"].sum() / tot) if tot > 0 else np.nan
        flags = set()
        for f in df["flags"]:
            flags.update(x for x in f.split(";") if x)
        per = [dominant(x)[0] for _, x in df.groupby("rkey")]
        if len(set(per)) > 1: flags.add("REPORTS_DISAGREE")
        z = df.drop_duplicates("rkey").zs
        zero = "all" if z.all() else ("some" if z.any() else "none")
        if zero != "none": flags.add("AMBIG_ZERO_SAMPLE_RANGE")
        if sl == "UNDATED": flags.update(set(df["flags"]) & {"UNDATED_ABOVE_FIRST_PICK", "UNDATED_NO_PICKS"})
        rows.append(dict(api10=api10, api12_list=",".join(sorted(df.api12.unique())),
                         report_keys=",".join(sorted(df.rkey.unique())), slice=sl,
                         dominant_code=dom, median_code=med, grid_code=gdom,
                         shallow_code=int(df.code.min()), deep_code=int(df.code.max()),
                         n_intervals=int(df.ivid.nunique()), n_pieces=len(df), thickness_ft=round(tot, 1),
                         dominant_share=round(share, 3) if share == share else np.nan,
                         code0_share=round(c0, 3) if c0 == c0 else np.nan,
                         n_displaced=int(df.disp.sum()), n_transported_terr=int(df.tt.sum()),
                         n_reports=df.rkey.nunique(), flags=";".join(sorted(flags)), zero_sample=zero))
    return pd.DataFrame(rows)

# ======================================================================
# geometry
# ======================================================================
LON0, LAT0 = -90.0, 27.0
KX = 111.32 * math.cos(math.radians(LAT0)); KY = 110.57
def to_km(lon, lat):
    return np.column_stack([(np.asarray(lon) - LON0) * KX, (np.asarray(lat) - LAT0) * KY])

def raster(wells, lon_edges_c, lat_c, maxkm):
    """class-wise nearest neighbour on a lon/lat pixel grid; NaN beyond maxkm."""
    from scipy.spatial import cKDTree
    tree = cKDTree(to_km(wells.lon.values, wells.lat.values))
    LO, LA = np.meshgrid(lon_edges_c, lat_c)
    dist, idx = tree.query(to_km(LO.ravel(), LA.ravel()), k=1)
    cls = wells.grid_code.values[idx].astype(float)
    cls[dist > maxkm] = np.nan
    return cls.reshape(LO.shape), dist.reshape(LO.shape)

def area_within(wells, km):
    """area (km2) within km of any well, on a uniform CELL_KM grid."""
    from scipy.spatial import cKDTree
    xy = to_km(wells.lon.values, wells.lat.values)
    x0, y0 = xy.min(0) - km - CELL_KM; x1, y1 = xy.max(0) + km + CELL_KM
    gx, gy = np.meshgrid(np.arange(x0, x1, CELL_KM), np.arange(y0, y1, CELL_KM))
    d, _ = cKDTree(xy).query(np.column_stack([gx.ravel(), gy.ravel()]), k=1)
    return float((d <= km).sum() * CELL_KM ** 2)

# ======================================================================
# sanity checks, plots, html data
# ======================================================================
def sanity(w):
    from scipy.stats import spearmanr
    from scipy.spatial import cKDTree
    w = w[w.median_code.notna()]
    if len(w) < 5: return np.nan, np.nan, 0
    rho = spearmanr(w.median_code, w.lat).statistic
    xy = to_km(w.lon.values, w.lat.values); tree = cKDTree(xy)
    ok = tot = 0
    lat = w.lat.values; med = w.median_code.values
    for i, nb in enumerate(tree.query_ball_point(xy, 50.0)):
        north = [j for j in nb if lat[j] > lat[i] and j != i]
        if not north: continue
        tot += 1
        ok += med[i] >= np.median(med[north])
    return float(rho), (ok / tot if tot else np.nan), tot

def hex2rgba(h, a=1.0):
    h = h.lstrip("#"); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [a]

def slug(name): return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

def draw_map(sl, span, w, allw, colors, legdf, path, variant, stats, sands=None):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.lines import Line2D
    cols = [TAN0] + [colors[c] for c in range(1, 8)]
    cmap = ListedColormap(cols)
    g = w[w.grid_code.notna()]
    lon_min, lon_max = allw.lon.min() - 0.3, allw.lon.max() + 0.3
    lat_min, lat_max = allw.lat.min() - 0.3, allw.lat.max() + 0.3
    dlat = CELL_KM / KY; dlon = CELL_KM / KX
    lons = np.arange(lon_min, lon_max, dlon); lats = np.arange(lat_min, lat_max, dlat)
    fig, ax = plt.subplots(figsize=(14, 7.4), dpi=130)
    ax.set_facecolor("#F4F2EC")
    cls = dist = None
    if len(g):
        cls, dist = raster(g.rename(columns={}), lons, lats, MASK_KM)
        ax.imshow(np.ma.masked_invalid(cls), origin="lower", cmap=cmap, vmin=-0.5, vmax=7.5, alpha=0.8,
                  extent=[lons[0] - dlon / 2, lons[-1] + dlon / 2, lats[0] - dlat / 2, lats[-1] + dlat / 2],
                  interpolation="nearest", zorder=1, aspect="auto")
        shelf = np.where(np.isnan(cls), np.nan, (cls >= 4).astype(float))
        if np.nanmin(shelf) < 0.5 < np.nanmax(shelf):
            LO, LA = np.meshgrid(lons, lats)
            ax.contour(LO, LA, np.ma.masked_invalid(shelf), levels=[0.5], colors="#222222", linewidths=1.3, linestyles="--", zorder=3)
        near = np.where(dist <= MASK_KM, 1.0, 0.0)
        LO, LA = np.meshgrid(lons, lats)
        ax.contour(LO, LA, near, levels=[0.5], colors="#777777", linewidths=0.5, zorder=2)
    # coverage layer: every well in the dump with no call in this slice
    have = set(w.api10)
    rest = allw[~allw.api10.isin(have)]
    ax.scatter(rest.lon, rest.lat, s=1.2, c="#9a9a9a", alpha=0.55, linewidths=0, zorder=4)
    nz = w[w.zero_sample != "all"]; zz = w[w.zero_sample == "all"]
    ax.scatter(nz.lon, nz.lat, s=16, c=[cols[c] for c in nz.dominant_code], edgecolors="#1a1a1a", linewidths=0.45, zorder=5)
    ax.scatter(zz.lon, zz.lat, s=26, marker="D", c=[cols[c] for c in zz.dominant_code], edgecolors="#1a1a1a", linewidths=0.9, zorder=6)
    if sands is not None and len(sands):
        for k, (mk, col) in PLAY_STYLE.items():
            q = sands[sands.cls == k]
            if len(q):
                if mk == "x":
                    ax.scatter(q.lon, q.lat, s=12, marker=mk, c=col, linewidths=0.9, alpha=0.9, zorder=7)
                else:
                    ax.scatter(q.lon, q.lat, s=15, marker=mk, facecolors="none", edgecolors=col, linewidths=0.9, alpha=0.9, zorder=7)
    xl = (allw.lon.quantile(0.002) - 0.3, allw.lon.quantile(0.998) + 0.3)
    ax.set_xlim(*xl); ax.set_ylim(lat_min, lat_max)
    ax.set_aspect(1 / math.cos(math.radians(LAT0)))
    ax.set_xlabel("longitude (surface location)"); ax.set_ylabel("latitude (surface location)")
    ax.grid(color="#ffffff", linewidth=0.6, alpha=0.7)
    vt = "excluding zero-sample reports" if variant == "no_zero" else "all reports; zero-sample wells as diamonds"
    agetxt = (f"{span.top:g}-{span.base:g} Ma, ages from out/age/age_map.csv" if SLICING == "epoch"
              else f"approx. {span.top:g}-{span.base:g} Ma from tagged markers (ICS), BOEM chronozone")
    ax.set_title(f"{sl}  ({agetxt})  |  {len(w):,} wells with an ecozone call  |  {vt}", fontsize=9.5, loc="left")
    handles = [Line2D([0], [0], marker="s", ls="", markersize=10, markerfacecolor=cols[int(r.code)], markeredgecolor="#1a1a1a",
                      label=f"{r.code} {r.label}" + (f" ({r.water_depth_m_low}-{r.water_depth_m_high} m)" if r.code != "0" and r.water_depth_m_high != "" and not pd.isna(r.water_depth_m_high) else (" (>2000 m)" if r.code == "7" else "")))
               for r in legdf.itertuples()]
    handles += [Line2D([0], [0], marker="D", ls="", markersize=6, markerfacecolor="white", markeredgecolor="#1a1a1a", label="diamond: well only in zero-sample reports"),
                Line2D([0], [0], marker="o", ls="", markersize=3, markerfacecolor="#9a9a9a", markeredgecolor="none", label="grey dot: well in dump, no call in this slice"),
                Line2D([0], [0], color="#222222", ls="--", label="approx. shelf edge (200 m, zones 3|4)")]
    if sands is not None:
        names = dict(zip(sands.cls, sands.cls_name))
        for k, (mk, col) in PLAY_STYLE.items():
            if k in names:
                handles.append(Line2D([0], [0], marker=mk, ls="", markersize=6, markerfacecolor="none" if mk != "x" else col, markeredgecolor=col,
                                      label=f"sand, play class {k}: {names[k]} ({int((sands.cls == k).sum()):,})"))
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), borderaxespad=0, fontsize=7.4, framealpha=0.95, title="Ecozone = dominant code per well", title_fontsize=7.8)
    cap = (f"{CAPTION}\nColour fill = nearest-well class (not a smooth average), masked beyond {MASK_KM:g} km of a well with a call; blank = unknown, NOT 'no deposition'. "
           f"Surface locations; deviated wells may be offset. No seismic, analog or outcrop control; no coastline layer. Wells counted by API10.\n"
           f"Spearman(median code, latitude) = {stats['spearman']:.2f}; {stats['pct_agree']*100:.0f}% of wells at or deeper than wells to their north within 50 km; "
           f"{stats['n_code0']} code-0 wells; {stats['n_disp']} displaced-fauna and {stats['n_tt']} transported-terrestrial pieces flagged.")
    cap += "\n" + EQ_N_NOTE
    if sands is not None:
        cap += ("\nSands: BOEM Sands Atlas 2023, discovery-well locations (NAD27 lat/long reprojected to WGS 84 with PROJ, approx.; "
                "the paleo header datum is not stated). Marks are sand locations, not ecozone calls.")
    fig.text(0.01, 0.005, cap, fontsize=6.6, va="bottom", ha="left", wrap=True, color="#333333")
    fig.subplots_adjust(left=0.05, right=0.77, top=0.93, bottom=0.19)
    fig.savefig(path); plt.close(fig)

def web_raster(g, allw, path_png, path_edge):
    """transparent RGBA overlay on a Web-Mercator-uniform lat grid + shelf-edge GeoJSON."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    lon_min, lon_max = allw.lon.min() - 0.3, allw.lon.max() + 0.3
    lat_min, lat_max = allw.lat.min() - 0.3, allw.lat.max() + 0.3
    merc = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    inv = lambda y: math.degrees(2 * math.atan(math.exp(y)) - math.pi / 2)
    dlon = CELL_KM / KX
    my = np.arange(merc(lat_max), merc(lat_min), -math.radians(CELL_KM / KY))  # north to south
    lats = np.array([inv(y) for y in my]); lons = np.arange(lon_min, lon_max, dlon)
    cls, dist = raster(g, lons, lats, MASK_KM)
    return cls, lons, lats, (lon_min, lon_max, lats[0], lats[-1])

def shelf_geojson(cls, lons, lats):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    shelf = np.where(np.isnan(cls), np.nan, (cls >= 4).astype(float))
    feats = []
    if np.isfinite(shelf).any() and np.nanmin(shelf) < 0.5 < np.nanmax(shelf):
        fig, ax = plt.subplots()
        LO, LA = np.meshgrid(lons, lats)
        cs = ax.contour(LO, LA, np.ma.masked_invalid(shelf), levels=[0.5])
        for path in cs.get_paths():
            for poly in path.to_polygons(closed_only=False):
                if len(poly) > 3:
                    feats.append({"type": "Feature", "properties": {}, "geometry": {"type": "LineString", "coordinates": [[round(x, 4), round(y, 4)] for x, y in poly[::2]]}})
        plt.close(fig)
    return {"type": "FeatureCollection", "features": feats}

def write_png_overlay(cls, colors, path):
    import matplotlib.image as mi
    cols = np.array([hex2rgba(TAN0, 0.8)] + [hex2rgba(colors[c], 0.8) for c in range(1, 8)])
    img = np.zeros(cls.shape + (4,), float)
    ok = np.isfinite(cls)
    img[ok] = cols[cls[ok].astype(int)]
    mi.imsave(path, img)

# ======================================================================
# orchestration
# ======================================================================
NOISE_FLAGS = {"EXTENDED_SAME_AT", "BASE_LAST_SAMPLE", "LEAD_IN_ROWS_BEFORE_FIRST_AT"}

def legend_tests(h, iv, sanity_rows):
    ivs = iv.copy(); ivs["code"] = ivs.ecozone.astype(int)
    ivs = ivs.sort_values(["rkey", "top_md"])
    L = ["# Legend tests (rerun by build_gde.py)", "",
         "Data tests of the BOEM bathymetric order for ECOZONE codes. Water depth is the header field as stored (assumed feet); chart zones are metres (0.3048 m/ft).", ""]
    first = ivs.groupby("rkey").first().join(h.set_index("rkey").water_depth)
    bins = [-1, 50, 100, 200, 500, 1000, 2000, 4000, 1e9]
    labs = ["<=50", "50-100", "100-200", "200-500", "500-1000", "1000-2000", "2000-4000", ">4000"]
    first["wd"] = pd.cut(first.water_depth, bins=bins, labels=labs)
    ct = pd.crosstab(first.wd, first.code)
    L += ["## Shallowest interval per report vs present-day header water depth (ft)", "", ct.to_markdown(), ""]
    modal = ct.idxmax(axis=1).to_dict()
    L += ["Modal code per water-depth bin: " + ", ".join(f"{k}: {v}" for k, v in modal.items()), ""]
    prev = ivs.groupby("rkey").code.shift(1)
    tr = (ivs.code - prev).dropna()
    L += ["## Downhole transitions", "", f"- to a higher code: {(tr > 0).sum():,}; to a lower code: {(tr < 0).sum():,}; equal: {(tr == 0).sum():,}; deepen share {(tr > 0).sum() / ((tr != 0).sum()):.1%}", ""]
    eq = ivs.join(h.set_index("rkey").ecozone_eq_mms.fillna(""), on="rkey")
    eq["g"] = eq.ecozone_eq_mms.replace("", "blank")
    L += ["## ECOZONE EQ MMS group vs code (share of intervals)", "", (pd.crosstab(eq.g, eq.code, normalize="index") * 100).round(1).to_markdown(), ""]
    nxt = ivs.groupby("rkey").code.shift(-1)
    z = ivs[ivs.code == 0]
    zi = z.index
    above = prev.loc[zi]; below = nxt.loc[zi]
    wdz = ivs.loc[zi].join(h.set_index("rkey").water_depth, on="rkey").water_depth
    wda = ivs.join(h.set_index("rkey").water_depth, on="rkey").water_depth
    firstmask = ivs.groupby("rkey").cumcount() == 0
    lastmask = ivs.groupby("rkey").cumcount(ascending=False) == 0
    both_deep = ((above >= 4) & (below >= 4)).sum()
    L += ["## Code 0 (Terrestrial, user-stated) profile", "",
          f"- intervals: {len(z)} in {z.rkey.nunique()} reports",
          f"- code above: 1 = {(above == 1).sum()}, 4-6 = {above.between(4, 6).sum()}, none = {above.isna().sum()}; code below: 1 = {(below == 1).sum()}, 4-6 = {below.between(4, 6).sum()}, none = {below.isna().sum()}",
          f"- median present-day water depth: code-0 intervals {wdz.median():.0f} ft vs all intervals {wda.median():.0f} ft",
          f"- first interval in report: {firstmask.loc[zi].sum()}; last interval: {lastmask.loc[zi].sum()}",
          f"- code >= 4 directly above AND below (POSSIBLE_TRANSPORTED_TERRESTRIAL candidates): {both_deep}", ""]
    L += ["## Pleistocene (and other slices) north-south check", "",
          pd.DataFrame(sanity_rows).to_markdown(index=False), "",
          "Expectation: negative Spearman rho (shallower codes toward the northern coast) and a high agreement share. Disagreeing wells are reported, not corrected.", ""]
    (OUT / "legend_tests.md").write_text("\n".join(L))
    return modal, int((tr > 0).sum()), int((tr < 0).sum())

def build(h, p, iv, key, s, spans, legdf, colors, sha):
    h = h.copy()
    h["api10"] = h.api12.str[:10]
    h["zero_sample"] = (h.high_sample == 0) & (h.low_sample == 0)
    assert int(h.zero_sample.sum()) == 3872, h.zero_sample.sum()
    log("Zero-sample reports:", int(h.zero_sample.sum()))
    d, pst = load_picks(p, s, spans)
    log("Picks:", pst)
    segs = build_segments(d)
    ivs, pc = make_pieces(iv, segs)
    # reconciliation: every interval appears, MD thickness closes
    chk = pc.assign(l=pc.base_md - pc.top_md).groupby("ivid").l.sum()
    ref = (ivs.set_index("ivid").base_md - ivs.set_index("ivid").top_md)
    assert pc.ivid.nunique() == len(iv) == 28321
    assert (chk.reindex(ref.index) == ref).all(), "interval thickness does not close"
    log("Interval reconciliation closes: 28,321 intervals,", len(pc), "pieces, MD thickness exact")
    pc.to_parquet(OUT / "gde_pieces.parquet", index=False)

    # well coordinates
    hc = h[h.surface_lat.notna() & h.surface_lon.notna() & (h.surface_lat != 0) & (h.surface_lon != 0)]
    coord = hc.groupby("api10").agg(lat=("surface_lat", "first"), lon=("surface_lon", "first"),
                                    lat_sd=("surface_lat", lambda x: x.max() - x.min()), lon_sd=("surface_lon", lambda x: x.max() - x.min()))
    coord["coord_varies"] = (coord.lat_sd > 5e-4) | (coord.lon_sd > 5e-4)
    allw = coord.reset_index()[["api10", "lat", "lon", "coord_varies"]]
    n_nocoord = int(h.api10.nunique() - len(allw))
    log("Wells (API10):", h.api10.nunique(), "with coordinates:", len(allw), "without:", n_nocoord, "coord varies:", int(allw.coord_varies.sum()))

    wp = well_calls(pc, h)
    wp = wp.merge(allw, on="api10", how="left")
    def clean(fl):
        t = set(x for x in fl.split(";") if x) - NOISE_FLAGS
        return ";".join(sorted(t))
    wp["flags"] = wp["flags"].map(clean)
    wp["flags"] = [f + (";COORD_VARIES" if cv is True else "") if f else ("COORD_VARIES" if cv is True else "") for f, cv in zip(wp["flags"], wp.coord_varies)]
    wp.loc[wp.lat.isna(), "flags"] = wp.loc[wp.lat.isna(), "flags"].map(lambda x: (x + ";" if x else "") + "NO_COORD")
    wp = wp.drop(columns=["coord_varies"])
    # pseudo slices: UNDATED etc. keep their rows
    order = {n: i for i, n in enumerate(spans.slice)}
    wp["_o"] = wp.slice.map(lambda x: order.get(x, 99)); wp = wp.sort_values(["_o", "api10"]).drop(columns="_o")
    cols = ["api10", "api12_list", "report_keys", "lat", "lon", "slice", "dominant_code", "median_code", "grid_code", "shallow_code", "deep_code",
            "n_intervals", "n_pieces", "n_reports", "thickness_ft", "dominant_share", "code0_share", "n_displaced", "n_transported_terr", "flags", "zero_sample"]
    wp = wp[cols]
    wp.to_parquet(OUT / "gde_well_picks.parquet", index=False); wp.to_csv(OUT / "gde_well_picks.csv", index=False)

    # slices to map
    dated = wp[wp.slice.isin(spans.slice) & wp.lat.notna()]
    counts = dated.groupby("slice").api10.nunique().reindex(spans.slice).fillna(0).astype(int)
    log("Wells per slice:\n" + counts.to_string())
    mapped = [x for x in spans.slice if (x in DEFAULT_SLICES) or counts[x] >= MIN_WELLS_EXTRA_SLICE]
    log("Mapped slices:", mapped)

    # coverage numbers
    n_rep_total = len(h); rk_iv = set(iv.rkey)
    rk_picks = set(d.rkey)
    covrows = []; sanity_rows = []
    sp = spans.set_index("slice")
    meta_slices = []
    for sl in mapped:
        w = dated[dated.slice == sl].copy()
        wn = w[w.zero_sample != "all"]
        pcs = pc[pc.slice == sl]
        st = {}
        rho, agree, nn_ = sanity(w)
        st.update(spearman=rho, pct_agree=agree, n_agree_wells=nn_)
        st["n_code0"] = int((w.dominant_code == 0).sum()); st["n_disp"] = int(pcs["flags"].str.contains("POSSIBLE_DISPLACED_FAUNA").sum()); st["n_tt"] = int(pcs["flags"].str.contains("POSSIBLE_TRANSPORTED_TERRESTRIAL").sum())
        gw = w[w.grid_code.notna()]; gwn = gw[gw.zero_sample != "all"]
        a10 = area_within(gw, MASK_KM); a25 = area_within(gw, MASK_KM_CHECK)
        a10n = area_within(gwn, MASK_KM) if len(gwn) else 0
        # with/without zero-sample: share of masked cells whose class changes
        lon_lo, lon_hi = allw.lon.min() - 0.3, allw.lon.max() + 0.3
        dl = CELL_KM / KX; dla = CELL_KM / KY
        lons = np.arange(lon_lo, lon_hi, dl); lats = np.arange(allw.lat.min() - 0.3, allw.lat.max() + 0.3, dla)
        c1, _ = raster(gw, lons, lats, MASK_KM)
        c2, _ = raster(gwn, lons, lats, MASK_KM) if len(gwn) else (np.full_like(c1, np.nan), None)
        both = np.isfinite(c1) & np.isfinite(c2)
        changed = float((c1[both] != c2[both]).mean()) if both.any() else np.nan
        covrows.append(dict(
            slice=sl, top_ma=sp.loc[sl, "top"], base_ma=sp.loc[sl, "base"], wells=w.api10.nunique(),
            reports=int(pcs.rkey.nunique()), pieces=len(pcs), intervals=int(pcs.ivid.nunique()),
            wells_zero_sample_only=int((w.zero_sample == "all").sum()), reports_zero_sample=int(pcs[pcs.rkey.isin(h[h.zero_sample].rkey)].rkey.nunique()),
            wells_without_zero_sample=len(wn), wells_code0_dominant=st["n_code0"],
            wells_any_code0=int(pcs[pcs.code == 0].api10.nunique()),
            displaced_fauna_pieces=st["n_disp"], transported_terrestrial_pieces=st["n_tt"], reports_disagree_wells=int(w["flags"].str.contains("REPORTS_DISAGREE").sum()),
            span_crosses_slice_wells=int(w["flags"].str.contains("SPAN_CROSSES_SLICE").sum()),
            area_within_10km_km2=round(a10), area_within_25km_km2=round(a25), area_10km_without_zero_sample_km2=round(a10n),
            grid_cells_class_changed_without_zero_sample=round(changed, 4) if changed == changed else np.nan,
            spearman_median_code_vs_lat=round(rho, 3), pct_wells_at_or_deeper_than_north=round(agree, 3) if agree == agree else np.nan, n_wells_in_agreement_test=nn_))
        sanity_rows.append(dict(slice=sl, wells=len(w), spearman_rho=round(rho, 3), pct_agree=round(agree * 100, 1) if agree == agree else None, n_tested=nn_))
        stem = slug(sl)
        draw_map(sl, sp.loc[sl], w, allw, colors, legdf, MAPS / f"{stem}.png", "all", st)
        if len(wn) and len(wn) != len(w):
            draw_map(sl, sp.loc[sl], wn, allw, colors, legdf, MAPS / f"{stem}_without_zero_sample.png", "no_zero", st)
        # web data
        cls, wl, wla, ext = web_raster(gw, allw, None, None)
        write_png_overlay(cls, colors, DATA / f"{stem}_surface.png")
        (DATA / f"{stem}_shelf.json").write_text(json.dumps(shelf_geojson(cls, wl, wla)))
        feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r.lon, 5), round(r.lat, 5)]},
                  "properties": {"a": r.api10, "c": int(r.dominant_code), "m": None if pd.isna(r.median_code) else float(r.median_code),
                                 "s": int(r.shallow_code), "d": int(r.deep_code), "n": int(r.n_intervals), "t": float(r.thickness_ft),
                                 "z": r.zero_sample, "f": r.flags}} for r in w.itertuples()]
        (DATA / f"{stem}_wells.json").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
        meta_slices.append(dict(slice=sl, stem=stem, top_ma=float(sp.loc[sl, "top"]), base_ma=float(sp.loc[sl, "base"]), wells=int(w.api10.nunique()),
                                wells_wo_zero=int(len(wn)), bounds=[ext[0], ext[3], ext[1], ext[2]], stats={k: (None if (isinstance(v, float) and v != v) else v) for k, v in st.items()}))
        log(f"  {sl}: wells {w.api10.nunique()}, rho {rho:.2f}, agree {agree:.2f}")
    cov = pd.DataFrame(covrows)
    # exclusion / reconciliation rows
    nrep_no_iv = n_rep_total - len(rk_iv)
    und = pc[pc.slice == "UNDATED"]; rev = pc[pc.slice == "AGE_ORDER_REVERSED"]; uns = pc[pc.slice == "OTHER_UNSLICED"]
    recon = dict(
        reports_total=n_rep_total, reports_total_key=key["reports"], paleo_rows=len(p), paleo_rows_key=key["rows"],
        intervals_total=len(iv), pieces_total=len(pc),
        reports_with_intervals=len(rk_iv), reports_without_intervals=nrep_no_iv,
        reports_with_intervals_and_dated_picks=len(rk_iv & rk_picks), reports_with_intervals_no_dated_picks=len(rk_iv - rk_picks),
        reports_with_intervals_and_picks_zero_sample=int(len((rk_iv & rk_picks) & set(h[h.zero_sample].rkey))),
        pieces_undated_above_first_pick=int(und["flags"].str.contains("UNDATED_ABOVE_FIRST_PICK").sum()),
        pieces_undated_no_picks=int(und["flags"].str.contains("UNDATED_NO_PICKS").sum()),
        pieces_age_order_reversed=len(rev), pieces_other_unsliced=len(uns),
        wells_undated=int(und.api10.nunique()), wells_age_order_reversed=int(rev.api10.nunique()), wells_other_unsliced=int(uns.api10.nunique()),
        wells_total=int(h.api10.nunique()), wells_total_key=key["api10"], wells_without_coord=n_nocoord,
        pick_rows_dated=pst["n_dated_rows"], pick_rows_dropped_below_td=pst["dropped"].get("DATA_PICK_BELOW_TD", 0),
        pick_rows_dropped_outside_sampled=pst["dropped"].get("DATA_PICK_OUTSIDE_SAMPLED", 0), pos_picks_dropped_disagree=pst["n_pos_dropped"],
        reports_pos_only_picks=pst["reports_pos_only"], picks_used=pst["picks_used"])
    pd.DataFrame([recon]).T.reset_index().rename(columns={"index": "item", 0: "value"}).to_csv(OUT / "reconciliation.csv", index=False)
    cov.to_csv(OUT / "coverage.csv", index=False)
    # slice counts incl. non-mapped
    counts.rename("wells").reset_index().to_csv(OUT / "wells_per_slice.csv", index=False)
    modal, up, down = legend_tests(h, iv, sanity_rows)
    # coverage layer for the HTML
    ok = h.api10.drop_duplicates()
    wi = allw.merge(pd.DataFrame({"api10": ok}), on="api10")
    (DATA / "all_wells.json").write_text(json.dumps({"a": wi.api10.tolist(), "x": [round(v, 4) for v in wi.lon], "y": [round(v, 4) for v in wi.lat]}, separators=(",", ":")))
    legj = legdf.to_dict("records")
    for r in legj:
        for k in ("water_depth_m_low", "water_depth_m_high"):
            if pd.isna(r[k]) or r[k] == "": r[k] = None
            else: r[k] = int(r[k])
    (DATA / "meta.json").write_text(json.dumps(dict(caption=CAPTION, eq_n_note=EQ_N_NOTE, mask_km=MASK_KM, legend=legj, slices=meta_slices, blank_color=BLANK_GREY), indent=1))
    (OUT / "recon.json").write_text(json.dumps(recon, indent=1, default=str))
    log("Reconciliation:", json.dumps(recon, default=str))
    (OUT / "build_log.txt").write_text("\n".join(LOG))

def chronozone_coverage(h, p, s, spans):
    """coverage_chronozone.csv: what drops out when only chronozone-tagged picks take part."""
    a = pd.read_csv(AGE_MAP, dtype=str, keep_default_na=False)
    dated = a[(a.kind == "stage_pick") & (a.ics_base_ma != "") & (a.ics_top_ma != "")]
    tagged = set(dated[dated.chronozone != ""].age_string); alld = set(dated.age_string)
    pp = p[p.paleo_age.isin(alld)].copy(); pp["rkey"] = pp.api12 + "|" + pp.report_id
    pp["tagged"] = pp.paleo_age.isin(tagged)
    picks_all, picks_tag = len(pp), int(pp.tagged.sum())
    rep_all = pp.rkey.nunique(); rep_tag = pp[pp.tagged].rkey.nunique()
    rows = [dict(scope="ALL", slice="(all dated stage-pick rows)", dated_pick_rows=picks_all, tagged_pick_rows=picks_tag, ignored_pick_rows=picks_all - picks_tag,
                 reports_with_dated_picks=rep_all, reports_with_tagged_picks=rep_tag, reports_dropped_no_tagged_pick=rep_all - rep_tag,
                 strings_dated=len(alld), strings_tagged=len(tagged)),]
    wp = pd.read_parquet(OUT / "gde_well_picks.parquet")
    per = pp.groupby("rkey").agg(n=("md", "size"), nt=("tagged", "sum"))
    for sl in spans.slice:
        w = wp[wp.slice == sl]
        keys = set(k for ks in w.report_keys for k in ks.split(","))
        sub = per.reindex(list(keys)).dropna() if keys else per.iloc[0:0]
        rows.append(dict(scope="SLICE", slice=sl, dated_pick_rows=int(sub.n.sum()) if len(sub) else 0, tagged_pick_rows=int(sub.nt.sum()) if len(sub) else 0,
                         ignored_pick_rows=int((sub.n - sub.nt).sum()) if len(sub) else 0, reports_with_dated_picks=len(sub),
                         reports_with_tagged_picks=len(sub), reports_dropped_no_tagged_pick=0, strings_dated="", strings_tagged=""))
    pd.DataFrame(rows).to_csv(OUT / "coverage_chronozone.csv", index=False)
    print(f"chronozone coverage: {picks_tag:,} of {picks_all:,} dated stage-pick rows tagged; reports {rep_tag:,} of {rep_all:,} keep at least one tagged pick")

def main():
    legdf, colors, sha = gate0_legend()
    h, p, iv, key = load_inputs()
    s, spans = build_slices()
    s = assign_pick_slice(s, spans)
    s[["age_string", "epoch", "series", "stage", "ics_top_ma", "ics_base_ma", "slice", "crosses"]].to_csv(OUT / "age_string_slice.csv", index=False)
    spans.to_csv(OUT / "slice_spans.csv", index=False)
    if SLICING == "chronozone":
        spans.to_csv(OUT / "slice_spans_chronozone.csv", index=False)
    log("slice spans (from age_map.csv):\n" + spans.to_string())
    build(h, p, iv, key, s, spans, legdf, colors, sha)
    if SLICING == "chronozone":
        chronozone_coverage(h, p, s, spans)
    if (ROOT / "data/atlas_2023/sands.csv").exists():
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import sands_overlay
        sands_overlay.run()
    else:
        print("Sands atlas not loaded (data/atlas_2023/ missing): no sands overlay.")

if __name__ == "__main__":
    main()
