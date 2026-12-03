# Urban Fingerprints — reproducible geometry preparation
# From repository root: Rscript scripts/05_prepare_urban_fingerprints.R
# Optional: --refresh to re-query OSM; --self-test to check geometry without network.
# Install once: install.packages(c("osmdata", "sf", "jsonlite"))
suppressPackageStartupMessages({
  library(sf)
  library(osmdata)
  library(jsonlite)
})

# A study area is a centre + a metric window, not a municipal boundary.
# Add future neighbourhoods here without changing the pipeline.
study_areas <- data.frame(
  id = "victoria-inner-harbour",
  city = "Victoria",
  label = "Inner Harbour",
  lon = -123.3707, lat = 48.424666,
  epsg = 32610L, extent_km = 8,
  stringsAsFactors = FALSE
)
# Broad motor-road network plus optional non-motorized paths.
road_groups <- list(
  arterial = c("motorway", "motorway_link", "trunk", "trunk_link",
               "primary", "primary_link", "secondary", "secondary_link"),
  collector = c("tertiary", "tertiary_link"),
  local = c("residential", "living_street", "unclassified", "road"),
  service = c("service"),
  path = c("pedestrian", "footway", "cycleway", "path", "steps", "track")
)
classes <- names(road_groups)
classify <- function(highway) {
  match_class <- vapply(highway, function(h) {
    ix <- which(vapply(road_groups, function(g) !is.na(h) && h %in% g, logical(1)))
    if (length(ix)) ix[1] - 1L else NA_integer_
  }, integer(1))
  unname(match_class)
}
window_for <- function(area) {
  centre <- st_sfc(st_point(c(area$lon, area$lat)), crs = 4326)
  centre <- st_coordinates(st_transform(centre, area$epsg))[1, 1:2]
  half <- area$extent_km * 500
  bbox <- st_bbox(c(xmin = unname(centre[1]-half), ymin = unname(centre[2]-half),
                    xmax = unname(centre[1]+half), ymax = unname(centre[2]+half)),
                  crs = st_crs(area$epsg))
  list(centre = unname(centre), polygon = st_as_sfc(bbox), half = half)
}
# One segment per pair of adjacent OSM vertices after clipping.
# Coordinates are local metres, x east, y north. Bearing is axial grid-north
# (0=N/S, 90=E/W), modulo 180; this is not a true-north compass bearing.
segment_lines <- function(lines, centre) {
  pieces <- lapply(seq_len(nrow(lines)), function(i) {
    xy <- st_coordinates(st_geometry(lines)[[i]])[, 1:2, drop = FALSE]
    if (nrow(xy) < 2) return(NULL)
    a <- sweep(xy[-nrow(xy), , drop=FALSE], 2, centre)
    b <- sweep(xy[-1, , drop=FALSE], 2, centre)
    dx <- b[,1] - a[,1]; dy <- b[,2] - a[,2]
    len <- sqrt(dx^2 + dy^2)
    bearing <- (atan2(dx, dy) * 180 / pi) %% 180
    keep <- is.finite(len) & len > 0.01
    # x1,y1,x2,y2,class_id,length_m,orientation_deg
    cbind(a, b, lines$class_id[i], len, bearing)[keep, , drop=FALSE]
  })
  out <- do.call(rbind, pieces)
  if (is.null(out) || !nrow(out)) stop("No nonzero road segments in study area.")
  unname(out)
}
prepare_city <- function(area, refresh=FALSE, root=".") {
  stopifnot(nrow(area)==1, area$extent_km > 0)
  win <- window_for(area)
  # Slightly larger query rectangle catches roads near the projected boundary.
  query_poly <- st_buffer(win$polygon, 250)
  bb <- st_bbox(st_transform(query_poly, 4326))
  query_bbox <- unname(as.numeric(bb[c("xmin","ymin","xmax","ymax")]))
  q <- opq(bbox=query_bbox, timeout=180) |>
    add_osm_feature(key="highway", value=unlist(road_groups, use.names=FALSE))
  cache_dir <- file.path(root, "data", "raw", "urban-fingerprints")
  dir.create(cache_dir, recursive=TRUE, showWarnings=FALSE)
  cache <- file.path(cache_dir, paste0(area$id, "-", area$extent_km, "km.rds"))
  query_text <- opq_string(q)
  entry <- if (!refresh && file.exists(cache)) readRDS(cache) else NULL
  if (is.null(entry) || !identical(entry$query, query_text)) {
    message("Fetching OSM geometry: ", area$id)
    result <- osmdata_sf(q, quiet=FALSE)
    if (is.null(result$osm_lines) || !nrow(result$osm_lines)) stop("OSM returned no lines.")
    entry <- list(query=query_text, retrieved_at=format(Sys.time(), "%Y-%m-%dT%H:%M:%SZ", tz="UTC"),
                  osm_metadata=result$meta, lines=result$osm_lines)
    saveRDS(entry, cache)
  } else message("Using cached OSM snapshot: ", cache)
  roads <- entry$lines
  roads$class_id <- classify(roads$highway)
  roads <- roads[!is.na(roads$class_id), c("osm_id","highway","class_id")]
  roads <- st_transform(roads, area$epsg)
  # Clip in metres, not degrees, then explode disjoint pieces into lines.
  clipped <- suppressWarnings(st_intersection(roads, win$polygon))
  clipped <- clipped[!st_is_empty(clipped) & st_dimension(clipped)==1, ]
  clipped <- suppressWarnings(st_collection_extract(clipped, "LINESTRING", warn=FALSE))
  clipped <- suppressWarnings(st_cast(clipped, "LINESTRING", warn=FALSE))
  if (!nrow(clipped)) stop("No roads after clipping.")
  seg <- segment_lines(clipped, win$centre)
  stopifnot(ncol(seg)==7L, all(is.finite(seg)), all(abs(seg[,1:4]) <= win$half+0.05),
            all(seg[,5] %in% (seq_along(classes)-1L)),
            all(seg[,6]>0), all(seg[,7]>=0 & seg[,7]<180))
  meta <- list(schema_version=1L, id=area$id, city=area$city, label=area$label,
               centre=list(lon=area$lon, lat=area$lat), epsg=area$epsg,
               extent_m=area$extent_km*1000, retrieved_at=entry$retrieved_at,
               source="OpenStreetMap", license="ODbL 1.0",
               attribution="© OpenStreetMap contributors",
               attribution_url="https://www.openstreetmap.org/copyright",
               orientation="Axial grid-north degrees, modulo 180",
               columns=c("x1","y1","x2","y2","class_id","length_m","orientation_deg"),
               classes=classes, highway_groups=road_groups,
               segment_count=nrow(seg), total_length_m=sum(seg[,6]))
  # Keep a lineage-preserving clipped asset locally; publish only compact rendering JSON.
  saveRDS(list(metadata=meta, clipped=clipped), file.path(cache_dir,paste0(area$id,"-clipped.rds")))
  outdir <- file.path(root,"experiments","urban-fingerprints","data")
  dir.create(outdir, recursive=TRUE, showWarnings=FALSE)
  path <- file.path(outdir,paste0(area$id,".json"))
  tmp <- tempfile(tmpdir=outdir)
  write_json(list(meta=meta, segments=seg), tmp, auto_unbox=TRUE, digits=3, matrix="rowmajor")
  if (!file.rename(tmp,path)) { if (!file.copy(tmp,path,overwrite=TRUE)) stop("Cannot publish JSON."); unlink(tmp) }
  message("Wrote ", path, " | ", nrow(seg), " segments | ", round(sum(seg[,6])/1000,1), " km")
  invisible(meta)
}
self_test <- function() {
  g <- st_sfc(st_linestring(matrix(c(0,0,0,100,100,100,0,0),ncol=2,byrow=TRUE)),crs=32610)
  x <- st_sf(class_id=2L, geometry=g)
  z <- segment_lines(x,c(0,0))
  stopifnot(nrow(z)==3, isTRUE(all.equal(z[,7], c(0,90,45))),
            identical(classify(c("primary","tertiary","residential","service","footway","construction")),c(0L,1L,2L,3L,4L,NA_integer_)))
  message("Geometry and classification self-test passed.")
}
args <- commandArgs(trailingOnly=TRUE)
if ("--self-test" %in% args) {
  self_test()
} else {
  self_test()
  for (i in seq_len(nrow(study_areas))) prepare_city(study_areas[i,,drop=FALSE], refresh="--refresh" %in% args)
}
