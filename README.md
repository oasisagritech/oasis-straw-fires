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
