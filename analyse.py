"""Autumn (1 Sep - 30 Nov) fire detections in the Nile Delta rice governorates, from NASA FIRMS.
Keeps vegetation fires only (type 0), drops low-confidence detections, assigns each to a governorate."""
import csv, glob, json, collections, sys, os
sys.stdout.reconfigure(encoding="utf-8")
RICE = ["Kafr el-Sheikh Governorate", "Dakahlia Governorate", "Al Sharqia Governorate",
        "Beheira Governorate", "Gharbiyya Governorate", "Damietta Governorate"]
g = json.load(open("raw/egy_adm1.geojson", encoding="utf-8"))
polys = []
for f in g["features"]:
    geom = f["geometry"]; rings = geom["coordinates"] if geom["type"] == "Polygon" else [r for p in geom["coordinates"] for r in p]
    if geom["type"] == "MultiPolygon":
        parts = [p for p in geom["coordinates"]]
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
# Near-real-time (NRT) files have no "type" column, so vegetation fires cannot be picked out directly. Proxy: drop NRT
# detections within one grid step of a place FIRMS flagged as a static or other non-vegetation source (type 1-3) in
# the SP years since 2018. Checked on SP 2024 and 2025 (whole box): the proxy count was within -4% to +9% of the type-0 count.
NRT = {"VIIRS_SNPP_SP": "VIIRS_SNPP_NRT", "MODIS_SP": "MODIS_NRT"}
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
    if r.get("type"):  # standard processing: FIRMS says what kind of heat source it is
        if r["type"] != "0": return False
    elif near(float(r["latitude"]), float(r["longitude"])): return False  # no or empty type: proxy
    c = r["confidence"]
    return c in ("n", "h") if src.startswith("VIIRS") else int(c) >= 30
out = {}
for src in ["VIIRS_SNPP_SP", "MODIS_SP"]:
    tab = collections.defaultdict(lambda: collections.Counter())
    month = collections.defaultdict(collections.Counter); night = collections.Counter(); total = collections.Counter()
    nrt = collections.Counter(); near = static_places(src)
    files = sorted(glob.glob(f"raw/{src}_*.csv")) + sorted(glob.glob(f"raw/provisional/{src}_*.csv")) + sorted(glob.glob(f"raw/provisional/{NRT[src]}_*.csv"))
    for fn in files:
        y = int(fn.rsplit("_", 1)[1][:4]); is_nrt = "_NRT_" in fn
        for r in csv.DictReader(open(fn)):
            if not keep(src, r, near): continue
            gname = gov(float(r["longitude"]), float(r["latitude"]))
            if gname not in RICE: continue
            tab[y][gname] += 1; total[y] += 1; nrt[y] += is_nrt
            month[y][r["acq_date"][5:7]] += 1
            if r["daynight"] == "N": night[y] += 1
    out[src] = {y: {"by_gov": dict(tab[y]), "total": total[y], "by_month": dict(month[y]), "night": night[y]} for y in sorted(tab)}
    c = cov.get(src)
    if c and c["year"] in out[src]:
        out[src][c["year"]].update(provisional=True, sp_days=c["sp"], nrt_days=c["nrt"], missing_days=len(c["missing"]), nrt_detections=nrt[c["year"]])
    print(f"\n== {src}: vegetation fires, 1 Sep-30 Nov, six rice governorates")
    print("year  total  " + "  ".join(n.split()[0][:8] for n in RICE) + "  Sep/Oct/Nov  night%")
    for y in sorted(tab):
        m = month[y]
        print(y, f"{total[y]:6d} ", "  ".join(f"{tab[y][n]:8d}" for n in RICE), f"  {m['09']}/{m['10']}/{m['11']}", f"  {100*night[y]/max(total[y],1):4.0f}",
              *(["  PROVISIONAL"] if out[src][y].get("provisional") else []))
    if c and c["year"] in out[src]:
        d = out[src][c["year"]]
        print(f"   {c['year']} is provisional: SP {c['sp']}, NRT {c['nrt']} ({d['nrt_detections']} of the kept detections), "
              f"{len(c['missing'])} season days in neither feed" + (f" ({c['missing'][0]} to {c['missing'][-1]})" if c["missing"] else "") + ".")
        y0 = c["year"]; so = lambda y: month[y]["09"] + month[y]["10"]
        print(f"   Sep+Oct only: {y0} {so(y0)}; " + "  ".join(f"{y}:{so(y)}" for y in sorted(tab) if y0 - 8 <= y < y0))
json.dump(out, open("results.json", "w"), indent=1)

# Normalise by national paddy rice production (FAOSTAT via Our World in Data).
prod = {int(r["Year"]): float(r["Rice - Production (tonnes)"]) for r in csv.DictReader(open("raw/owid_rice-production.csv")) if r["Entity"] == "Egypt"}
print("\n== Fires per 1,000 t of paddy rice (national production)")
for src in out:
    rows = [(y, d["total"], prod.get(y)) for y, d in out[src].items()]
    print(src, "  ".join(f"{y}:{t/(p/1000):.3f}" for y, t, p in rows if p))
    pre = [t/(p/1000) for y, t, p in rows if p and 2012 <= y <= 2017]
    post = [t/(p/1000) for y, t, p in rows if p and 2018 <= y <= 2024]
    if pre and post:
        a, b = sum(pre)/len(pre), sum(post)/len(post)
        print(f"   mean 2012-17 {a:.3f}  mean 2018-24 {b:.3f}  change {100*(b-a)/a:+.0f}%")
