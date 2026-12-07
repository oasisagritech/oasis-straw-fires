# Autumn crop-residue fires in the Nile Delta rice governorates, 2001-2025

Counts NASA FIRMS active-fire detections from 1 September to 30 November each year in six rice
governorates (Kafr El Sheikh, Dakahlia, Sharqia, Beheira, Gharbia, Damietta), as an index of rice-straw burning.

- `fetch.py` downloads VIIRS S-NPP (375 m, 2012-2025) and MODIS (1 km, 2001-2025) standard-processing
  detections for the box 29.9-32.4 E, 30.3-31.65 N. Needs a free FIRMS map key in `.env` (`FIRMS_MAP_KEY=...`, not committed).
- `analyse.py` keeps vegetation fires (type 0), drops low-confidence detections (VIIRS "l", MODIS < 30),
  assigns each to a governorate (geoBoundaries ADM1, simplified), and normalises by national paddy production
  (FAOSTAT via Our World in Data). Output: `results.txt`, `results.json`.

Limits: detection counts are an index, not tonnes. Satellites pass about twice a day per sensor, so short or
small fires are missed, and a shift to night burning changes what is seen. Detections also include other
crop residues and some non-agricultural fires. Converting to tonnes needs field-level burned-area mapping
(Sentinel-2) checked against field visits.

Data: NASA FIRMS (https://firms.modaps.eosdis.nasa.gov), geoBoundaries (https://www.geoboundaries.org),
FAOSTAT via Our World in Data (https://ourworldindata.org/grapher/rice-production).

## Sentinel-2 burned-field test (December 2026)

`burnrule.py`, `burnmap.py`, `mapview.py`, `probe.py` test a per-pixel burn rule on Sentinel-2 L2A through the
Copernicus Data Space Sentinel Hub APIs (OAuth client in `.env`: `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET`).
Test tile: 31.10-31.30 E, 31.40-31.55 N (Kafr El Sheikh), 20 Aug - 30 Nov, about 20 m pixels.

Rule (current): field green earlier (NBR >= 0.35); then within 12 days NBR falls >= 0.15 to <= -0.05 with
NIR <= 0.14, and the next clear view (<= 15 days) still has NBR <= 0 and NIR <= 0.16.

| Year | VIIRS fires in tile | Share of tile flagged | Flag density at fires vs random | Fires with a flag dated within 12 days |
| --- | --- | --- | --- | --- |
| 2023 | 27 | 4.7% | 2.1x | 81% |
| 2019 | 12 | 3.8% | 1.6x | 83% |
| 2025 | 6 | 2.4% | 2.2x | 67% |

The looser first rule (NIR <= 0.18 / 0.20) flagged 7.0%, 6.0% and 4.7% and barely followed the VIIRS trend.
Reading: the rule finds burned fields (flags cluster at VIIRS fires, with matching dates) but also flags other
dark post-harvest fields, most likely freshly ploughed clay. It is not accurate enough to give tonnes without
labelled fields. Next step: label burned and unburned fields (field visits in the 2027 harvest, or 3 m
PlanetScope images through Planet's research programme) and fit the thresholds to those labels.
About 1,500 processing units used.
