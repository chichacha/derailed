# Weather Donuts | 01 — Harvest city-day weather
# Run from the DERAILED repository root (or blender/weather-donuts).
# install.packages(c("httr2", "jsonlite", "dplyr", "purrr", "readr", "tibble"))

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
# Fixed UTC-8 keeps the daily rain aggregation reproducible across seasons.
# For additional cities, choose an appropriate fixed-offset IANA timezone.
cities <- tribble(
  ~city_id,    ~city,       ~latitude, ~longitude, ~weather_timezone,
  "victoria",  "Victoria",   48.4284,  -123.3656, "Etc/GMT+8",
  "vancouver", "Vancouver",  49.2827,  -123.1207, "Etc/GMT+8"
)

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
VARIABLES <- c("rain_sum", "daylight_duration", "sunshine_duration",
               "precipitation_sum", "snowfall_sum")
EXPECTED_DATES <- seq(START_DATE, END_DATE, by = "day")
stopifnot(START_DATE <= END_DATE, END_DATE < Sys.Date(),
          nrow(cities) > 0, !anyDuplicated(cities$city_id),
          all(grepl("^[a-z0-9_-]+$", cities$city_id)))

# ---- Source-aligned retrieval --------------------------------------------
harvest_city <- function(city_id, city, latitude, longitude, weather_timezone) {
  # Include request configuration in the cache key so changing coordinates,
  # dates, model or variable contract does not accidentally reuse old data.
  safe_timezone <- gsub("[^A-Za-z0-9+-]", "_", weather_timezone)
  key <- paste(city_id, latitude, longitude, MODEL, START_DATE, END_DATE,
               safe_timezone, "daily-v1", sep = "__")
  raw_path <- file.path(RAW_DIR, paste0(key, ".json"))

  req <- request(ENDPOINT) |>
    req_url_query(
      latitude = latitude, longitude = longitude,
      start_date = as.character(START_DATE),
      end_date = as.character(END_DATE),
      models = MODEL, timezone = weather_timezone,
      cell_selection = "land", precipitation_unit = "mm",
      daily = paste(VARIABLES, collapse = ",")
    ) |>
    req_retry(max_tries = 3) |>
    req_timeout(60)

  if (!file.exists(raw_path) || REFRESH_RAW) {
    message("Fetching ", city, " from Open-Meteo...")
    resp <- req_perform(req)
    raw_json <- resp_body_string(resp)
  } else {
    message("Using cached response: ", basename(raw_path))
    raw_json <- paste(readLines(raw_path, warn = FALSE), collapse = "\n")
  }

  result <- fromJSON(raw_json)
  if (isTRUE(result$error)) stop(city, ": ", result$reason)
  if (is.null(result$daily) || is.null(result$daily_units)) {
    stop(city, ": response is missing daily data or units.")
  }

  daily <- result$daily
  units <- result$daily_units
  expected_units <- c(rain_sum = "mm", daylight_duration = "s",
                     sunshine_duration = "s", precipitation_sum = "mm",
                     snowfall_sum = "cm")
  for (v in VARIABLES) {
    if (is.null(daily[[v]]) || length(daily[[v]]) != length(EXPECTED_DATES)) {
      stop(city, ": unexpected/missing array for ", v)
    }
    if (!identical(units[[v]], unname(expected_units[v]))) {
      stop(city, ": unexpected unit for ", v, ": ", units[[v]])
    }
  }
  dates <- as.Date(daily$time)
  if (!identical(dates, EXPECTED_DATES)) {
    stop(city, ": daily dates are missing, duplicated or out of order.")
  }
  # Explicit NA remains missing; it is never interpreted as zero rain.
  rows <- tibble(
    city_id = city_id,
    city = city,
    date = dates,
    day_of_year = as.integer(format(dates, "%j")),
    rain_mm = as.numeric(daily$rain_sum),
    daylight_hours = as.numeric(daily$daylight_duration) / 3600,
    sunshine_hours = as.numeric(daily$sunshine_duration) / 3600,
    precipitation_mm = as.numeric(daily$precipitation_sum),
    snowfall_cm = as.numeric(daily$snowfall_sum)
  )

  if (any(rows$rain_mm < 0, na.rm = TRUE) ||
      any(rows$precipitation_mm < 0, na.rm = TRUE) ||
      any(rows$snowfall_cm < 0, na.rm = TRUE) ||
      any(rows$daylight_hours < 0 | rows$daylight_hours > 24, na.rm = TRUE) ||
      any(rows$sunshine_hours < 0 | rows$sunshine_hours > 24, na.rm = TRUE)) {
    stop(city, ": invalid units or impossible weather values.")
  }
  if (anyNA(rows)) warning(city, ": some values are missing; retained as NA.")

  # Preserve the unmodified response only after validating the response shape.
  if (!file.exists(raw_path) || REFRESH_RAW) writeLines(raw_json, raw_path)
  provenance <- tibble(
    city_id = city_id, city = city,
    requested_latitude = latitude, requested_longitude = longitude,
    grid_latitude = result$latitude, grid_longitude = result$longitude,
    grid_elevation_m = result$elevation,
    model = MODEL, timezone_requested = weather_timezone,
    timezone_returned = result$timezone,
    utc_offset_seconds = result$utc_offset_seconds,
    start_date = START_DATE, end_date = END_DATE,
    raw_file = basename(raw_path),
    cached_at_utc = format(file.info(raw_path)$mtime, tz = "UTC", usetz = TRUE)
  )
  list(rows = rows, provenance = provenance)
}

# ---- Canonical city-day table --------------------------------------------
harvest <- pmap(cities, harvest_city)
weather <- bind_rows(map(harvest, "rows")) |>
  arrange(city_id, date)
provenance <- bind_rows(map(harvest, "provenance"))

stopifnot(nrow(weather) == nrow(cities) * length(EXPECTED_DATES),
          !anyDuplicated(weather[c("city_id", "date")]))

write_csv(weather, file.path(REFINED_DIR, "daily_weather.csv"), na = "")
write_csv(provenance, file.path(REFINED_DIR, "provenance.csv"))

# Blender-friendly long-form data; null means unknown, zero means zero
# rain in the source reanalysis. Keep units separate from artistic mappings.
payload <- list(
  schema_version = "1.0",
  source = list(provider = "Open-Meteo", model = MODEL, endpoint = ENDPOINT,
                license = "CC BY 4.0", start_date = as.character(START_DATE),
                end_date = as.character(END_DATE)),
  units = list(rain_mm = "mm", daylight_hours = "h", sunshine_hours = "h",
               precipitation_mm = "mm", snowfall_cm = "cm"),
  cities = provenance,
  days = weather
)
write_json(payload, file.path(REFINED_DIR, "daily_weather.json"),
           dataframe = "rows", auto_unbox = TRUE, na = "null",
           digits = NA, pretty = TRUE)

print(weather |> count(city, name = "days"))
message("Saved ", nrow(weather), " city-day rows to ", REFINED_DIR)
