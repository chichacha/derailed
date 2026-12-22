# Local calendar boundaries, independent of API requests.
# Numeric inputs/outputs are Unix seconds; hourly quantities refer to the
# half-open interval [hour_end - 3600, hour_end).
local_day_boundaries <- function(dates, timezone) {
  stopifnot(inherits(dates, "Date"), length(dates) > 0,
            timezone %in% OlsonNames(),
            all(diff(as.numeric(dates)) == 1))
  midnight <- as.POSIXct(
    paste(c(dates, tail(dates, 1) + 1), "00:00:00"),
    format = "%Y-%m-%d %H:%M:%S", tz = timezone
  )
  if (anyNA(midnight) || any(diff(as.numeric(midnight)) <= 0) ||
      any(format(midnight, "%H:%M:%S", tz = timezone) != "00:00:00")) {
    stop("Unsupported local-midnight boundary in ", timezone)
  }
  data.frame(date = dates, start_utc = head(as.numeric(midnight), -1),
             end_utc = tail(as.numeric(midnight), -1))
}

aggregate_local_days <- function(hour_end, measures, dates, timezone) {
  stopifnot(length(hour_end) > 0, all(is.finite(hour_end)),
            all(diff(hour_end) == 3600), nrow(measures) == length(hour_end))
  bounds <- local_day_boundaries(dates, timezone)
  hour_start <- hour_end - 3600
  result <- lapply(seq_len(nrow(bounds)), function(i) {
    lo <- bounds$start_utc[i]
    hi <- bounds$end_utc[i]
    # Exactly align preceding-hour accumulations with the local day.
    # Fractional-offset zones split an hour in proportion to elapsed time;
    # this assumes a uniform rate within that hour.
    use <- which(hour_end > lo & hour_start < hi)
    weights <- (pmin(hour_end[use], hi) - pmax(hour_start[use], lo)) / 3600
    if (abs(sum(weights) * 3600 - (hi - lo)) > 1e-6) {
      stop("Incomplete UTC interval coverage for ", bounds$date[i])
    }
    sums <- vapply(measures, function(x) {
      if (anyNA(x[use])) NA_real_ else sum(x[use] * weights)
    }, numeric(1))
    data.frame(date = bounds$date[i],
               day_elapsed_hours = (hi - lo)/3600,
               as.list(sums), check.names = FALSE)
  })
  do.call(rbind, result)
}

# Format one UTC interval vector using exactly one IANA time zone.
# Keep this separate from tibble construction to avoid column-name masking.
format_hour_start <- function(hour_start, timezone) {
  stopifnot(inherits(hour_start, "POSIXct"), is.character(timezone),
            length(timezone) == 1L, !is.na(timezone),
            timezone %in% OlsonNames())
  list(
    hour_start_local = format(hour_start, "%Y-%m-%dT%H:%M:%S%z", tz = timezone),
    local_start_date = as.Date(hour_start, tz = timezone)
  )
}


# Solar algorithms may label an event using a different nominal day than
# its actual local civil date (especially east of Greenwich). Match each
# event independently using the instant, not the input/output row label.
# Expect padded candidate events; missing or unpairable days stay NA.
align_solar_events <- function(dates, sunrise, sunset, timezone) {
  stopifnot(inherits(dates, "Date"), !anyNA(dates), !anyDuplicated(dates),
            timezone %in% OlsonNames(),
            inherits(sunrise, "POSIXt"), inherits(sunset, "POSIXt"))
  event_seconds <- function(events, label) {
    seconds <- as.numeric(as.POSIXct(events))
    local_dates <- as.Date(as.POSIXct(events), tz = timezone)
    keep <- is.finite(seconds) & !is.na(local_dates) & local_dates %in% dates
    # Overlapping padded calculations can produce the exact same event.
    # Collapse exact duplicates only. Distinct events on the same local
    # date are ambiguous, so do not arbitrarily choose one.
    candidates <- unique(data.frame(date = local_dates[keep],
                                    seconds = seconds[keep]))
    if (anyDuplicated(candidates$date)) {
      stop("Multiple distinct ", label, " events for a local date in ", timezone)
    }
    candidates$seconds[match(dates, candidates$date)]
  }
  rise <- event_seconds(sunrise, "sunrise")
  set <- event_seconds(sunset, "sunset")
  hours <- (set - rise) / 3600
  # At extreme latitudes, a same-date sunrise-to-sunset pair may not
  # exist (or sunset precedes sunrise). Leave it unknown, not zero.
  hours[!is.na(hours) & (hours < 0 | hours > 24)] <- NA_real_
  data.frame(date = dates, daylight_hours = hours)
}
