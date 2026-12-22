# Weather Donuts | 02 — Inspect weather before defining geometry rules
# install.packages(c("dplyr", "readr", "tidyr", "ggplot2"))
library(dplyr)
library(readr)
library(tidyr)
library(ggplot2)

ROOT <- if (dir.exists("blender/weather-donuts")) {
  "blender/weather-donuts"
} else if (file.exists("R/02_profile_daily_weather.R")) {
  "."
} else {
  stop("Run from the DERAILED root or blender/weather-donuts.")
}
weather <- read_csv(file.path(ROOT, "data", "refined", "daily_weather.csv"),
                    show_col_types = FALSE)
stopifnot(!anyDuplicated(weather[c("city_id", "date")]))

# Do not equate an incomplete year to a complete annual rainfall total.
summary <- weather |>
  group_by(city) |>
  summarise(
    days = n(),
    missing_rain = sum(is.na(rain_mm)),
    missing_daylight = sum(is.na(daylight_hours)),
    missing_sunshine = sum(is.na(sunshine_hours)),
    total_rain_mm = if (anyNA(rain_mm)) NA_real_ else sum(rain_mm),
    rainy_days = if (anyNA(rain_mm)) NA_integer_ else sum(rain_mm >= 1),
    mean_daylight_h = if (anyNA(daylight_hours)) NA_real_ else mean(daylight_hours),
    total_sunshine_h = if (anyNA(sunshine_hours)) NA_real_ else sum(sunshine_hours),
    .groups = "drop"
  )
print(summary, n = Inf)
write_csv(summary, file.path(ROOT, "data", "refined", "city_summary.csv"), na = "")

rain_plot <- ggplot(weather, aes(date, rain_mm)) +
  geom_col(fill = "#367D84", width = 1) +
  facet_wrap(~city, ncol = min(4, n_distinct(weather$city))) +
  scale_x_date(date_breaks = "2 months", date_labels = "%b") +
  labs(title = "A year of rain", subtitle = "Daily rain · Open-Meteo reanalysis",
       x = NULL, y = "Rain (mm)") +
  theme_minimal(base_size = 12)

light_plot <- weather |>
  pivot_longer(c(daylight_hours, sunshine_hours), names_to = "measure",
               values_to = "hours") |>
  ggplot(aes(date, hours, colour = measure)) +
  geom_line(linewidth = .5) +
  facet_wrap(~city, ncol = min(4, n_distinct(weather$city))) +
  scale_colour_manual(values = c(daylight_hours = "#D49436", sunshine_hours = "#367D84"),
                      labels = c(daylight_hours = "Daylight", sunshine_hours = "Sunshine")) +
  scale_x_date(date_breaks = "2 months", date_labels = "%b") +
  labs(title = "A year of light", subtitle = "Day length versus direct sunshine",
       x = NULL, y = "Hours", colour = NULL) +
  theme_minimal(base_size = 12) +
  theme(legend.position = "bottom")

print(rain_plot)
print(light_plot)

