"""Download FIRMS fire detections over the Nile Delta, 1 Sep - 30 Nov each year.

Complete seasons use standard processing (SP) and are cached in raw/. A season that SP does not yet cover in full
(the latest one) is provisional: SP up to SP's last day, near-real-time (NRT) after it, written to raw/provisional/
with coverage.json saying which days came from which feed and which days neither feed has. Provisional files are
refetched on every run, so the season switches to SP once FIRMS publishes it.
"""
import os, sys, time, json, datetime as dt, urllib.request
KEY = open(".env").read().split("FIRMS_MAP_KEY=")[1].split()[0]
BBOX = "29.9,30.3,32.4,31.65"  # west,south,east,north: Nile Delta rice governorates
FIRST = {"VIIRS_SNPP_SP": 2012, "MODIS_SP": 2001}
NRT = {"VIIRS_SNPP_SP": "VIIRS_SNPP_NRT", "MODIS_SP": "MODIS_NRT"}
def url(path):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(f"https://firms.modaps.eosdis.nasa.gov/api/{path}", headers={"User-Agent": "fire-study/1.0"}), timeout=120).read().decode()
        except Exception as e:
            time.sleep(5 * (i + 1)); err = e
    raise err
def span(src, d, end):
    """Rows for src from date d to end inclusive, in 5-day requests."""
    rows, hdr = [], None
    while d <= end:
        n = min(5, (end - d).days + 1)
        txt = url(f"area/csv/{KEY}/{src}/{BBOX}/{n}/{d.isoformat()}").strip().splitlines()
        if not txt or not txt[0].startswith("latitude"):
            sys.exit(f"bad response {src} {d}: {txt[:1]}")
        hdr = txt[0]; rows += txt[1:]; d += dt.timedelta(days=n)
    return hdr, rows
def write(out, hdr, rows):
    open(out, "w").write("\n".join([hdr] + rows) + "\n")
def season(src, year):
    out = f"raw/{src}_{year}.csv"
    if os.path.exists(out): return
    hdr, rows = span(src, dt.date(year, 9, 1), dt.date(year, 11, 30))
    write(out, hdr, rows); print(src, year, len(rows), flush=True)
def provisional(src, year, avail, cov):
    a, b = dt.date(year, 9, 1), dt.date(year, 11, 30)
    sp_end = min(b, avail[src][1]); c = {"sp": None, "nrt": None, "missing": []}
    if sp_end >= a:
        hdr, rows = span(src, a, sp_end); write(f"raw/provisional/{src}_{year}.csv", hdr, rows)
        c["sp"] = [a.isoformat(), sp_end.isoformat()]; print(src, year, "SP", len(rows), flush=True)
    n0, n1 = max(sp_end + dt.timedelta(days=1), a, avail[NRT[src]][0]), min(b, avail[NRT[src]][1])
    if n1 >= n0:
        hdr, rows = span(NRT[src], n0, n1); write(f"raw/provisional/{NRT[src]}_{year}.csv", hdr, rows)
        c["nrt"] = [n0.isoformat(), n1.isoformat()]; print(NRT[src], year, "NRT", len(rows), flush=True)
    covered = lambda d: (c["sp"] and d <= sp_end) or (c["nrt"] and n0 <= d <= n1)
    d = a
    while d <= b:
        if not covered(d): c["missing"].append(d.isoformat())
        d += dt.timedelta(days=1)
    cov[src] = {**c, "year": year, "checked": dt.date.today().isoformat()}
os.makedirs("raw/provisional", exist_ok=True)
avail = {}
for line in url(f"data_availability/csv/{KEY}/ALL").strip().splitlines()[1:]:
    k, lo, hi = line.split(",")
    avail[k] = (dt.date.fromisoformat(lo), dt.date.fromisoformat(hi))
today = dt.date.today(); last = today.year if today >= dt.date(today.year, 9, 1) else today.year - 1
for f in os.listdir("raw/provisional"): os.remove(f"raw/provisional/{f}")
cov = {}
for src, y0 in FIRST.items():
    for y in range(y0, last + 1):
        if avail[src][1] >= dt.date(y, 11, 30): season(src, y)
        else: provisional(src, y, avail, cov)
json.dump(cov, open("raw/provisional/coverage.json", "w"), indent=1)
print(json.dumps(cov, indent=1)[:1500])
