# KONBINI / 02 — Define mainland Kanto and compare prefectures
# Run from repository root, after script 11.
# This is a spatial join: assign prefecture using location, not a shared ID.

library(tidyverse)
library(fs)
library(sf)

# 1. Inputs and settings ------------------------------------------------
if (!exists("konbini_inventory")) {
  source("scripts/11_inventory_kanto_konbini.R")
}

# UTM zone 54N: projected coordinates in metres, suitable for this region.
kanto_crs <- 32654L
kanto_names <- c(
  "Tokyo", "Kanagawa", "Chiba", "Saitama", "Ibaraki", "Tochigi", "Gunma"
)

boundary_dir <- path("data", "raw", "konbini-kanto", "boundaries")
dir_create(boundary_dir)
boundary_file <- Sys.getenv(
  "KONBINI_BOUNDARY", path(boundary_dir, "japan-adm1.geojson")
)

# 2. Obtain prefecture polygons once ------------------------------------
# These are independent administrative boundaries, not another OSM PBF.
# Either supply an existing local file or permit one download:
# Sys.setenv(KONBINI_FETCH_BOUNDARY = "1")
if (!file_exists(boundary_file)) {
  if (Sys.getenv("KONBINI_FETCH_BOUNDARY") != "1") {
    stop("Supply KONBINI_BOUNDARY or set KONBINI_FETCH_BOUNDARY=1.")
  }

  api <- "https://www.geoboundaries.org/api/current/gbOpen/JPN/ADM1/"
  boundary_metadata <- jsonlite::fromJSON(api, simplifyVector = FALSE)
  boundary_url <- boundary_metadata[["gjDownloadURL"]]
  if (is.null(boundary_url) || !nzchar(boundary_url)) {
    stop("Boundary API did not return a download URL.")
  }

  dir_create(path_dir(boundary_file))
  tmp <- file_temp(tmp_dir = path_dir(boundary_file), ext = "geojson")
  download.file(boundary_url, tmp, mode = "wb")

  # Check that GDAL can read the download before caching it permanently.
  boundary_check <- st_read(tmp, quiet = TRUE)
  stopifnot(nrow(boundary_check) > 0)
  file_move(tmp, boundary_file)
  saveRDS(boundary_metadata, paste0(boundary_file, ".metadata.rds"))
}

# 3. Select the seven prefectures ---------------------------------------
japan_prefectures <- st_read(boundary_file, quiet = TRUE)
name_field <- Sys.getenv("KONBINI_PREF_FIELD", "shapeName")
if (!name_field %in% names(japan_prefectures)) {
  stop("Set KONBINI_PREF_FIELD to the prefecture name column.")
}

# Normalize variations such as "Tokyo Metropolis" and "Kanagawa Prefecture".
# Keep this inspection table so you can see exactly which names matched.
prefecture_lookup <- japan_prefectures |>
  st_drop_geometry() |>
  transmute(
    original_name = as.character(.data[[name_field]]),
    key = iconv(original_name, to = "ASCII//TRANSLIT") |>
      str_to_lower() |>
      str_remove_all("prefecture|metropolis|ken$|to$") |>
      str_remove_all("[^a-z]"),
    key = recode(key, "tokyomunicipality" = "tokyo",
                 "toukyou" = "tokyo", "tokyou" = "tokyo"),
    prefecture = kanto_names[match(key, str_to_lower(kanto_names))]
  )

kanto_prefectures <- japan_prefectures |>
  mutate(prefecture = prefecture_lookup$prefecture) |>
  filter(!is.na(prefecture)) |>
  select(prefecture)

# Fail rather than silently producing a map missing a whole prefecture.
missing_prefectures <- setdiff(kanto_names, kanto_prefectures$prefecture)
if (length(missing_prefectures) > 0) {
  print(prefecture_lookup, n = Inf)
  stop("Boundary missing prefectures: ", paste(missing_prefectures, collapse = ", "))
}

# Reproject, repair invalid geometries, merge pieces within each prefecture.
kanto_prefectures <- kanto_prefectures |>
  st_transform(kanto_crs) |>
  st_make_valid() |>
  group_by(prefecture) |>
  summarise(do_union = TRUE, .groups = "drop")

# 4. Remove offshore islands -------------------------------------------
# st_union dissolves the seven prefectures' internal boundaries.
# st_cast separates a multipolygon into individual connected polygons.
# The largest connected land component is our mainland study area.
kanto_union <- st_union(kanto_prefectures)
land_parts <- kanto_union |>
  st_collection_extract("POLYGON") |>
  st_cast("POLYGON")

land_area_m2 <- as.numeric(st_area(land_parts))
mainland <- land_parts[which.max(land_area_m2)]

# A rough sanity check, not a guarantee of boundary accuracy.
if (as.numeric(st_area(mainland)) < 2e10) {
  stop("Mainland boundary looks fragmented. Inspect land_parts and kanto_union.")
}

# Intersect each prefecture with the mainland mask to remove detached islands.
pref_main <- suppressWarnings(st_intersection(kanto_prefectures, mainland))

# Try plot(st_geometry(pref_main)) to inspect the scope.

# 5. Spatial join: assign a prefecture to each point --------------------
projected_points <- st_transform(konbini_inventory$points, kanto_crs)

# st_intersects returns a list. Element i contains the row numbers of
# prefecture polygons touching point i. An empty element = outside scope.
prefecture_hits <- st_intersects(projected_points, pref_main)
keep <- lengths(prefecture_hits) > 0L

mainland_points <- projected_points[keep, ]
mainland_points$prefecture <- map_chr(
  prefecture_hits[keep],
  ~ paste(sort(pref_main$prefecture[.x]), collapse = " / ")
)

# Points exactly on a shared boundary are retained ONCE, with both names.
if (any(lengths(prefecture_hits[keep]) > 1L)) {
  warning("Some nodes touch multiple prefectures; retained with combined names.")
}
if (nrow(mainland_points) == 0) stop("No points within mainland scope.")

excluded_points <- projected_points[!keep, ]

# 6. Compare brands within each prefecture -------------------------------
# The denominator is ALL mapped convenience nodes in that prefecture,
# including unclassified brands. This is not sales or true market share.
mainland_table <- mainland_points |> st_drop_geometry() |> as_tibble()
counts <- mainland_table |>
  count(prefecture, brand_group, name = "mapped_nodes") |>
  group_by(prefecture) |>
  mutate(share_of_mapped_nodes = mapped_nodes / sum(mapped_nodes)) |>
  ungroup() |>
  arrange(prefecture, desc(mapped_nodes))

# 7. Save reusable local assets ------------------------------------------
boundary_checksum <- unname(tools::md5sum(boundary_file))
out <- path(konbini_inventory$directory, paste0("mainland-", boundary_checksum))
dir_create(out)

write_csv(counts, path(out, "prefecture-brand-shares.csv"))
mainland_table |>
  select(osm_node_id, brand_group, prefecture, lon, lat) |>
  write_csv(path(out, "mainland-points.csv"))

metadata_file <- paste0(boundary_file, ".metadata.rds")
boundary_metadata <- if (file_exists(metadata_file)) readRDS(metadata_file) else NULL

konbini_scope <- list(
  points = mainland_points,
  mask = mainland,
  prefectures = pref_main,
  counts = counts,
  directory = out,
  source_md5 = konbini_inventory$source_md5,
  boundary_md5 = boundary_checksum,
  boundary_path = as.character(path_real(boundary_file)),
  boundary_metadata = boundary_metadata,
  attribution = konbini_inventory$attribution,
  scope_rule = "Largest connected land polygon of the union of seven Kanto prefectures; no detached islands"
)
saveRDS(konbini_scope, path(out, "mainland-scope.rds"))

# 8. Explore! -----------------------------------------------------------
message("Mainland nodes: ", nrow(mainland_points),
        " / ", nrow(projected_points), " in original extract.")
print(counts, n = 40)

# View(prefecture_lookup)
# View(counts)
# View(excluded_points)
# ggplot() + geom_sf(data = pref_main, fill = NA) +
#   geom_sf(data = mainland_points, aes(colour = brand_group), size = 0.15)
