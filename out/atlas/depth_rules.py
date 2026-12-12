"""Depth rules shared by out/atlas/build.py (IHL, sands) and the sand-age cross-check.

Moved out of build.py unchanged in behaviour (atlas output must stay byte-identical).
No ages live here: ages come only from age_map.csv rows passed in by the caller.

A report dict R is the atlas per-report record:
    R["picks"]  [[line, md, tvd, def_pos, at_in, ai, ecozone, eco_def_pos, eco_at_in], ...]
    R["flags"]  [[code, md_a, md_b, ...], ...]
    R["eco"]    [[ecozone, top_md, base_md, ...], ...]
`dated` is a boolean sequence indexed by age index (kind == stage_pick with both ages);
`base_ma`, `top_ma` are sequences indexed by age index.
"""


def pick_table(R, dated, base_ma, top_ma):
    """Dated stage picks of a report, one per MD (AT over IN, DEF over POS, narrower span),
    DATA_PICK_* rows dropped. Returns [(md, ai, line, def_pos)] sorted by MD."""
    bad = {int(f[1]) for f in R["flags"]
           if f[0] in ("DATA_PICK_BELOW_TD", "DATA_PICK_OUTSIDE_SAMPLED") and f[1] not in ("", None)}
    best = {}
    for line, md, tvd, dp, atin, ai, *_ in R["picks"]:
        if ai is None or not dated[ai] or not md or md <= 0 or md in bad:
            continue
        span = float(base_ma[ai] - top_ma[ai])
        kk = (0 if atin == "AT" else 1, 0 if dp == "DEF" else 1, span, line)
        if md not in best or kk < best[md][0]:
            best[md] = (kk, ai, line, dp)
    return [(md, v[1], v[2], v[3]) for md, v in sorted(best.items())]


def reversed_spans(R):
    """MD spans (a, b) of GEO_AGE_REVERSAL / GEO_REPEATED_SECTION flags: an age taken
    from a pick that starts inside a span is not trusted (AGE_ORDER_REVERSED)."""
    return [(int(f[1]), int(f[2])) for f in R["flags"]
            if f[0] in ("GEO_AGE_REVERSAL", "GEO_REPEATED_SECTION") and f[1] and f[2]]


def last_pick_md(R):
    return max([x[1] for x in R["picks"] if x[1]] or [0])


def age_at(pk, rev, top, last_md):
    """'Age at top': the dated stage pick directly above `top` (MD), carried downward.
    Returns (ai, pick_md, flags). Flags in this order: one of NO_DATED_PICKS /
    ABOVE_FIRST_PICK / AGE_ORDER_REVERSED / BELOW_LAST_PICK (or none), then BELOW_LAST_SAMPLE."""
    flags, ai, pick_md = [], None, None
    if not pk:
        flags.append("NO_DATED_PICKS")
    else:
        above = [x for x in pk if top is not None and x[0] <= top]
        if not above:
            flags.append("ABOVE_FIRST_PICK")
        else:
            md0, ai0, line0, dp0 = above[-1]
            if any(a <= md0 < b for a, b in rev):
                flags.append("AGE_ORDER_REVERSED")
            else:
                ai, pick_md = ai0, md0
                if md0 == pk[-1][0] and top > md0:
                    flags.append("BELOW_LAST_PICK")
    if top is not None and top > last_md:
        flags.append("BELOW_LAST_SAMPLE")
    return ai, pick_md, flags


def eco_at(ecos, top):
    """'Ecozone at top': first ecozone interval with top_md <= top < base_md; if none, the
    first with top_md <= top <= base_md (inclusive pass labels zero-thickness intervals and
    tops exactly at a base). Returns the ecozone code or ''."""
    for e in ecos:
        if e[1] is not None and top is not None and e[1] <= top < e[2]:
            return e[0]
    for e in ecos:
        if e[1] is not None and top is not None and e[1] <= top <= e[2]:
            return e[0]
    return ""
