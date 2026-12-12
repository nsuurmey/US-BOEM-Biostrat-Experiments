"""BOEM Sands Atlas overlay on the GDE maps, and the reservoir environment table.

Called at the end of build_gde.py (both slicings); can also be run alone after a build:
    out/parsed/venv/bin/python -I out/gde/sands_overlay.py [--slicing chronozone]

Reads (never edits): data/atlas_2023/*.csv via out/sands/sands_lib.py, out/gde/play_classes.csv,
out/qa/sand_age/sand_age_check.csv (sand-top MD per report), out/atlas/depth_rules.py (ecozone at top),
and the GDE outputs of the same slicing (gde_well_picks.parquet, slice_spans.csv, gde_maps/data/).
Writes (in the slicing's output folder): gde_maps/data/<slice>_sands.json, gde_maps/<slice>_sands.png,
gde_maps/data/sands_meta.json, sands_slice_counts.csv, sands_environment.csv, sands_environment_crosstabs.md.
No ages are typed here: a sand's slice comes from its CHRONOZONE (chronozone mode) or from the epoch + series read
out of the chronozone description text (epoch mode).
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "out/sands")); sys.path.insert(0, str(ROOT / "out/atlas"))
import build_gde as B          # shares SLICING, OUT, MAPS, DATA with the build that is running
import sands_lib as sl
import depth_rules as dr

OUT, MAPS, DATA, SLICING = B.OUT, B.MAPS, B.DATA, B.SLICING
WHOLE_EPOCH = ("Pleistocene", "Pliocene", "Oligocene")          # same grouping rule as build_gde.build_slices
SERIES_EPOCH = ("Miocene", "Eocene", "Paleocene", "Cretaceous", "Jurassic")
NOTE = ("Sands: BOEM Sands Atlas 2023, discovery-well locations. LAT/LONG are NAD27 and are reprojected to WGS 84 with PROJ "
        "(approximate Helmert transformation, about 20 m; no grid-shift files). The GDE wells use the header surface lat/lon, whose datum is not stated.")


def epoch_slice(desc):
    ep, se = sl.chrono_epoch_series(desc)
    if ep in WHOLE_EPOCH:
        return ep
    if se in ("Lower", "Middle", "Upper") and ep in SERIES_EPOCH:
        return f"{se} {ep}"
    return None


def run():
    D = sl.load_sands()
    sands = D["sands"].copy()
    CZ = sl.chrono_lookup(D["chronozones"])
    plays = D["plays"]
    pcl = pd.read_csv(HERE / "play_classes.csv", dtype=str, keep_default_na=False)
    cls_of = dict(zip(pcl.play_type, pcl.play_class)); cname = dict(zip(pcl.play_class, pcl.class_name))
    spans = pd.read_csv(OUT / "slice_spans.csv")
    meta = json.load(open(DATA / "meta.json"))
    mapped = {m["slice"]: m for m in meta["slices"]}
    wp = pd.read_parquet(OUT / "gde_well_picks.parquet")
    aw = json.load(open(DATA / "all_wells.json"))
    allw = pd.DataFrame({"api10": aw["a"], "lon": aw["x"], "lat": aw["y"]})
    legdf = pd.read_csv(OUT / "ecozone_legend.csv", dtype=str, keep_default_na=False)
    eco_label = dict(zip(legdf.code, legdf.label))
    h = pd.read_parquet(ROOT / "out/parsed/header.parquet")
    api10_in_dump = set(h.api12.str[:10]); api12_in_dump = set(h.api12)

    # ---------------------------------------------------------------- reproject NAD27 -> WGS 84
    from pyproj import Transformer
    tr = Transformer.from_crs(4267, 4326, always_xy=True)
    lon27 = pd.to_numeric(sands.LONG, errors="coerce"); lat27 = pd.to_numeric(sands.LAT, errors="coerce")
    ok = lon27.notna() & lat27.notna()
    lon84 = pd.Series(np.nan, index=sands.index); lat84 = lon84.copy()
    x, y = tr.transform(lon27[ok].values, lat27[ok].values)
    lon84[ok], lat84[ok] = x, y
    sands["lon"], sands["lat"] = lon84, lat84
    shift_m = np.hypot((lon84[ok] - lon27[ok]) * B.KX * 1000, (lat84[ok] - lat27[ok]) * B.KY * 1000)

    # ---------------------------------------------------------------- slice per sand
    names = {}
    for r in sands.itertuples():
        d, kind, ep, se = CZ.get(r.CHRONOZONE, ("", "unknown", "", ""))
        if SLICING == "chronozone":
            nm = f"{r.CHRONOZONE} {d}" if kind == "zone" else None
        else:
            nm = epoch_slice(d) if kind == "zone" else None
        if nm is None:
            reason = {"group": "GROUP_CHRONOZONE", "none": "BLANK_CHRONOZONE", "unknown": "CHRONOZONE_NOT_IN_TABLE"}.get(kind, "NO_SLICE_FOR_EPOCH")
        elif nm not in set(spans.slice):
            nm, reason = None, "SLICE_NOT_IN_SPANS"
        else:
            reason = ""
        names[r.Index] = (nm, reason)
    sands["slice"] = [names[i][0] for i in sands.index]
    sands["reason"] = [names[i][1] for i in sands.index]
    sands.loc[~ok, "reason"] = sands.loc[~ok, "reason"].where(sands.loc[~ok, "reason"] != "", "NO_COORD")
    sands["status"] = np.where(sands.reason != "", sands.reason,
                               np.where(sands.slice.isin(list(mapped)), "ASSIGNED_MAPPED_SLICE", "ASSIGNED_UNMAPPED_SLICE"))
    sands["pt"] = sands.PLAY_TYPE
    sands["cls"] = sands.pt.map(cls_of).fillna("Other")
    sands["cls_name"] = sands.cls.map(cname)
    sands["api10"] = sands.WELLAPI.str[:10]
    sands["in_atlas"] = sands.api10.isin(api10_in_dump)
    cnt = sands.groupby(["status", "slice"], dropna=False).size().reset_index(name="sands")
    cnt["slice"] = cnt.slice.fillna("")
    cnt.to_csv(OUT / "sands_slice_counts.csv", index=False)
    assert cnt.sands.sum() == len(sands) == 13434, "sands counts do not close"

    # ---------------------------------------------------------------- per slice: json, png, shelf edge
    num = lambda v: sl.num(v)
    shelf_info, slice_pts, sl_meta = {}, {}, []
    gdraw = B.RAMP
    for slname, m in mapped.items():
        q = sands[(sands.slice == slname) & sands.lon.notna()].copy()
        w = wp[(wp.slice == slname) & wp.lat.notna()].copy()
        gw = w[w.grid_code.notna()]
        stem = m["stem"]
        feats = []
        for _, row in q.iterrows():
            feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(row["lon"], 5), round(row["lat"], 5)]},
                          "properties": {"n": row["SAND_NAME"], "f": row["BOEM_FIELD"], "s": row["SAND"], "cz": row["CHRONOZONE"], "pl": row["PLAY_NAME"],
                                         "pt": row["pt"], "pc": row["cls"], "t": row["SD_TYPE"], "thk": num(row["THK"]),
                                         "ob": num(row["ORIGINAL BOE"]), "cb": num(row["CUM BOE"]), "rb": num(row["BOE RESERVES"]),
                                         "w": row["WELLAPI"], "a": row["api10"] if row["in_atlas"] else ""}})
        (DATA / f"{stem}_sands.json").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
        # PNG with the sands drawn on the ecozone map
        stats = {k: (np.nan if v is None else v) for k, v in m["stats"].items()}
        sp = spans.set_index("slice").loc[slname]
        B.draw_map(slname, sp, w, allw, gdraw, legdf, MAPS / f"{stem}_sands.png", "all", stats, sands=q)
        # shelf-edge line of this slice (same raster and rule as the ecozone map)
        shelf_pts = None
        if len(gw):
            cls, wl, wla, _ = B.web_raster(gw, allw, None, None)
            gj = B.shelf_geojson(cls, wl, wla)
            segs = []
            for ft in gj["features"]:
                c = np.array(ft["geometry"]["coordinates"])
                for a, b in zip(c[:-1], c[1:]):
                    n = max(2, int(np.hypot(*(B.to_km([b[0]], [b[1]])[0] - B.to_km([a[0]], [a[1]])[0])) / 0.5) + 1)
                    segs.append(np.column_stack([np.linspace(a[0], b[0], n), np.linspace(a[1], b[1], n)]))
            if segs:
                shelf_pts = np.vstack(segs)
        shelf_info[slname] = (shelf_pts, gw)
        sl_meta.append({"slice": slname, "stem": stem, "sands": int(len(q)),
                        "by_class": {k: int((q.cls == k).sum()) for k in PLAY_ORDER if (q.cls == k).any()}})
        print(f"  sands {slname}: {len(q):,} placed")

    # ---------------------------------------------------------------- reservoir environment table (5c)
    chk = pd.read_csv(ROOT / "out/qa/sand_age/sand_age_check.csv", dtype=str, keep_default_na=False)
    chk = chk[chk.sand_md != ""].copy()
    chk["md"] = chk.sand_md.astype(float)
    iv = pd.read_parquet(ROOT / "out/ecozone/ecozone_intervals.parquet").sort_values(["api12", "report_id", "top_md"])
    eco_by = {k: [[x.ecozone, x.top_md, x.base_md] for x in g.itertuples()] for k, g in iv.groupby(["api12", "report_id"])}
    rows = []
    srec = sands.set_index("SAND_NAME")
    from scipy.spatial import cKDTree
    kd = {}
    for sn_, g in chk.groupby("sand_name", sort=False):
        g = g.assign(_o=[(len(r), r) for r in g.report_id]).sort_values("_o")
        per = []
        for r in g.itertuples():
            ez = dr.eco_at(eco_by.get((r.api12, r.report_id), []), r.md)
            per.append((r.report_id, r.md, ez, r.depth_flag))
        have = [x for x in per if x[2] != ""]
        pick = have[0] if have else per[0]
        ezs = sorted({x[2] for x in per if x[2] != ""})
        s = srec.loc[sn_]
        flags = [f for f in [pick[3]] if f]
        if len(ezs) > 1: flags.append("REPORTS_DISAGREE_ECOZONE")
        if not ezs: flags.append("NO_ECOZONE_AT_TOP")
        d = dict(sand_name=sn_, boem_field=s.BOEM_FIELD, sand=s.SAND, api12=s.WELLAPI, api10=s.api10, report_id=pick[0], n_reports_with_md=len(per),
                 chronozone=s.CHRONOZONE, slice=s["slice"] if isinstance(s["slice"], str) else "", play_type=s.pt, play_class=s.cls, play_class_name=s.cls_name, sd_type=s.SD_TYPE,
                 md_ft=round(pick[1], 1), ecozone=pick[2], ecozone_label=eco_label.get(pick[2], "") if pick[2] != "" else "",
                 orig_boe=num(s["ORIGINAL BOE"]), slice_status=s.status, flags=";".join(flags))
        # shelf-edge distance in the sand's slice (only slices with a mapped surface and a shelf-edge line)
        d.update(shelf_signed_km=None, shelf_side="", shelf_flag="")
        if s["slice"] in shelf_info and pd.notna(s["lon"]):
            pts, gw = shelf_info[s["slice"]]
            if pts is None or not len(gw):
                d["shelf_flag"] = "NO_SHELF_EDGE_IN_SLICE"
            else:
                if s["slice"] not in kd:
                    kd[s["slice"]] = (cKDTree(B.to_km(pts[:, 0], pts[:, 1])), cKDTree(B.to_km(gw.lon.values, gw.lat.values)))
                xy = B.to_km([s["lon"]], [s["lat"]])
                dist, _ = kd[s["slice"]][0].query(xy, k=1)
                wd, wi = kd[s["slice"]][1].query(xy, k=1)
                basin = gw.grid_code.values[int(wi[0])] >= 4
                d["shelf_signed_km"] = round(float(dist[0]) * (1 if basin else -1), 2)
                d["shelf_side"] = "basinward" if basin else "landward"
                d["shelf_flag"] = "BEYOND_MASK_NEAREST_WELL" if wd[0] > B.MASK_KM else ""
        elif s["slice"] and s.status == "ASSIGNED_UNMAPPED_SLICE":
            d["shelf_flag"] = "SLICE_NOT_MAPPED"
        rows.append(d)
    env = pd.DataFrame(rows)
    env.to_csv(OUT / "sands_environment.csv", index=False)
    pd.DataFrame(sl_meta).to_json(DATA / "sands_slices.json", orient="records")
    (DATA / "sands_meta.json").write_text(json.dumps(dict(
        note=NOTE, class_names=cname, styles={k: {"marker": v[0], "color": v[1]} for k, v in B.PLAY_STYLE.items()},
        slices=sl_meta, total=int(len(sands)), slicing=SLICING,
        status_counts={k: int(v) for k, v in sands.status.value_counts().items()}), indent=1))

    # ---------------------------------------------------------------- crosstabs
    e = env[env.ecozone != ""]
    L = [f"# Sands reservoir environment crosstabs ({SLICING} slicing)", "",
         f"{len(env):,} discovery-well sands have a converted MD; {len(e):,} have an ecozone at the sand top (`out/atlas/depth_rules.py`, one report per sand: "
         "the first report with an ecozone). The other sands have no MD (SS_BELOW_TD, NO_TVD_PAIRS, DEPTH_OUT_OF_RANGE) and are not in this table, by user ruling.", "",
         "## Play class x ecozone (sands)", "", pd.crosstab(e.play_class, e.ecozone).to_markdown(), "",
         "## BOEM chronozone x ecozone (sands)", "", pd.crosstab(e.chronozone, e.ecozone).to_markdown(), "",
         "## Original BOE (as reported, no unit) summed by ecozone", ""]
    bo = e.assign(ob=pd.to_numeric(e.orig_boe, errors="coerce")).groupby("ecozone").agg(sands=("sand_name", "size"), orig_boe_sum=("ob", "sum")).round(1)
    L += [bo.to_markdown(), ""]
    s2 = env[env.shelf_side != ""]
    sh = pd.crosstab(s2.play_class, s2.shelf_side)
    sh["share_basinward"] = (sh.get("basinward", 0) / sh.sum(axis=1)).round(3)
    L += ["## Position relative to the approximate shelf edge (sands in a mapped slice with a shelf-edge line)", "",
          f"{len(s2):,} sands; signed distance = km to the dashed line of the sand's own slice, positive basinward, negative landward (sign from the class of the nearest well with a call). "
          f"Flags: {env.shelf_flag.replace('', 'none').value_counts().to_dict()}.", "", sh.to_markdown(), ""]
    (OUT / "sands_environment_crosstabs.md").write_text("\n".join(L))
    print(f"sands overlay: {len(sands):,} sands, status {sands.status.value_counts().to_dict()}; environment rows {len(env):,}; "
          f"reprojection shift median {np.median(shift_m):.1f} m, max {shift_m.max():.1f} m")


PLAY_ORDER = ["A", "B", "C", "Other"]

if __name__ == "__main__":
    run()
