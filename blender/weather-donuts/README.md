# Weather Donuts — geographic pastries

A computational illustration experiment by DERAILED. Starting with Victoria and
Vancouver, BC, the series now spans 16 cities around the world. R establishes
the data contract; Blender turns it into a collection of geographic pastries.

## Global collection

- Period: January 1 – December 31, 2025 (a complete, non-leap calendar year).
- Sixteen approximate city-centre reference points; 365 days per city, 5,840 expected rows.
- Source: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api),
  explicitly using ERA5 reanalysis (approximately 25 km grid). This combines
  observational information and numerical modelling; it is not station-measured rain
  or a citywide average. Coastal topography and local rainfall may be poorly
  resolved. For station-level fidelity, compare with Environment and Climate
  Change Canada historical station records in a later study.
- Each city uses its own IANA time zone (including the half-hour offset in Mumbai). The API is requested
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
Edit START_DATE, END_DATE and the `city_catalog` tibble in the first script to expand.
Defaults: CITY_IDS <- "all". Select a subset with e.g.
`CITY_IDS <- c("victoria", "tokyo", "mumbai")`.
Subset runs replace the refined outputs, but preserve the raw cache.
Victoria and Vancouver retain the original coordinates/cache keys.
The roster is Victoria, Vancouver, Phoenix, Mexico City, Lima, Buenos Aires,
London, Helsinki, Marrakech, Cape Town, Nairobi, Dubai, Mumbai, Singapore,
Tokyo and Sydney. These are illustrative city-centre coordinates, not stations.
Requests are cached individually; if a new city fails, rerun after fixing the
issue or waiting for the API quota to reset. Completed raw responses are reused.
Use geographic IANA time zones (e.g. Asia/Tokyo). Cached original UTC hourly
JSON responses are reused unless REFRESH_RAW is TRUE. The v2 cache key keeps
previous daily-response files separate; no need to delete those files.

Daylight is independently calculated with
[suncalc](https://search.r-project.org/CRAN/refmans/suncalc/html/getSunlightTimes.html)
from sunrise to sunset at the requested city coordinates per local calendar
date. The calculation uses two days of padding on either side, obtains solar
events as UTC instants, and independently matches sunrise and sunset by their
actual local dates. This avoids treating the nominal suncalc date label as
the civil date in eastern/fractional-offset time zones. Sunshine duration
still comes from the ERA5 reanalysis. For polar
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

## Blender — geographic pastries

Open `build_weather_donuts.py` **from disk** in Blender's Scripting workspace,
then click Run Script. It loads `data/refined/daily_weather.json` relative to
the script (no manual path changes) and reuses the existing `donut-revisited`
parametric surface, dough and material helpers. No third-party Python packages
are required. The script builds a new scene without deleting existing assets.
It does not overwrite or save your .blend.

Press F12 to render, or set AUTO_RENDER = True to render directly to
`renders/2025/`. PREVIEW controls resolution and Cycles samples. CITY_IDS = "all" reads every
city in the selected year, in the JSON provenance order. Or choose an explicit
tuple, e.g. CITY_IDS = ("victoria", "tokyo", "mumbai"). LAYOUT = "auto" selects
a 9:16 portrait for one or two cities (1080 × 1920 full resolution), and a
grid for three or more. LAYOUT = "grid", GRID_COLUMNS = 4,
GRID_PIXELS_PER_CELL = 540 gives a 4 × 4, 2160 × 2160 image for all 16 cities
(1080 × 1080 in preview). Set GRID_COLUMNS, GRID_SPACING or camera manually
for other compositions; incomplete rows are centered. LAYOUT = "landscape"
or "portrait" forces a single horizontal/vertical arrangement.
All donuts exist as editable city collections regardless of camera framing.
Choose
Khronos PBR Neutral or AgX via COLOR_MANAGEMENT. The script falls back to AgX
if Khronos is unavailable. Set ENGINE to BLENDER_EEVEE_NEXT for quick previews
on Blender 4.3+; adjust materials, lights and camera manually after building.

### Recipe / visual grammar

One donut = one city-year. The revised recipe prioritizes the pastry aesthetic.
Change the variables at the top of `build_weather_donuts.py`:

| Data | Artist controls | Mapping |
| --- | --- | --- |
| Annual known rain (mm) | MM_PER_SPRINKLE = 4.0 | Rounded annual total / shared scale = number of candy sprinkles |
| Monthly known rain (mm) | SPRINKLE_DISTRIBUTION = "monthly" | Allocate annual count in proportion to each month’s rainfall; scatter within its calendar sector |
| Requested latitude | GLAZE_POLAR, GLAZE_EQUATOR | Linear RGB interpolation by 1 − abs(latitude)/90; warmer at the equator |
| Requested longitude | LONGITUDE_TEXTURE, DOUGH_PORE_SCALE | Procedural dough pore frequency increases from west to east |
| DST transitions | DST_GLITCH, GLITCH_STRENGTH, GLITCH_WIDTH_DAYS | Localized angular step in the glaze edge, centered on each detected transition date |
| Daylight hours | DAYLIGHT_DRAPE | Subtle seasonal variation of the glaze edge; set to zero to disable |
| Typography | CITY_FONT, YEAR_FONT, CITY_FONT_SIZE, YEAR_FONT_SIZE | Separate editable Blender text objects; use local font files or None |

The annual count is deliberately linear: approximately one sprinkle per 4 mm
by default, regardless of city or year. The default SPRINKLE_DISTRIBUTION
is "monthly": January starts at 12 o'clock, then months progress clockwise.
Month sectors follow the actual number of days, including leap-year February.
Largest-remainder allocation distributes the rounded annual count in
proportion to each month's known rainfall, so the counts sum exactly to the
annual count and dry months get zero. Positions and colors are reproducibly
random within each month, not individual daily observations.
Switch to "scattered" for the previous uniform-around-the-ring placement.
SHOW_MONTH_TICKS=True adds optional calendar reference marks.

Missing rain days are counted and reported separately, not filled with
zero; the labels include a known-total marker when days are missing.
The monthly known rainfall, missing-day count and (in monthly mode) actual
sprinkle allocation are available as custom properties on each city-year
parent Empty, ordered January to December. The console also reports the
monthly counts in monthly mode.

Monthly clustering requires smaller candies: SPRINKLE_LENGTH=.050,
SPRINKLE_RADIUS=.010 and SPRINKLE_GAP=.060 by default. The script refuses to
silently cap or under-pack sprinkle counts or move them to another month.
AUTO_FIT_SPRINKLES=True automatically retries packing with 10% smaller
candies (length, radius and minimum gap together), using one common scale
for all selected cities, before creating a scene. The count and month
allocation never change. MIN_SPRINKLE_SCALE=.5 is the lower size limit;
the chosen scale and final size settings are recorded on the scene/city
custom properties and the console reports retries. Set AUTO_FIT_SPRINKLES=False
to insist on fixed candy dimensions. For cross-render size comparisons,
use a shared fixed size or compare cities in one build.
If even the smallest size cannot fit, increase MM_PER_SPRINKLE for all cities
(or reduce sprinkle dimensions and gap together). MAX_SPRINKLES is a
configurable safety limit. Monthly and scattered renders have distinct
output filenames.

Latitude and longitude come from the requested city coordinates in the JSON
cities/provenance metadata, not the ERA5 grid centroid. Both hemispheres use
the same latitude scale. Longitude is an artistic texture mapping, not a
physical climate model; the east/west seam at the antimeridian is intentional.
The two nearby BC cities have very similar colors and textures. Cities at
similar absolute latitudes also share similar glaze colors across hemispheres.

The DST glitch uses the harvested local civil day length and Python IANA
timezone DST offsets; non-DST clock shifts are not intentionally decorated.
It is localized around the transition's calendar sector (January 1 centered at
12 o'clock, clockwise). GLITCH_WIDTH_DAYS deliberately exaggerates the
visual width, not the amount of lost/gained time. A location without DST has
no glitch; a timezone database differing from the R environment may disagree
on historical rules. Set DST_GLITCH=False if timezone data is unavailable.
Month ticks and an explanatory header are opt-in.

### Font files on macOS

For example, if Source Serif 4 is installed under your user fonts folder:
```python
CITY_FONT = "/Users/chisato/Library/Fonts/SourceSerif4-Regular.otf"
YEAR_FONT = None
CITY_FONT_SIZE = .19
YEAR_FONT_SIZE = .105
```
Use the actual file path shown in Font Book (right-click the font and choose
Show in Finder if available). Relative paths are resolved alongside the script;
`~/Library/Fonts/...` also works. Font files are not bundled or committed.
The font stays editable in Blender; very long city names scale down to fit.

This is a stylized comparison of ERA5-based estimates, not a station
observation or a calibrated chart. For future years, use complete calendar-year
data and set YEAR and CITY_IDS. Raw/refined files remain ignored.

### Python validation

`python blender/weather-donuts/test_weather_data.py` checks the date contract,
leap years, unknown values, duplicate/missing dates, rain count, geographic
factors, monthly allocation (including leap years, rounding and missing values)
and DST without Blender, R or a network connection.

## Validation

The harvester checks complete hourly coverage, units, nonnegative weather
values and unique city-day and city-hour keys; missing measures stay missing.
The independent calendar test uses synthetic hourly rain to verify the 2025
DST transitions, midnight attribution, missing values, fractional offsets and
local time labels across the repeated fall-back hour, plus solar-event
local-date alignment for Mumbai and Tokyo. Raw API responses are
cached after source validation, before downstream transformations.
Run it without any network access or packages:

```sh
Rscript blender/weather-donuts/R/test_calendar.R
```

The daily JSON retains its original fields plus day_elapsed_hours (schema 1.1).
No live responses or R execution are bundled; run locally to validate the data.



