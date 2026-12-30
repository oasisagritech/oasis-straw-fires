# Autumn crop-residue fires in the Nile Delta rice governorates, 2001-2026

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25340961.svg)](https://doi.org/10.5281/zenodo.25340961)

Counts NASA FIRMS active-fire detections from 1 September to 30 November each year in six rice
governorates (Kafr El Sheikh, Dakahlia, Sharqia, Beheira, Gharbia, Damietta), as an index of rice-straw burning.

- `fetch.py` downloads VIIRS S-NPP (375 m, 2012-2025) and MODIS (1 km, 2001-2025) standard-processing
  detections for the box 29.9-32.4 E, 30.3-31.65 N. Needs a free FIRMS map key in `.env` (`FIRMS_MAP_KEY=...`, not committed).
- The latest season is fetched as **provisional** when FIRMS standard processing does not yet cover all of it:
  SP up to its last day, near-real-time (NRT) after that, in `raw/provisional/` with `coverage.json`. Provisional
  files are refetched on every run, so rerun `fetch.py` and `analyse.py` once SP covers 30 November.
- `analyse.py` keeps vegetation fires (type 0), drops low-confidence detections (VIIRS "l", MODIS < 30),
  assigns each to a governorate (geoBoundaries ADM1, simplified), and normalises by national paddy production
  (FAOSTAT via Our World in Data). Output: `results.txt`, `results.json`.
- `check_results.py` checks `results.json` offline (governorate names, and per-governorate and per-month counts adding up to each total). CI runs it on every push.

## 2026 season: provisional (checked 2026-12-17)

| Sensor | Standard (SP) | Near-real-time (NRT) | Not covered | Vegetation fires, 1 Sep-30 Nov |
| --- | --- | --- | --- | --- |
| VIIRS S-NPP | 1-30 Sep | 1 Oct-2 Nov | 3-30 Nov (FIRMS has no S-NPP data after 2 Nov) | 348 (Sep 110, Oct 231, Nov 7) |
| MODIS | 1 Sep-31 Oct | 1-30 Nov | none | 49 (Sep 15, Oct 29, Nov 5) |

NRT files carry no fire-type column, so vegetation fires are approximated by dropping NRT detections next to places
FIRMS flagged as static or other non-vegetation sources (type 1-3) in SP years since 2018. On SP 2024 and 2025 this
proxy came within -4% to +9% of the true type-0 count. 238 of the 348 VIIRS detections and 5 of the 49 MODIS
detections are NRT.

Reading, with that caveat: 1 September to 31 October is fully covered by both sensors. VIIRS counted 341 fires then,
below 2025 (424) and the lowest since the VIIRS record starts in 2012, even allowing for the proxy error. MODIS counted 44, the same low range as 2018, 2019 and 2025
(33-57). No per-tonne figure for 2026 yet: national paddy production for 2026 is not published.

Limits: detection counts are an index, not tonnes. Satellites pass about twice a day per sensor, so short or
small fires are missed, and a shift to night burning changes what is seen. Detections also include other
crop residues and some non-agricultural fires. Converting to tonnes needs field-level burned-area mapping
(Sentinel-2) checked against field visits.

Data: NASA FIRMS (https://firms.modaps.eosdis.nasa.gov), geoBoundaries (https://www.geoboundaries.org),
FAOSTAT via Our World in Data (https://ourworldindata.org/grapher/rice-production).

## December to February

- `fetch_winter.py` downloads December to February for each season (the key comes from the `FIRMS_MAP_KEY` environment variable).
- `analyse_full.py` applies the same filters as `analyse.py` to September to February and writes `results_full.json`. Season 2014 means September 2014 to February 2015.
- Winter detections are not all rice straw. March to August is not counted. The map area cuts off the far edges of Beheira and Sharqia.

## All twelve months, on a wider map (30 December 2026)

[REPORT-wide.md](REPORT-wide.md) counts every month of each season (September to August) on a map box that takes in all of the six governorates. VIIRS detections averaged 4,305 a season in 2014 to 2017 and 2,154 in 2018 to 2025. September to November fell from 3,172 to 1,240; December to February went from 244 to 214; March to August, which also covers wheat and other residues, went from 890 to 700. So the autumn fall was not made up later in the year.

Run `python fetch_wide.py` (needs `FIRMS_MAP_KEY`), then `python analyse_wide.py`. Results: `results_wide.json` and `results_wide.txt`.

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

## Data dictionary

`results.json` holds one object per sensor, `VIIRS_SNPP_SP` (2012 onward) and `MODIS_SP` (2001 onward). Under each,
one object per season, keyed by year (`"2013"`). Each season covers 1 September to 30 November and counts kept
vegetation-fire detections (type 0, low confidence dropped) inside the six governorates.

| Field | Type | Meaning |
| --- | --- | --- |
| `by_gov` | object | Detections per governorate, keyed by the geoBoundaries ADM1 name (for example `Kafr el-Sheikh Governorate`). |
| `total` | integer | All detections in the six governorates; equals the sum of `by_gov` and of `by_month`. |
| `by_month` | object | Detections per month, keys `09`, `10`, `11`. |
| `night` | integer | Detections from night overpasses (FIRMS `daynight` = N). |
| `provisional` | boolean | Present and `true` only for a season that standard processing does not yet fully cover. |
| `sp_days`, `nrt_days` | [first, last] dates | Days covered by standard (SP) and near-real-time (NRT) data in a provisional season. |
| `missing_days` | integer | Season days covered by neither feed. |
| `nrt_detections` | integer | How many of the kept detections came from NRT data. |

`results.txt` prints the same counts as tables, plus fires per 1,000 tonnes of national paddy production
(FAOSTAT via Our World in Data) for years with published production. Counts are an index of detected fires, not tonnes burned.

## Purpose, data and safeguards

**Why it exists.** Burning rice straw in the open is a known source of the autumn air-pollution episodes over Cairo and the Delta. A long, repeatable count of satellite fire detections lets anyone check whether burning is falling year by year. The study is aimed at UN Sustainable Development Goal targets 3.9 (deaths and illness from air pollution), 11.6 (air quality in cities), 13.3 (awareness of climate change) and 2.4 (sustainable farming practice).

**No personal data.** The study uses only public satellite fire detections, administrative boundaries and national crop statistics. It collects, stores and publishes no information about any person or farm.

**Open formats and independence.** Everything runs in Python with open libraries. Inputs are open data: NASA FIRMS (needs a free map key), geoBoundaries, FAOSTAT via Our World in Data, and, for the optional burned-field test, Copernicus Sentinel-2 through a free Copernicus Data Space account. Results are written to plain text (`results.txt`) and JSON (`results.json`).

**How to read the results.** A satellite fire detection is a hot spot in a 375 m or 1 km pixel at the time of an overpass, not a counted field. Clouds, overpass times and sensor changes affect the counts, as explained above. The numbers are an index for comparing years, not a measure of tonnes burned or of anyone's actions.

## Use of AI

Much of this repository (code, designs and documentation) was produced with generative AI tools, including Anthropic's Claude, OpenAI Codex and Google Gemini, under the direction of the author. Check anything here before you rely on it. See [AI-USE.md](.github/AI-USE.md) and [how generative AI was used](https://oasisagritech.org/pricing/#ai).

## Licence and attribution

Code: MIT (`LICENSE-CODE`). Tables and figures: CC BY 4.0 (`LICENSE-DATA`), which also lists the required
attributions for NASA FIRMS, Copernicus Sentinel-2, geoBoundaries and FAOSTAT. Raw downloads (`raw/`) are not
included; `fetch.py` rebuilds them with your own free FIRMS map key.

Study page: https://oasisagritech.org/studies/nile-delta-straw-fires/

The [`LICENSES/`](LICENSES/) folder and [`REUSE.toml`](REUSE.toml) record which licence covers each file, in the machine-readable [REUSE](https://reuse.software/) format. Security problems: see [SECURITY.md](.github/SECURITY.md). Contributions: see [CONTRIBUTING.md](.github/CONTRIBUTING.md).

