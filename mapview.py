"""PNG of the burn rule over a test tile: burned = red, background = NIR of the season's last clear view."""
import json, sys, urllib.request
from cdse import token
from burnrule import RULE, SETUP
west, south, east, north, year = 31.10, 31.40, 31.30, 31.55, int(sys.argv[1]) if len(sys.argv) > 1 else 2023
ev = "//VERSION=3\n" + SETUP % '[{id:"default",bands:3}]' + RULE + """
function evaluatePixel(samples, scenes){var b=burnInfo(samples,scenes); var g=0;
  for(var i=0;i<samples.length;i++){if(samples[i].dataMask==1&&CLEAR.indexOf(samples[i].SCL)>=0){g=samples[i].B08*2.5;break;}}
  return b.burned?[1,0.1,0.1]:[g,g,g];}
function preProcessScenes(c){c.scenes.orbits.sort(function(a,b){return Date.parse(b.dateFrom)-Date.parse(a.dateFrom)});return c;}"""
body = {"input": {"bounds": {"bbox": [west, south, east, north], "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"}},
                  "data": [{"type": "sentinel-2-l2a", "dataFilter": {"timeRange": {"from": f"{year}-08-20T00:00:00Z", "to": f"{year}-11-30T23:59:59Z"}, "maxCloudCoverage": 60}}]},
        "output": {"width": 1000, "height": 850, "responses": [{"identifier": "default", "format": {"type": "image/png"}}]}, "evalscript": ev}
req = urllib.request.Request("https://sh.dataspace.copernicus.eu/api/v1/process", data=json.dumps(body).encode(),
    headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json", "Accept": "image/png"})
try:
    r = urllib.request.urlopen(req, timeout=600)
except urllib.error.HTTPError as e: raise SystemExit(e.read().decode()[:800])
open(f"tile_{year}.png", "wb").write(r.read()); print("PU spent:", r.headers.get("x-processingunits-spent"))
