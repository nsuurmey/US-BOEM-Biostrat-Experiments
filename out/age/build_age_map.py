"""Build age_map.csv and ambiguous.csv from distinct_ages.csv.
ICS International Chronostratigraphic Chart v2024/12 (stratigraphy.org/ICSchart/ChronostratChart2024-12.pdf).
Run: out/parsed/venv/bin/python out/age/build_age_map.py
"""
import os
import re
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__)) + "/"
d = pd.read_csv(BASE + "distinct_ages.csv", keep_default_na=False, dtype={"age_string": str})

# ---- ICS v2024/12 ages (base, top) in Ma ----
STAGE = {  # stage: (base, top, epoch, series expected)
    "Upper Pleistocene": (0.129, 0.0117, "Pleistocene", "Upper"),
    "Chibanian": (0.774, 0.129, "Pleistocene", "Middle"),
    "Calabrian": (1.80, 0.774, "Pleistocene", "Lower"),
    "Gelasian": (2.58, 1.80, "Pleistocene", "Lower"),
    "Piacenzian": (3.600, 2.58, "Pliocene", "Upper"),
    "Zanclean": (5.333, 3.600, "Pliocene", "Lower"),
    "Messinian": (7.246, 5.333, "Miocene", "Upper"),
    "Tortonian": (11.63, 7.246, "Miocene", "Upper"),
    "Serravallian": (13.82, 11.63, "Miocene", "Middle"),
    "Langhian": (15.98, 13.82, "Miocene", "Middle"),
    "Burdigalian": (20.45, 15.98, "Miocene", "Lower"),
    "Aquitanian": (23.04, 20.45, "Miocene", "Lower"),
    "Chattian": (27.30, 23.04, "Oligocene", "Upper"),
    "Rupelian": (33.9, 27.30, "Oligocene", "Lower"),
    "Priabonian": (37.71, 33.9, "Eocene", "Upper"),
    "Bartonian": (41.03, 37.71, "Eocene", "Middle"),
    "Lutetian": (48.07, 41.03, "Eocene", "Middle"),
    "Ypresian": (56.00, 48.07, "Eocene", "Lower"),
    "Thanetian": (59.24, 56.00, "Paleocene", "Upper"),
    "Selandian": (61.66, 59.24, "Paleocene", "Upper"),  # GoM usage in this dump: Upper Paleocene
    "Danian": (66.00, 61.66, "Paleocene", "Lower"),
    "Maastrichtian": (72.2, 66.00, "Cretaceous", "Upper"),
    "Campanian": (83.6, 72.2, "Cretaceous", "Upper"),
    "Santonian": (85.7, 83.6, "Cretaceous", "Upper"),
    "Coniacian": (89.8, 85.7, "Cretaceous", "Upper"),
    "Turonian": (93.9, 89.8, "Cretaceous", "Upper"),
    "Cenomanian": (100.5, 93.9, "Cretaceous", "Upper"),
    "Albian": (113.2, 100.5, "Cretaceous", "Lower"),
    "Aptian": (121.4, 113.2, "Cretaceous", "Lower"),
    "Barremian": (125.77, 121.4, "Cretaceous", "Lower"),
    "Hauterivian": (132.6, 125.77, "Cretaceous", "Lower"),
    "Valanginian": (137.05, 132.6, "Cretaceous", "Lower"),
    "Berriasian": (143.1, 137.05, "Cretaceous", "Lower"),
    "Tithonian": (149.2, 143.1, "Jurassic", "Upper"),
    "Kimmeridgian": (154.8, 149.2, "Jurassic", "Upper"),
    "Oxfordian": (161.5, 154.8, "Jurassic", "Upper"),
    "Callovian": (165.3, 161.5, "Jurassic", "Middle"),
}
SERIES = {  # (series, epoch): (base, top, note)
    ("", "Holocene"): (0.0117, 0.0, ""),
    ("", "Pleistocene"): (2.58, 0.0117, ""),
    ("Lower", "Pleistocene"): (2.58, 0.774, "Lower Pleistocene = Gelasian+Calabrian"),
    ("Middle", "Pleistocene"): (0.774, 0.129, "Middle Pleistocene = Chibanian"),
    ("Upper", "Pleistocene"): (0.129, 0.0117, ""),
    ("", "Pliocene"): (5.333, 2.58, ""),
    ("Lower", "Pliocene"): (5.333, 3.600, "Lower Pliocene = Zanclean"),
    ("Upper", "Pliocene"): (3.600, 2.58, "Upper Pliocene = Piacenzian"),
    ("", "Miocene"): (23.04, 5.333, ""),
    ("Lower", "Miocene"): (23.04, 15.98, ""),
    ("Middle", "Miocene"): (15.98, 11.63, ""),
    ("Upper", "Miocene"): (11.63, 5.333, ""),
    ("", "Oligocene"): (33.9, 23.04, ""),
    ("Lower", "Oligocene"): (33.9, 27.30, "Lower Oligocene = Rupelian (ICS chart has no Paleogene subseries; stage equivalence)"),
    ("Upper", "Oligocene"): (27.30, 23.04, "Upper Oligocene = Chattian (stage equivalence)"),
    ("", "Eocene"): (56.00, 33.9, ""),
    ("Lower", "Eocene"): (56.00, 48.07, "Lower Eocene = Ypresian (stage equivalence)"),
    ("Middle", "Eocene"): (48.07, 37.71, "Middle Eocene = Lutetian+Bartonian (stage equivalence)"),
    ("Upper", "Eocene"): (37.71, 33.9, "Upper Eocene = Priabonian (stage equivalence)"),
    ("", "Paleocene"): (66.00, 56.00, ""),
    ("Lower", "Paleocene"): (66.00, 61.66, "Lower Paleocene = Danian (stage equivalence)"),
    ("Upper", "Paleocene"): (61.66, 56.00, "Upper Paleocene = Selandian+Thanetian, as this dump assigns both stages to Upper Paleocene"),
    ("", "Cretaceous"): (143.1, 66.00, ""),
    ("Lower", "Cretaceous"): (143.1, 100.5, ""),
    ("Upper", "Cretaceous"): (100.5, 66.00, ""),
    ("", "Jurassic"): (201.4, 143.1, ""),
    ("Middle", "Jurassic"): (174.7, 161.5, ""),
    ("Upper", "Jurassic"): (161.5, 143.1, ""),
    ("", "Triassic"): (251.902, 201.4, ""),
    ("", "Paleozoic"): (538.8, 251.902, "era, not epoch"),
}
EPOCHS = "Holocene|Pleistocene|Pliocene|Miocene|Oligocene|Eocene|Paleocene|Cretaceous|Jurassic|Triassic|Paleozoic"
SER = r"(Lower|Middle|Upper)(?: \((?:Early|Late)\))?"

# ---- taxon spelling suspects (age unaffected; listed in ambiguous.csv) ----
TYPO = {
    "Morozovella velascoenesis": "Morozovella velascoensis",
    "Scyphosphaera pulcherima": "Scyphosphaera pulcherrima",
    "Sphenolithus furcatolithioides": "Sphenolithus furcatolithoides (also present as its own string)",
    "Discoaster bergenii": "Discoaster berggrenii (also present as its own string)",
    "Mompites actinus": "Momipites actinus (cf. Momipites wyomingensis in dump)",
    "Mompites anellus": "Momipites anellus (cf. Momipites wyomingensis in dump)",
    "Pyramidina szajnoche": "Pyramidina szajnochae",
    "Lithraphidites pseudoquatratus": "Lithraphidites pseudoquadratus",
    "Coriollithon kennedyi": "Corollithion kennedyi",
    "Discoaster druggi": "Discoaster druggii (cf. 'Discoaster druggii increase' in dump)",
    "Planulorotalites pseudomenardii": "Planorotalites pseudomenardii (genus spelled Planorotalites elsewhere in dump)",
    "Pseudosphenolithus abies": "Sphenolithus abies (genus not known; Sphenolithus abies strings present)",
    "Pemma stratdneri": "Pemma stradneri",
    "Everticyclammina virginulina": "Everticyclammina virguliana",
    "Favusella hoteriva": "Favusella hoterivica",
    "Valvulineria H": "Valvulina H (cf. 'Valvulina H / Alvarezina sinuata' in same stage)",
}

EVENT_SUFFIX = [  # order matters: longest first
    (r" coil-change right-to-left$", "coil-change right-to-left"),
    (r" coil-change left-to-right$", "coil-change left-to-right"),
    (r" base of acme$", "base of acme"),
    (r" acme/PETM$", "acme (PETM)"),
    (r" acme ([A-Z])$", None),  # acme with label
    (r" acme$", "acme"),
    (r" increase$", "increase"),
    (r" decrease$", "decrease"),
    (r" decline$", "decline"),
    (r" flood$", "flood"),
    (r" FAD$", "first occurrence (FAD)"),
    (r" consistent$", "consistent occurrence"),
    (r" very rare$", "very rare occurrence"),
    (r" climbing$", "climbing"),
    (r" maximum$", "maximum"),
    (r" crisis$", "crisis"),
]


def split_event(rest):
    notes = []
    rest = rest.strip()
    m = re.search(r"\s*\((ostracod|dinoflagellate)\)$", rest)
    if m:
        notes.append(f"group: {m.group(1)}")
        rest = rest[: m.start()]
    m = re.search(r"\s*\((downdip|updip)\)$", rest)
    if m:
        notes.append(f"setting qualifier: {m.group(1)}")
        rest = rest[: m.start()]
    event = ""
    for pat, ev in EVENT_SUFFIX:
        m = re.search(pat, rest)
        if m:
            event = ev if ev else f"acme {m.group(1)}"
            rest = rest[: m.start()]
            break
    if rest.endswith(" spp"):
        notes.append("spp = several species")
    if "  " in rest:
        notes.append("double space in source string")
        rest_clean = re.sub(r"\s+", " ", rest)
    else:
        rest_clean = rest
    return rest_clean.strip(), event, notes


# ---- non-chronostratigraphic strings: kind, taxon, event, note ----
NONCHRONO = {
    "- - - - -": ("placeholder", "", "", "no age assigned (dash placeholder)"),
    "last sample examined": ("sample_boundary", "", "", ""),
    "first sample examined": ("sample_boundary", "", "", ""),
    "sample gap top": ("sample_gap", "", "", ""),
    "sample gap bottom": ("sample_gap", "", "", ""),
    "poor sample interval top": ("sample_gap", "", "", "poor-sample interval, treated as gap-type interval marker"),
    "poor sample interval bottom": ("sample_gap", "", "", "poor-sample interval, treated as gap-type interval marker"),
    "maximum flooding surface": ("structure_surface", "", "", "sequence-stratigraphic surface"),
    "condensed section": ("structure_surface", "", "", "sequence-stratigraphic interval"),
    "sequence boundary": ("structure_surface", "", "", "sequence-stratigraphic surface"),
    "unconformity": ("structure_surface", "", "", ""),
    "fault": ("structure_surface", "", "", ""),
    "gouge": ("structure_surface", "", "", "fault gouge"),
    "base of salt": ("structure_surface", "", "", "variant: 'bottom of salt'"),
    "bottom of salt": ("structure_surface", "", "", "variant of 'base of salt'"),
    "salt weld": ("structure_surface", "", "", ""),
    "inclusion in salt": ("structure_surface", "", "", "sediment inclusion within salt body"),
    "salt stringer": ("structure_surface", "", "", "salt-related body; could also be read as lithology"),
    "out-of-place section": ("structure_surface", "", "", "structural/displaced section"),
    "overturned section": ("structure_surface", "", "", ""),
    "normal section": ("structure_surface", "", "", "return to normal (in-place) section"),
    "jumbled (mixed) zone": ("other", "", "", "mixed/reworked zone; explorer may class as lithology"),
    "drilling material": ("other", "", "", "drilling contamination, not geologic"),
    "reworked material": ("lithology_fauna", "", "", "reworked fossils"),
    "faunal change (no faunal increase)": ("local_marker", "fauna", "faunal change", ""),
    "foram flood": ("local_marker", "foraminifera", "flood", ""),
    "floral flood": ("local_marker", "flora (nannofossils/palynomorphs)", "flood", ""),
    "Arenaceous faunal increase": ("local_marker", "arenaceous fauna", "increase", ""),
    "local white arenaceous fauna": ("local_marker", "white arenaceous fauna", "local marker", ""),
    "Turtle Grass fauna = Amphistegina Mound": ("local_marker", "Turtle Grass fauna / Amphistegina", "local marker", "Amphistegina mound fauna; informal GoM marker"),
    "Grand Isle Ash": ("local_marker", "", "local marker", "named ash bed; no stage in string"),
    "Illinoian fauna (local marker)": ("local_marker", "Illinoian fauna", "local marker", "North American glacial stage name (regional)"),
    "Wisconsin fauna (local marker)": ("local_marker", "Wisconsin fauna", "local marker", "North American glacial stage name (regional)"),
    "Aftonian fauna (local marker)": ("local_marker", "Aftonian fauna", "local marker", "North American glacial stage name (regional, obsolete)"),
}
LITH = ["pyrite", "cement", "salt", "limestone", "sand", "anhydrite", "glauconite", "gray shale", "siltstone",
        "gypsum", "oxidized shale", "miliolid limestone", "sandstone", "ash", "charophytes", "oolites", "calcite",
        "reefal material", "domal material", "dolomite", "volcanics", "black shale", "basement rock", "caprock",
        "granite wash", "brown shale", "caprock/limestone", "radiolarians", "shell fragments", "Bathysiphon fauna",
        "non-marine sediment", "transported shelf fauna", "transported outer shelf facies", "transported inner shelf facies",
        "turbid water facies", "downdip deepwater facies"]
for s in LITH:
    NONCHRONO.setdefault(s, ("lithology_fauna", "", "", ""))
NONCHRONO["Bathysiphon fauna"] = ("lithology_fauna", "Bathysiphon", "", "fauna/facies descriptor")
NONCHRONO["radiolarians"] = ("lithology_fauna", "Radiolaria", "", "sample content descriptor")
NONCHRONO["charophytes"] = ("lithology_fauna", "Charophyta", "", "non-marine indicator")

rows, amb = [], []


def add_amb(s, rc, why, cand):
    amb.append(dict(age_string=s, row_count=rc, why=why, candidate_readings=cand))


for s, rc, rpc in d[["age_string", "row_count", "report_count"]].itertuples(index=False):
    r = dict(age_string=s, row_count=rc, report_count=rpc, kind="", epoch="", series="", stage="", taxon="",
             event="", ics_base_ma="", ics_top_ma="", confidence="", notes="")
    notes = []
    if s in NONCHRONO:
        k, tx, ev, nt = NONCHRONO[s]
        r.update(kind=k, taxon=tx, event=ev, confidence="high" if k != "other" else "medium")
        if nt:
            notes.append(nt)
        if s == "Grand Isle Ash":
            r["confidence"] = "medium"
    elif s.startswith("deepwater facies"):
        r.update(kind="lithology_fauna", taxon=s[len("deepwater facies "):], confidence="medium")
        notes.append("deepwater facies named after a fauna/local name; no stage in string")
    elif s.startswith("local marker"):
        rest = s[len("local marker"):].strip()
        tx, ev = rest, "local marker"
        m = re.match(r"(.*?)\s*(increase|decrease)$", rest)
        if m:
            tx, ev = m.group(1), f"local marker {m.group(2)}"
        m2 = re.match(r"(.*?)\s*\((.*)\)$", tx)
        if m2:
            tx = m2.group(1)
            notes.append(m2.group(2))
        if tx == "floral":
            tx = "flora (nannofossils/palynomorphs)"
        r.update(kind="local_marker", taxon=tx, event=ev, confidence="high")
    elif s.endswith("(local marker)"):
        r.update(kind="local_marker", taxon=s[: -len("(local marker)")].strip(), event="local marker", confidence="high")
    else:
        # ---------- chronostratigraphic strings ----------
        mrange = re.match(rf"^(?:(Lower|Middle|Upper)(?:-(Lower|Upper))? ({EPOCHS})-(Lower|Upper) ({EPOCHS})|Upper-Lower Cretaceous) (.*)$", s)
        mA = re.match(rf"^(?:{SER} )?({EPOCHS}) \(([A-Za-z]+)\)\s*(.*)$", s)
        mB = re.match(rf"^(?:{SER} )?({EPOCHS}) ([A-Z][a-z]+) Stage$", s)
        mC = re.match(rf"^(?:{SER} )?({EPOCHS})( strata)?$", s)
        mD = re.match(rf"^(?:{SER} )?({EPOCHS}) (.+)$", s)
        if mrange:
            r.update(kind="stage_pick", confidence="low")
            unit = mrange.group(6)
            r["taxon"] = ""
            notes.append(f"mixed range; unit: {unit}")
            if s.startswith("Upper-Lower Cretaceous"):
                r.update(epoch="Cretaceous", series="Upper-Lower")
            else:
                r.update(epoch=f"{mrange.group(3)}-{mrange.group(5)}", series=f"{mrange.group(1)}-{mrange.group(4)}")
            add_amb(s, rc, "mixed range across series/epochs; provincial lithostratigraphic unit",
                    "span of both series named; or regional unit age from Gulf Coast correlation charts")
        elif mA:
            ser, ep, st, rest = mA.group(1) or "", mA.group(2), mA.group(3), mA.group(4)
            r.update(kind="stage_pick", epoch=ep, series=ser, stage=st)
            tx, ev, nts = split_event(rest)
            notes += nts
            r.update(taxon=tx, event=ev)
            if re.search(r"\)\S", s):
                notes.append("missing space after stage parenthesis in source")
            typo = next((v for k, v in TYPO.items() if tx.startswith(k)), None)
            if st == "Ionian":
                b, t, _ = SERIES[("Middle", "Pleistocene")]
                r.update(ics_base_ma=b, ics_top_ma=t, confidence="medium")
                notes.append("Ionian is an informal name; ICS formal equivalent Chibanian (ratified 2020). Ages = Middle Pleistocene/Chibanian")
            elif st in STAGE:
                b, t, ep_exp, ser_exp = STAGE[st]
                if ep_exp != ep or ser_exp != ser:
                    r.update(confidence="low")
                    notes.append(f"series/stage conflict: {st} is {ser_exp} {ep_exp} by ICS/dump convention")
                    add_amb(s, rc, f"series/stage conflict ({ser} {ep} vs {st})",
                            f"{st} {b}-{t} Ma; or {ser} {ep} series span")
                else:
                    r.update(ics_base_ma=b, ics_top_ma=t, confidence="high")
                    if st == "Selandian":
                        notes.append("Selandian under 'Upper Paleocene' is Gulf Coast usage; ICS chart does not subdivide Paleocene into series")
            else:
                r.update(confidence="low")
                add_amb(s, rc, f"unknown stage name '{st}'", "")
            if typo:
                notes.append(f"taxon spelling suspect: probably {typo}; stage age unaffected")
                if r["confidence"] == "high":
                    r["confidence"] = "medium"
                add_amb(s, rc, "taxon looks like a typo (stage age is filled in age_map; only taxon uncertain)", typo)
            if tx.endswith("?") or "?" in tx:
                notes.append("author query mark in taxon")
            if s == "Middle Pleistocene (Ionian) Sangamon fauna":
                notes.append("Sangamon(ian) is a regional N. American interglacial usually placed near the Middle/Upper Pleistocene boundary")
        elif mB:
            ser, ep, st = mB.group(1) or "", mB.group(2), mB.group(3)
            r.update(kind="stage_pick", epoch=ep, series=ser, stage=st, event="stage pick")
            if st in STAGE:
                b, t, ep_exp, ser_exp = STAGE[st]
                r.update(ics_base_ma=b, ics_top_ma=t, confidence="high" if (ep_exp, ser_exp) == (ep, ser) else "low")
                notes.append("stage named without marker taxon ('<stage> Stage' form)")
            elif st == "Tarantian":
                b, t, _ = SERIES[("Upper", "Pleistocene")]
                r.update(ics_base_ma=b, ics_top_ma=t, confidence="medium")
                notes.append("Tarantian is informal; ICS stage is 'Upper Pleistocene'. Ages = Upper Pleistocene")
            else:
                r.update(confidence="low")
                add_amb(s, rc, f"unknown stage name '{st}'", "")
        elif mC:
            ser, ep = mC.group(1) or "", mC.group(2)
            r.update(kind="stage_pick", epoch=ep, series=ser, event="epoch/series pick")
            b, t, nt = SERIES[(ser, ep)]
            r.update(ics_base_ma=b, ics_top_ma=t, confidence="medium")
            notes.append("series/epoch only, no stage; ages are the full series/epoch span" + (f"; {nt}" if nt else ""))
            if re.search(r"\((Early|Late)\)", s):
                notes.append("Early/Late synonym given in parentheses")
            if ep == "Paleozoic":
                notes.append("era-level only (Paleozoic strata)")
        elif mD:
            ser, ep, rest = mD.group(1) or "", mD.group(2), mD.group(3)
            r.update(kind="stage_pick", epoch=ep, series=ser)
            if re.search(r"Formation|Group|Stage|Member|Salt|Anhydrite|Chalk|Unit", rest):
                r.update(kind="provincial_unit" if "Provincial Stage" in rest else "lithostratigraphic_unit", taxon="", event="lithostratigraphic/provincial unit", confidence="low")
                notes.append(f"unit: {rest}")
                why = ("provincial Group/Provincial Stage name" if "Provincial Stage" in rest
                       else "lithostratigraphic formation/member name, not an ICS stage")
                add_amb(s, rc, why, f"{ser + ' ' if ser else ''}{ep} span at most; formation age from regional correlation chart")
            else:
                tx, ev, nts = split_event(rest)
                notes += nts
                b, t, nt = SERIES[(ser, ep)]
                r.update(taxon=tx, event=ev, ics_base_ma=b, ics_top_ma=t, confidence="medium")
                notes.append("epoch named, no stage; ages are the full epoch span")
                if tx == "recent fauna":
                    r["taxon"] = "recent fauna"
        else:
            r.update(kind="other", confidence="low")
            add_amb(s, rc, "unparsed string", "")
    r["notes"] = "; ".join(notes)
    rows.append(r)

out = pd.DataFrame(rows)
out.loc[0, "notes"] = ("ICS chart v2024/12. " + out.loc[0, "notes"]).strip()

# record variant groups (case/spelling) in notes, never merged
norm = out.age_string.str.lower().str.replace(r"\s+", " ", regex=True).str.replace(r"^(lower|middle|upper) \((early|late)\) ", r"\1 ", regex=True)
for key, grp in out.groupby(norm):
    if len(grp) > 1:
        for i in grp.index:
            others = [x for x in grp.age_string if x != out.at[i, "age_string"]]
            out.at[i, "notes"] = (out.at[i, "notes"] + "; " if out.at[i, "notes"] else "") + "variant of: " + " | ".join(others)

out.to_csv(BASE + "age_map.csv", index=False)
a = pd.DataFrame(amb, columns=["age_string", "row_count", "why", "candidate_readings"]).sort_values("row_count", ascending=False)
a.to_csv(BASE + "ambiguous.csv", index=False)
print(out.kind.value_counts().to_string())
print(out.confidence.value_counts().to_string())
print(pd.crosstab(out.kind, out.confidence).to_string())
print("ambiguous rows:", len(a), "distinct:", a.age_string.nunique())
print(a.why.str.replace(r"'.*'|\(.*\)", "", regex=True).value_counts().to_string())
