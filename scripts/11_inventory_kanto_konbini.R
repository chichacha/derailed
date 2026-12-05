# KONBINI / 01 — Discover the convenience stores in our OSM snapshot
# Run from the repository root. Work through the numbered sections in RStudio.
# This script reads POINTS ONLY: one OSM node is not necessarily one real store.
# No new OSM download, website output, or custom functions.

library(tidyverse)
library(fs)
library(sf)
library(osmextract)

# 1. Set up paths ---------------------------------------------------------
# We share the original PBF with Urban Cutouts and Urban Fingerprints.
konbini_pbf <- Sys.getenv(
  "KONBINI_PBF",
  path("data", "raw", "osm", "kanto", "kanto-latest.osm.pbf")
)
konbini_root <- path("data", "raw", "konbini-kanto")

if (!file_exists(konbini_pbf)) {
  stop("PBF not found: ", konbini_pbf, ". Set KONBINI_PBF to its local path.")
}

# MD5 fingerprints the input file. A different snapshot gets a different
# output folder, preventing us from mixing observations from two dates.
checksum <- unname(tools::md5sum(konbini_pbf))
out <- path(konbini_root, paste0("points-v1-", checksum))
dir_create(out)
cache <- path(out, "inventory.rds")

# 2. Read the existing inventory OR extract it once ----------------------
# Reuse the existing RDS, including its original extracted attributes.
# Always rerun the lightweight column cleanup and classification below.
# This also repairs inventories cached by the earlier script.
if (file_exists(cache)) {
  message("Reusing ", cache)
  konbini_inventory <- readRDS(cache)
  konbini_points <- konbini_inventory$points
} else {

  # OSM stores attributes as key/value tags. Ask osmextract to expose the
  # tags we need as named columns, then use SQL to select convenience nodes.
  # The first translation can take time and create a large local GeoPackage.
  konbini_tags <- c(
    "shop", "brand", "brand:wikidata", "operator",
    "name:en", "opening_hours"
  )

  konbini_points <- oe_read(
    konbini_pbf,
    layer = "points",
    extra_tags = konbini_tags,
    query = "SELECT * FROM points WHERE shop = 'convenience'",
    quiet = FALSE
  )

}

# 2b. Reconcile OSM tag names with GDAL column names --------------------
# OSM uses colons in tag keys, but GDAL can replace them with underscores.
# An earlier script accidentally added empty colon-named columns.
# Prefer the extracted underscore columns; use the colon variants only
# as a fallback if they contain values. Keep one column per attribute.
for (tag in c("name_en", "name:en", "brand_wikidata", "brand:wikidata")) {
  if (!tag %in% names(konbini_points)) {
    konbini_points[[tag]] <- NA_character_
  }
}

konbini_points <- konbini_points |>
  mutate(
    name_en = coalesce(
      na_if(str_trim(as.character(name_en)), ""),
      na_if(str_trim(as.character(.data[["name:en"]])), "")
    ),
    brand_wikidata = coalesce(
      na_if(str_trim(as.character(brand_wikidata)), ""),
      na_if(str_trim(as.character(.data[["brand:wikidata"]])), "")
    )
  ) |>
  select(-all_of(c("name:en", "brand:wikidata")))

# Use the actual R column names from this point onward.
required <- c(
  "osm_id", "name", "brand", "name_en", "brand_wikidata",
  "operator", "shop", "opening_hours"
)

for (tag in setdiff(required, names(konbini_points))) {
  konbini_points[[tag]] <- NA_character_
}

konbini_points <- konbini_points |>
  filter(!st_is_empty(st_geometry(konbini_points))) |>
  mutate(osm_node_id = as.character(osm_id))

stopifnot(
  nrow(konbini_points) > 0,
  !anyNA(konbini_points$osm_node_id),
  !anyDuplicated(konbini_points$osm_node_id)
)

# 3. Define that: how do we identify a brand? ----------------------------
# Prefer the explicit brand tag; if blank, inspect Japanese/English names.
# Rules are provisional and order matters: recognize Lawson sub-brands
# BEFORE generic Lawson. Do not overwrite the original source attributes.
konbini_points <- konbini_points |>
  mutate(
    brand_text = str_trim(coalesce(as.character(brand), "")),
    name_text = str_c(
      str_trim(coalesce(as.character(name), "")),
      str_trim(coalesce(as.character(name_en), "")),
      sep = " "
    ),
    brand_search = str_to_lower(
      if_else(brand_text != "", brand_text, name_text)
    ),
    brand_group = case_when(
      str_detect(brand_search, "ローソン[[:space:]]*(ストア)?[[:space:]]*100|lawson[[:space:]]*(store)?[[:space:]]*100") ~ "Lawson Store 100",
      str_detect(brand_search, "ナチュラルローソン|natural[[:space:]]*lawson") ~ "Natural Lawson",
      str_detect(brand_search, "セブン[[:space:]・-]*イレブン|7[[:space:]‐‑–-]*eleven|seven[[:space:]‐‑–-]*eleven") ~ "7-Eleven",
      str_detect(brand_search, "ファミリーマート|family[[:space:]]*mart") ~ "FamilyMart",
      str_detect(brand_search, "ローソン|lawson") ~ "Lawson",
      str_detect(brand_search, "ミニストップ|mini[[:space:]]*stop") ~ "Mini Stop",
      str_detect(brand_search, "デイリーヤマザキ|daily[[:space:]]*yamazaki") ~ "Daily Yamazaki",
      str_detect(brand_search, "セイコーマート|seicomart") ~ "Seicomart",
      str_detect(brand_search, "ニューデイズ|new[[:space:]]*days") ~ "NewDays",
      str_detect(brand_search, "ポプラ|poplar") ~ "Poplar",
      str_detect(brand_search, "セーブオン|save[[:space:]]*on") ~ "Save On",
      brand_text != "" ~ brand_text,
      TRUE ~ "Unclassified"
    ),
    brand_evidence = case_when(
      brand_text != "" ~ "brand",
      brand_group != "Unclassified" ~ "name heuristic",
      TRUE ~ "unclassified"
    )
  ) |>
  select(-brand_text, -name_text, -brand_search)

# EPSG:4326 = longitude/latitude in degrees. Handy for maps and OSM links.
# Later scripts use a projected CRS for distances in metres.
konbini_points <- st_transform(konbini_points, 4326)
xy <- st_coordinates(konbini_points)
konbini_points <- konbini_points |>
  mutate(lon = xy[, 1], lat = xy[, 2])

# 4. Explore the attributes ---------------------------------------------
# sf = a data frame with a geometry column. Drop geometry only when doing
# ordinary tabular analysis. as_tibble enables print(n = Inf).
konbini_table <- konbini_points |>
  st_drop_geometry() |>
  as_tibble()

brand_counts <- konbini_table |>
  count(brand_group, sort = TRUE, name = "mapped_nodes")

raw_brand_counts <- konbini_table |>
  count(brand, sort = TRUE, name = "mapped_nodes")

tag_missingness <- konbini_table |>
  summarise(across(
    all_of(required),
    ~ sum(is.na(.x) | str_trim(as.character(.x)) == "")
  )) |>
  pivot_longer(everything(), names_to = "tag", values_to = "missing_nodes")

# 5. Cache intermediate data locally -----------------------------------
# RDS preserves the sf geometry, CRS and metadata. CSV is convenient for
# inspection. data/raw/ is gitignored; nothing here goes to the website.
write_csv(brand_counts, path(out, "brand-counts-all-extract.csv"))
write_csv(raw_brand_counts, path(out, "raw-brand-counts.csv"), na = "")
write_csv(tag_missingness, path(out, "tag-missingness.csv"))
konbini_table |>
  select(osm_node_id, name, brand, name_en, brand_wikidata,
         operator, opening_hours, brand_group, brand_evidence, lon, lat) |>
  write_csv(path(out, "point-inventory.csv"), na = "")

konbini_inventory <- list(
  points = konbini_points,
  brand_counts = brand_counts,
  raw_brand_counts = raw_brand_counts,
  missing = tag_missingness,
  directory = out,
  source_md5 = checksum,
  source_path = as.character(path_real(konbini_pbf)),
  grain = "One mapped OSM node with shop=convenience; not a verified store census",
  attribution = "© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright"
)
saveRDS(konbini_inventory, cache)

# 6. Explore in RStudio --------------------------------------------------
# These objects also exist when the inventory was loaded from cache.
konbini_points <- konbini_inventory$points
konbini_table <- konbini_points |> st_drop_geometry() |> as_tibble()
brand_counts <- as_tibble(konbini_inventory$brand_counts)
raw_brand_counts <- as_tibble(konbini_inventory$raw_brand_counts)
tag_missingness <- as_tibble(konbini_inventory$missing)

print(brand_counts, n = Inf)
print(tag_missingness, n = Inf)
message("Mapped convenience nodes (before mainland mask): ", nrow(konbini_points))

# Try these in the console:
# View(konbini_table)
# View(raw_brand_counts)
# konbini_table |> count(brand_evidence)
# ggplot(konbini_points) + geom_sf(aes(colour = brand_group), size = 0.2)
