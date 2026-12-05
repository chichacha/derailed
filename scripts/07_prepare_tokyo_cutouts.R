# Urban Cutouts — Greater Tokyo / The Art of Crowding
# Run from repository root: source("scripts/07_prepare_tokyo_cutouts.R")
# Download Kanto once if absent; reuse the exact local snapshot thereafter.
suppressPackageStartupMessages({library(sf);library(jsonlite)})
cache <- file.path("data","raw","osm","kanto")
pbf_url <- "https://download.geofabrik.de/asia/japan/kanto-latest.osm.pbf"
pbf <- file.path(cache,basename(pbf_url))
outcache <- file.path("data","raw","urban-cutouts-tokyo")
outdir <- file.path("experiments","urban-cutouts-tokyo","data")
# Approximate artistic reference points, not official district boundaries.
# Keep the original Shibuya/Ginza centres; audition the remaining candidates at equal scale.
# Yokohama: Chinatown/Kannai; Hiroo: west of station; Kamata: between the two stations.
# Machida: Haramachida; Fujisawa: south of station.
# New centres: Sangenjaya triangle, Tsujido/Kamiooka/Unoki station vicinity,
# and Niijima Honson village. Island coverage in the local PBF is not assumed.
study_areas <- data.frame(
  id=c("shibuya","ginza","hiroo","kamata","yokohama","machida","fujisawa","sangenjaya","tsujido","kamiooka","unoki","niijima"),
  city=c("Tokyo","Tokyo","Tokyo","Tokyo","Kanagawa","Tokyo","Kanagawa","Tokyo","Kanagawa","Kanagawa","Tokyo","Tokyo"),
  label=c("Shibuya","Ginza","Hiroo","Kamata","Yokohama","Machida","Fujisawa","Sangenjaya","Tsujido","Kamiooka","Unoki","Niijima"),
  lon=c(139.7015,139.7652,139.7190,139.7208,139.6445,139.4460,139.4870,139.6693,139.4465,139.5961,139.6806,139.2559),
  lat=c(35.6586,35.6719,35.6515,35.5621,35.4434,35.5425,35.3363,35.6439,35.3368,35.4085,35.5753,34.3756),
  stringsAsFactors=FALSE)
# Retired studies remain on disk but are not part of the featured collection.
epsg <- 32654L
extent_m <- 4000
# Polygon -> array of rings; multipolygon -> array of polygons.
# Keep the exterior and interior rings; never replace a courtyard with a solid fill.
encode_geometry <- function(g, centre) {
  stopifnot(inherits(g,"MULTIPOLYGON"))
  lapply(g,function(poly) lapply(poly,function(ring) {
    unname(round(sweep(ring[,1:2,drop=FALSE],2,centre),3))
  }))
}
compactness <- function(area, perimeter) pmin(1,4*pi*area/perimeter^2)
self_test <- function(){
  outer <- matrix(c(0,0,10,0,10,10,0,10,0,0),ncol=2,byrow=TRUE)
  inner <- matrix(c(2,2,2,4,4,4,4,2,2,2),ncol=2,byrow=TRUE)
  g <- st_sfc(st_multipolygon(list(list(outer,inner))),crs=epsg)
  enc <- encode_geometry(g[[1]],c(0,0))
  stopifnot(length(enc)==1L,length(enc[[1]])==2L,
    abs(as.numeric(st_area(g))-96)<1e-8,
    abs(compactness(100,40)-pi/4)<1e-8)
  message("Polygon encoding and metrics self-test passed.")
}
prepare_region <- function(){
  dir.create(cache,recursive=TRUE,showWarnings=FALSE)
  dir.create(outcache,recursive=TRUE,showWarnings=FALSE)
  dir.create(outdir,recursive=TRUE,showWarnings=FALSE)
  stamp <- paste0(pbf,".metadata.rds")
  if(!file.exists(pbf)){
    tmp <- tempfile(tmpdir=cache,fileext=".osm.pbf")
    on.exit(unlink(tmp),add=TRUE)
    old <- options(timeout=max(1800,getOption("timeout")))
    on.exit(options(old),add=TRUE)
    message("Downloading the regional Kanto PBF once: ",pbf_url)
    status <- download.file(pbf_url,tmp,mode="wb",method="libcurl",quiet=FALSE)
    if(!identical(as.integer(status),0L)||!file.exists(tmp)||file.info(tmp)$size<1024)
      stop("PBF download did not complete.")
    if(!file.rename(tmp,pbf)) stop("Could not move PBF to cache.")
    saveRDS(list(url=pbf_url,md5=unname(tools::md5sum(pbf)),
      retrieved_at=format(Sys.time(),"%Y-%m-%dT%H:%M:%SZ",tz="UTC")),stamp)
  } else message("Using cached Kanto snapshot: ",pbf)
  checksum <- unname(tools::md5sum(pbf))
  info <- if(file.exists(stamp)) readRDS(stamp) else NULL
  matched <- !is.null(info) && identical(info$md5,checksum)
  retrieved_at <- if(matched) info$retrieved_at else NA_character_
  url <- if(matched) info$url else pbf_url
  gpkg <- file.path(outcache,paste0("kanto-buildings-",substr(checksum,1,12),".gpkg"))
  if(!file.exists(gpkg)){
    tmp <- tempfile(tmpdir=outcache,fileext=".gpkg")
    on.exit(unlink(c(tmp,paste0(tmp,"-wal"),paste0(tmp,"-shm"))),add=TRUE)
    message("[1/3] Reconstructing regional building polygons; this is a larger region than South Island.")
    sf::gdal_utils("vectortranslate",source=pbf,destination=tmp,
      options=c("-f","GPKG","-nln","buildings","-select","osm_id,osm_way_id,building",
                "-where","building IS NOT NULL AND building <> 'no'","-progress","multipolygons"),quiet=FALSE)
    if(!file.exists(tmp)||!("buildings" %in% st_layers(tmp)$name)) stop("Building conversion failed; check GDAL OSM driver.")
    if(!file.rename(tmp,gpkg)) stop("Cannot move building GeoPackage into cache.")
  } else message("[1/3] Using cached building GeoPackage: ",gpkg)
  list(gpkg=gpkg,checksum=checksum,retrieved_at=retrieved_at,url=url)
}
prepare_buildings <- function(area,region){
  id <- area$id
  centre_lonlat <- c(area$lon,area$lat)
  centre <- as.numeric(st_coordinates(st_transform(st_sfc(st_point(centre_lonlat),crs=4326),epsg))[1,1:2])
  half <- extent_m/2
  window <- st_as_sfc(st_bbox(c(xmin=centre[1]-half,ymin=centre[2]-half,xmax=centre[1]+half,ymax=centre[2]+half),crs=st_crs(epsg)))
  gpkg <- region$gpkg
  checksum <- region$checksum
  retrieved_at <- region$retrieved_at
  url <- region$url
  message("[2/3] Selecting ",area$label," building footprints...")
  bb <- st_bbox(st_transform(st_buffer(window,250),4326))
  b <- st_read(gpkg,layer="buildings",wkt_filter=st_as_text(st_as_sfc(bb)),quiet=TRUE)
  if(!nrow(b)) stop("No mapped buildings found for ",id," in the cached Kanto extract; check source coverage and centre.")
  b <- st_transform(b,epsg)
  b <- st_make_valid(b)
  b <- suppressWarnings(st_collection_extract(b,"POLYGON",warn=FALSE))
  b <- b[!st_is_empty(b) & !is.na(b$building),]
  b <- suppressWarnings(st_cast(b,"MULTIPOLYGON",warn=FALSE))
  b <- b[lengths(st_intersects(b,window))>0,]
  if(!nrow(b)) stop("No valid building polygons intersect the window.")
  # Compute metrics BEFORE clipping so border buildings retain full footprint metrics.
  b$area_m2 <- as.numeric(st_area(b))
  b$perimeter_m <- as.numeric(st_length(st_boundary(st_geometry(b))))
  b <- b[is.finite(b$area_m2)&is.finite(b$perimeter_m)&b$area_m2>0&b$perimeter_m>0,]
  b$compactness <- compactness(b$area_m2,b$perimeter_m)
  b$feature_id <- ifelse(!is.na(b$osm_way_id)&nzchar(as.character(b$osm_way_id)),
    paste0("w",b$osm_way_id),paste0("r",b$osm_id))
  if(anyDuplicated(b$feature_id)) stop("Unexpected duplicate OSM feature identifiers.")
  if(!nrow(b)) stop("No measurable footprints.")
  # Retain whole geometry locally and in rendering JSON; the renderer clips the viewport.
  meta <- list(schema_version=1L,id=id,city=area$city,label=area$label,
    centre=list(lon=centre_lonlat[1],lat=centre_lonlat[2]),epsg=epsg,extent_m=extent_m,
    source="OpenStreetMap",source_url=url,source_md5=checksum,retrieved_at=retrieved_at,
    license="ODbL 1.0",attribution="© OpenStreetMap contributors",
    attribution_url="https://www.openstreetmap.org/copyright",feature_count=nrow(b),
    metrics="Whole selected footprint; not clipped area. Compactness = 4*pi*A/P^2.")
  message("[3/3] Encoding ",nrow(b)," building features...")
  saveRDS(list(metadata=meta,buildings=b),file.path(outcache,paste0(id,"-buildings.rds")))
  geom <- st_geometry(b)
  features <- lapply(seq_len(nrow(b)),function(i) list(
    id=b$feature_id[i],type=as.character(b$building[i]),area_m2=b$area_m2[i],
    compactness=b$compactness[i],polygons=encode_geometry(geom[[i]],centre)))
  tmp <- tempfile(tmpdir=outdir)
  write_json(list(meta=meta,features=features),tmp,auto_unbox=TRUE,digits=3,matrix="rowmajor",na="null")
  destination <- file.path(outdir,paste0(id,".json"))
  if(!file.rename(tmp,destination)){if(!file.copy(tmp,destination,overwrite=TRUE)) stop("Cannot write JSON.");unlink(tmp)}
  message("Wrote ",destination," | ",nrow(b)," mapped building features.")
}
self_test()
if(!("--self-test" %in% commandArgs(trailingOnly=TRUE))){
  requested <- trimws(strsplit(Sys.getenv("TOKYO_AREAS",""),",",fixed=TRUE)[[1]])
  requested <- requested[nzchar(requested)]
  unknown <- setdiff(requested,study_areas$id)
  if(length(unknown)) stop("Unknown study area(s): ",paste(unknown,collapse=", "))
  selected <- if(length(requested)) study_areas[match(unique(requested),study_areas$id),,drop=FALSE] else study_areas
  region <- prepare_region()
  for(i in seq_len(nrow(selected))) prepare_buildings(selected[i,,drop=FALSE],region)
}
