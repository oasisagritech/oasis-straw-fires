"""Autumn (1 Sep - 30 Nov) fire detections in the Nile Delta rice governorates, from NASA FIRMS.
Keeps vegetation fires only (type 0), drops low-confidence detections, assigns each to a governorate."""
import csv, glob, json, collections, sys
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
def keep(src, r):
    if r.get("type", "0") not in ("0", ""): return False
    c = r["confidence"]
    return c in ("n", "h") if src.startswith("VIIRS") else int(c) >= 30
out = {}
for src in ["VIIRS_SNPP_SP", "MODIS_SP"]:
    tab = collections.defaultdict(lambda: collections.Counter())
    month = collections.defaultdict(collections.Counter); night = collections.Counter(); total = collections.Counter()
    for fn in sorted(glob.glob(f"raw/{src}_*.csv")):
        y = int(fn.rsplit("_", 1)[1][:4])
        for r in csv.DictReader(open(fn)):
            if not keep(src, r): continue
            gname = gov(float(r["longitude"]), float(r["latitude"]))
            if gname not in RICE: continue
            tab[y][gname] += 1; total[y] += 1
            month[y][r["acq_date"][5:7]] += 1
            if r["daynight"] == "N": night[y] += 1
    out[src] = {y: {"by_gov": dict(tab[y]), "total": total[y], "by_month": dict(month[y]), "night": night[y]} for y in sorted(tab)}
    print(f"\n== {src}: vegetation fires, 1 Sep-30 Nov, six rice governorates")
    print("year  total  " + "  ".join(n.split()[0][:8] for n in RICE) + "  Sep/Oct/Nov  night%")
    for y in sorted(tab):
        m = month[y]
        print(y, f"{total[y]:6d} ", "  ".join(f"{tab[y][n]:8d}" for n in RICE), f"  {m['09']}/{m['10']}/{m['11']}", f"  {100*night[y]/max(total[y],1):4.0f}")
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
