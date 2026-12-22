# Weather Donuts | 01 — Harvest city-day weather
# Run from the DERAILED repository root (or blender/weather-donuts).
# install.packages(c("httr2", "jsonlite", "dplyr", "purrr", "readr", "tibble", "suncalc"))

library(httr2)
library(jsonlite)
library(dplyr)
library(purrr)
library(readr)
library(tibble)

# ---- Configuration --------------------------------------------------------
START_DATE <- as.Date("2025-01-01")
END_DATE   <- as.Date("2025-12-31")
MODEL <- "era5"  # consistent reanalysis; approx. 25 km grid
REFRESH_RAW <- FALSE

# Coordinates are chosen city-centre reference points, not weather stations.
# Geographic IANA time zones define local calendar days, including DST.
# "all" harvests all 16 cities; use a vector of IDs to select a subset.
# Subset runs replace the refined outputs; cached raw responses are kept.
CITY_IDS <- "all"
city_catalog <- tribble(
  ~city_id,      ~city,         ~latitude, ~longitude, ~weather_timezone,
  "victoria",    "Victoria",      48.4284,  -123.3656, "America/Vancouver",
  "vancouver",   "Vancouver",     49.2827,  -123.1207, "America/Vancouver",
  "phoenix",     "Phoenix",       33.4484,  -112.0740, "America/Phoenix",
  "mexico_city", "Mexico City",   19.4326,   -99.1332, "America/Mexico_City",
  "lima",        "Lima",         -12.0464,   -77.0428, "America/Lima",
  "buenos_aires","Buenos Aires", -34.6037,   -58.3816, "America/Argentina/Buenos_Aires",
  "london",      "London",        51.5074,    -0.1278, "Europe/London",
  "helsinki",    "Helsinki",      60.1699,    24.9384, "Europe/Helsinki",
  "marrakech",   "Marrakech",     31.6295,    -7.9811, "Africa/Casablanca",
  "cape_town",   "Cape Town",    -33.9249,    18.4241, "Africa/Johannesburg",
  "nairobi",     "Nairobi",       -1.2921,    36.8219, "Africa/Nairobi",
  "dubai",       "Dubai",         25.2048,    55.2708, "Asia/Dubai",
  "mumbai",      "Mumbai",        19.0760,    72.8777, "Asia/Kolkata",
  "singapore",   "Singapore",      1.3521,   103.8198, "Asia/Singapore",
  "tokyo",       "Tokyo",         35.6762,   139.6503, "Asia/Tokyo",
  "sydney",      "Sydney",       -33.8688,   151.2093, "Australia/Sydney"
)
stopifnot(!anyDuplicated(city_catalog$city_id), length(CITY_IDS) > 0,
          !anyNA(CITY_IDS), !anyDuplicated(CITY_IDS))
if (identical(CITY_IDS, "all")) {
  cities <- city_catalog
} else {
  unknown <- setdiff(CITY_IDS, city_catalog$city_id)
  if (length(unknown)) stop("Unknown city IDs: ", paste(unknown, collapse = ", "))
  cities <- city_catalog[match(CITY_IDS, city_catalog$city_id), ]
}

ROOT <- if (dir.exists("blender/weather-donuts")) {
  "blender/weather-donuts"
} else if (file.exists("R/01_harvest_daily_weather.R")) {
  "."
} else {
  stop("Run from the DERAILED root or blender/weather-donuts.")
}
RAW_DIR <- file.path(ROOT, "data", "raw")
REFINED_DIR <- file.path(ROOT, "data", "refined")
dir.create(RAW_DIR, recursive = TRUE, showWarnings = FALSE)
dir.create(REFINED_DIR, recursive = TRUE, showWarnings = FALSE)

ENDPOINT <- "https://archive-api.open-meteo.com/v1/archive"
VARIABLES <- c("rain", "sunshine_duration", "precipitation", "snowfall")
EXPECTED_DATES <- seq(START_DATE, END_DATE, by = "day")
stopifnot(START_DATE <= END_DATE, END_DATE < Sys.Date(),
          nrow(cities) > 0, !anyDuplicated(cities$city_id),
          all(grepl("^[a-z0-9_-]+$", cities$city_id)),
          all(cities$weather_timezone %in% OlsonNames()),
          all(is.finite(cities$latitude) & abs(cities$latitude) <= 90),
          all(is.finite(cities$longitude) & abs(cities$longitude) <= 180))
source(file.path(ROOT, "R", "calendar.R"))
# Check every civil calendar before making API calls.
walk(unique(cities$weather_timezone), ~local_day_boundaries(EXPECTED_DATES, .x))
message("Harvesting ", nrow(cities), " cities × ", length(EXPECTED_DATES),
        " local calendar days (", nrow(cities)*length(EXPECTED_DATES), " rows).")

# ---- Source-aligned retrieval --------------------------------------------
harvest_city <- function(city_id, city, latitude, longitude, weather_timezone) {
  # One padded UTC day on each side covers modern civil UTC offsets and
  # includes the interval ending at the final local midnight.
  utc_start <- START_DATE - 1
  utc_end <- END_DATE + 1
  key <- paste(city_id, latitude, longitude, MODEL, utc_start, utc_end,
               "UTC-hourly-v2", sep = "__")
  raw_path <- file.path(RAW_DIR, paste0(key, ".json"))

  req <- request(ENDPOINT) |>
    req_url_query(
      latitude = latitude, longitude = longitude,
      start_date = as.character(utc_start), end_date = as.character(utc_end),
      models = MODEL, timezone = "GMT", timeformat = "unixtime",
      cell_selection = "land", precipitation_unit = "mm",
      hourly = paste(VARIABLES, collapse = ",")
    ) |>
    req_retry(max_tries = 3) |>
    req_timeout(90)

  if (!file.exists(raw_path) || REFRESH_RAW) {
    message("Fetching UTC hourly weather: ", city)
    raw_json <- resp_body_string(req_perform(req))
  } else {
    message("Using cached response: ", basename(raw_path))
    raw_json <- paste(readLines(raw_path, warn = FALSE), collapse = "\n")
  }

  result <- fromJSON(raw_json)
  if (isTRUE(result$error)) stop(city, ": ", result$reason)
  if (is.null(result$hourly) || is.null(result$hourly_units) ||
      !isTRUE(result$utc_offset_seconds == 0)) {
    stop(city, ": expected hourly data in UTC.")
  }
  hourly <- result$hourly
  units <- result$hourly_units
  hour_end <- as.numeric(hourly$time)
  expected_hours <- seq(
    as.numeric(as.POSIXct(as.character(utc_start), tz = "UTC")),
    as.numeric(as.POSIXct(as.character(utc_end + 1), tz = "UTC")) - 3600,
    by = 3600
  )
  if (length(hour_end) != length(expected_hours) || anyNA(hour_end) ||
      !all(hour_end == expected_hours)) {
    stop(city, ": UTC hours are missing, duplicated or out of order.")
  }
  expected_units <- c(rain = "mm", sunshine_duration = "s",
                      precipitation = "mm", snowfall = "cm")
  for (v in VARIABLES) {
    if (is.null(hourly[[v]]) || length(hourly[[v]]) != length(hour_end)) {
      stop(city, ": unexpected/missing array for ", v)
    }
    if (!identical(units[[v]], unname(expected_units[v]))) {
      stop(city, ": unexpected unit for ", v, ": ", units[[v]])
    }
  }

  measures <- tibble(
    rain_mm = as.numeric(hourly$rain),
    sunshine_hours = as.numeric(hourly$sunshine_duration) / 3600,
    precipitation_mm = as.numeric(hourly$precipitation),
    snowfall_cm = as.numeric(hourly$snowfall)
  )
  if (any(vapply(measures, function(x) any(!is.na(x) & (!is.finite(x) | x < 0)),
                 logical(1))) ||
      any(measures$sunshine_hours > 1, na.rm = TRUE)) {
    stop(city, ": invalid hourly values.")
  }

  # Save the validated raw source before downstream transformations; if a
  # later step fails, rerunning can use the original cached API response.
  if (!file.exists(raw_path) || REFRESH_RAW) writeLines(raw_json, raw_path)

  # Source-aligned UTC interval records, with local labels for exploration.
  # Offsets in the string distinguish the repeated fall-back hour.
  hour_start <- as.POSIXct(hour_end - 3600, origin = "1970-01-01", tz = "UTC")
  hour_stop <- as.POSIXct(hour_end, origin = "1970-01-01", tz = "UTC")
  bounds <- local_day_boundaries(EXPECTED_DATES, weather_timezone)
  keep <- hour_end > bounds$start_utc[1] &
    hour_end - 3600 < tail(bounds$end_utc, 1)
  # Compute with the scalar function argument BEFORE tibble() recycles it
  # into a column. Otherwise the data mask shadows weather_timezone with
  # a vector of time zones, which format.POSIXct() cannot accept.
  local_labels <- format_hour_start(hour_start, weather_timezone)
  hourly_rows <- bind_cols(
    tibble(
      city_id = city_id, city = city, weather_timezone = weather_timezone,
      hour_start_utc = hour_start, hour_end_utc = hour_stop,
      hour_start_local = local_labels$hour_start_local,
      local_start_date = local_labels$local_start_date
    ),
    measures
  )[keep, ]

  # Aggregate by true local midnights: rain at midnight belongs to the
  # preceding local day because the API timestamp marks interval END.
  daily <- aggregate_local_days(hour_end, measures, EXPECTED_DATES, weather_timezone)

  # Daylight is astronomical, not an accumulation of weather hours.
  # Calculate a padded set of solar events as UTC instants, then assign
  # each sunrise and sunset by its actual local civil date. The date
  # column returned by suncalc is a calculation label, not necessarily
  # the local calendar date of each event (e.g. Mumbai, Tokyo, Sydney).
  solar_dates <- seq(START_DATE - 2, END_DATE + 2, by = "day")
  solar <- suncalc::getSunlightTimes(
    date = solar_dates, lat = latitude, lon = longitude,
    keep = c("sunrise", "sunset"), tz = "UTC"
  )
  daylight_by_date <- align_solar_events(daily$date, solar$sunrise,
                                         solar$sunset, weather_timezone)
  daylight <- daylight_by_date$daylight_hours
  if (anyNA(daylight)) {
    warning(city, ": ", sum(is.na(daylight)),
            " local dates lack a valid sunrise-to-sunset pair; daylight remains NA.")
  }

  rows <- as_tibble(daily) |>
    mutate(city_id = city_id, city = city,
           day_of_year = as.integer(format(date, "%j")),
           daylight_hours = daylight) |>
    select(city_id, city, date, day_of_year, rain_mm, daylight_hours,
           sunshine_hours, precipitation_mm, snowfall_cm, day_elapsed_hours)

  if (any(rows$daylight_hours < 0 | rows$daylight_hours > 24, na.rm = TRUE) ||
      any(rows$sunshine_hours > rows$day_elapsed_hours, na.rm = TRUE)) {
    stop(city, ": invalid daily light duration.")
  }
  if (anyNA(rows)) warning(city, ": missing measures retained as NA.")

  provenance <- tibble(
    city_id = city_id, city = city,
    requested_latitude = latitude, requested_longitude = longitude,
    grid_latitude = result$latitude, grid_longitude = result$longitude,
    grid_elevation_m = result$elevation,
    model = MODEL, weather_timezone = weather_timezone,
    source_timezone = result$timezone, source_utc_offset_seconds = result$utc_offset_seconds,
    start_date = START_DATE, end_date = END_DATE,
    utc_request_start = utc_start, utc_request_end = utc_end,
    daylight_method = "suncalc padded UTC solar events paired by actual local date at city coordinates",
    raw_file = basename(raw_path),
    cached_at_utc = format(file.info(raw_path)$mtime, tz = "UTC", usetz = TRUE)
  )
  list(rows = rows, hourly = hourly_rows, provenance = provenance)
}

# ---- Canonical city-day and city-hour tables -------------------------------
harvest <- pmap(cities, harvest_city)
weather <- bind_rows(map(harvest, "rows")) |> arrange(city_id, date)
hourly_weather <- bind_rows(map(harvest, "hourly")) |> arrange(city_id, hour_start_utc)
provenance <- bind_rows(map(harvest, "provenance"))

stopifnot(nrow(weather) == nrow(cities) * length(EXPECTED_DATES),
          !anyDuplicated(weather[c("city_id", "date")]),
          !anyDuplicated(hourly_weather[c("city_id", "hour_start_utc")]))

write_csv(weather, file.path(REFINED_DIR, "daily_weather.csv"), na = "")
write_csv(hourly_weather, file.path(REFINED_DIR, "hourly_weather.csv"), na = "")
write_csv(provenance, file.path(REFINED_DIR, "provenance.csv"))

# Preserve the existing Blender-friendly days array and original fields.
payload <- list(
  schema_version = "1.1",
  source = list(provider = "Open-Meteo", model = MODEL, endpoint = ENDPOINT,
                license = "CC BY 4.0", start_date = as.character(START_DATE),
                end_date = as.character(END_DATE),
                aggregation = "Local civil days from UTC preceding-hour intervals",
                daylight_method = "suncalc padded UTC solar events paired by actual local date at city coordinates"),
  units = list(rain_mm = "mm", daylight_hours = "h", sunshine_hours = "h",
               precipitation_mm = "mm", snowfall_cm = "cm", day_elapsed_hours = "h"),
  cities = provenance,
  days = weather
)
write_json(payload, file.path(REFINED_DIR, "daily_weather.json"),
           dataframe = "rows", auto_unbox = TRUE, na = "null",
           digits = NA, pretty = TRUE)

print(weather |> count(city, name = "days"))
print(weather |> filter(day_elapsed_hours != 24) |>
        select(city, date, day_elapsed_hours))
message("Saved ", nrow(weather), " city-day rows and ", nrow(hourly_weather),
        " hourly intervals to ", REFINED_DIR)


