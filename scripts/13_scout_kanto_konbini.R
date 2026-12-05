# KONBINI / 03 — Scout Desert, Dessert and Oasis
# Run from the repo root after script 12. R-only analysis, no published art.
# Read top to bottom or run individual sections in RStudio.

library(tidyverse)
library(fs)
library(sf)

# 1. Settings and inputs ------------------------------------------------
if (!exists("konbini_scope")) {
  source("scripts/12_scope_kanto_konbini.R")
}

# How far apart are our sampling points? How big is a Dessert search circle?
# Change these defaults, or set the existing environment variables.
grid_m <- as.numeric(Sys.getenv("KONBINI_GRID_M", "2000"))
radius_m <- as.numeric(Sys.getenv("KONBINI_RADIUS_M", "1000"))
top_n <- as.integer(Sys.getenv("KONBINI_TOP", "30"))
stopifnot(
  is.finite(grid_m), grid_m > 0,
  is.finite(radius_m), radius_m > 0,
  is.finite(top_n), top_n >= 1
)

mainland_points <- konbini_scope$points
mainland <- konbini_scope$mask

# Script 12 has already projected these to metres (UTM zone 54N).
stopifnot(nrow(mainland_points) >= 3, !st_is_longlat(mainland_points))
out <- path(
  konbini_scope$directory,
  paste0("scout-grid", grid_m, "-radius", radius_m)
)
dir_create(out)

# 2. Create sampling points across mainland Kanto -----------------------
# Think of a regular lattice laid over a map. Only centres inside land
# are retained. At 2 km spacing, we sample roughly one point per 4 km².
# These locations are not necessarily roads or inhabited places.
grid_centres <- st_make_grid(mainland, cellsize = grid_m, what = "centers")
grid_centres <- grid_centres[lengths(st_intersects(grid_centres, mainland)) > 0]
stopifnot(length(grid_centres) > 0)

grid <- st_sf(
  grid_id = seq_along(grid_centres),
  geometry = grid_centres
)

# 3. DESERT: distance to the nearest store -------------------------------
# st_nearest_feature returns the row number of the nearest mapped store
# for each grid point. It does NOT return a distance.
nearest_store <- st_nearest_feature(grid, mainland_points)

# by_element = TRUE computes paired distances (one per grid point),
# instead of a huge matrix of every possible point/store combination.
nearest_distance <- st_distance(
  grid,
  mainland_points[nearest_store, ],
  by_element = TRUE
)

# Boundary distance helps identify cases where a store just OUTSIDE
# our chosen study region might be closer than any store inside.
boundary_distance <- st_distance(grid, st_boundary(mainland))

grid <- grid |>
  mutate(
    nearest_node = mainland_points$osm_node_id[nearest_store],
    nearest_brand = mainland_points$brand_group[nearest_store],
    nearest_m = as.numeric(nearest_distance),
    boundary_m = as.numeric(boundary_distance),
    desert_edge_sensitive = boundary_m <= nearest_m
  )

# This is an approximate largest-empty-circle search using grid centres,
# not an exact geometric solution. Smaller grid spacing = finer search.

# 4. DESSERT: abundance within a radius ---------------------------------
# Draw a circle around each sampling point. Count mapped store nodes
# inside that circle, then count distinct brand labels (excluding Unknown).
#
# We first search using a spatial index and slightly oversized polygon
# buffers. The extra 0.1% compensates for the polygon approximation of a
# circle. We then calculate exact straight-line distances for candidates.
store_xy <- st_coordinates(mainland_points)
grid_xy <- st_coordinates(grid)

grid$nodes_in_radius <- 0L
grid$brand_groups_in_radius <- 0L

# Batching limits memory use, particularly if you reduce grid spacing.
# Each iteration handles up to 1,000 grid points.
for (start in seq(1L, nrow(grid), by = 1000L)) {
  ids <- seq.int(start, min(start + 999L, nrow(grid)))

  search_circles <- st_buffer(
    st_geometry(grid[ids, ]),
    dist = radius_m * 1.001,
    nQuadSegs = 30
  )

  # A list of candidate store row numbers, one list element per circle.
  candidates <- st_intersects(search_circles, mainland_points)

  # map2 pairs each candidate list with its corresponding grid row.
  # The Pythagorean theorem removes any candidates outside the exact radius.
  nearby <- map2(candidates, ids, ~ {
    delta_x <- store_xy[.x, 1] - grid_xy[.y, 1]
    delta_y <- store_xy[.x, 2] - grid_xy[.y, 2]
    .x[delta_x^2 + delta_y^2 <= radius_m^2]
  })

  grid$nodes_in_radius[ids] <- lengths(nearby)
  grid$brand_groups_in_radius[ids] <- map_int(nearby, ~ {
    brands <- mainland_points$brand_group[.x]
    n_distinct(brands[brands != "Unclassified"])
  })
}

# Same edge caution as Desert: external stores are excluded.
grid$dessert_edge_sensitive <- grid$boundary_m <= radius_m

# 5. Rank the grid points ------------------------------------------------
# Convert coordinates back to longitude/latitude for OSM map links.
grid_lonlat <- st_coordinates(st_transform(grid, 4326))
grid <- grid |>
  mutate(
    lon = grid_lonlat[, 1],
    lat = grid_lonlat[, 2],
    osm_link = sprintf(
      "https://www.openstreetmap.org/?mlat=%.6f&mlon=%.6f#map=15/%.6f/%.6f",
      lat, lon, lat, lon
    )
  )

grid_metrics <- grid |> st_drop_geometry() |> as_tibble()

# Desert = furthest nearest neighbour.
# Dessert = most stores, using brand diversity to break ties.
desert <- grid_metrics |>
  arrange(desc(nearest_m), grid_id) |>
  slice_head(n = top_n)

dessert <- grid_metrics |>
  arrange(desc(nodes_in_radius), desc(brand_groups_in_radius), grid_id) |>
  slice_head(n = top_n)

write_csv(grid_metrics, path(out, "grid-metrics.csv"))
write_csv(desert, path(out, "desert-shortlist.csv"))
write_csv(dessert, path(out, "dessert-shortlist.csv"))

# At this point you can already explore:
# View(desert)
# View(dessert)
# ggplot(grid) + geom_sf(aes(colour = nearest_m))

# 6. OASIS: prepare the Voronoi generator points -------------------------
# Voronoi requires one generator per distinct coordinate.
# Multiple OSM nodes may be at exactly the same location. We retain
# their count and label conflicting brand groups as "Mixed".
# This is a geometric grouping, NOT a physical-store deduplication.
site_table <- mainland_points |>
  st_drop_geometry() |>
  as_tibble() |>
  transmute(
    osm_node_id, brand_group,
    easting = store_xy[, 1],
    northing = store_xy[, 2]
  ) |>
  group_by(easting, northing) |>
  summarise(
    osm_node_id = first(osm_node_id),
    mapped_nodes = n(),
    brand_group = if (n_distinct(brand_group) == 1L) first(brand_group) else "Mixed",
    .groups = "drop"
  ) |>
  mutate(site_id = row_number())

sites <- st_as_sf(site_table, coords = c("easting", "northing"),
                  crs = st_crs(mainland_points))
stopifnot(nrow(sites) >= 3)

# 7. Generate and label Voronoi cells -----------------------------------
# A Voronoi cell contains locations closer to its generator than any
# other generator, using straight-line distance.
#
# st_union combines all the points into one geometry so GEOS builds ONE
# tessellation for the entire set. The envelope extends cells far enough
# to cover the mainland mask; the actual clipping happens afterwards.
envelope <- st_as_sfc(st_bbox(mainland))
voronoi_geometry <- st_union(st_geometry(sites)) |>
  st_voronoi(envelope = envelope) |>
  st_collection_extract("POLYGON") |>
  st_cast("POLYGON")

# GEOS does not guarantee that cell order matches input point order.
# Spatially identify the generating point for each polygon BEFORE clipping.
cell_hits <- st_intersects(voronoi_geometry, sites)

if (length(voronoi_geometry) != nrow(sites) ||
    any(lengths(cell_hits) != 1L)) {
  stop("Voronoi site assignment is ambiguous. Inspect cell_hits and sites.")
}
site_rows <- unlist(cell_hits, use.names = FALSE)
stopifnot(!anyDuplicated(site_rows))

cells <- st_sf(
  site_id = sites$site_id[site_rows],
  geometry = voronoi_geometry
)

# 8. Clip the tessellation to mainland and measure area ------------------
# Without clipping, coastal cells can extend over the ocean.
# A clipped cell may have several pieces: merge them by generating site.
cells <- suppressWarnings(st_intersection(cells, mainland))
cells <- cells[!st_is_empty(cells) & st_dimension(cells) == 2, ]

cells <- cells |>
  group_by(site_id) |>
  summarise(do_union = TRUE, .groups = "drop") |>
  mutate(area_km2 = as.numeric(st_area(geometry)) / 1e6)

# The largest territories belong to the most geometrically isolated sites.
# These are NOT actual catchments. External stores and mapping gaps can
# make territories near the study boundary appear larger than reality.
site_lonlat <- st_coordinates(st_transform(sites, 4326))

oasis <- sites |>
  st_drop_geometry() |>
  as_tibble() |>
  mutate(lon = site_lonlat[, 1], lat = site_lonlat[, 2]) |>
  left_join(st_drop_geometry(cells), by = "site_id") |>
  mutate(
    osm_link = sprintf(
      "https://www.openstreetmap.org/?mlat=%.6f&mlon=%.6f#map=15/%.6f/%.6f",
      lat, lon, lat, lon
    )
  ) |>
  arrange(desc(area_km2), site_id)

# 9. Save results locally ------------------------------------------------
write_csv(oasis, path(out, "oasis-all-sites.csv"))
write_csv(slice_head(oasis, n = top_n), path(out, "oasis-shortlist.csv"))

# This list is the same public R interface as the previous version.
# RDS keeps the spatial geometry intact for future stories and experiments.
konbini_scout <- list(
  grid = grid,
  desert = desert,
  dessert = dessert,
  sites = sites,
  voronoi = cells,
  oasis = oasis,
  directory = out,
  grid_m = grid_m,
  radius_m = radius_m,
  source_md5 = konbini_scope$source_md5,
  boundary_md5 = konbini_scope$boundary_md5,
  attribution = konbini_scope$attribution,
  interpretation = paste(
    "Mapped-node analysis; projected straight-line distances;",
    "mainland-only sites; grid approximation;",
    "not market share, accessibility or actual service areas."
  )
)
saveRDS(konbini_scout, path(out, "scout-result.rds"))

# 10. Explore! ----------------------------------------------------------
message("Desert candidates:")
desert |> select(lat, lon, nearest_m, desert_edge_sensitive) |> print(n = 10)

message("Dessert candidates:")
dessert |> select(lat, lon, nodes_in_radius, brand_groups_in_radius) |> print(n = 10)

message("Oasis candidates:")
oasis |> select(lat, lon, brand_group, area_km2) |> print(n = 10)

message("Local results: ", out)

# View(desert)
# View(dessert)
# View(oasis)
# ggplot(cells) + geom_sf(aes(fill = area_km2), colour = NA)
