"""Download FIRMS fire detections for all 12 months of each burning season, wide bounding box.

Season Y covers Sep Y through Aug Y+1. Files saved as raw/wide/{src}_season{Y}_{mm}.csv.
Skips files that already exist. Key is read from FIRMS_MAP_KEY env var only.
"""
import os, sys, time, json, calendar, datetime as dt, urllib.request

KEY = os.environ.get("FIRMS_MAP_KEY")
if not KEY:
    sys.exit("FIRMS_MAP_KEY environment variable is not set")

# Six-governorate bounding box + 0.05 deg: W,S,E,N
# Raw gov bounds: W=29.6169 S=29.9203 E=32.2255 N=31.6015
BBOX = "29.5669,29.8703,32.2755,31.6515"

FIRST = {"VIIRS_SNPP_SP": 2012, "MODIS_SP": 2001}
NRT = {"VIIRS_SNPP_SP": "VIIRS_SNPP_NRT", "MODIS_SP": "MODIS_NRT"}
# Sep-Nov are in calendar year = season year; Dec is too; Jan-Aug are in season year + 1
ALL_MONTHS = ["09", "10", "11", "12", "01", "02", "03", "04", "05", "06", "07", "08"]


def url(path):
    for i in range(4):
        try:
            return urllib.request.urlopen(
                urllib.request.Request(
                    f"https://firms.modaps.eosdis.nasa.gov/api/{path}",
                    headers={"User-Agent": "fire-study/1.0"}),
                timeout=120).read().decode()
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")[:200]
            print(f"HTTP {e.code} (attempt {i+1}/4): {body}", flush=True)
            time.sleep(15 * (i + 1)); err = e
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
    cal_year = season_year if mm in ("09", "10", "11", "12") else season_year + 1
    m = int(mm)
    last = calendar.monthrange(cal_year, m)[1]
    return dt.date(cal_year, m, 1), dt.date(cal_year, m, last)


os.makedirs("raw/wide", exist_ok=True)

avail = {}
for line in url(f"data_availability/csv/{KEY}/ALL").strip().splitlines()[1:]:
    k, lo, hi = line.split(",")
    avail[k] = (dt.date.fromisoformat(lo), dt.date.fromisoformat(hi))

today = dt.date.today()
last_season = today.year if today >= dt.date(today.year, 9, 1) else today.year - 1

print(f"Wide bbox: {BBOX}", flush=True)
print(f"Processing seasons {min(FIRST.values())} through {last_season}", flush=True)

for src, y0 in FIRST.items():
    for y in range(y0, last_season + 1):
        for mm in ALL_MONTHS:
            out = f"raw/wide/{src}_season{y}_{mm}.csv"
            nrt_out = f"raw/wide/{NRT[src]}_season{y}_{mm}.csv"
            start, end = month_range(mm, y)
            if start > today:
                continue

            if avail[src][1] >= end:
                if not os.path.exists(out):
                    hdr, rows = span(src, start, end)
                    write(out, hdr, rows)
                    print(src, f"season{y}", mm, len(rows), flush=True)
                continue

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
