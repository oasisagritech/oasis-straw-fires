"""Sentinel-2 L2A time series around VIIRS fire points, to calibrate a burn rule."""
import csv, sys, random
from cdse import post
sys.stdout.reconfigure(encoding="utf-8")
EVAL = """//VERSION=3
function setup(){return {input:[{bands:["B04","B08","B12","SCL","dataMask"]}],output:[{id:"d",bands:4,sampleType:"FLOAT32"},{id:"dataMask",bands:1}]};}
function evaluatePixel(s){var ok=s.dataMask==1&&[2,4,5,6,7].indexOf(s.SCL)>=0;var nbr=(s.B08-s.B12)/(s.B08+s.B12);return {d:[s.B04,s.B08,s.B12,nbr],dataMask:[ok?1:0]};}"""
def series(lat, lon, start, end, half=0.0006):
    body = {"input": {"bounds": {"bbox": [lon-half, lat-half, lon+half, lat+half], "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"}},
                      "data": [{"type": "sentinel-2-l2a", "dataFilter": {"maxCloudCoverage": 60}}]},
            "aggregation": {"timeRange": {"from": start + "T00:00:00Z", "to": end + "T23:59:59Z"}, "aggregationInterval": {"of": "P1D"},
                            "evalscript": EVAL, "resx": 0.0001, "resy": 0.0001}}
    out = []
    for it in post("/api/v1/statistics", body)["data"]:
        b = it["outputs"]["d"]["bands"]; st = [b[f"B{i}"]["stats"] for i in range(4)]
        if st[0].get("sampleCount", 0) - st[0].get("noDataCount", 0) <= 0: continue
        out.append((it["interval"]["from"][:10], *[round(s["mean"], 3) for s in st]))
    return out
if __name__ == "__main__":
    rows = [r for r in csv.DictReader(open("raw/VIIRS_SNPP_SP_2023.csv")) if r["type"] == "0" and r["confidence"] != "l"
            and 31.0 < float(r["latitude"]) < 31.55 and 30.4 < float(r["longitude"]) < 31.3]
    random.seed(3)
    for r in random.sample(rows, 6):
        print("\nFIRE", r["latitude"], r["longitude"], r["acq_date"], "frp", r["frp"])
        for t in series(float(r["latitude"]), float(r["longitude"]), "2023-08-15", "2023-11-30"):
            print("  ", t[0], "B04", t[1], "B08", t[2], "B12", t[3], "NBR", t[4], "  <-- fire" if t[0] == r["acq_date"] else "")
