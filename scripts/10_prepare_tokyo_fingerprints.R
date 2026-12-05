# Urban Fingerprints Tokyo — reproducible road geometry preparation
# Derived from Edition 01; run from repository root.
# Shares Kanto PBF and artistic centres with Urban Cutouts Tokyo.
suppressPackageStartupMessages({
  library(sf)
  library(jsonlite)
})

source("scripts/tokyo_study_areas.R",local=TRUE)
study_areas <- transform(tokyo_study_areas, epsg=32654L, extent_km=4,
  pbf_url="https://download.geofabrik.de/asia/japan/kanto-latest.osm.pbf",
  centre_source="Shared Urban Cutouts Tokyo artistic reference centre")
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
utc_now <- function() format(Sys.time(), "%Y-%m-%dT%H:%M:%SZ", tz="UTC")
publish_local <- function(tmp, destination) {
  if (!file.rename(tmp, destination)) {
    if (!file.copy(tmp, destination, overwrite=TRUE)) stop("Cannot write ", destination)
    unlink(tmp)
  }
}
read_pbf_roads <- function(area, bb, cache_dir, refresh=FALSE) {
  url <- area$pbf_url
  if (length(url)!=1 || is.na(url) || !nzchar(url))
    stop("Set pbf_url to an OSM extract covering this area, or choose Overpass explicitly.")
  extract_id <- basename(url)
  pbf_dir <- file.path("data","raw","osm","kanto")
  if (!file.exists(file.path(pbf_dir,extract_id))) stop("Cached Kanto PBF missing. Run scripts/07_prepare_tokyo_cutouts.R first.")
  pbf <- file.path(pbf_dir, extract_id)
  stamp <- paste0(pbf, ".metadata.rds")
  if (refresh) stop("Shared Kanto snapshot is managed by Cutouts; no automatic refresh here.")
  message("[1/4] Using shared cached Kanto PBF: ", pbf)
  checksum <- unname(tools::md5sum(pbf))
  info <- if (file.exists(stamp)) readRDS(stamp) else NULL
  if (is.null(info) || !identical(info$md5,checksum) || !identical(info$url,url)) {
    info <- list(url=url,retrieved_at=NA_character_,md5=checksum)
  }
  # Reconstruct complete regional highway ways before geographic filtering.
  # Spatial filtering raw OSM nodes can truncate ways.
  gpkg <- file.path(cache_dir, paste0(sub("\\.osm\\.pbf$", "", extract_id),
                                    "-roads-", substr(checksum,1,12), ".gpkg"))
  if (!file.exists(gpkg)) {
    tmp_gpkg <- tempfile(tmpdir=cache_dir, fileext=".gpkg")
    on.exit(unlink(c(tmp_gpkg,paste0(tmp_gpkg,"-wal"),paste0(tmp_gpkg,"-shm"))), add=TRUE)
    message("[2/4] Converting PBF highway ways to a cached GeoPackage...")
    sf::gdal_utils("vectortranslate", source=pbf, destination=tmp_gpkg,
       options=c("-f","GPKG","-nln","roads","-select","osm_id,highway",
                 "-where","highway IS NOT NULL","-progress","lines"), quiet=FALSE)
    if (!file.exists(tmp_gpkg) || !("roads" %in% sf::st_layers(tmp_gpkg)$name))
      stop("PBF conversion failed; check whether your sf/GDAL build supports the OSM driver.")
    publish_local(tmp_gpkg, gpkg)
  } else message("[2/4] Using cached road GeoPackage: ", gpkg)
  message("[3/4] Reading highway lines near ", area$id, "...")
  lines <- st_read(gpkg, layer="roads",
                   wkt_filter=st_as_text(st_as_sfc(bb)), quiet=TRUE)
  if (!nrow(lines)) stop("No highway lines found in the Kanto extract for ",area$id,".")
  list(lines=lines, retrieved_at=info$retrieved_at, method="regional_pbf",
       source_url=url, source_md5=checksum)
}
read_overpass_roads <- function(area, bb, cache_dir, refresh=FALSE) {
  if (!requireNamespace("osmdata", quietly=TRUE))
    stop("Install osmdata for optional Overpass mode.")
  query_bbox <- unname(as.numeric(bb[c("xmin","ymin","xmax","ymax")]))
  q <- osmdata::opq(bbox=query_bbox, timeout=180) |>
    osmdata::add_osm_feature(key="highway", value=unlist(road_groups, use.names=FALSE))
  cache <- file.path(cache_dir, paste0(area$id, "-", area$extent_km, "km.rds"))
  query_text <- osmdata::opq_string(q)
  entry <- if (!refresh && file.exists(cache)) readRDS(cache) else NULL
  if (is.null(entry) || !identical(entry$query, query_text)) {
    message("Fetching OSM geometry via Overpass: ", area$id)
    result <- osmdata::osmdata_sf(q, quiet=FALSE)
    if (is.null(result$osm_lines) || !nrow(result$osm_lines)) stop("OSM returned no lines.")
    entry <- list(query=query_text, retrieved_at=utc_now(),
                  osm_metadata=result$meta, lines=result$osm_lines,
                  source_url=osmdata::get_overpass_url())
    saveRDS(entry, cache)
  } else message("Using cached Overpass snapshot: ", cache)
  entry$method <- "overpass"
  entry
}
prepare_city <- function(area, refresh=FALSE, root=".",
                         source=Sys.getenv("TOKYO_FINGERPRINT_SOURCE", "pbf")) {
  stopifnot(nrow(area)==1, area$extent_km > 0)
  source <- match.arg(source, c("pbf","overpass"))
  win <- window_for(area)
  bb <- st_bbox(st_transform(st_buffer(win$polygon, 250), 4326))
  cache_dir <- file.path(root, "data", "raw", "urban-fingerprints-tokyo")
  dir.create(cache_dir, recursive=TRUE, showWarnings=FALSE)
  entry <- if (source=="pbf") {
    read_pbf_roads(area, bb, cache_dir, refresh)
  } else {
    read_overpass_roads(area, bb, cache_dir, refresh)
  }
  message("[4/4] Projecting, clipping, segmenting and exporting ", area$id, "...")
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
               centre=list(lon=area$lon, lat=area$lat), centre_source=area$centre_source, epsg=area$epsg,
               extent_m=area$extent_km*1000, retrieved_at=entry$retrieved_at,
               source="OpenStreetMap", acquisition_method=entry$method,
               source_url=entry$source_url, source_md5=entry$source_md5,
               license="ODbL 1.0",
               attribution="© OpenStreetMap contributors",
               attribution_url="https://www.openstreetmap.org/copyright",
               orientation="Axial grid-north degrees, modulo 180",
               columns=c("x1","y1","x2","y2","class_id","length_m","orientation_deg"),
               classes=classes, highway_groups=road_groups,
               segment_count=nrow(seg), total_length_m=sum(seg[,6]))
  # Keep a lineage-preserving clipped asset locally; publish only compact rendering JSON.
  saveRDS(list(metadata=meta, clipped=clipped), file.path(cache_dir,paste0(area$id,"-clipped.rds")))
  outdir <- file.path(root,"experiments","urban-fingerprints-tokyo","data")
  dir.create(outdir, recursive=TRUE, showWarnings=FALSE)
  path <- file.path(outdir,paste0(area$id,".json"))
  tmp <- tempfile(tmpdir=outdir)
  write_json(list(meta=meta, segments=seg), tmp, auto_unbox=TRUE, digits=3, matrix="rowmajor")
  if (!file.rename(tmp,path)) { if (!file.copy(tmp,path,overwrite=TRUE)) stop("Cannot publish JSON."); unlink(tmp) }
  message("Wrote ", path, " | ", nrow(seg), " segments | ", round(sum(seg[,6])/1000,1), " km")
  invisible(meta)
}
self_test <- function() {
  g <- st_sfc(st_linestring(matrix(c(0,0,0,100,100,100,0,0),ncol=2,byrow=TRUE)),crs=32654)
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
  # Optional comma-separated IDs, e.g. TOKYO_FINGERPRINT_AREAS=shibuya,ginza.
  requested <- trimws(strsplit(Sys.getenv("TOKYO_FINGERPRINT_AREAS", ""), ",", fixed=TRUE)[[1]])
  requested <- requested[nzchar(requested)]
  unknown <- setdiff(requested, study_areas$id)
  if (length(unknown)) stop("Unknown study area(s): ", paste(unknown, collapse=", "))
  selected <- if (length(requested)) study_areas[match(unique(requested), study_areas$id),,drop=FALSE] else study_areas
  refreshed <- character()
  source_mode <- Sys.getenv("TOKYO_FINGERPRINT_SOURCE", "pbf")
  failures <- character()
  for (i in seq_len(nrow(selected))) {
    area <- selected[i,,drop=FALSE]
    refresh_key <- if (source_mode=="pbf") area$pbf_url else area$id
    refresh <- "--refresh" %in% args && !(refresh_key %in% refreshed)
    message("\nStudy area ", i, "/", nrow(selected), ": ", area$label)
    tryCatch({
      prepare_city(area, refresh=refresh, source=source_mode)
      refreshed <- unique(c(refreshed, refresh_key))
    }, error=function(e) {
      failures <<- c(failures, area$id)
      message("Failed ", area$id, ": ", conditionMessage(e))
    })
  }
  if (length(failures)) stop("Some study areas failed: ", paste(failures, collapse=", "))
}
