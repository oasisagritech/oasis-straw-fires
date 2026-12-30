"""Full burning-season (Sep–Feb) fire detections in the Nile Delta rice governorates.

Extends analyse.py to include winter months (Dec, Jan, Feb) from raw/winter/.
Outputs results_full.json with by_month keys covering all available months.
"""
import csv, glob, json, collections, sys, os
sys.stdout.reconfigure(encoding="utf-8")

RICE = ["Kafr el-Sheikh Governorate", "Dakahlia Governorate", "Al Sharqia Governorate",
        "Beheira Governorate", "Gharbiyya Governorate", "Damietta Governorate"]

g = json.load(open("raw/egy_adm1.geojson", encoding="utf-8"))
polys = []
for f in g["features"]:
    geom = f["geometry"]
    if geom["type"] == "MultiPolygon":
        parts = geom["coordinates"]
    else:
        parts = [geom["coordinates"]]
    polys.append((f["properties"]["shapeName"], parts))

def inside(x, y, ring):
    c = False; j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][:2]; xj, yj = ring[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
        j = i
    return c

def gov(lon, lat):
    for name, parts in polys:
        for p in parts:
            if inside(lon, lat, p[0]) and not any(inside(lon, lat, h) for h in p[1:]): return name
    return None

NRT_MAP = {"VIIRS_SNPP_SP": "VIIRS_SNPP_NRT", "MODIS_SP": "MODIS_NRT"}
TOL = {"VIIRS_SNPP_SP": 0.005, "MODIS_SP": 0.01}
cov = json.load(open("raw/provisional/coverage.json")) if os.path.exists("raw/provisional/coverage.json") else {}

def static_places(src):
    tol, s = TOL[src], set()
    for fn in glob.glob(f"raw/{src}_*.csv"):
        if int(fn.rsplit("_", 1)[1][:4]) < 2018: continue
        for r in csv.DictReader(open(fn)):
            if r["type"] in ("1", "2", "3"): s.add((round(float(r["latitude"]) / tol), round(float(r["longitude"]) / tol)))
    return lambda la, lo: any((round(la / tol) + i, round(lo / tol) + j) in s for i in (-1, 0, 1) for j in (-1, 0, 1))

def keep(src, r, near=None):
    if r.get("type"):
        if r["type"] != "0": return False
    elif near(float(r["latitude"]), float(r["longitude"])): return False
    c = r["confidence"]
    return c in ("n", "h") if src.startswith("VIIRS") else int(c) >= 30

def parse_winter_filename(fn):
    """Extract (src, season_year, month_mm) from raw/winter/{src}_season{year}_{mm}.csv."""
    base = os.path.basename(fn)[:-4]  # strip .csv
    mm = base.rsplit("_", 1)[1]       # e.g. "12"
    front = base.rsplit("_", 1)[0]    # e.g. "VIIRS_SNPP_SP_season2014"
    season_year = int(front.rsplit("season", 1)[1])
    src_name = front.rsplit("_season", 1)[0]
    return src_name, season_year, mm

out = {}
for src in ["VIIRS_SNPP_SP", "MODIS_SP"]:
    tab = collections.defaultdict(lambda: collections.Counter())
    month = collections.defaultdict(collections.Counter)
    night = collections.Counter(); total = collections.Counter(); nrt_count = collections.Counter()
    near = static_places(src)

    # Autumn files (Sep–Nov), same as analyse.py
    autumn_files = (sorted(glob.glob(f"raw/{src}_*.csv")) +
                    sorted(glob.glob(f"raw/provisional/{src}_*.csv")) +
                    sorted(glob.glob(f"raw/provisional/{NRT_MAP[src]}_*.csv")))
    for fn in autumn_files:
        y = int(fn.rsplit("_", 1)[1][:4]); is_nrt = "_NRT_" in fn
        for r in csv.DictReader(open(fn)):
            if not keep(src, r, near): continue
            gname = gov(float(r["longitude"]), float(r["latitude"]))
            if gname not in RICE: continue
            tab[y][gname] += 1; total[y] += 1; nrt_count[y] += is_nrt
            month[y][r["acq_date"][5:7]] += 1
            if r["daynight"] == "N": night[y] += 1

    # Winter files (Dec, Jan, Feb)
    if os.path.exists("raw/winter"):
        nrt_name = NRT_MAP[src]
        for fn in sorted(glob.glob(f"raw/winter/*_season*_*.csv")):
            fn_src, season_yr, mm = parse_winter_filename(fn)
            if fn_src not in (src, nrt_name): continue
            is_nrt = fn_src == nrt_name
            for r in csv.DictReader(open(fn)):
                if not keep(src, r, near): continue
                gname = gov(float(r["longitude"]), float(r["latitude"]))
                if gname not in RICE: continue
                tab[season_yr][gname] += 1; total[season_yr] += 1; nrt_count[season_yr] += is_nrt
                month[season_yr][mm] += 1
                if r["daynight"] == "N": night[season_yr] += 1

    out[src] = {y: {"by_gov": dict(tab[y]), "total": total[y], "by_month": dict(month[y]), "night": night[y]} for y in sorted(tab)}
    # Carry through provisional flags from coverage.json
    c = cov.get(src)
    if c and c["year"] in out[src]:
        out[src][c["year"]].update(provisional=True, sp_days=c["sp"], nrt_days=c["nrt"],
                                   missing_days=len(c["missing"]), nrt_detections=nrt_count[c["year"]])

    all_mm = ["09", "10", "11", "12", "01", "02"]
    print(f"\n== {src}: vegetation fires, Sep–Feb, six rice governorates")
    header = "year  total  " + "  ".join(all_mm)
    print(header)
    for y in sorted(tab):
        m = month[y]
        vals = "  ".join(f"{m.get(mm, 0):5d}" for mm in all_mm)
        prov = " PROVISIONAL" if out[src][y].get("provisional") else ""
        print(y, f"{total[y]:6d}  {vals}{prov}")

json.dump(out, open("results_full.json", "w"), indent=1)
print("\nWrote results_full.json")
