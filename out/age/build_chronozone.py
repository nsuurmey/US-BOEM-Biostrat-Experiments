"""Add BOEM chronozone columns to age_map.csv (chronozone, chronozone_source, chronozone_note).

Run after build_age_map.py:  out/parsed/venv/bin/python -I out/age/build_chronozone.py

Rules (out/chronozone/PLAN.md section 2 + user rulings 2026-12-12):
- Only kind == stage_pick rows can get a chronozone.
- CHART_EXACT: taxon (+ event, where the row has one) equals a chart marker from
  data/biostrat_chart_extract.md section 4 after normalisation (lower case,
  punctuation stripped). Never inferred from ICS age or stage; chart-printed ages
  are never read.
- CHART_SYNONYM: only through rows of taxon_synonyms.csv with status ACCEPTED.
- BOUNDARY_MARKER: the matched marker's text line on the chart PDF lies within one
  text-line pitch of its derived chronozone row edge. The extract's zone is kept.
The original 13 columns are written back unchanged (pandas round-trip is
byte-identical; checked in out/chronozone/age_map_coverage.md).
"""
import csv
import json
import os
import re
import html
import subprocess
import statistics
import tempfile

import numpy as np
import pandas as pd
from PIL import Image

AGE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(AGE))
EXTRACT = os.path.join(ROOT, "data", "biostrat_chart_extract.md")
PDF = os.path.join(ROOT, "data", "petgeo2018-008_si_003.pdf")
CODES = os.path.join(ROOT, "out", "ref", "boem_chronozones.csv")
AGE_MAP = os.path.join(AGE, "age_map.csv")
SYN = os.path.join(AGE, "taxon_synonyms.csv")
BOUND = os.path.join(AGE, "chronozone_boundary_markers.csv")
BASE_COLS = ["age_string", "row_count", "report_count", "kind", "epoch", "series", "stage",
             "taxon", "event", "ics_base_ma", "ics_top_ma", "confidence", "notes"]
NEW_COLS = ["chronozone", "chronozone_source", "chronozone_note"]
# ACCEPTED synonyms that are NOT applied, with the reason. The user's 2026-12-12 list maps
# Menardella miocenica (a planktic globorotaliid, = Globorotalia miocenica, chart PU) to the
# benthic Gyroidina miocenica (chart MMM). The dump string is Gelasian and the dump also has a
# separate "Gyroidina miocenica" (Serravallian) string, so the pairing looks like a slip.
# Held for user confirmation instead of writing Middle Miocene MMM onto a Gelasian pick.
HELD = {"menardella miocenica"}


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


# ---------------------------------------------------------------- chart markers
def read_extract():
    """[(zone, marker_text, rgb)] from section 4 of the extract."""
    out, zone, rgb, sec4 = [], None, None, False
    for line in open(EXTRACT, encoding="utf-8").read().splitlines():
        if line.startswith("## 4."):
            sec4 = True
        elif line.startswith("## 5."):
            sec4 = False
        if not sec4:
            continue
        m = re.match(r"#### (\w+)\s+\(box colour RGB (\d+),(\d+),(\d+)\)", line)
        if m:
            zone, rgb = m.group(1), tuple(int(m.group(i)) for i in (2, 3, 4))
            continue
        if line.startswith("- ") and zone:
            out.append((zone, line[2:].strip(), rgb))
    return out


def marker_keys(text):
    """Normalised keys a chart line answers to: (key, how)."""
    keys = [(norm(text), "line")]
    no_o = re.sub(r"\(O\)", " ", text)
    if norm(no_o) != keys[0][0]:
        keys.append((norm(no_o), "ostracod tag (O) ignored"))
    # '=' separates synchronous LADs (chart legend); a comma separates synchronous LADs
    # only where every part starts with a capitalised genus (so 'coiling change, right-to-left'
    # is never split). '/' is NOT split: it joins synonyms and informal labels.
    parts = None
    if " = " in text:
        parts = text.split(" = ")
    elif "," in text.rstrip(", "):
        p = [x.strip() for x in text.rstrip(", ").split(",")]
        if len(p) > 1 and all(x[:1].isupper() for x in p):
            parts = p
    if parts:
        for p in parts:
            p2 = re.sub(r"\(O\)", " ", p)
            keys.append((norm(p2), "component of chart line"))
    return keys


EVENT_CANON = {
    "coil-change right-to-left": "coiling change right-to-left",
    "coil-change left-to-right": "coiling change left-to-right",
    "first occurrence (FAD)": "FAD",
}


def row_key(taxon, event):
    ev = EVENT_CANON.get(event, event)
    return norm(taxon + " " + ev)


# ---------------------------------------------------------------- PDF geometry
def pdf_rows(markers):
    """Chronozone row edges per panel from colour runs of the code column (72 dpi render).
    Returns {zone: (top_edge, bottom_edge, panel)} in PDF points."""
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["pdftoppm", "-r", "72", "-png", PDF, os.path.join(td, "p")], check=True)
        png = [f for f in os.listdir(td) if f.endswith(".png")][0]
        im = np.array(Image.open(os.path.join(td, png)).convert("RGB"))
    zone_rgb = {}
    for z, _, rgb in markers:
        zone_rgb[z] = rgb
    left = [z for z in dict.fromkeys(m[0] for m in markers)][:15]   # PLU..OL
    right = [z for z in dict.fromkeys(m[0] for m in markers)][15:]  # EU..JM
    rows = {}
    for panel, zones, x in (("left", left, 1390), ("right", right, 2455)):
        col = im[:, x, :]
        runs, start = [], 0
        for y in range(1, len(col) + 1):
            if y == len(col) or tuple(col[y]) != tuple(col[start]):
                runs.append((start, y - 1, tuple(int(v) for v in col[start])))
                start = y
        # walk the zones top to bottom, taking the next run of each zone's colour
        # (colours repeat within a panel, e.g. EU and KUL, so match in sequence)
        found, after = [], -1
        for z in zones:
            r = [r for r in runs if r[2] == zone_rgb[z] and r[1] - r[0] >= 8 and r[0] > after]
            assert r, (panel, z)
            a, b, _ = min(r)
            found.append((z, a, b))
            after = b
        for (z1, a1, b1), (z2, a2, b2) in zip(found, found[1:]):
            assert 0 < a2 - b1 <= 4, ("rows not adjacent", z1, z2)
        for i, (z, a, b) in enumerate(found):
            # pixel row y covers [y, y+1) pt; an edge is the centre of the separator line
            top = (found[i - 1][2] + 1 + a) / 2 if i else a
            bot = (b + 1 + found[i + 1][1]) / 2 if i + 1 < len(found) else b + 1
            rows[z] = (top, bot, panel)
    return rows


def pdf_lines():
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "b.html")
        subprocess.run(["pdftotext", "-bbox-layout", PDF, out], check=True)
        t = open(out, encoding="utf-8").read()
    lines = []
    for x0, y0, x1, y1, body in re.findall(
            r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', t, re.S):
        words = [html.unescape(w) for w in re.findall(r">([^<]*)</word>", body)]
        lines.append((float(x0), float(y0), float(x1), float(y1), " ".join(words)))
    return lines


def main():
    codes = pd.read_csv(CODES, comment="#", dtype=str)
    zone_codes = codes[codes.kind == "zone"].sort_values("order", key=lambda s: s.astype(int))
    zone_order = list(zone_codes.code)

    markers = read_extract()
    assert len(markers) == 465 and len({m[0] for m in markers}) == 27, len(markers)
    assert all(m[0] in zone_order for m in markers)

    # key -> (zone, chart line, how); line matches win over derived keys
    idx = {}
    for prio in ("line", "ostracod tag (O) ignored", "component of chart line"):
        for z, text, _ in markers:
            for k, how in marker_keys(text):
                if how != prio:
                    continue
                if k in idx:
                    assert idx[k][0] == z or prio != "line", ("key clash", k)
                    continue
                idx[k] = (z, text, how)
    full_line = {norm(t): (z, t) for z, t, _ in markers}

    # ------------------------------------------------ PDF positions of every marker
    rows = pdf_rows(markers)
    lines = pdf_lines()
    pos = {}
    for z, text, _ in markers:
        k = norm(text)
        c = [l for l in lines if norm(l[4]) == k] or [l for l in lines if k in norm(l[4])]
        assert len(c) == 1, (text, len(c))
        x0, y0, x1, y1, _ = c[0]
        top, bot, panel = rows[z]
        yc = (y0 + y1) / 2
        assert top <= yc <= bot, ("extract zone disagrees with PDF y", z, text, yc)
        pos[text] = (yc, yc - top, bot - yc, round(x0))
    # one text line = median line pitch between consecutive marker lines in the same column
    pitches = []
    for xcol in sorted({p[3] for p in pos.values()}):
        ys = sorted({p[0] for p in pos.values() if p[3] == xcol})
        pitches += [b - a for a, b in zip(ys, ys[1:])]
    pitch = statistics.median(pitches)

    def neighbour(z, side):
        i = zone_order.index(z)
        if side == "top":
            return zone_order[i - 1] if i else "(uncoded Holocene row)"
        return zone_order[i + 1] if i + 1 < len(zone_order) else "(chart end)"

    # ------------------------------------------------ synonyms
    syn = pd.read_csv(SYN, dtype=str, keep_default_na=False)
    accepted = {}
    for _, r in syn[syn.status == "ACCEPTED"].iterrows():
        accepted[norm(r.dump_name)] = r
    assert len(accepted) == 17, len(accepted)
    proposed = {norm(x) for x in syn.dump_name[syn.status == "PROPOSED"]}

    # ------------------------------------------------ age_map
    am = pd.read_csv(AGE_MAP, dtype=str, keep_default_na=False)[BASE_COLS]
    cz, src, note = [], [], []
    bmarks = []
    for _, r in am.iterrows():
        c, s, n, mtext = "", "NONE", "", None
        if r.kind == "stage_pick" and r.taxon:
            k = row_key(r.taxon, r.event)
            tk = norm(r.taxon)
            hit = idx.get(k)
            if hit:
                z, text, how = hit
                c, s, mtext = z, "CHART_EXACT", text
                n = f'chart marker "{text}"' + ("" if how == "line" else f" ({how})")
            elif tk in accepted and r.event == "":
                sr = accepted[tk]
                if tk in HELD:
                    n = f'SYNONYM_NOT_APPLIED: user-ruled synonym {r.taxon} -> {sr.chart_name} held; see taxon_synonyms.csv'
                else:
                    z, text = full_line[norm(sr.chart_name)]
                    c, s, mtext = z, "CHART_SYNONYM", text
                    n = f'chart marker "{text}" via ACCEPTED synonym {r.taxon} -> {sr.chart_name}'
            elif r.event and tk in idx:
                z, text, _ = idx[tk]
                n = f'TAXON_MATCH_EVENT_DIFFERS: chart marker "{text}" [{z}] is a different datum than "{r.event}"; not assigned'
            elif tk in proposed or norm(r.taxon + " " + r.event) in proposed:
                n = "PROPOSED synonym only (not used); see taxon_synonyms.csv"
            if c:
                yc, dtop, dbot, _ = pos[mtext]
                side, d = ("top", dtop) if dtop <= dbot else ("bottom", dbot)
                if d < pitch:
                    n += "; BOUNDARY_MARKER"
                    bmarks.append({"age_string": r.age_string, "chronozone": c,
                                   "neighbour_zone": neighbour(c, side),
                                   "distance_pt": round(d, 1)})
        cz.append(c)
        src.append(s)
        note.append(n)
    am["chronozone"] = cz
    am["chronozone_source"] = src
    am["chronozone_note"] = note
    assert set(am.chronozone) - {""} <= set(zone_order)
    assert (am.loc[am.kind != "stage_pick", "chronozone"] == "").all()
    am.to_csv(AGE_MAP, index=False)
    pd.DataFrame(bmarks, columns=["age_string", "chronozone", "neighbour_zone", "distance_pt"]).to_csv(
        BOUND, index=False)
    json.dump({"line_pitch_pt": round(pitch, 2),
               "rows": {z: [round(a, 1), round(b, 1), p] for z, (a, b, p) in rows.items()}},
              open(os.path.join(AGE, "chronozone_pdf_rows.json"), "w"), indent=1)
    print("pitch", pitch, "boundary markers", len(bmarks))
    print(am.chronozone_source.value_counts().to_dict())


if __name__ == "__main__":
    main()
