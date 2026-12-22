# Run from DERAILED root: Rscript blender/weather-donuts/R/test_calendar.R
ROOT <- if (dir.exists("blender/weather-donuts")) "blender/weather-donuts" else "."
source(file.path(ROOT, "R", "calendar.R"))

# Synthetic data: one mm every UTC hour. No network or packages required.
ends <- seq(as.numeric(as.POSIXct("2025-01-01", tz = "UTC")),
            as.numeric(as.POSIXct("2026-01-02", tz = "UTC")), by = 3600)
daily <- aggregate_local_days(ends, data.frame(rain_mm = rep(1, length(ends))),
                              seq(as.Date("2025-01-01"), as.Date("2025-12-31"), by = "day"),
                              "America/Vancouver")
stopifnot(nrow(daily) == 365, sum(daily$rain_mm) == 8760,
          daily$rain_mm[daily$date == as.Date("2025-03-09")] == 23,
          daily$rain_mm[daily$date == as.Date("2025-11-02")] == 25,
          all(daily$rain_mm == daily$day_elapsed_hours))

# Midnight is the end of an hourly accumulation, not its start.
dates <- as.Date(c("2025-01-01", "2025-01-02"))
b <- local_day_boundaries(dates, "America/Vancouver")
rain <- rep(0, length(ends))
rain[ends == b$end_utc[1]] <- 12
rain[ends == b$end_utc[1] + 3600] <- 3
d <- aggregate_local_days(ends, data.frame(rain_mm = rain), dates, "America/Vancouver")
stopifnot(identical(d$rain_mm, c(12, 3)))

# A missing source interval is unknown, not zero.
rain[ends == b$end_utc[1]] <- NA_real_
d <- aggregate_local_days(ends, data.frame(rain_mm = rain), dates, "America/Vancouver")
stopifnot(is.na(d$rain_mm[1]), d$rain_mm[2] == 3)

# A fractional offset splits the boundary interval without losing mass.
# Kathmandu starts Jan 2 at 18:15 UTC on Jan 1.
dates <- as.Date(c("2025-01-01", "2025-01-02"))
ends_k <- seq(as.numeric(as.POSIXct("2024-12-31", tz = "UTC")),
              as.numeric(as.POSIXct("2025-01-03", tz = "UTC")), by = 3600)
b <- local_day_boundaries(dates, "Asia/Kathmandu")
rain <- rep(0, length(ends_k))
rain[ends_k == ceiling(b$end_utc[1]/3600)*3600] <- 4
d <- aggregate_local_days(ends_k, data.frame(rain_mm = rain), dates, "Asia/Kathmandu")
stopifnot(identical(d$rain_mm, c(1, 3)), all(d$day_elapsed_hours == 24))

# Fall-back repeats 01:00 local, but the UTC offsets distinguish the hours.
# Regression: format a vector of times with ONE scalar timezone, before
# construction of a data frame/tibble with a repeated timezone column.
instants <- as.POSIXct(c("2025-11-02 08:00:00", "2025-11-02 09:00:00"),
                      tz = "UTC")
labels <- format_hour_start(instants, "America/Vancouver")
stopifnot(identical(labels$hour_start_local,
                    c("2025-11-02T01:00:00-0700", "2025-11-02T01:00:00-0800")),
          all(labels$local_start_date == as.Date("2025-11-02")))
# Mumbai: a solar calculation can return the sunrise and sunset of
# two different local days on the same nominal input row.
# Match by actual local date, even when candidates arrive out of order.
dates <- as.Date(c("2025-01-01", "2025-01-02", "2025-01-03"))
rise <- as.POSIXct(c("2025-01-02 01:30:00", "2025-01-01 01:30:00",
                     "2025-01-01 01:30:00", "2024-12-31 01:30:00"), tz = "UTC")
set <- as.POSIXct(c("2025-01-01 12:30:00", "2025-01-02 13:00:00",
                    "2025-01-03 12:30:00", "2024-12-31 12:30:00"), tz = "UTC")
solar <- align_solar_events(dates, rise, set, "Asia/Kolkata")
stopifnot(identical(solar$date, dates),
          identical(solar$daylight_hours, c(11, 11.5, NA_real_)))

# Tokyo: the UTC date of the sunrise is the PRECEDING local date.
# A padded candidate on Dec 31 is needed to recover Jan 1's sunrise.
rise <- as.POSIXct(c("2024-12-31 22:00:00", "2025-01-01 22:00:00"), tz = "UTC")
set <- as.POSIXct(c("2025-01-01 08:00:00", "2025-01-02 08:15:00"), tz = "UTC")
solar <- align_solar_events(dates, rise, set, "Asia/Tokyo")
stopifnot(identical(solar$daylight_hours, c(10, 10.25, NA_real_)))

# Multiple distinct sunrises on the same local date must not silently pick one.
ambiguous <- as.POSIXct(c("2025-01-01 01:00:00", "2025-01-01 01:30:00"), tz = "UTC")
stopifnot(inherits(try(align_solar_events(dates, ambiguous, set, "Asia/Kolkata"),
                     silent = TRUE), "try-error"))

message("Calendar and solar alignment tests passed.")

