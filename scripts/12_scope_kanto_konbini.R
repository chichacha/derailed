# KONBINI / 02: define the land domain before spatial analysis.
# Run from repo root. Reuse script 11 inventory. No automatic network access.
suppressPackageStartupMessages({library(sf); library(dplyr)})
if (!exists("konbini_inventory")) source("scripts/11_inventory_kanto_konbini.R")
kanto_crs <- 32654L
kanto_names <- c("Tokyo","Kanagawa","Chiba","Saitama","Ibaraki","Tochigi","Gunma")
boundary_dir <- "data/raw/konbini-kanto/boundaries"
dir.create(boundary_dir,recursive=TRUE,showWarnings=FALSE)
boundary_file <- Sys.getenv("KONBINI_BOUNDARY",file.path(boundary_dir,"japan-adm1.geojson"))
if (!file.exists(boundary_file)) {
  if (!identical(Sys.getenv("KONBINI_FETCH_BOUNDARY"),"1"))
    stop("Supply a local Japan prefecture polygon file via KONBINI_BOUNDARY, or set ",
         "KONBINI_FETCH_BOUNDARY=1 to fetch the separate geoBoundaries ADM1 boundary once. ",
         "No additional OSM download.")
  if (!requireNamespace("jsonlite",quietly=TRUE)) stop("Install jsonlite.")
  api <- "https://www.geoboundaries.org/api/current/gbOpen/JPN/ADM1/"
  meta <- jsonlite::fromJSON(api,simplifyVector=FALSE)
  url <- meta[["gjDownloadURL"]]
  if (is.null(url) || !nzchar(url)) stop("Boundary API did not return a download URL.")
  dir.create(dirname(boundary_file),recursive=TRUE,showWarnings=FALSE)
  tmp <- tempfile(tmpdir=dirname(boundary_file),fileext=".geojson")
  download.file(url,tmp,mode="wb")
  test <- st_read(tmp,quiet=TRUE)
  if (!nrow(test)) stop("Empty boundary.")
  if (!file.rename(tmp,boundary_file)) stop("Cannot save boundary.")
  saveRDS(meta,paste0(boundary_file,".metadata.rds"))
}
pref <- st_read(boundary_file,quiet=TRUE)
name_field <- Sys.getenv("KONBINI_PREF_FIELD","shapeName")
if (!name_field %in% names(pref)) stop("Set KONBINI_PREF_FIELD to the prefecture name column.")
normalize_pref <- function(x) {
  x <- tolower(iconv(x,to="ASCII//TRANSLIT"))
  x <- gsub("prefecture|metropolis|ken$|to$","",x)
  gsub("[^a-z]","",x)
}
# Explicit aliases for Tokyo; do not silently drop unmatched prefectures.
key <- normalize_pref(pref[[name_field]])
key[key %in% c("tokyo","tokyomunicipality")] <- "tokyo"
# Some transliteration engines leave Tokyo as tokyo, others as toukyou.
key[key %in% c("toukyou","tokyou")] <- "tokyo"
pref$prefecture <- kanto_names[match(key,tolower(kanto_names))]
pref <- pref[!is.na(pref$prefecture), "prefecture",drop=FALSE]
if (!setequal(pref$prefecture,kanto_names))
  stop("Boundary is missing required names: ",paste(setdiff(kanto_names,pref$prefecture),collapse=", "),
       ". Inspect prefecture names and supply a matching boundary.")
pref <- st_make_valid(st_transform(pref,kanto_crs))
pref <- pref |> group_by(prefecture) |> summarise(do_union=TRUE,.groups="drop")
land_parts <- st_cast(st_collection_extract(st_union(pref),"POLYGON"),"POLYGON")
# Main connected component only: excludes detached islands, including Niijima.
mainland <- land_parts[which.max(st_area(land_parts))]
if (as.numeric(st_area(mainland)) < 2e10) stop("Mainland boundary appears fragmented; review input.")
pref_main <- suppressWarnings(st_intersection(pref,mainland))
x <- st_transform(konbini_inventory$points,kanto_crs)
hit <- st_intersects(x,pref_main)
keep <- lengths(hit)>0L
x <- x[keep,]
x$prefecture <- vapply(hit[keep],function(i) paste(sort(pref_main$prefecture[i]),collapse=" / "),character(1))
if (!nrow(x)) stop("No nodes within mainland boundary.")
if (any(lengths(hit[keep])>1L)) warning("Some nodes touch multiple prefectures; retained as explicit combined names.")
counts <- st_drop_geometry(x) |> count(prefecture,brand_group,name="mapped_nodes") |>
  group_by(prefecture) |> mutate(share_of_mapped_nodes=mapped_nodes/sum(mapped_nodes)) |>
  ungroup() |> arrange(prefecture,desc(mapped_nodes))
out <- file.path(konbini_inventory$directory,paste0("mainland-",unname(tools::md5sum(boundary_file))))
dir.create(out,recursive=TRUE,showWarnings=FALSE)
write.csv(counts,file.path(out,"prefecture-brand-shares.csv"),row.names=FALSE)
write.csv(st_drop_geometry(x)[,c("osm_node_id","brand_group","prefecture","lon","lat")],
          file.path(out,"mainland-points.csv"),row.names=FALSE)
konbini_scope <- list(points=x,mask=mainland,prefectures=pref_main,counts=counts,directory=out,
  source_md5=konbini_inventory$source_md5,boundary_md5=unname(tools::md5sum(boundary_file)),
  boundary_path=normalizePath(boundary_file),
  boundary_metadata=if(file.exists(paste0(boundary_file,".metadata.rds"))) readRDS(paste0(boundary_file,".metadata.rds")) else NULL,
  attribution=konbini_inventory$attribution,
  scope_rule="Largest connected land polygon of the union of seven Kanto prefectures; no detached islands")
saveRDS(konbini_scope,file.path(out,"mainland-scope.rds"))
message("Mainland nodes: ",nrow(x)," / ",nrow(konbini_inventory$points)," in original extract.")
print(tibble::as_tibble(counts), n=40)
