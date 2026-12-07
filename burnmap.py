"""Burn-day raster for a tile (PNG, band 1 = day-of-year minus 200 of the first burn, 0 = none;
band 2 = clear observations), then validation against VIIRS detections in the tile."""
import json, sys, urllib.request, csv, random, datetime as dt
import numpy as np
from PIL import Image
from cdse import token
from burnrule import RULE, SETUP
def fetch(bbox, year, w, h, out):
    ev = "//VERSION=3\n" + SETUP % '[{id:"default",bands:3,sampleType:"UINT8"}]' + RULE.replace("return {burned:1, nobs:obs.length};", "return {burned:1, doy:Math.floor((b.t-Date.UTC(%d,0,1))/864e5)+1, nobs:obs.length};" % year) + """
function evaluatePixel(samples, scenes){var b=burnInfo(samples,scenes); return [b.burned?Math.min(255,b.doy-200):0, Math.min(255,b.nobs), 0];}
function preProcessScenes(c){c.scenes.orbits.sort(function(a,b){return Date.parse(b.dateFrom)-Date.parse(a.dateFrom)});return c;}"""
    body = {"input": {"bounds": {"bbox": bbox, "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"}},
                      "data": [{"type": "sentinel-2-l2a", "dataFilter": {"timeRange": {"from": f"{year}-08-20T00:00:00Z", "to": f"{year}-11-30T23:59:59Z"}, "maxCloudCoverage": 60}}]},
            "output": {"width": w, "height": h, "responses": [{"identifier": "default", "format": {"type": "image/png"}}]}, "evalscript": ev}
    req = urllib.request.Request("https://sh.dataspace.copernicus.eu/api/v1/process", data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json", "Accept": "image/png"})
    try: r = urllib.request.urlopen(req, timeout=900)
    except urllib.error.HTTPError as e: raise SystemExit(e.read().decode()[:800])
    open(out, "wb").write(r.read()); return float(r.headers.get("x-processingunits-spent") or 0)
def validate(png, bbox, year, half=0.00175):
    a = np.array(Image.open(png)); burn, nobs = a[..., 0].astype(int), a[..., 1]
    H, W = burn.shape; west, south, east, north = bbox
    def box(lat, lon):
        c0, c1 = int((lon-half-west)/(east-west)*W), int((lon+half-west)/(east-west)*W)
        r0, r1 = int((north-lat-half)/(north-south)*H), int((north-lat+half)/(north-south)*H)
        return burn[max(r0,0):r1+1, max(c0,0):c1+1]
    fires = [r for r in csv.DictReader(open(f"raw/VIIRS_SNPP_SP_{year}.csv")) if r["type"] == "0" and r["confidence"] != "l"
             and south+half < float(r["latitude"]) < north-half and west+half < float(r["longitude"]) < east-half]
    fb, fm = [], []
    for r in fires:
        b = box(float(r["latitude"]), float(r["longitude"])); fdoy = dt.date.fromisoformat(r["acq_date"]).timetuple().tm_yday
        fb.append((b > 0).mean()); fm.append(((b > 0) & (abs(b + 200 - fdoy) <= 12)).mean())
    random.seed(0); rb = []
    for _ in range(1000):
        lat, lon = random.uniform(south+half, north-half), random.uniform(west+half, east-half); rb.append((box(lat, lon) > 0).mean())
    print(f"tile burned fraction {(burn>0).mean():.3f}; median clear views {np.median(nobs):.0f}")
    print(f"VIIRS fires in tile: {len(fires)}")
    print(f"mean burned fraction in 375 m box: at fires {np.mean(fb):.3f}, at random points {np.mean(rb):.3f}, ratio {np.mean(fb)/max(np.mean(rb),1e-9):.1f}")
    print(f"share of fire boxes with any burn dated within 12 days of the fire: {np.mean([m>0 for m in fm]):.2f}")
    print(f"share of fire boxes with any burned pixel: {np.mean([x>0 for x in fb]):.2f}; random boxes: {np.mean([x>0 for x in rb]):.2f}")
if __name__ == "__main__":
    bbox, year = [31.10, 31.40, 31.30, 31.55], int(sys.argv[1])
    pu = fetch(bbox, year, 1000, 850, f"burn_tile_{year}.png"); print("PU", round(pu))
    validate(f"burn_tile_{year}.png", bbox, year)
