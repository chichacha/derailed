# Mountains Made of People / 人がつくる山脈
# DERAILED. — A little expedition into human geography.
#
# Open in RStudio with the repository root as your working directory.
# Run each numbered section in order (Ctrl/Cmd + Enter).
# The first trip is deliberately small: Japan at resolution 6.
#
# First time only:
# install.packages(c("tidyverse", "sf", "h3jsr", "jsonlite"))
#
# Prefer the terminal? The original batch workflow still works:
# Rscript experiments/mountains-made-of-people/scripts/prepare_population.R /path/to/japan.gpkg
# In batch mode we export every region and resolution.

# 01 | Pack for the expedition --------------------------------------------

library(tidyverse)
library(sf)
library(h3jsr)

# Edit these settings before setting off.
# Leave the path blank to choose the extracted .gpkg interactively.
input_file <- ""
output_dir <- "experiments/mountains-made-of-people/data"
layer_name <- NULL  # NULL means use the first layer

# Start small. You can return to Step 05 and change these two settings
# without reading the original GeoPackage again.
regions_to_make <- "japan"
resolutions_to_make <- 6L

# For the whole collection:
# regions_to_make <- c("japan", "kanto", "kansai")
# resolutions_to_make <- 6:8

# Command-line compatibility (optional; ignore this in RStudio).
if (!interactive()) {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) < 1L) stop("Please supply the extracted Japan GeoPackage.")
  input_file <- args[1]
  if (length(args) >= 2L) output_dir <- args[2]
  if (length(args) >= 3L) layer_name <- args[3]
  regions_to_make <- c("japan", "kanto", "kansai")
  resolutions_to_make <- 6:8
}

if (!nzchar(input_file)) {
  if (!interactive()) stop("Set input_file to the Japan GeoPackage.")
  input_file <- file.choose()
}
input_file <- normalizePath(input_file, mustWork = TRUE)
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

# 02 | Meet the inhabitants -----------------------------------------------

# Before transforming anything, let's see what Kontur actually gave us.
layers <- st_layers(input_file)
print(layers)

if (is.null(layer_name)) layer_name <- layers$name[1]
population_raw <- st_read(input_file, layer = layer_name, quiet = TRUE)

glimpse(population_raw)
print(names(population_raw))

# H3 already tells us where each cell is. We don't need to carry all
# those polygon coordinates around to make our little mountains.
population_attributes <- population_raw %>%
  st_drop_geometry() %>%
  as_tibble()

# Optional: reclaim memory once you've inspected the original polygons.
# rm(population_raw); gc()

# A small helper in case Kontur changes its column names in a future release.
find_column <- function(candidates, available) {
  found <- match(tolower(candidates), tolower(available))
  found <- found[!is.na(found)]
  if (!length(found)) {
    stop("Expected one of: ", paste(candidates, collapse = ", "),
         ". Available: ", paste(available, collapse = ", "))
  }
  available[found[1]]
}

h3_col <- find_column(c("h3", "h3_id", "h3_index", "h3index"), names(population_attributes))
pop_col <- find_column(c("population", "pop"), names(population_attributes))

population_r8 <- population_attributes %>%
  transmute(
    h3 = str_to_lower(as.character(.data[[h3_col]])),
    population = as.numeric(as.character(.data[[pop_col]]))
  )

glimpse(population_r8)

# 03 | Trust, but count the hexagons ---------------------------------------

# Grain: one row per native H3 resolution-8 cell.
# Never turn H3 IDs into numeric values: they are identifiers, not quantities.
if (nrow(population_r8) == 0L ||
    anyNA(population_r8$h3) ||
    any(!str_detect(population_r8$h3, "^88[0-9a-f]{13}$")) ||
    anyDuplicated(population_r8$h3) > 0L) {
  stop("Expected nonempty, unique resolution-8 H3 IDs.")
}

valid_h3 <- h3jsr::is_valid(population_r8$h3)
if (anyNA(valid_h3) || !all(valid_h3)) stop("Invalid H3 cell IDs.")
if (any(!is.finite(population_r8$population) | population_r8$population < 0)) {
  stop("Population must be finite and nonnegative.")
}

source_profile <- population_r8 %>%
  summarise(
    cells = n(),
    occupied_cells = sum(population > 0),
    total_population = sum(population),
    largest_cell = max(population),
    median_cell = median(population)
  )
print(source_profile)

# Where are the busiest ten cells?
population_r8 %>%
  slice_max(population, n = 10, with_ties = FALSE) %>%
  print()

# 04 | Give each hexagon an address on Earth -------------------------------

# Convert H3 identifiers to their centre points (longitude, latitude).
# This is the magic of H3: no geometry join needed.
centres_r8 <- population_r8$h3 %>%
  h3jsr::cell_to_point() %>%
  st_coordinates()

stopifnot(nrow(centres_r8) == nrow(population_r8),
          all(is.finite(centres_r8)))

population_geo <- population_r8 %>%
  mutate(
    lon = centres_r8[, 1],
    lat = centres_r8[, 2]
  )

glimpse(population_geo)

# Optional little cartographic detour! Uncomment to see a quick 2D map.
# This is a longitude/latitude diagnostic, not an equal-area map.
# population_geo %>%
#   filter(population > 0) %>%
#   ggplot(aes(lon, lat, colour = population)) +
#   geom_point(size = 0.25, alpha = 0.7) +
#   scale_colour_viridis_c(trans = "sqrt") +
#   coord_quickmap() +
#   labs(title = "Before the mountains", colour = "People / cell") +
#   theme_minimal()

# 05 | Decide how far we want to wander ------------------------------------

# These are exploratory bounding boxes, not official region boundaries.
# Select native cells by their centres BEFORE aggregating to parent cells.
regions <- list(
  japan = population_geo,
  kanto = population_geo %>%
    filter(between(lon, 138.5, 141), between(lat, 34.8, 37)),
  kansai = population_geo %>%
    filter(between(lon, 134.2, 137.2), between(lat, 33.4, 35.9))
)

region_profile <- imap_dfr(regions, function(cells, region) {
  cells %>%
    summarise(
      region = region,
      cells = n(),
      total_population = sum(population)
    )
})
print(region_profile)

# The first sculpture uses the choices from Step 01.
# For your next expedition, edit and run these lines, then Steps 06–09:
# regions_to_make <- "kanto"
# resolutions_to_make <- 8L

stopifnot(length(regions_to_make) > 0L,
          all(regions_to_make %in% names(regions)),
          length(resolutions_to_make) > 0L,
          all(resolutions_to_make %in% 6:8))

export_plan <- expand_grid(
  region = unique(regions_to_make),
  resolution = unique(resolutions_to_make)
)
print(export_plan)

# 06 | Meet the H3 family -------------------------------------------------

# Resolution 8 is the finest grain we have. Going to 7 or 6 means
# gathering children into parents, NOT inventing new people.
# We keep the parent IDs as character strings and check the total.

aggregate_population <- function(cells, resolution) {
  if (!nrow(cells)) stop("No source cells in this region.")
  total_before <- sum(cells$population)

  parent_ids <- if (resolution == 8L) {
    cells$h3
  } else {
    h3jsr::get_parent(cells$h3, res = resolution)
  }

  if (length(parent_ids) != nrow(cells) ||
      anyNA(parent_ids) || !is.character(parent_ids)) {
    stop("H3 parent lookup did not return one valid ID per source cell.")
  }

  aggregated <- cells %>%
    mutate(h3 = parent_ids) %>%
    group_by(h3) %>%
    summarise(
      population = sum(population),
      source_cells = n(),
      .groups = "drop"
    ) %>%
    arrange(h3)

  # Conservation of people: no disappearing inhabitants, please.
  stopifnot(isTRUE(all.equal(sum(aggregated$population),
                             total_before, tolerance = 1e-9)))

  aggregated %>%
    filter(population > 0)
}

# Try it on the first requested landscape and inspect the result.
preview_region <- export_plan$region[1]
preview_resolution <- export_plan$resolution[1]
population_aggregated <- aggregate_population(
  regions[[preview_region]], preview_resolution
)

glimpse(population_aggregated)
print(population_aggregated %>% slice_max(population, n = 5))

# 07 | Flatten the Earth, then raise the mountains ------------------------

# Longitude/latitude are angles, not distances. Three.js needs Cartesian
# coordinates. We use one equal-area projection centred on Japan.
japan_crs <- paste(
  "+proj=laea +lat_0=37 +lon_0=138",
  "+datum=WGS84 +units=m +no_defs"
)

prepare_landscape <- function(cells) {
  xy <- cells$h3 %>%
    h3jsr::cell_to_point() %>%
    st_transform(crs = japan_crs) %>%
    st_coordinates()

  result <- cells %>%
    mutate(
      x_km = xy[, 1] / 1000,
      z_km = -xy[, 2] / 1000, # north becomes negative Z in Three.js
      cell_area_km2 = h3jsr::cell_area(h3, units = "km2"),
      population_density = population / cell_area_km2
    )

  stopifnot(all(is.finite(result$x_km)),
            all(is.finite(result$z_km)),
            all(is.finite(result$cell_area_km2)),
            all(result$cell_area_km2 > 0))

  # Density uses full H3 cell area, including water and any parts of
  # a parent cell outside the selected bounding box.
  result
}

landscape <- prepare_landscape(population_aggregated)
glimpse(landscape)

# Optional: a sneak peek at the sculpture, before it goes to Three.js.
# landscape %>%
#   ggplot(aes(x_km, -z_km, colour = population_density)) +
#   geom_point(size = 0.6) +
#   scale_colour_viridis_c(trans = "sqrt") +
#   coord_equal() +
#   labs(title = "Mountains in waiting", colour = "People / km²") +
#   theme_void()

# 08 | Pack the sculpture for the web -------------------------------------

# Keep the JSON contract unchanged: one row is an array containing
# H3 ID, X, Z, population, cell area. No heavy polygons in the browser.
# pmap() makes each row a list, preserving both strings and numbers.
write_landscape <- function(landscape, region, resolution, total_population) {
  web_rows <- landscape %>%
    transmute(
      h3,
      x_km = round(x_km, 4),
      z_km = round(z_km, 4),
      population,
      cell_area_km2 = round(cell_area_km2, 6)
    ) %>%
    pmap(function(h3, x_km, z_km, population, cell_area_km2) {
      list(h3, x_km, z_km, population, cell_area_km2)
    })

  asset <- list(
    schema = 1L,
    synthetic = FALSE,
    region = region,
    resolution = resolution,
    source = "Kontur Population via HDX (CC BY 4.0)",
    input = basename(input_file),
    prepared = as.character(Sys.Date()),
    projection = japan_crs,
    columns = c("h3", "x_km", "z_km", "population", "cell_area_km2"),
    total_population = total_population,
    rows = web_rows
  )

  path <- file.path(output_dir, str_glue("{region}-r{resolution}.json"))
  jsonlite::write_json(asset, path, auto_unbox = TRUE, digits = NA, pretty = FALSE)

  tibble(
    region = region,
    resolution = resolution,
    cells = nrow(landscape),
    total_population = total_population,
    size_mb = round(file.info(path)$size / 1024^2, 2),
    file = path
  )
}

# 09 | Open the exhibition doors ------------------------------------------

# Reuse the preview for the first asset, then repeat for remaining choices.
# The expensive part only happens when you ask for it.
export_summary <- pmap_dfr(export_plan, function(region, resolution) {
  message("Making mountains: ", region, " / H3 ", resolution, " ...")
  source_cells <- regions[[region]]

  current_landscape <- if (region == preview_region &&
                           resolution == preview_resolution) {
    landscape
  } else {
    source_cells %>%
      aggregate_population(resolution) %>%
      prepare_landscape()
  }

  write_landscape(current_landscape, region, resolution,
                  total_population = sum(source_cells$population))
})

print(export_summary, width = Inf)

message("Expedition complete. Time to visit the museum!")
# From the repository root, start a local web server:
# python -m http.server 8000
# http://localhost:8000/experiments/mountains-made-of-people/
#
# One thing led to another. — DERAILED.
