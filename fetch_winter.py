"""Download FIRMS fire detections for Dec, Jan, Feb of each burning season.

Season definition: season year Y covers Sep Y through Aug Y+1. The winter months
(Dec of Y, Jan–Feb of Y+1) are stored in raw/winter/ as {src}_season{Y}_{mm}.csv.
Complete months use standard processing (SP). The most recent incomplete season
falls back to near-real-time (NRT) for months SP has not yet published.
"""
import os, sys, time, json, calendar, datetime as dt, urllib.request

KEY = (os.environ.get("FIRMS_MAP_KEY") or
       open(".env").read().split("FIRMS_MAP_KEY=")[1].split()[0])
BBOX = "29.9,30.3,32.4,31.65"
FIRST = {"VIIRS_SNPP_SP": 2012, "MODIS_SP": 2001}
NRT = {"VIIRS_SNPP_SP": "VIIRS_SNPP_NRT", "MODIS_SP": "MODIS_NRT"}
WINTER_MONTHS = ["12", "01", "02"]

def url(path):
    for i in range(4):
        try:
            return urllib.request.urlopen(
                urllib.request.Request(
                    f"https://firms.modaps.eosdis.nasa.gov/api/{path}",
                    headers={"User-Agent": "fire-study/1.0"}),
                timeout=120).read().decode()
        except Exception as e:
            time.sleep(5 * (i + 1)); err = e
    raise err

def span(src, d, end):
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

def month_range(mm, season_year):
    """Return (start_date, end_date) for month mm of a given season year."""
    cal_year = season_year if mm == "12" else season_year + 1
    m = int(mm)
    last = calendar.monthrange(cal_year, m)[1]
    return dt.date(cal_year, m, 1), dt.date(cal_year, m, last)

os.makedirs("raw/winter", exist_ok=True)

# Check what FIRMS has available
avail = {}
for line in url(f"data_availability/csv/{KEY}/ALL").strip().splitlines()[1:]:
    k, lo, hi = line.split(",")
    avail[k] = (dt.date.fromisoformat(lo), dt.date.fromisoformat(hi))

today = dt.date.today()
last_season = today.year if today >= dt.date(today.year, 9, 1) else today.year - 1

for src, y0 in FIRST.items():
    for y in range(y0, last_season + 1):
        for mm in WINTER_MONTHS:
            out = f"raw/winter/{src}_season{y}_{mm}.csv"
            nrt_out = f"raw/winter/{NRT[src]}_season{y}_{mm}.csv"
            start, end = month_range(mm, y)
            if start > today:
                continue  # future month

            # SP covers this month fully
            if avail[src][1] >= end:
                if not os.path.exists(out):
                    hdr, rows = span(src, start, end)
                    write(out, hdr, rows)
                    print(src, f"season{y}", mm, len(rows), flush=True)
                continue

            # SP covers it partially or not at all — use NRT for the uncovered part
            sp_end = min(end, avail[src][1])
            nrt_start = max(start, avail[NRT[src]][0], sp_end + dt.timedelta(days=1))
            nrt_end = min(end, avail[NRT[src]][1])

            if not os.path.exists(out) and sp_end >= start:
                hdr, rows = span(src, start, sp_end)
                write(out, hdr, rows)
                print(src, f"season{y}", mm, "SP", len(rows), flush=True)

            if not os.path.exists(nrt_out) and nrt_end >= nrt_start:
                hdr, rows = span(NRT[src], nrt_start, nrt_end)
                write(nrt_out, hdr, rows)
                print(NRT[src], f"season{y}", mm, "NRT", len(rows), flush=True)
