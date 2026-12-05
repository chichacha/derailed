# KONBINI / Shared research pantry (notebooks 02 and 03).

# Source this from a notebook after loading libraries and calling here::i_am().

# Sequential R code copied from notebook 01; no downloads or file writes.

# Notebook 01 remains unchanged as the original discovery notebook.



## Presentation

if (!requireNamespace("gt", quietly = TRUE)) {
  stop("Run install-table-packages manually, then render again.")
}

# Shared table design tokens. Keep the data itself unchanged.
table_font <- c("Noto Sans JP", "Hiragino Sans", "Yu Gothic", "sans-serif")
table_ink <- "#263e3c"
table_paper <- "#ffffff"
table_rule <- "#d8d1c3"
table_header <- "#efebe1"


# Change these two names to try different pairings.
plot_body_font <- "Noto Sans JP"
plot_title_font <- "Noto Serif JP"

# A local macOS alternative, if installed:
# plot_body_font <- "Osaka"
# plot_title_font <- "Osaka"

if (!requireNamespace("systemfonts", quietly = TRUE) ||
    !requireNamespace("ragg", quietly = TRUE)) {
  stop("Run the install-typography chunk manually first.")
}

available_fonts <- systemfonts::system_fonts() |>
  as_tibble()

missing_fonts <- setdiff(
  c(plot_body_font, plot_title_font),
  available_fonts$family
)

if (length(missing_fonts) > 0L) {
  stop("Missing font families: ", paste(missing_fonts, collapse = ", "),
       ". Run install-typography, or choose installed Japanese fonts.",
       " Restart R if newly downloaded fonts are not yet discovered.")
}

# Shared typography for both maps and analytical charts.
konbini_typography <- theme(
  text = element_text(family = plot_body_font, colour = "#263e3c"),
  plot.title = element_text(
    family = plot_title_font, face = "bold", size = 20,
    margin = margin(b = 7)
  ),
  plot.subtitle = element_text(size = 11, colour = "#586961",
                               margin = margin(b = 12)),
  plot.caption = element_text(size = 9, colour = "#586961",
                              margin = margin(t = 10)),
  plot.title.position = "plot",
  plot.caption.position = "plot",
  plot.background = element_rect(fill = "white", colour = NA),
  plot.margin = margin(14, 16, 14, 16)
)

konbini_chart_theme <- theme_minimal(
  base_family = plot_body_font, base_size = 12
) +
  konbini_typography +
  theme(panel.grid.minor = element_blank())

konbini_map_theme <- theme_void(
  base_family = plot_body_font, base_size = 12
) +
  konbini_typography +
  theme(legend.position = "none")

# Exploratory ggplots without an explicit theme use the chart theme.
theme_set(konbini_chart_theme)



## Source inventory

inventory_root <- here("data", "raw", "konbini-kanto")

if (!dir_exists(inventory_root)) {
  stop("Missing inventory directory. Run script 11 first.")
}

inventory_files <- dir_ls(inventory_root, recurse = TRUE, type = "file")
inventory_files <- inventory_files[path_file(inventory_files) == "inventory.rds"]

# Do not silently choose among different OSM snapshots.
if (length(inventory_files) != 1L) {
  stop("Expected one inventory.rds. Inspect inventory_files and explicitly select a snapshot.")
}

inventory_file <- inventory_files[1]
konbini_inventory <- readRDS(inventory_file)
konbini_points <- konbini_inventory$points

stopifnot(
  inherits(konbini_points, "sf"),
  all(c("osm_node_id", "brand_group") %in% names(konbini_points)),
  nrow(konbini_points) > 0L,
  !anyNA(konbini_points$osm_node_id),
  !anyDuplicated(konbini_points$osm_node_id),
  !is.na(st_crs(konbini_points))
)




## N03 source boundary


# Official January 1, 2026 N03 snapshot downloaded by script 12b.
tokyo_dir <- here("data", "raw", "boundaries", "japan",
                  "n03", "2026", "tokyo", "extracted")

if (!dir_exists(tokyo_dir)) {
  stop("Missing Tokyo boundaries. Run script 12b first.")
}

tokyo_files <- dir_ls(tokyo_dir, recurse = TRUE, type = "file")
tokyo_candidates <- tokyo_files[str_detect(str_to_lower(tokyo_files), "[.]geojson$")]

# Same preference as script 12b: GeoJSON, then shapefile.
if (length(tokyo_candidates) == 0L) {
  tokyo_candidates <- tokyo_files[str_detect(str_to_lower(tokyo_files), "[.]shp$")]
}

if (length(tokyo_candidates) != 1L) {
  stop("Expected one Tokyo boundary file. Inspect tokyo_files.")
}

tokyo_boundary_file <- tokyo_candidates[1]
n03_tokyo <- st_read(tokyo_boundary_file, quiet = TRUE)

stopifnot(
  all(c("N03_001", "N03_004", "N03_007") %in% names(n03_tokyo)),
  !is.na(st_crs(n03_tokyo))
)

research_inputs <- tibble(
  asset = c("KONBINI inventory", "MLIT N03 Tokyo boundary"),
  file = c(as.character(inventory_file), as.character(tokyo_boundary_file)),
  file_md5 = unname(tools::md5sum(file))
)




## Geography


# Select the municipal names ending in 区 within Tokyo.
# Cross-check against the 23 official ward codes.
tokyo_23_raw <- n03_tokyo |>
  filter(str_ends(N03_004, "区"))

ward_identities <- tokyo_23_raw |>
  st_drop_geometry() |>
  as_tibble() |>
  distinct(ward_code = as.character(N03_007),
           ward_name = N03_004) |>
  arrange(ward_code)

stopifnot(
  nrow(ward_identities) == 23L,
  !anyDuplicated(ward_identities$ward_name),
  setequal(ward_identities$ward_code, as.character(13101:13123))
)



# WGS 84 / UTM zone 54N: planar coordinates in metres.
tokyo_crs <- 32654L

tokyo_23 <- tokyo_23_raw |>
  st_transform(tokyo_crs) |>
  st_make_valid() |>
  group_by(ward_code = as.character(N03_007),
           ward_name = N03_004) |>
  summarise(.groups = "drop")

stopifnot(
  nrow(tokyo_23) == 23L,
  !anyDuplicated(tokyo_23$ward_code),
  all(st_is_valid(tokyo_23)),
  !any(st_is_empty(tokyo_23))
)



# Tokyo Porcelain — indigo, celadon, clay, ochre and warm stone.
# Assign a fixed colour to each official ward code, independent of row order.
ward_palette <- c(
  "13101" = "#597E91", # 千代田区
  "13102" = "#C4A16D", # 中央区
  "13103" = "#839D91", # 港区
  "13104" = "#B77F70", # 新宿区
  "13105" = "#A8B9C5", # 文京区
  "13106" = "#8D9E71", # 台東区
  "13107" = "#718AA7", # 墨田区
  "13108" = "#D2B8A0", # 江東区
  "13109" = "#4D807C", # 品川区
  "13110" = "#B7A278", # 目黒区
  "13111" = "#A2B4A4", # 大田区
  "13112" = "#788FA4", # 世田谷区
  "13113" = "#D0A197", # 渋谷区
  "13114" = "#658E83", # 中野区
  "13115" = "#C2B596", # 杉並区
  "13116" = "#8B9EB1", # 豊島区
  "13117" = "#D4C2A4", # 北区
  "13118" = "#9C827E", # 荒川区
  "13119" = "#739A9D", # 板橋区
  "13120" = "#A0AC83", # 練馬区
  "13121" = "#B48E60", # 足立区
  "13122" = "#ADBCC7", # 葛飾区
  "13123" = "#8FA39C"  # 江戸川区
)

stopifnot(
  setequal(names(ward_palette), tokyo_23$ward_code),
  !anyDuplicated(unname(ward_palette))
)



## Spatial assignment

konbini_projected <- konbini_points |>
  st_transform(st_crs(tokyo_23))

stopifnot(st_crs(konbini_projected) == st_crs(tokyo_23))

within_matches <- st_within(konbini_projected, tokyo_23)
intersect_matches <- st_intersects(konbini_projected, tokyo_23)

ward_match_audit <- tibble(
  osm_node_id = konbini_projected$osm_node_id,
  within_n = lengths(within_matches),
  intersects_n = lengths(intersect_matches)
) |>
  mutate(status = case_when(
    within_n > 1L ~ "Multiple interior matches",
    within_n == 1L ~ "Assigned",
    intersects_n > 0L ~ "Boundary only",
    TRUE ~ "Outside 23 wards"
  ))



# Stop rather than count a point in more than one ward.
stopifnot(!any(ward_match_audit$within_n > 1L))

tokyo_23_konbini <- konbini_projected |>
  st_join(tokyo_23, join = st_within, left = FALSE)

stopifnot(
  nrow(tokyo_23_konbini) > 0L,
  !anyDuplicated(tokyo_23_konbini$osm_node_id),
  nrow(tokyo_23_konbini) == sum(ward_match_audit$within_n == 1L)
)

tokyo_23_table <- tokyo_23_konbini |>
  st_drop_geometry() |>
  as_tibble()




## Curated ward summaries


# Start with all 23 wards, retaining even zero-count wards.
ward_counts <- ward_identities |>
  left_join(
    tokyo_23_table |>
      count(ward_code, ward_name, name = "konbini_count"),
    by = c("ward_code", "ward_name")
  ) |>
  mutate(konbini_count = replace_na(konbini_count, 0L)) |>
  arrange(desc(konbini_count), ward_code)

stopifnot(sum(ward_counts$konbini_count) == nrow(tokyo_23_table))


ward_brand_composition <- tokyo_23_table |>
  mutate(brand_group = coalesce(na_if(str_trim(brand_group), ""),
                                "Unclassified")) |>
  count(ward_code, ward_name, brand_group, name = "konbini_count") |>
  group_by(ward_code, ward_name) |>
  mutate(ward_total = sum(konbini_count),
         brand_share = konbini_count / ward_total) |>
  ungroup()

# Grain: one ward × observed brand group.
# Share denominator: all mapped convenience nodes in that ward.

brand_order <- c("7-Eleven", "FamilyMart", "Lawson", "Other", "Unclassified")

brand_colours <- c(
  "7-Eleven" = "#f4811f",
  "FamilyMart" = "#45a834",
  "Lawson" = "#0068b7",
  "Other" = "#bcb6a7",
  "Unclassified" = "#777b78"
)

ward_composition_simple <- ward_brand_composition |>
  mutate(
    brand_category = case_when(
      brand_group %in% c("7-Eleven", "FamilyMart", "Lawson", "Unclassified") ~ brand_group,
      TRUE ~ "Other"
    )
  ) |>
  group_by(ward_code, ward_name, brand_category) |>
  summarise(konbini_count = sum(konbini_count), .groups = "drop") |>
  left_join(
    ward_counts |> select(ward_code, ward_total = konbini_count),
    by = "ward_code"
  ) |>
  mutate(
    brand_share = konbini_count / ward_total,
    brand_category = factor(brand_category, levels = brand_order),
    ward_name = factor(ward_name, levels = rev(ward_counts$ward_name))
  )

share_check <- ward_composition_simple |>
  group_by(ward_code) |>
  summarise(total_share = sum(brand_share), .groups = "drop")

stopifnot(all(abs(share_check$total_share - 1) < 1e-8))



## Shared map attribution

konbini_attribution <- "© OpenStreetMap contributors · ODbL 1.0 | MLIT N03 · CC BY 4.0"
