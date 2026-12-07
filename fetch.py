"""Download FIRMS fire detections over the Nile Delta, 1 Sep - 30 Nov each year."""
import os, sys, time, datetime as dt, urllib.request
KEY = open(".env").read().split("FIRMS_MAP_KEY=")[1].split()[0]
BBOX = "29.9,30.3,32.4,31.65"  # west,south,east,north: Nile Delta rice governorates
def get(src, start, days):
    u = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{KEY}/{src}/{BBOX}/{days}/{start}"
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "fire-study/1.0"}), timeout=120).read().decode()
        except Exception as e:
            time.sleep(5 * (i + 1)); err = e
    raise err
def season(src, year):
    out = f"raw/{src}_{year}.csv"
    if os.path.exists(out): return
    d, end, rows, hdr = dt.date(year, 9, 1), dt.date(year, 11, 30), [], None
    while d <= end:
        n = min(5, (end - d).days + 1)
        txt = get(src, d.isoformat(), n).strip().splitlines()
        if not txt or not txt[0].startswith("latitude"):
            sys.exit(f"bad response {src} {d}: {txt[:1]}")
        hdr = txt[0]; rows += txt[1:]; d += dt.timedelta(days=n)
    open(out, "w").write("\n".join([hdr] + rows) + "\n")
    print(src, year, len(rows), flush=True)
os.makedirs("raw", exist_ok=True)
for y in range(2012, 2026): season("VIIRS_SNPP_SP", y)
for y in range(2001, 2026): season("MODIS_SP", y)
