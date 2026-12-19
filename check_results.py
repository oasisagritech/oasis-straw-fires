"""Offline checks for the published results (no network, no FIRMS key): run by CI.

Every governorate named is one of the six rice governorates (a governorate with no detections is left out),
and per-governorate and per-month counts add up to the total.
"""
import json
import sys

GOVS = {"Kafr el-Sheikh Governorate", "Dakahlia Governorate", "Al Sharqia Governorate",
        "Beheira Governorate", "Gharbiyya Governorate", "Damietta Governorate"}
data = json.load(open("results.json", encoding="utf-8"))
errors = []
for sensor, seasons in data.items():
    for year, s in seasons.items():
        if set(s["by_gov"]) - GOVS:
            errors.append(f"{sensor} {year}: unexpected governorates {sorted(set(s['by_gov']) - GOVS)}")
        if sum(s["by_gov"].values()) != s["total"]:
            errors.append(f"{sensor} {year}: governorates add up to {sum(s['by_gov'].values())}, total is {s['total']}")
        if isinstance(s.get("by_month"), dict) and sum(s["by_month"].values()) != s["total"]:
            errors.append(f"{sensor} {year}: months add up to {sum(s['by_month'].values())}, total is {s['total']}")
print("\n".join(errors) or f"results.json OK: {sum(len(v) for v in data.values())} sensor-seasons")
sys.exit(1 if errors else 0)
