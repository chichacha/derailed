# Urban Cutouts — South Island collection
# Run from repository root: source("scripts/06_prepare_urban_cutouts.R")
# Reuses the cached PBF; never downloads or refreshes it.
suppressPackageStartupMessages({library(sf);library(jsonlite)})
cache <- file.path("data","raw","urban-fingerprints")
pbf <- file.path(cache,"island-admreg-latest.osm.pbf")
outcache <- file.path("data","raw","urban-cutouts")
outdir <- file.path("experiments","urban-cutouts","data")
study_areas <- data.frame(
  id=c("victoria-inner-harbour","sidney","colwood","langford","sooke"),
  city=c("Victoria","Sidney","Colwood","Langford","Sooke"),
  label=c("Inner Harbour","Saanich Peninsula","West Shore","West Shore","Harbour and Hills"),
  lon=c(-123.3707,-(123+23/60+54/3600),-(123+29/60+36/3600),
        -(123+30/60+16/3600),-(123+43/60+54/3600)),
  lat=c(48.424666,48+39/60+1/3600,48+25/60+24/3600,
        48+26/60+58/3600,48+22/60+57/3600),
  stringsAsFactors=FALSE)
epsg <- 32610L
extent_m <- 8000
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
prepare_buildings <- function(area){
  id <- area$id
  centre_lonlat <- c(area$lon,area$lat)
  centre <- as.numeric(st_coordinates(st_transform(st_sfc(st_point(centre_lonlat),crs=4326),epsg))[1,1:2])
  half <- extent_m/2
  window <- st_as_sfc(st_bbox(c(xmin=centre[1]-half,ymin=centre[2]-half,xmax=centre[1]+half,ymax=centre[2]+half),crs=st_crs(epsg)))
  if(!file.exists(pbf)) stop("Cached regional PBF not found: ",pbf,
    ". Run the Urban Fingerprints preparation first or restore that snapshot.")
  dir.create(outcache,recursive=TRUE,showWarnings=FALSE)
  dir.create(outdir,recursive=TRUE,showWarnings=FALSE)
  checksum <- unname(tools::md5sum(pbf))
  stamp <- paste0(pbf,".metadata.rds")
  info <- if(file.exists(stamp)) readRDS(stamp) else NULL
  matched <- !is.null(info) && identical(info$md5,checksum)
  retrieved_at <- if(matched) info$retrieved_at else NA_character_
  url <- if(matched) info$url else "https://download.geofabrik.de/north-america/canada/british-columbia/island-admreg-latest.osm.pbf"
  gpkg <- file.path(outcache,paste0("island-buildings-",substr(checksum,1,12),".gpkg"))
  if(!file.exists(gpkg)){
    tmp <- tempfile(tmpdir=outcache,fileext=".gpkg")
    on.exit(unlink(c(tmp,paste0(tmp,"-wal"),paste0(tmp,"-shm"))),add=TRUE)
    message("[1/3] Extracting regional building polygons from cached PBF...")
    sf::gdal_utils("vectortranslate",source=pbf,destination=tmp,
      options=c("-f","GPKG","-nln","buildings","-select","osm_id,osm_way_id,building",
                "-where","building IS NOT NULL AND building <> 'no'","-progress","multipolygons"),quiet=FALSE)
    if(!file.exists(tmp)||!("buildings" %in% st_layers(tmp)$name)) stop("Building conversion failed; check GDAL OSM driver.")
    if(!file.rename(tmp,gpkg)) stop("Cannot move building GeoPackage into cache.")
  } else message("[1/3] Using cached building GeoPackage: ",gpkg)
  message("[2/3] Selecting ",area$city," building footprints...")
  bb <- st_bbox(st_transform(st_buffer(window,250),4326))
  b <- st_read(gpkg,layer="buildings",wkt_filter=st_as_text(st_as_sfc(bb)),quiet=TRUE)
  if(!nrow(b)) stop("No building features in this study.")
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
  requested <- trimws(strsplit(Sys.getenv("CUTOUT_AREAS",""),",",fixed=TRUE)[[1]])
  requested <- requested[nzchar(requested)]
  unknown <- setdiff(requested,study_areas$id)
  if(length(unknown)) stop("Unknown study area(s): ",paste(unknown,collapse=", "))
  selected <- if(length(requested)) study_areas[match(unique(requested),study_areas$id),,drop=FALSE] else study_areas
  for(i in seq_len(nrow(selected))) prepare_buildings(selected[i,,drop=FALSE])
}
