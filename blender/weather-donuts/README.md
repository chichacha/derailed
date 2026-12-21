# Weather Donuts — a year of rain and light

A computational illustration experiment by DERAILED. Start with Victoria and
Vancouver, BC, before expanding to other cities. R establishes the data contract; Blender turns it into a calendar sculpture.

## Pilot

- Period: January 1 – December 31, 2025 (a complete, non-leap calendar year).
- Two approximate city-centre reference points; 365 days per city, 730 expected rows.
- Source: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api),
  explicitly using ERA5 reanalysis (approximately 25 km grid). This combines
  observational information and numerical modelling; it is not station-measured rain
  or a citywide average. Coastal topography and local rainfall may be poorly
  resolved. For station-level fidelity, compare with Environment and Climate
  Change Canada historical station records in a later study.
- Both cities use the IANA time zone America/Vancouver. The API is requested
  in UTC at hourly resolution, with a padded day on either side. R aggregates
  the preceding-hour quantities by actual local midnights (including 23-hour
  and 25-hour days). This avoids the API's fixed-offset daily aggregation.
  In fractional-offset time zones, partial boundary hour totals are apportioned
  by overlap, assuming a uniform within-hour rate.
- Data licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/);
  attribute Open-Meteo and the underlying ERA5 data (Copernicus/ECMWF).
  The free API is intended for non-commercial use; see
  [Open-Meteo terms](https://open-meteo.com/en/terms).

## Run in Positron

From the repository root:

```r
install.packages(c("httr2", "jsonlite", "dplyr", "purrr", "readr",
                   "tibble", "tidyr", "ggplot2", "suncalc"))
source("blender/weather-donuts/R/01_harvest_daily_weather.R")
source("blender/weather-donuts/R/02_profile_daily_weather.R")
```

The scripts also work with blender/weather-donuts as the working directory.
Edit START_DATE, END_DATE and the cities tibble in the first script to expand.
Use geographic IANA time zones (e.g. Asia/Tokyo). Cached original UTC hourly
JSON responses are reused unless REFRESH_RAW is TRUE. The v2 cache key keeps
previous daily-response files separate; no need to delete those files.

Daylight is independently calculated with
[suncalc](https://search.r-project.org/CRAN/refmans/suncalc/html/getSunlightTimes.html)
from sunrise to sunset at the requested city coordinates per local calendar
date. Sunshine duration still comes from the ERA5 reanalysis. For polar
locations with no sunrise/sunset, daylight is currently NA rather than a
fabricated zero.

## Data contract

One row per city_id + date; the calendar has no gaps. Null/NA is unknown,
not zero. Source values are retained (hours are converted from seconds).

| Field | Units | Meaning |
| --- | --- | --- |
| city_id, city | — | Stable identifier and display label |
| date | ISO date | Local civil calendar day |
| day_of_year | 1–365/366 | Calendar coordinate |
| rain_mm | mm | Daily liquid rain |
| daylight_hours | h | Astronomical sunrise-to-sunset duration (suncalc) |
| sunshine_hours | h | Modelled direct sunshine duration |
| precipitation_mm | mm | Total precipitation, including snow water equivalent |
| snowfall_cm | cm | Snowfall depth |
| day_elapsed_hours | h | Actual length of the local civil day (e.g. 23, 24, 25) |

Generated files (ignored by Git):

- data/raw/ — original UTC hourly response per request
- data/refined/hourly_weather.csv — UTC interval start/end and local labels with offset, plus hourly weather; includes entire source intervals overlapping the requested date range
- data/refined/daily_weather.csv — canonical long-form data
- data/refined/provenance.csv — coordinates, grid, model, civil time zone, UTC request window, daylight method and cache origin
- data/refined/daily_weather.json — Blender-ready records plus source metadata
- data/refined/city_summary.csv — quality checks and city-level summary

## Blender — Rain / Light

Open `build_weather_donuts.py` **from disk** in Blender's Scripting workspace,
then click Run Script. It loads `data/refined/daily_weather.json` relative to
the script (no manual path changes) and reuses the existing `donut-revisited`
parametric surface, dough and material helpers. No third-party Python packages
are required. The script builds a new scene without deleting existing assets.
It does not overwrite or save your .blend.

Press F12 to render, or set AUTO_RENDER = True to render directly to
`renders/2025/`. PREVIEW controls resolution and Cycles samples. The default
is a 9:16 portrait for the two cities (1080 × 1920 at full resolution).
Switch LAYOUT to landscape for the side-by-side composition. Choose
Khronos PBR Neutral or AgX via COLOR_MANAGEMENT. The script falls back to AgX
if Khronos is unavailable. Set ENGINE to BLENDER_EEVEE_NEXT for quick previews
on Blender 4.3+; adjust materials, lights and camera manually after building.

### Visual grammar

One donut = one city-year. Each day occupies one equal angular sector,
clockwise from January 1 centred at 12 o'clock. Monthly ticks are optional
(the longest is January); leap years have 366 sectors. Both donuts use the
same shape, seed and dimensions so the weather, not the pastry, can vary.

- **Rain:** blue raised icing strokes project inward from the crown; the
  additional radial reach encodes daily liquid rain. Zero rain has no
  stroke. Pink short strokes indicate unknown rain. RAIN_MAPPING = "sqrt"
  makes small events more visible; "linear" gives proportional radial reach.
  RAIN_CAP_MM = None uses a single maximum across the selected city-years.
  Specify a fixed positive mm cap for future cross-artwork comparisons.
  Values above the cap are clipped; console output reports clipping.
  The small constant offset of the start point is the same for all marks.
  Lengths in a perspective image are not a calibrated ruler.
- **Daylight:** the honey glaze extends outward from a constant crown
  by a fraction of the torus radius based on sunrise-to-sunset hours
  (fixed 0–24 hour scale, plus a small baseline). Known adjacent days
  interpolate continuously between day centres; unknown days use a narrow
  pink sector. This represents daylight duration, not actual sunshine.
- **Sunshine:** optional SUNSHINE_ACCENT=True colors the glaze gold according
  to modelled sunshine / astronomical daylight (nine steps, bounded to 1).
  Unknown sunshine retains neutral glaze; that option is off by default.
- Dough stays constant. Color hex values at the top of the Python script let
  you experiment with different visual palettes.
- SHOW_LABELS and SHOW_MONTH_TICKS control artwork annotations. The city-year
  text and scale are independent objects in Blender, so they can be edited.

This is a stylized comparison of ERA5-based estimates, not a station
observation or an engineering-grade quantitative chart. Keep the same scale
and calendar orientation for comparisons. For future years, use complete
calendar-year data and set YEAR and CITY_IDS. Raw/refined files remain ignored.

### Python validation

`python blender/weather-donuts/test_weather_data.py` checks the date contract,
leap years, unknown values, duplicate and missing dates, and scale functions
without Blender, R or a network connection.

## Validation

The harvester checks complete hourly coverage, units, nonnegative weather
values and unique city-day and city-hour keys; missing measures stay missing.
The independent calendar test uses synthetic hourly rain to verify the 2025
DST transitions, midnight attribution, missing values, fractional offsets and
local time labels across the repeated fall-back hour. Raw API responses are
cached after source validation, before downstream transformations.
Run it without any network access or packages:

```sh
Rscript blender/weather-donuts/R/test_calendar.R
```

The daily JSON retains its original fields plus day_elapsed_hours (schema 1.1).
No live responses or R execution are bundled; run locally to validate the data.

