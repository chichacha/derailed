# Weather Donuts — a year of rain and light

A computational illustration experiment by DERAILED. Start with Victoria and
Vancouver, BC, before expanding to other cities. This branch intentionally
establishes the data contract first; Blender geometry and shaders follow after
exploring the data.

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

## Proposed artistic vocabulary (not implemented yet)

One donut = one city-year. March clockwise around the torus, one day per
angular segment, with January 1 at a fixed angle. Use the same scale and
material rules across both donuts to make comparisons meaningful.

- Rain: procedural blue icing drips or raised beads, proportional to daily
  rainfall. A zero-rain day has no bead; missing data has a separate treatment.
- Daylight: glaze thickness or width, expressing the seasonal rhythm.
- Sunshine: a possible warm-colour accent, distinct from daylight.
- Keep the dough as a constant baseline. Avoid per-city normalization if the
  aim is to compare rainfall magnitude. A shared cap or square-root mapping
  could be tested to prevent exceptional storm days obscuring the rest.

Alternative: one mini-donut per day with rainfall and daylight driving its
decoration. Begin with the two annual torus sculptures first; decide the mapping
after looking at the actual distributions and validating geographic context.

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
