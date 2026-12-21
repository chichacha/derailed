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
