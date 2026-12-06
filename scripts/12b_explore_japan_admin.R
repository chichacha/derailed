# JAPAN / N03 — Administrative boundaries (行政区域データ)
# Source: MLIT 国土数値情報, snapshot 2026-01-01, CC BY 4.0.
# https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N03-2026.html
# Run from the repository root, one section at a time.
# Independent of KONBINI and the OSM PBF. No website output.

library(tidyverse)
library(fs)
library(sf)

# 1. Choose prefectures and prepare download paths -----------------------
# Prefecture codes are identifiers, not quantities. Keep them as strings.
# To add another prefecture later, extend this table with its code.
n03_year <- 2026L
n03_date <- as.Date("2026-01-01")
n03_root <- path("data", "raw", "boundaries", "japan", "n03", n03_year)
n03_source <- "https://nlftp.mlit.go.jp/ksj/gml/data/N03/N03-2026"

n03_downloads <- tribble(
  ~prefecture_code, ~prefecture_name, ~folder,
  "13", "東京都", "tokyo",
  "14", "神奈川県", "kanagawa"
) |>
  mutate(
    filename = str_c("N03-", format(n03_date, "%Y%m%d"),
                     "_", prefecture_code, "_GML.zip"),
    url = str_c(n03_source, "/", filename),
    directory = path(n03_root, folder),
    archive = path(directory, filename),
    extracted = path(directory, "extracted")
  )

print(n03_downloads, width = Inf)

# 2. Download and extract the original archives -------------------------
# Preserve the ZIP and all its original contents, including metadata.
# Re-running the script reuses a valid local ZIP rather than downloading again.
for (i in seq_len(nrow(n03_downloads))) {
  archive <- n03_downloads$archive[i]
  directory <- n03_downloads$directory[i]
  extracted <- n03_downloads$extracted[i]

  dir_create(directory)
  dir_create(extracted)

  if (!file_exists(archive)) {
    message("Downloading ", n03_downloads$prefecture_name[i])
    # Download into a temporary path first, so incomplete files are not cached.
    partial <- str_c(archive, ".part")
    status <- download.file(n03_downloads$url[i], partial,
                            mode = "wb", method = "libcurl")
    if (status != 0L || !file_exists(partial)) {
      stop("Download failed: ", n03_downloads$url[i])
    }
    # Validate the ZIP directory before promoting it to the cache.
    entries <- utils::unzip(partial, list = TRUE)
    if (nrow(entries) == 0L) stop("Empty or invalid ZIP: ", partial)
    file_move(partial, archive)
  } else {
    message("Reusing ", archive)
  }

  entries <- utils::unzip(archive, list = TRUE)
  if (nrow(entries) == 0L) stop("Invalid ZIP: ", archive)
  utils::unzip(archive, exdir = extracted, overwrite = TRUE)
}

# Record the exact source archives and their fingerprints.
n03_manifest <- n03_downloads |>
  mutate(
    snapshot_date = n03_date,
    md5 = unname(tools::md5sum(archive)),
    attribution = "国土交通省 国土数値情報（行政区域データ）2026年版 / CC BY 4.0"
  )

write_csv(n03_manifest, path(n03_root, "download-manifest.csv"))

# 3. Discover the actual files and read the boundary geometry -----------
# Prefer GeoJSON (easy to read with sf); fall back to shapefile if necessary.
# Do not silently choose between multiple candidate boundary datasets.
n03_geo_files <- character(nrow(n03_downloads))
for (i in seq_len(nrow(n03_downloads))) {
  files <- dir_ls(n03_downloads$extracted[i], recurse = TRUE, type = "file")
  candidates <- files[str_detect(str_to_lower(files), "[.]geojson$")]
  if (length(candidates) == 0L) {
    candidates <- files[str_detect(str_to_lower(files), "[.]shp$")]
  }
  if (length(candidates) != 1L) {
    print(files)
    stop("Expected one boundary file in ", n03_downloads$extracted[i],
         "; inspect the archive contents before proceeding.")
  }
  n03_geo_files[i] <- candidates[1]
}

n03_downloads <- n03_downloads |>
  mutate(geometry_file = n03_geo_files)

# These two source-aligned sf objects preserve the original N03 field names.
n03_tokyo <- st_read(n03_downloads$geometry_file[
  n03_downloads$prefecture_code == "13"
], quiet = TRUE)

n03_kanagawa <- st_read(n03_downloads$geometry_file[
  n03_downloads$prefecture_code == "14"
], quiet = TRUE)

names(n03_tokyo)
names(n03_kanagawa)
print(st_crs(n03_tokyo))
print(st_crs(n03_kanagawa))
print(table(st_geometry_type(n03_tokyo)))
print(table(st_geometry_type(n03_kanagawa)))

# 4. Explore administrative attributes without changing the source -------
# N03_001: prefecture; N03_002: Hokkaido subprefecture; N03_003: district
# N03_004: municipality / Tokyo special ward
# N03_005: designated-city administrative ward
# N03_007: five-digit administrative area code
# One source polygon feature is NOT necessarily one municipality.
# Multiple polygons (e.g. islands) can share an administrative code.
required <- c("N03_001", "N03_003", "N03_004", "N03_005", "N03_007")
stopifnot(
  all(required %in% names(n03_tokyo)),
  all(required %in% names(n03_kanagawa)),
  nrow(n03_tokyo) > 0L,
  nrow(n03_kanagawa) > 0L
)

n03_admin_table <- bind_rows(
  st_drop_geometry(n03_tokyo),
  st_drop_geometry(n03_kanagawa)
) |>
  transmute(
    prefecture = N03_001,
    district = N03_003,
    municipality = N03_004,
    ward = N03_005,
    admin_code = na_if(str_trim(as.character(N03_007)), "")
  ) |>
  count(prefecture, district, municipality, ward, admin_code,
        name = "polygon_features") |>
  arrange(prefecture, municipality, ward)

# Observe duplicated ward names rather than treating them as duplicate entities.
n03_repeated_wards <- n03_admin_table |>
  filter(!is.na(ward), ward != "") |>
  group_by(prefecture, ward) |>
  filter(n_distinct(municipality) > 1L) |>
  ungroup()

print(n03_repeated_wards, n = Inf)
# View(n03_admin_table)
# View(n03_repeated_wards)

# 5. First geographic portraits -----------------------------------------
# Leave islands and all source geometry intact for now.
# These are exploratory maps, not a processed mainland mask.
n03_tokyo_map <- ggplot(n03_tokyo) +
  geom_sf(aes(fill = N03_004), colour = "white", linewidth = 0.1) +
  theme_void() +
  theme(legend.position = "none") +
  labs(title = "東京都", subtitle = "Municipal and special-ward boundaries",
       caption = "Source: MLIT N03, 2026-01-01 · CC BY 4.0")

n03_kanagawa_map <- ggplot(n03_kanagawa) +
  geom_sf(aes(fill = N03_004), colour = "white", linewidth = 0.1) +
  theme_void() +
  theme(legend.position = "none") +
  labs(title = "神奈川県", subtitle = "Municipal boundaries and ward outlines",
       caption = "Source: MLIT N03, 2026-01-01 · CC BY 4.0")

# Run these individually when ready:
# print(n03_tokyo_map)
# print(n03_kanagawa_map)
# We will explore geometry validity, dissolve by administrative code,
# mainland masks and spatial joins separately, after inspecting the source.
