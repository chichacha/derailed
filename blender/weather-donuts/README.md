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
- Weather days use fixed UTC-8 (Etc/GMT+8), a common local-standard-time basis
  for both cities. Summer date boundaries differ from local daylight-saving
  civil days. This deliberately avoids a request-date-dependent UTC offset.
- Data licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/);
  attribute Open-Meteo and the underlying ERA5 data (Copernicus/ECMWF).
  The free API is intended for non-commercial use; see
  [Open-Meteo terms](https://open-meteo.com/en/terms).

## Run in Positron

From the repository root:

```r
install.packages(c("httr2", "jsonlite", "dplyr", "purrr", "readr",
                   "tibble", "tidyr", "ggplot2"))
source("blender/weather-donuts/R/01_harvest_daily_weather.R")
source("blender/weather-donuts/R/02_profile_daily_weather.R")
```

The scripts also work with blender/weather-donuts as the working directory.
Edit START_DATE, END_DATE and the cities tibble in the first script to expand.
Cached original JSON responses are reused unless REFRESH_RAW is TRUE.

## Data contract

One row per city_id + date; the calendar has no gaps. Null/NA is unknown,
not zero. Source values are retained (hours are converted from seconds).

| Field | Units | Meaning |
| --- | --- | --- |
| city_id, city | — | Stable identifier and display label |
| date | ISO date | Fixed-offset weather day |
| day_of_year | 1–365/366 | Calendar coordinate |
| rain_mm | mm | Daily liquid rain |
| daylight_hours | h | Astronomical daylight, not weather-dependent sunshine |
| sunshine_hours | h | Modelled direct sunshine duration |
| precipitation_mm | mm | Total precipitation, including snow water equivalent |
| snowfall_cm | cm | Snowfall depth |

Generated files (ignored by Git):

- data/raw/ — source response per request
- data/refined/daily_weather.csv — canonical long-form data
- data/refined/provenance.csv — coordinates, grid, model, offset and cache origin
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

The harvester checks dates, array lengths, units, nonnegative weather values
and unique city-day keys; missing measures stay missing. Profiling plots the
daily rainfall and compares daylight and sunshine. No live source responses
or R execution are bundled with this initial branch; run locally to obtain and
validate the data before beginning Blender modelling.
