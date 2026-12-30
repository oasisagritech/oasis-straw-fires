"""Full year (Sep–Aug) fire detections in the Nile Delta rice governorates, wide bounding box.

Loads raw/wide/ files produced by fetch_wide.py. Applies the same vegetation-fire filters
as analyse_full.py. A season runs Sep Y through Aug Y+1.

Checks (all must pass before the report is written):
  1. Limited to old box (29.9,30.3,32.4,31.65), Sep-Feb counts equal results_full.json
     for every standard-processing season.
  2. Per-gov and per-month counts add up to each season total.
  3. No month silently empty: lists every month with no file or no data.

Writes results_wide.json, results_wide.txt, and REPORT-wide.md.
"""
import csv, glob, json, collections, sys, os, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")

RICE = ["Kafr el-Sheikh Governorate", "Dakahlia Governorate", "Al Sharqia Governorate",
        "Beheira Governorate", "Gharbiyya Governorate", "Damietta Governorate"]

SEASON_MONTHS = ["09", "10", "11", "12", "01", "02", "03", "04", "05", "06", "07", "08"]
MONTH_LABELS = ["Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"]
SEPFEB = {"09", "10", "11", "12", "01", "02"}
OLD_W, OLD_S, OLD_E, OLD_N = 29.9, 30.3, 32.4, 31.65
FIRST = {"VIIRS_SNPP_SP": 2012, "MODIS_SP": 2001}

g = json.load(open("raw/egy_adm1.geojson", encoding="utf-8"))
polys = []
for f in g["features"]:
    geom = f["geometry"]
    parts = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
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


def static_places(src):
    tol, s = TOL[src], set()
    for fn in glob.glob(f"raw/{src}_*.csv"):
        if int(fn.rsplit("_", 1)[1][:4]) < 2018: continue
        for r in csv.DictReader(open(fn)):
            if r["type"] in ("1", "2", "3"):
                s.add((round(float(r["latitude"]) / tol), round(float(r["longitude"]) / tol)))
    return lambda la, lo: any(
        (round(la / tol) + i, round(lo / tol) + j) in s for i in (-1, 0, 1) for j in (-1, 0, 1))


def keep(src, r, near=None):
    if r.get("type"):
        if r["type"] != "0": return False
    elif near(float(r["latitude"]), float(r["longitude"])): return False
    c = r["confidence"]
    return c in ("n", "h") if src.startswith("VIIRS") else int(c) >= 30


def parse_wide_filename(fn):
    base = os.path.basename(fn)[:-4]
    mm = base.rsplit("_", 1)[1]
    front = base.rsplit("_", 1)[0]
    season_year = int(front.rsplit("season", 1)[1])
    src_name = front.rsplit("_season", 1)[0]
    return src_name, season_year, mm


def half_date(dates):
    if not dates: return None
    s = sorted(dates)
    return s[(len(s) - 1) // 2]


def month_start(mm, season_year):
    cal_year = season_year if mm in ("09", "10", "11", "12") else season_year + 1
    return dt.date(cal_year, int(mm), 1)


files_seen = collections.defaultdict(lambda: collections.defaultdict(set))
latest = {}
out = {}
lines = []

for src in ["VIIRS_SNPP_SP", "MODIS_SP"]:
    tab = collections.defaultdict(lambda: collections.Counter())
    month = collections.defaultdict(collections.Counter)
    night = collections.Counter()
    total = collections.Counter()
    nrt_flag = collections.defaultdict(bool)
    old_box_sf = collections.Counter()
    dates_list = collections.defaultdict(list)
    near = static_places(src)
    nrt_name = NRT_MAP[src]

    for fn in sorted(glob.glob("raw/wide/*_season*_*.csv")):
        fn_src, season_yr, mm = parse_wide_filename(fn)
        if fn_src not in (src, nrt_name): continue
        is_nrt = fn_src == nrt_name
        files_seen[src][season_yr].add(mm)
        for r in csv.DictReader(open(fn)):
            latest[src] = max(latest.get(src, ""), r["acq_date"])
            if not keep(src, r, near): continue
            lon, lat = float(r["longitude"]), float(r["latitude"])
            gname = gov(lon, lat)
            if gname not in RICE: continue
            tab[season_yr][gname] += 1
            total[season_yr] += 1
            month[season_yr][mm] += 1
            if r["daynight"] == "N": night[season_yr] += 1
            if is_nrt: nrt_flag[season_yr] = True
            dates_list[season_yr].append(r["acq_date"])
            if mm in SEPFEB and OLD_W <= lon <= OLD_E and OLD_S <= lat <= OLD_N:
                old_box_sf[season_yr] += 1

    out[src] = {}
    for y in sorted(tab):
        entry = {
            "by_gov": dict(tab[y]),
            "total": total[y],
            "by_month": dict(month[y]),
            "night": night[y],
            "old_box_sepfeb": old_box_sf[y],
            "half_date": half_date(dates_list[y]),
        }
        if nrt_flag.get(y): entry["provisional"] = True
        out[src][y] = entry

    lines.append(f"\n== {src}: vegetation fires, Sep–Aug (wide box)")
    lines.append("season  total  " + "  ".join(SEASON_MONTHS))
    for y in sorted(tab):
        m = month[y]
        vals = "  ".join(f"{m.get(mm, 0):5d}" for mm in SEASON_MONTHS)
        prov = " PROVISIONAL" if nrt_flag.get(y) else ""
        lines.append(f"{y}  {total[y]:6d}  {vals}{prov}")

json.dump(out, open("results_wide.json", "w"), indent=1)

# ---------------------------------------------------------------------------
# Check 1: old-box Sep-Feb == results_full.json for SP seasons
# ---------------------------------------------------------------------------
errors = []
if os.path.exists("results_full.json"):
    full = json.load(open("results_full.json"))
    for src in ["VIIRS_SNPP_SP", "MODIS_SP"]:
        for y_str, d in full.get(src, {}).items():
            if d.get("provisional"): continue
            y = int(y_str)
            if y not in out.get(src, {}):
                errors.append(f"  {src} season {y}: in results_full.json (SP) but absent from wide data")
                continue
            expected = sum(d["by_month"].get(mm, 0) for mm in SEPFEB)
            got = out[src][y]["old_box_sepfeb"]
            if expected != got:
                errors.append(
                    f"  {src} season {y}: results_full={expected}, old-box-wide={got} (diff={got - expected:+d})")
    if errors:
        print("CHECK 1 FAILED: old-box Sep-Feb counts differ from results_full.json:")
        for e in errors: print(e)
        sys.exit(1)
    lines.append("\nCheck 1 PASSED: old-box Sep-Feb counts match results_full.json for all SP seasons.")
else:
    lines.append("\nCheck 1 SKIPPED: results_full.json not found.")

# ---------------------------------------------------------------------------
# Check 2: per-gov and per-month sums equal season total
# ---------------------------------------------------------------------------
mismatch2 = []
for src in ["VIIRS_SNPP_SP", "MODIS_SP"]:
    for y, d in out.get(src, {}).items():
        gs = sum(d["by_gov"].values())
        ms = sum(d["by_month"].values())
        if gs != d["total"] or ms != d["total"]:
            mismatch2.append(f"  {src} {y}: total={d['total']} gov_sum={gs} mon_sum={ms}")
if mismatch2:
    print("CHECK 2 FAILED:")
    for m in mismatch2: print(m)
    sys.exit(1)
lines.append("Check 2 PASSED: per-gov and per-month counts add up to season totals.")

# ---------------------------------------------------------------------------
# Check 3: list every month with no file or no data
# ---------------------------------------------------------------------------
today = dt.date.today()
last_season = today.year if today >= dt.date(today.year, 9, 1) else today.year - 1

empty_months = []
for src, y0 in FIRST.items():
    for y in range(y0, last_season + 1):
        for mm in SEASON_MONTHS:
            if month_start(mm, y) > today: continue
            has_file = mm in files_seen[src][y]
            has_data = out.get(src, {}).get(y, {}).get("by_month", {}).get(mm, 0) > 0
            if not has_file:
                empty_months.append(f"  {src} season{y} {mm}: no file in raw/wide/")
            elif not has_data:
                empty_months.append(f"  {src} season{y} {mm}: file present, 0 detections after filters")

lines.append(f"\nCheck 3: months with no file or no data ({len(empty_months)} total):")
for e in empty_months: lines.append(e)
if not empty_months: lines.append("  None.")

for line in lines: print(line)
open("results_wide.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\nWrote results_wide.json, results_wide.txt")

# ---------------------------------------------------------------------------
# REPORT-wide.md
# ---------------------------------------------------------------------------
rep = []
rep.append("# Wide-Box Year-Round Fire Detections — Nile Delta Rice Governorates")
rep.append("")
rep.append(f"Generated {today.isoformat()}. Source: NASA FIRMS VIIRS SNPP SP and MODIS SP/NRT.")
rep.append("Bounding box: 29.5669,29.8703,32.2755,31.6515 (W,S,E,N) — six-governorate extent + 0.05°.")
rep.append("A season runs September Y through August Y+1.")
rep.append("Old box: 29.9,30.3,32.4,31.65 (the box used in the previously published counts).")
rep.append("")
rep.append("**Old-box total**: detections within the old download box, September–February only.")
rep.append("**Wide-box total**: all detections within the new box, all twelve months.")
rep.append("**Half-date**: the date by which half the season's detections had occurred.")
rep.append("Detections are point observations, not area burned or tonnes of straw.")
rep.append("March–August fires are not restricted to rice straw; wheat is harvested in April–May.")
rep.append("")

for src in ["VIIRS_SNPP_SP", "MODIS_SP"]:
    if src not in out: continue
    rep.append(f"## {src}")
    rep.append("")
    hdr = "| Season | Old-box Sep–Feb | Wide total | " + " | ".join(MONTH_LABELS) + " | Half-date |"
    sep = "|--------|-----------------|------------|" + "|".join(["------"] * 12) + "|-----------|"
    rep.append(hdr)
    rep.append(sep)
    for y in sorted(out[src]):
        d = out[src][y]
        m = d["by_month"]
        flag = " \\*" if d.get("provisional") else ""
        old = d["old_box_sepfeb"]
        wide = d["total"]
        months_str = " | ".join("–" if month_start(mm, y).isoformat() > latest[src] else str(m.get(mm, 0)) for mm in SEASON_MONTHS)
        hd = "–" if d.get("provisional") else d["half_date"] or "—"
        rep.append(f"| {y}{flag} | {old} | {wide} | {months_str} | {hd} |")
    rep.append("")
    rep.append("\\* Incomplete season (provisional data).")
    rep.append("")

# Summary observations (at most 10 lines)
rep.append("## Notes")
rep.append("")
rep.append(f"- In the current season “–” means no data yet, not zero fires. Latest detection date: VIIRS {latest['VIIRS_SNPP_SP']}, MODIS {latest['MODIS_SP']}.")

# Compute statistics for observations
viirs = out.get("VIIRS_SNPP_SP", {})
modis = out.get("MODIS_SP", {})

# 1. How much does the wider box add in Sep-Feb (vs old box)?
def box_gain_sepfeb(src_data):
    rows = [(y, d["old_box_sepfeb"], sum(d["by_month"].get(mm, 0) for mm in SEPFEB))
            for y, d in src_data.items() if not d.get("provisional")]
    gains = [wide - old for _, old, wide in rows if old > 0]
    return gains

vg = box_gain_sepfeb(viirs)
mg = box_gain_sepfeb(modis)

# 2. How much do Mar-Aug add to the season total?
def maraug_fraction(src_data):
    rows = [(y, d["total"], sum(d["by_month"].get(mm, 0) for mm in SEASON_MONTHS if mm not in SEPFEB))
            for y, d in src_data.items() if not d.get("provisional") and d["total"] > 0]
    fracs = [spring / total for _, total, spring in rows if total > 0]
    return fracs, rows

vf, vrows = maraug_fraction(viirs)
mf, mrows = maraug_fraction(modis)

obs = []

if vg:
    avg_vg = sum(vg) / len(vg)
    obs.append(f"The wider bounding box adds an average of {avg_vg:.0f} VIIRS detections per season "
               f"in September–February ({'+' if avg_vg >= 0 else ''}{avg_vg / (sum(d['old_box_sepfeb'] for d in viirs.values() if not d.get('provisional') and d['old_box_sepfeb']) / max(1, sum(1 for d in viirs.values() if not d.get('provisional') and d['old_box_sepfeb'])))*100:.1f}% on average).")

if mg:
    avg_mg = sum(mg) / len(mg)
    obs.append(f"For MODIS the wider box adds an average of {avg_mg:.1f} additional detections "
               f"per season in September–February.")

if vf:
    avg_vf = sum(vf) / len(vf) * 100
    obs.append(f"March–August accounts for an average of {avg_vf:.0f}% of the annual VIIRS detection "
               f"count across completed seasons.")

if mf:
    avg_mf = sum(mf) / len(mf) * 100
    obs.append(f"For MODIS, March–August accounts for an average of {avg_mf:.0f}% of the annual count.")

# High-spring seasons (top 3 by Mar-Aug fraction for VIIRS)
if vrows:
    top3 = sorted(vrows, key=lambda x: x[2], reverse=True)[:3]
    if top3[0][2] > 0:
        top_str = ", ".join(f"{y} ({n})" for y, _, n in top3)
        obs.append(f"The three VIIRS seasons with the most March–August detections: {top_str}.")

# Note that 2026 is current/incomplete
obs.append(f"Season 2026 (September 2026 – August 2027) is the current season and is incomplete.")

# Check if any season has Mar-Aug > Sep-Feb
viirs_sp_dominated = [(y, d) for y, d in viirs.items()
                      if not d.get("provisional") and
                      sum(d["by_month"].get(mm, 0) for mm in SEASON_MONTHS if mm not in SEPFEB) >
                      sum(d["by_month"].get(mm, 0) for mm in SEPFEB)]
if viirs_sp_dominated:
    yrs = ", ".join(str(y) for y, _ in viirs_sp_dominated[:5])
    obs.append(f"In {len(viirs_sp_dominated)} VIIRS season(s) ({yrs}), "
               f"March–August detections exceeded September–February detections.")

for o in obs[:10]:
    rep.append(f"- {o}")

rep.append("")

open("REPORT-wide.md", "w", encoding="utf-8").write("\n".join(rep) + "\n")
print("Wrote REPORT-wide.md")
