#!/usr/bin/env python3
"""GEPALDMP depth and stratigraphy QA (version 2: age_map-driven order checks).

Flags only. Never edits or corrects parsed data.

Run from the repo root:
    out/parsed/venv/bin/python -I out/qa/depth_qa.py

Inputs : out/parsed/header.parquet, out/parsed/paleo.parquet,
         out/ref/explorer_stats.json (answer key, used only for summary.csv),
         out/age/age_map.csv (stage_pick rows with ages drive all order/gap checks),
         out/age/ambiguous.csv (listed strings produce AMBIG_ flags only),
         out/qa/summary_fallback_run.csv (previous run, for old-vs-new columns only)
Outputs: out/qa/flags/<CODE>.csv (one per code), out/qa/summary.csv,
         out/qa/geo_observations.csv
"""
import csv
import json
import os
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

# ---------------- thresholds (adjust here) ----------------
HIATUS_AGE_MA = 5.0         # GEO_HIATUS_*: |difference in ics_base_ma| between two non-overlapping dated picks
HIATUS_SKIP_STAGES = 3      # GEO_HIATUS_*: or this many formal stages lying wholly in the gap between them
REVERSAL_MIN_RANK_GAP = 2   # GEO_AGE_REVERSAL: stage-vs-stage pairs must be >= this many stage ranks apart
MIXED_MIN_REVERSALS = 3     # GEO_MIXED_SECTION: this many reversals in one report ...
ECOZONE_JUMP_MIN = 3        # GEO_ECOZONE_JUMP: change of this many codes between consecutive ecozone rows
CORROB_FT = 500.0           # corroborated_by: marker within this many feet of a flagged depth
SAMPLE_SPACING_FT = 30.0    # AMBIG_SAMPLE_BOUNDARY_ODD: ASSUMED spacing (no spacing field in data)
ZERO_SAMPLE = (0, 0)        # HIGH SAMPLE, LOW SAMPLE both zero -> AMBIG_ZERO_SAMPLE_RANGE

ROOT = Path(__file__).resolve().parents[2]
QA = Path(os.environ["QA_OUT"]).resolve() if os.environ.get("QA_OUT") else ROOT / "out" / "qa"   # QA_OUT: write a comparison run elsewhere
# Ambiguity rule for order/hiatus flags (env AMBIG_RULE):
#   listed_or_low (default, "old rule"): a pick is ambiguous if its string is on out/age/ambiguous.csv OR its age_map confidence is low
#   low_only      ("new rule")         : ambiguous only if age_map confidence is low (listed strings with a clear stage age,
#                                        e.g. typo-like taxa at medium confidence, keep their age and can produce GEO_ flags)
AMBIG_RULE = os.environ.get("AMBIG_RULE", "listed_or_low")
assert AMBIG_RULE in ("listed_or_low", "low_only"), AMBIG_RULE
FLAGS = QA / "flags"
AGE_DIR = ROOT / "out" / "age"
AGE_MAP = AGE_DIR / "age_map.csv"
AMBIG_CSV = AGE_DIR / "ambiguous.csv"
FALLBACK_SUMMARY = ROOT / "out" / "qa" / "summary_fallback_run.csv"

DATA_CODES = [
    "DATA_LOW_BELOW_TD", "DATA_HIGH_BELOW_LOW", "DATA_REPORT_COUNT_MISMATCH",
    "DATA_RELEASE_BEFORE_WRITTEN", "DATA_TVD_GT_MD", "DATA_PICK_OUTSIDE_SAMPLED",
    "DATA_PICK_BELOW_TD", "DATA_MD_NOT_ASCENDING", "DATA_BAD_DATE_OR_DEPTH",
]
GEO_CODES = [
    "GEO_HIATUS_LARGE", "GEO_HIATUS_SAMPLED_GAP", "GEO_AGE_REVERSAL", "GEO_REPEATED_SECTION",
    "GEO_MIXED_SECTION", "GEO_SALT_OR_STRUCTURE_CONTEXT", "GEO_ECOZONE_JUMP",
]
AMBIG_CODES = ["AMBIG_AGE_ORDER_UNCERTAIN", "AMBIG_SAMPLE_BOUNDARY_ODD", "AMBIG_ZERO_SAMPLE_RANGE"]
ALL_CODES = DATA_CODES + GEO_CODES + AMBIG_CODES
CONTEXT = "GEO_SALT_OR_STRUCTURE_CONTEXT"
FIELDS = ["api12", "report_id", "code", "md_a", "md_b", "value_a", "value_b", "note"]

MARKERS = [
    "salt", "base of salt", "bottom of salt", "inclusion in salt", "salt stringer", "salt weld",
    "caprock", "fault", "overturned section", "jumbled (mixed) zone", "out-of-place section",
    "unconformity", "sequence boundary", "maximum flooding surface", "condensed section",
    "reworked material",
]
MARKERS_LONGEST_FIRST = sorted(MARKERS, key=len, reverse=True)
SAMPLE_GAP_PREFIXES = ("sample gap", "poor sample interval")
FIRST_S, LAST_S = "first sample examined", "last sample examined"
EPS = 1e-9


# ---------------- helpers ----------------
def num(x):
    """Scalar -> int/float or None (handles pandas NA/NaN)."""
    if x is None or x is pd.NA:
        return None
    try:
        if pd.isna(x):
            return None
    except (TypeError, ValueError):
        pass
    f = float(x)
    return int(f) if f.is_integer() else f


def text(x):
    return "" if x is None or (not isinstance(x, str) and pd.isna(x)) else str(x).strip()


def pdate(s):
    """MMDDYYYY text -> datetime, or None if blank/invalid."""
    s = text(s)
    if not re.fullmatch(r"\d{8}", s):
        return None
    try:
        return datetime.strptime(s, "%m%d%Y")
    except ValueError:
        return None


def marker_of(age):
    """Vocabulary marker that the whole age string equals or starts with, else None."""
    s = age.lower().strip()
    for m in MARKERS_LONGEST_FIRST:
        if s == m or any(s.startswith(m + sep) for sep in (" ", "/", "(")):
            return m
    return None


def load_age_tables():
    """Stage spans and per-string age info from out/age (stage_pick rows with ages only)."""
    if not AGE_MAP.exists():
        raise SystemExit(f"required input missing: {AGE_MAP}")
    am = pd.read_csv(AGE_MAP, dtype=str, keep_default_na=False)
    for c in am.columns:
        am[c] = am[c].str.strip()
    if not am["age_string"].is_unique:
        raise SystemExit("age_map.csv age_string is not unique")
    amb = set(pd.read_csv(AMBIG_CSV, dtype=str, keep_default_na=False)["age_string"].str.strip())

    dated_rows = am[(am["kind"] == "stage_pick") & (am["ics_base_ma"] != "") & (am["ics_top_ma"] != "")]
    spans = {}
    for stg, g in dated_rows[dated_rows["stage"] != ""].groupby("stage"):
        cnt = g.groupby(["ics_base_ma", "ics_top_ma"]).size()
        if len(cnt) > 1:
            print(f"NOTE stage {stg} has several spans in age_map; using most common: {cnt.to_dict()}")
        b, t = cnt.idxmax()
        spans[stg] = (float(b), float(t))
    order = sorted(spans, key=lambda s: (-spans[s][0], -spans[s][1]))  # oldest first
    rank = {s: i for i, s in enumerate(order)}

    info = {}
    for r in am.to_dict("records"):
        dated = r["kind"] == "stage_pick" and r["ics_base_ma"] != "" and r["ics_top_ma"] != ""
        stage = r["stage"] if dated else ""
        if dated:
            key = stage if stage else f"EPOCH:{r['epoch']}|{r['series']}"
            base, top = float(r["ics_base_ma"]), float(r["ics_top_ma"])
        else:
            key, base, top = None, None, None
        info[r["age_string"]] = {
            "dated": dated, "key": key, "stage": stage, "formal": bool(stage),
            "base": base, "top": top,
            "amb": ((r["age_string"] in amb) if AMBIG_RULE == "listed_or_low" else False) or (r["confidence"] == "low"),
            "kind": r["kind"],
        }
    return info, spans, rank, amb


def relation(p, q):
    """p shallower, q deeper. 'normal' = p younger or touching q; 'reversed' = p older or touching q;
    None = overlapping ranges, so no order or gap is tested."""
    if p["base"] <= q["top"] + EPS:
        return "normal"
    if p["top"] >= q["base"] - EPS:   # touching allowed here; reversal test below decides
        return "reversed"
    return None


def stages_in_window(lo_age, hi_age, spans):
    return [s for s, (b, t) in spans.items() if t >= lo_age - EPS and b <= hi_age + EPS]


def main():
    info, spans, RANK, amb_set = load_age_tables()
    hdr = pd.read_parquet(ROOT / "out/parsed/header.parquet")
    pal = pd.read_parquet(ROOT / "out/parsed/paleo.parquet")
    key = json.loads((ROOT / "out/ref/explorer_stats.json").read_text(encoding="utf-8"))["G"]

    flags = {c: [] for c in ALL_CODES}

    def emit(bucket, code, api, rid, md_a=None, md_b=None, va="", vb="", note=""):
        bucket.append({
            "api12": api, "report_id": rid, "code": code,
            "md_a": "" if md_a is None else md_a, "md_b": "" if md_b is None else md_b,
            "value_a": "" if va is None else va, "value_b": "" if vb is None else vb,
            "note": note,
        })

    # ---------- header-level checks ----------
    n_hdr = hdr.groupby("api12").size().to_dict()
    hinfo = {}
    blank_release = 0
    for h in hdr.to_dict("records"):
        api, rid = text(h["api12"]), text(h["report_id"])
        bmd, btvd = num(h["borehole_md"]), num(h["borehole_tvd"])
        lo, hi, tot = num(h["low_sample"]), num(h["high_sample"]), num(h["total_reports"])
        eff_raw, rel_raw = text(h["paleo_effective_date"]), text(h["public_release_date"])
        eff, rel = pdate(eff_raw), pdate(rel_raw)
        hinfo[(api, rid)] = {"bmd": bmd, "lo": lo, "hi": hi, "area": text(h["area"]),
                             "block": text(h["block"]), "year": eff.strftime("%Y") if eff else ""}
        if lo is not None and bmd is not None and lo > bmd:
            emit(flags["DATA_LOW_BELOW_TD"], "DATA_LOW_BELOW_TD", api, rid, lo, bmd, lo, bmd,
                 "LOW SAMPLE deeper than borehole measured depth")
        if hi is not None and lo is not None and hi > lo:
            emit(flags["DATA_HIGH_BELOW_LOW"], "DATA_HIGH_BELOW_LOW", api, rid, hi, lo, hi, lo,
                 "HIGH SAMPLE deeper than LOW SAMPLE")
        if tot is not None and tot != n_hdr[api]:
            emit(flags["DATA_REPORT_COUNT_MISMATCH"], "DATA_REPORT_COUNT_MISMATCH", api, rid,
                 None, None, tot, n_hdr[api],
                 f"TOTAL NUMBER OF REPORTS={tot} but {n_hdr[api]} header rows for this API12")
        if rel and eff and rel < eff:
            emit(flags["DATA_RELEASE_BEFORE_WRITTEN"], "DATA_RELEASE_BEFORE_WRITTEN", api, rid,
                 None, None, rel_raw, eff_raw, "public release date before paleo effective date")
        if btvd is not None and bmd is not None and btvd > bmd:
            emit(flags["DATA_TVD_GT_MD"], "DATA_TVD_GT_MD", api, rid, bmd, None, bmd, btvd,
                 "header borehole TVD > MD")
        if not eff:
            emit(flags["DATA_BAD_DATE_OR_DEPTH"], "DATA_BAD_DATE_OR_DEPTH", api, rid, None, None,
                 eff_raw, "", "paleo effective date blank or invalid")
        if rel_raw and not rel:
            emit(flags["DATA_BAD_DATE_OR_DEPTH"], "DATA_BAD_DATE_OR_DEPTH", api, rid, None, None,
                 rel_raw, "", "public release date invalid")
        if not rel_raw:
            blank_release += 1
        for nm, v in (("high_sample", hi), ("low_sample", lo), ("borehole_md", bmd)):
            if v is not None and v <= 0:
                emit(flags["DATA_BAD_DATE_OR_DEPTH"], "DATA_BAD_DATE_OR_DEPTH", api, rid, v, None,
                     v, "", f"{nm} zero or negative")

    # ---------- group paleo rows by report (file order kept) ----------
    groups = {}
    for r in pal.to_dict("records"):
        groups.setdefault((text(r["api12"]), text(r["report_id"])), []).append(r)

    geo_rows = []
    report_no_header = 0
    unknown_age_strings = set()
    zero_sample_reports = set()
    for (api, rid), raw in groups.items():
        hi_ = hinfo.get((api, rid))
        if hi_ is None:
            report_no_header += 1
            continue
        bmd, lo, hi = hi_["bmd"], hi_["lo"], hi_["hi"]
        is_zero = (hi == 0 and lo == 0)
        if is_zero:
            zero_sample_reports.add((api, rid))
        out_code = "AMBIG_ZERO_SAMPLE_RANGE" if is_zero else "DATA_PICK_OUTSIDE_SAMPLED"
        rows = []
        for r in raw:
            age = text(r["paleo_age"])
            meta = info.get(age)
            if meta is None:
                unknown_age_strings.add(age)
                meta = {"dated": False, "key": None, "stage": "", "formal": False, "base": None,
                        "top": None, "amb": False, "kind": ""}
            rows.append({"md": num(r["md"]), "tvd": num(r["tvd"]), "age": age,
                         "def_pos": text(r["age_def_pos"]), "at_in": text(r["age_at_in"]),
                         "eco": text(r["ecozone"]), **meta,
                         "unc": text(r["age_def_pos"]) == "POS" or text(r["age_at_in"]) == "IN"})
        fi = next((i for i, x in enumerate(rows) if x["age"].lower() == FIRST_S), None)
        li = max((i for i, x in enumerate(rows) if x["age"].lower() == LAST_S), default=None)
        R = []  # report-level flags: (code, md_a, md_b, va, vb, note)

        for i, x in enumerate(rows):
            md = x["md"]
            if md is not None and md <= 0:
                emit(flags["DATA_BAD_DATE_OR_DEPTH"], "DATA_BAD_DATE_OR_DEPTH", api, rid, md, None,
                     md, "", "pick MD zero or negative")
            if md is not None and x["tvd"] is not None and x["tvd"] > md:
                emit(flags["DATA_TVD_GT_MD"], "DATA_TVD_GT_MD", api, rid, md, None, md, x["tvd"],
                     "pick TVD > MD")
            if md is not None and bmd is not None and md > bmd:
                emit(flags["DATA_PICK_BELOW_TD"], "DATA_PICK_BELOW_TD", api, rid, md, bmd, md, bmd,
                     "pick deeper than borehole MD")
            if i not in (fi, li) and md is not None:
                if hi is not None and md < hi:
                    emit(flags[out_code], out_code, api, rid, md, hi, md, hi,
                         f"{x['age']} above HIGH SAMPLE" + (" (HIGH and LOW both 0)" if is_zero else ""))
                if lo is not None and md > lo:
                    emit(flags[out_code], out_code, api, rid, md, lo, md, lo,
                         f"{x['age']} below LOW SAMPLE" + (" (HIGH and LOW both 0)" if is_zero else ""))
            if i > 0 and md is not None and rows[i - 1]["md"] is not None and md < rows[i - 1]["md"]:
                emit(flags["DATA_MD_NOT_ASCENDING"], "DATA_MD_NOT_ASCENDING", api, rid,
                     rows[i - 1]["md"], md, rows[i - 1]["md"], md, "pick MD decreases vs previous row")

        # sample boundary oddities (unchanged rule)
        if fi is not None and hi is not None and rows[fi]["md"] is not None:
            if abs(rows[fi]["md"] - hi) > SAMPLE_SPACING_FT:
                emit(flags["AMBIG_SAMPLE_BOUNDARY_ODD"], "AMBIG_SAMPLE_BOUNDARY_ODD", api, rid,
                     rows[fi]["md"], hi, rows[fi]["md"], hi,
                     f"first sample row vs HIGH SAMPLE differs by > {SAMPLE_SPACING_FT:g} ft (assumed spacing)")
        if li is not None and lo is not None and rows[li]["md"] is not None:
            if abs(rows[li]["md"] - lo) > SAMPLE_SPACING_FT:
                emit(flags["AMBIG_SAMPLE_BOUNDARY_ODD"], "AMBIG_SAMPLE_BOUNDARY_ODD", api, rid,
                     rows[li]["md"], lo, rows[li]["md"], lo,
                     f"last sample row vs LOW SAMPLE differs by > {SAMPLE_SPACING_FT:g} ft (assumed spacing)")

        # markers (context) and sample gaps
        marks = []
        for x in rows:
            m = marker_of(x["age"]) if x["age"] else None
            if m:
                marks.append((x["md"], m))
                R.append((CONTEXT, x["md"], None, x["age"], "", f"vocabulary marker: {m}"))
        sg_idx = [i for i, x in enumerate(rows) if x["age"].lower().startswith(SAMPLE_GAP_PREFIXES)]

        # dated picks in file (depth) order: stage picks and epoch/series picks with ages
        seq = [{"i": i, **x} for i, x in enumerate(rows) if x["dated"] and x["md"] is not None]

        def ptag(p):
            return f"[{p['def_pos']}/{p['at_in']}{'/listed-ambig' if p['amb'] else ''}]"

        def order_ambig(ps):
            return any(p["amb"] for p in ps) or all(p["unc"] for p in ps)

        for a, b in zip(seq, seq[1:]):
            if a["key"] == b["key"]:
                continue
            rel = relation(a, b)
            if rel is None:
                continue  # overlapping ranges (e.g. epoch pick vs stage inside it): no test
            if rel == "normal":
                young, old = a, b
            else:
                young, old = b, a
            jump = abs(a["base"] - b["base"])
            win_lo, win_hi = (young["base"], old["top"])
            skipped = [s for s in stages_in_window(win_lo, win_hi, spans)]
            gap = any(a["i"] < j < b["i"] for j in sg_idx)
            if jump > HIATUS_AGE_MA or len(skipped) >= HIATUS_SKIP_STAGES:
                geo = "GEO_HIATUS_SAMPLED_GAP" if gap else "GEO_HIATUS_LARGE"
                note = (f"{a['age']} {ptag(a)} vs {b['age']} {ptag(b)}; ics_base difference {jump:.2f} Ma; "
                        f"{len(skipped)} formal stage(s) wholly in gap: {', '.join(skipped) or 'none'}; "
                        f"sample-gap marker between: {'yes' if gap else 'no'}")
                if order_ambig([a, b]):
                    R.append(("AMBIG_AGE_ORDER_UNCERTAIN", a["md"], b["md"], a["age"], b["age"],
                              f"would-be {geo}: " + note))
                else:
                    R.append((geo, a["md"], b["md"], a["stage"] or a["key"], b["stage"] or b["key"], note))
            if rel == "reversed":
                if a["formal"] and b["formal"]:
                    rgap = abs(RANK[a["stage"]] - RANK[b["stage"]])
                    is_rev = rgap >= REVERSAL_MIN_RANK_GAP
                else:  # epoch/series involved: require strictly non-touching ranges
                    is_rev = a["top"] > b["base"] + EPS
                if is_rev:
                    note = (f"shallower {a['age']} {ptag(a)} is older than deeper {b['age']} {ptag(b)} "
                            f"(non-overlapping ranges)")
                    if order_ambig([a, b]):
                        R.append(("AMBIG_AGE_ORDER_UNCERTAIN", a["md"], b["md"], a["age"], b["age"],
                                  "would-be GEO_AGE_REVERSAL: " + note))
                    else:
                        R.append(("GEO_AGE_REVERSAL", a["md"], b["md"], a["stage"] or a["key"],
                                  b["stage"] or b["key"], note))

        for x, y, z in zip(seq, seq[1:], seq[2:]):
            if x["key"] != z["key"] or y["key"] == x["key"]:
                continue
            if relation(x, y) is None or relation(y, z) is None:
                continue
            direction = "older" if y["base"] > x["base"] else "younger"
            note = (f"{x['key']} at {x['md']} repeated at {z['md']} below intervening "
                    f"{direction} {y['key']} at {y['md']}")
            if order_ambig([x, y, z]):
                R.append(("AMBIG_AGE_ORDER_UNCERTAIN", x["md"], z["md"], x["age"], z["age"],
                          "would-be GEO_REPEATED_SECTION: " + note))
            else:
                R.append(("GEO_REPEATED_SECTION", x["md"], z["md"], x["key"], y["key"], note))

        n_rev = sum(1 for f in R if f[0] == "GEO_AGE_REVERSAL")
        n_rep = sum(1 for f in R if f[0] == "GEO_REPEATED_SECTION")
        if n_rev >= MIXED_MIN_REVERSALS or (n_rev >= 1 and n_rep >= 1):
            mds = [f[1] for f in R if f[0] in ("GEO_AGE_REVERSAL", "GEO_REPEATED_SECTION") and f[1] is not None]
            R.append(("GEO_MIXED_SECTION", min(mds), max(mds), n_rev, n_rep,
                      f"{n_rev} reversal(s) and {n_rep} repeat(s) in one report"))

        eco = [(x["md"], int(x["eco"])) for x in rows if x["eco"].isdigit()]
        for (m1, e1), (m2, e2) in zip(eco, eco[1:]):
            if abs(e2 - e1) >= ECOZONE_JUMP_MIN:
                R.append(("GEO_ECOZONE_JUMP", m1, m2, e1, e2,
                          f"ecozone changes by {abs(e2 - e1)} codes between consecutive ecozone rows"))

        # emit, with corroboration for non-context GEO flags
        geo_codes, nonctx_depths = set(), []
        for f in R:
            code, md_a, md_b, va, vb, note = f
            if code == CONTEXT:
                emit(flags[code], code, api, rid, md_a, None, va, "", note)
                geo_codes.add(CONTEXT)
                continue
            if code.startswith("AMBIG"):
                emit(flags[code], code, api, rid, md_a, md_b, va, vb, note)
                continue
            corr = ";".join(
                [f"{m}@{md_m}" for md_m, m in marks
                 for d in ([md_a] + ([md_b] if md_b is not None else []))
                 if md_m is not None and d is not None and abs(md_m - d) <= CORROB_FT])
            corr = ";".join(dict.fromkeys(corr.split(";"))) if corr else ""
            emit(flags[code], code, api, rid, md_a, md_b, va, vb, note)
            flags[code][-1]["corroborated_by"] = corr
            geo_codes.add(code)
            nonctx_depths += [d for d in (md_a, md_b) if d is not None]
        if geo_codes:
            depths = [f[1] for f in R if f[1] is not None] + [f[2] for f in R if len(f) > 2 and f[2] is not None]
            near_names = set()
            for d in nonctx_depths:
                for md_m, m in marks:
                    if md_m is not None and abs(md_m - d) <= CORROB_FT:
                        near_names.add(f"{m}@{md_m}")
            geo_rows.append({
                "api12": api, "report_id": rid, "codes": ";".join(sorted(geo_codes)),
                "first_md": min(depths) if depths else "", "last_md": max(depths) if depths else "",
                "markers_nearby": ";".join(sorted(near_names)),
                "area": hi_["area"], "block": hi_["block"], "year": hi_["year"],
            })

    # ---------- write flag files ----------
    FLAGS.mkdir(parents=True, exist_ok=True)
    for c in ALL_CODES:
        cols = FIELDS + (["corroborated_by"] if c.startswith("GEO_") and c != CONTEXT else [])
        with open(FLAGS / f"{c}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for row in flags[c]:
                row.setdefault("corroborated_by", "")
                w.writerow(row)

    with open(QA / "geo_observations.csv", "w", newline="", encoding="utf-8") as fh:
        cols = ["api12", "report_id", "codes", "first_md", "last_md", "markers_nearby", "area", "block", "year"]
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for g in sorted(geo_rows, key=lambda d: (d["api12"], d["report_id"])):
            w.writerow(g)

    # ---------- summary ----------
    def rep_set(code):
        return {(r["api12"], r["report_id"]) for r in flags[code]}

    old = {}
    if FALLBACK_SUMMARY.exists():
        with open(FALLBACK_SUMMARY, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                old[r["code"]] = (r["reports_flagged"], r["rows_flagged"])

    expected_map = {
        "DATA_LOW_BELOW_TD": key["lo_gt_md"], "DATA_HIGH_BELOW_LOW": key["hi_gt_lo"],
        "DATA_REPORT_COUNT_MISMATCH": key["tot_mis"], "DATA_RELEASE_BEFORE_WRITTEN": key["rel_lt_eff"],
    }
    group_of = lambda c: c.split("_")[0]

    summary_rows = []  # code, group, scope, reports, rows, expected, status, old_reports, old_rows, delta_rows, note
    zero_set = zero_sample_reports
    for c in ALL_CODES:
        if c == "DATA_PICK_OUTSIDE_SAMPLED":
            scopes = [
                ("all other reports (HIGH or LOW not both zero)",
                 [r for r in flags[c]], "all reports (old run)"),
            ]
        elif c == "AMBIG_ZERO_SAMPLE_RANGE":
            scopes = [("HIGH and LOW SAMPLE both zero (likely no-sample convention)",
                       flags[c], "not in old run (old counts sit under DATA_PICK_OUTSIDE_SAMPLED)")]
        else:
            scopes = [("all", flags[c], "")]
        for scope, rowsel, note in scopes:
            reps = {(r["api12"], r["report_id"]) for r in rowsel}
            exp = expected_map.get(c)
            status = "NO-KEY" if exp is None else ("PASS" if len(rowsel) == exp else "FAIL")
            o_rep, o_row = old.get(c, ("", ""))
            if c == "AMBIG_ZERO_SAMPLE_RANGE":
                o_rep, o_row = "", ""
            delta = "" if o_row == "" else len(rowsel) - int(o_row)
            summary_rows.append([c, group_of(c), scope, len(reps), len(rowsel),
                                 "" if exp is None else exp, status, o_rep, o_row, delta, note])
    with open(QA / "summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["code", "group", "scope", "reports_flagged", "rows_flagged", "expected", "status",
                    "old_reports_flagged", "old_rows_flagged", "delta_rows_vs_old", "note"])
        w.writerows(summary_rows)

    # ---------- print recap ----------
    for c in ALL_CODES:
        print(f"{c:32s} reports={len(rep_set(c)):6d} rows={len(flags[c]):6d} "
              f"expected={expected_map.get(c, '-')}")
    print(f"zero-sample reports (HIGH and LOW both 0): {len(zero_set)}")
    print(f"reports with any GEO_ flag (incl. context-only): {len(geo_rows)}")
    print(f"dated-pick age strings not in age_map: {len(unknown_age_strings)}")
    print(f"header rows with blank public release date (not flagged): {blank_release}")
    print(f"paleo reports without header (skipped): {report_no_header}")


if __name__ == "__main__":
    main()
