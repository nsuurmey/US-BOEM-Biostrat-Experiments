"""Cross-check BOEM Sands Atlas chronozones against the paleo picks.

Run from the repo root:
    out/parsed/venv/bin/python -I out/qa/sand_age/sand_vs_paleo.py

For every sand whose discovery well (WELLAPI = api12) is in the dump, and each report of that
wellbore: sand top MD (SS -> TVD -> MD with the report's own TVD/MD pairs), the paleo age at that
MD (atlas 'age at top' rule, out/atlas/depth_rules.py), and a class comparing the sand's
CHRONOZONE (epoch + series parsed from its description text) with the pick's epoch + series.

These are cross-check observations, never data errors. Ages come only from out/age/age_map.csv;
chronozone -> epoch/series comes only from description text in out/ref/boem_chronozones.csv.
Writes to out/qa/sand_age/: sand_age_check.csv, summary.md, XCHK_SAND_AGE.csv.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "out/atlas"))
sys.path.insert(0, str(ROOT / "out/sands"))
import depth_rules as dr
import sands_lib as sl

AGE_MAP = ROOT / "out/age/age_map.csv"
if not AGE_MAP.exists():
    sys.exit("STOP: out/age/age_map.csv is missing (CLAUDE.md: it is the only source of ages).")

NEAR_FT = 200
SS_PLAN_SHARE = 0.99     # plan target
SS_FLOOR_SHARE = 0.90    # hard stop: below this the units/sign assumption is wrong

# ------------------------------------------------------------------ load
D = sl.load_sands()
sands, chrono = D["sands"], D["chronozones"]
CZ = sl.chrono_lookup(chrono)
h = pd.read_parquet(ROOT / "out/parsed/header.parquet")
h["line"] = h.index + 1
p = pd.read_parquet(ROOT / "out/parsed/paleo.parquet")
p["line"] = p.index + 1
age = pd.read_csv(AGE_MAP, dtype={"age_string": str}, keep_default_na=False, na_values=[""]).reset_index(drop=True)
age_idx = {s: i for i, s in enumerate(age.age_string)}
dated = ((age.kind == "stage_pick") & age.ics_base_ma.notna() & age.ics_top_ma.notna()).tolist()
base_ma, top_ma = age.ics_base_ma.tolist(), age.ics_top_ma.tolist()

api_in_dump = set(h.api12)
disc = sands[sands.WELLAPI.isin(api_in_dump)].copy()
print(f"discovery sands in dump: {len(disc):,}")

# ------------------------------------------------------------------ per-report records
need = set(disc.WELLAPI)
hh = h[h.api12.isin(need)]
pp = p[p.api12.isin(need)].copy()
pp["ai"] = pp.paleo_age.fillna("").map(age_idx)
fl = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False, usecols=range(8))
                for f in sorted((ROOT / "out/qa/flags").glob("*.csv"))], ignore_index=True)
fl = fl[fl.api12.isin(need) & fl.code.isin(["DATA_PICK_BELOW_TD", "DATA_PICK_OUTSIDE_SAMPLED", "GEO_AGE_REVERSAL", "GEO_REPEATED_SECTION"])]
fl_by = {k: g for k, g in fl.groupby(["api12", "report_id"])}
pk_by = {k: g for k, g in pp.sort_values("line").groupby(["api12", "report_id"])}

REP = {}
for r in hh.itertuples(index=False):
    k = (r.api12, r.report_id)
    g = pk_by.get(k)
    picks = [] if g is None else [[int(x.line), None if pd.isna(x.md) else float(x.md), None if pd.isna(x.tvd) else float(x.tvd),
                                   x.age_def_pos, x.age_at_in, None if pd.isna(x.ai) else int(x.ai)]
                                  for x in g.itertuples(index=False)]
    f = fl_by.get(k)
    flags = [] if f is None else [[x.code, x.md_a, x.md_b] for x in f.itertuples(index=False)]
    R = {"picks": picks, "flags": flags}
    pk = dr.pick_table(R, dated, base_ma, top_ma)
    REP[k] = {
        "R": R, "pk": pk, "pk_line": {md: line for md, ai, line, dp in pk},
        "rev": dr.reversed_spans(R), "last_md": dr.last_pick_md(R),
        "pairs": sl.tvd_md_pairs(picks),
        "rkb": None if pd.isna(r.rkb_elevation) else float(r.rkb_elevation),
        "tvd_td": None if pd.isna(r.borehole_tvd) else float(r.borehole_tvd),
        "zero": bool(r.high_sample == 0 and r.low_sample == 0),
    }
reps_of = {}
for (a, rid) in REP:
    reps_of.setdefault(a, []).append(rid)

# ------------------------------------------------------------------ SS sign / units validation
ok = n = 0
by_api_td = {}
for (a, rid), v in REP.items():
    if v["tvd_td"] and v["rkb"] is not None:
        by_api_td[a] = max(by_api_td.get(a, -1e9), v["tvd_td"] - v["rkb"])
for s in disc.itertuples(index=False):
    ss, td = sl.num(s.SS), by_api_td.get(s.WELLAPI)
    if ss is None or td is None:
        continue
    n += 1
    ok += ss < td
share = ok / n if n else 0
print(f"SS < header TVD - RKB: {ok:,} of {n:,} ({share:.2%})")
if share < SS_FLOOR_SHARE:
    sys.exit(f"STOP: SS < TVD-RKB for only {share:.2%} of discovery-well sands (< {SS_FLOOR_SHARE:.0%}). "
             "The SS units or sign assumption (feet subsea, positive down) is wrong.")
# User decision 2026-12-12: the plan's 99 % target was missed (see summary.md); proceed, and give the
# sands whose SS lies deeper than the wellbore's recorded TVD - RKB the flag SS_BELOW_TD and no depth.

# ------------------------------------------------------------------ per sand x report
def ep_se(ai):
    e, s = age.epoch[ai], age.series[ai]
    return ("" if pd.isna(e) else e), ("" if pd.isna(s) else s)

rows = []
for s in disc.itertuples(index=False):
    cz_desc, cz_kind, cz_ep, cz_se = CZ.get(s.CHRONOZONE, ("?", "unknown", "", ""))
    ss = sl.num(s.SS)
    for rid in sorted(reps_of.get(s.WELLAPI, []), key=lambda x: (len(x), x)):
        v = REP[(s.WELLAPI, rid)]
        md, tvd, dflag = sl.sand_top_md(ss, v["rkb"], v["pairs"])
        if ss is not None and by_api_td.get(s.WELLAPI) is not None and ss >= by_api_td[s.WELLAPI]:
            md, dflag = None, sl.FLAG_SS_BELOW_TD
        ai = pick_md = None
        aflags = []
        if md is not None:
            ai, pick_md, aflags = dr.age_at(v["pk"], v["rev"], md, v["last_md"])
        pe = ps = pst = pstr = ""
        pline = ""
        if ai is not None:
            pe, ps = ep_se(ai)
            pst = "" if pd.isna(age.stage[ai]) else age.stage[ai]
            pstr = age.age_string[ai]
            pline = v["pk_line"].get(pick_md, "")
        note = ""
        # classes, first match wins
        if md is None or ai is None or cz_kind != "zone":
            cls = "NOT_TESTABLE"
        elif pe == cz_ep and ps == cz_se and ps != "":
            cls = "AGREE_SERIES"
        elif pe == cz_ep:
            cls = "AGREE_EPOCH"
        elif pst == "Gelasian" and s.CHRONOZONE in ("PU", "PL"):
            cls = "CONVENTION_GELASIAN"
        else:
            cls = "CONFLICT"
            # NEAR_PICK: a dated pick within NEAR_FT of the sand top whose epoch matches the chronozone
            for pmd, pai, pl_, dp_ in v["pk"]:
                if abs(pmd - md) <= NEAR_FT and ep_se(pai)[0] == cz_ep:
                    cls = "NEAR_PICK"
                    note = f"{'above' if pmd <= md else 'below'} by {abs(pmd - md):.0f} ft"
                    break
        rows.append({
            "sand_name": s.SAND_NAME, "boem_field": s.BOEM_FIELD, "sand": s.SAND, "api12": s.WELLAPI, "report_id": rid,
            "chronozone": s.CHRONOZONE, "chrono_desc": cz_desc, "chrono_epoch": cz_ep, "chrono_series": cz_se,
            "ss": s.SS, "rkb": v["rkb"], "sand_tvd": None if tvd is None else round(tvd, 1),
            "sand_md": None if md is None else round(md, 1), "depth_flag": dflag,
            "pick_md": pick_md, "pick_line": pline, "pick_age": pstr, "pick_epoch": pe, "pick_series": ps, "pick_stage": pst,
            "age_flags": ";".join(aflags), "class": cls, "near_note": note, "zero_sample": v["zero"],
        })
df = pd.DataFrame(rows)
df.to_csv(OUT / "sand_age_check.csv", index=False, lineterminator="\n")

# ------------------------------------------------------------------ flags
xs = df[df["class"].isin(["CONFLICT", "CONVENTION_GELASIAN"])]
xf = pd.DataFrame({
    "api12": xs.api12, "report_id": xs.report_id,
    "code": np.where(xs["class"] == "CONFLICT", "XCHK_SAND_AGE_CONFLICT", "XCHK_SAND_AGE_CONVENTION"),
    "md_a": xs.sand_md, "md_b": xs.pick_md, "value_a": xs.chronozone,
    "value_b": (xs.pick_epoch + " " + xs.pick_series).str.strip() + np.where(xs.pick_stage != "", " (" + xs.pick_stage + ")", ""),
    "note": "cross-check, not a data error: sand " + xs.sand_name + " (" + xs.boem_field + " " + xs.sand + ") chronozone "
            + xs.chronozone + " (" + xs.chrono_desc + ") vs paleo age above its top: " + xs.pick_age
            + np.where(xs["class"] == "CONVENTION_GELASIAN", "; BOEM places the Gelasian in the Pliocene, ICS in the Pleistocene", ""),
})
xf.to_csv(OUT / "XCHK_SAND_AGE.csv", index=False, lineterminator="\n")

# ------------------------------------------------------------------ summary
order = ["AGREE_SERIES", "AGREE_EPOCH", "CONVENTION_GELASIAN", "NEAR_PICK", "CONFLICT", "NOT_TESTABLE"]
cnt = df["class"].value_counts()
nsand = df.sand_name.nunique()
L = ["# Sand age cross-check: BOEM Sands Atlas chronozone vs paleo pick above the sand top", "",
     "Generated by `out/qa/sand_age/sand_vs_paleo.py`. **Cross-check observations, never data errors.** Ages only from `out/age/age_map.csv`; "
     "chronozone epoch/series only from the description text in `out/ref/boem_chronozones.csv`.", "",
     "## Inputs and depth conversion", "",
     f"- Sands in the atlas: {len(sands):,}. Discovery well in the dump: **{len(disc):,}** sands ({disc.WELLAPI.nunique():,} wellbores). Sand × report rows: **{len(df):,}** ({nsand:,} sands).",
     f"- SS sign/units check: SS < header TVD − RKB (max over the wellbore's reports) for **{ok:,} of {n:,} ({share:.2%})** discovery-well sands. "
     f"The plan's target was ≥ {SS_PLAN_SHARE:.0%}, so it is **missed**; the overshoot of the other {n - ok:,} is modest (median ~500 ft), so SS is still treated as feet subsea, positive down "
     "(user decision 2026-12-12). Those sands get depth flag SS_BELOW_TD and no MD (NOT_TESTABLE).",
     "- Sand top MD: TVD = SS + RKB, linear interpolation between the report's own (TVD, MD) pairs (TVD > 0). "
     f"Up to {sl.EXTRAP_FT} ft outside the pair range the end-segment slope (clipped to 1–3) is used and the row is flagged MD_EXTRAPOLATED; beyond that no depth (DEPTH_OUT_OF_RANGE). Under 2 pairs: NO_TVD_PAIRS.", ""]
dc = df.depth_flag.replace("", "ok").value_counts()
L += ["| Depth flag | Rows |", "|---|---|"] + [f"| {k} | {v:,} |" for k, v in dc.items()]
dsand = df.drop_duplicates("sand_name")
L += ["", f"Sands with a converted MD in at least one report: **{df[df.sand_md.notna()].sand_name.nunique():,}** (plan expectation ≈ 4,162 before range flags).", "",
      "## Classes (sand × report rows)", "", "| Class | Rows | Share |", "|---|---|---|"]
for c in order:
    L.append(f"| {c} | {cnt.get(c, 0):,} | {cnt.get(c, 0) / len(df):.1%} |")
tst = df[df["class"] != "NOT_TESTABLE"]
nz = df[df.zero_sample]
L += ["", f"Testable rows: {len(tst):,}. Rows on zero-sample reports (HIGH = LOW = 0, AMBIG_ZERO_SAMPLE_RANGE, kept and counted apart): {len(nz):,} "
      f"(of which testable {int((nz['class'] != 'NOT_TESTABLE').sum()):,}); the picks are not treated as out of range.", ""]
nn_ = df[df["class"] == "NEAR_PICK"].near_note.str.split().str[0].value_counts()
L += [f"NEAR_PICK = a dated pick within {NEAR_FT} ft of the sand top whose epoch matches the chronozone. "
      f"Direction: {nn_.get('above', 0):,} above the sand top, {nn_.get('below', 0):,} below it. "
      "(The plan text reads 'within 200 ft below a pick'; both directions are counted here because a boundary placed slightly too deep or too shallow is the same effect.)", "",
      "### Per sand (best class over its reports: AGREE_SERIES < AGREE_EPOCH < CONVENTION_GELASIAN < NEAR_PICK < CONFLICT < NOT_TESTABLE)", "",
      "| Class | Sands |", "|---|---|"]
best = df.assign(o=df["class"].map({c: i for i, c in enumerate(order)})).groupby("sand_name").o.min().map(lambda i: order[i]).value_counts()
for c in order:
    L.append(f"| {c} | {best.get(c, 0):,} |")

# rough re-derivation of the plan's figure: epoch level, DEF picks only, one row per sand (first testable report)
t = tst[tst.pick_age != ""].copy()
t = t.sort_values(["sand_name", "report_id"]).drop_duplicates("sand_name")
t["epoch_agree"] = (t.pick_epoch == t.chrono_epoch)
L += ["", "## Rough re-derivation of the plan's 78.5 %", "",
      f"Epoch-level agreement of the chronozone with the paleo pick above the top, first testable report per sand: "
      f"**{t.epoch_agree.mean():.1%}** of {len(t):,} sands (plan: 78.5 % of 3,854, DEF picks only). "
      f"Treating the Gelasian/Pliocene convention as agreement: **{(t.epoch_agree | (t['class'] == 'CONVENTION_GELASIAN')).mean():.1%}**.", ""]
ct = pd.crosstab(t.chrono_epoch, t.pick_epoch)
L += ["### Atlas epoch (rows) vs paleo epoch of the pick above (columns), first testable report per sand", ""]
L += ["| atlas \\ paleo | " + " | ".join(ct.columns) + " |", "|---|" + "---|" * len(ct.columns)]
for r_, row in ct.iterrows():
    L.append(f"| {r_} | " + " | ".join(str(int(x)) for x in row) + " |")
cf = df[df["class"] == "CONFLICT"]
L += ["", "### CONFLICT rows by atlas chronozone × paleo epoch", ""]
cc = pd.crosstab(cf.chronozone, cf.pick_epoch)
L += ["| chronozone \\ paleo epoch | " + " | ".join(cc.columns) + " |", "|---|" + "---|" * len(cc.columns)]
for r_, row in cc.iterrows():
    L.append(f"| {r_} | " + " | ".join(str(int(x)) for x in row) + " |")
L += ["", f"Flags written: `XCHK_SAND_AGE.csv` {len(xf):,} rows ({(xf.code == 'XCHK_SAND_AGE_CONFLICT').sum():,} XCHK_SAND_AGE_CONFLICT, "
      f"{(xf.code == 'XCHK_SAND_AGE_CONVENTION').sum():,} XCHK_SAND_AGE_CONVENTION). `sand_age_check.csv`: {len(df):,} rows."]
(OUT / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
