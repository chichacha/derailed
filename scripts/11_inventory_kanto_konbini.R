# KONBINI / 01: inventory mapped point features. Run from repo root.
# No downloads, no HTML, no published data.
suppressPackageStartupMessages({
  library(sf)
  library(osmextract)
  library(dplyr)
})

konbini_pbf <- Sys.getenv("KONBINI_PBF", "data/raw/osm/kanto/kanto-latest.osm.pbf")
konbini_root <- "data/raw/konbini-kanto"
konbini_tags <- c("shop", "brand", "brand:wikidata", "operator", "name:en", "opening_hours")

# Conservative aliases. Prefer brand, then name; retain unknowns and raw evidence.
normalize_konbini_brand <- function(brand, name, name_en) {
  pick <- function(x) ifelse(is.na(x), "", trimws(as.character(x)))
  b <- pick(brand); n <- pick(name); e <- pick(name_en)
  s <- ifelse(nzchar(b), b, paste(n, e))
  s <- tolower(s)
  out <- ifelse(nzchar(b), b, "Unclassified")
  rules <- c("Lawson Store 100"="ローソン[[:space:]]*(ストア)?[[:space:]]*100|lawson[[:space:]]*(store)?[[:space:]]*100",
             "Natural Lawson"="ナチュラルローソン|natural[[:space:]]*lawson",
             "7-Eleven"="セブン[[:space:]・-]*イレブン|7[[:space:]‐‑–-]*eleven|seven[[:space:]‐‑–-]*eleven",
             "FamilyMart"="ファミリーマート|family[[:space:]]*mart",
             "Lawson"="ローソン|lawson",
             "Mini Stop"="ミニストップ|mini[[:space:]]*stop",
             "Daily Yamazaki"="デイリーヤマザキ|daily[[:space:]]*yamazaki",
             "Seicomart"="セイコーマート|seicomart",
             "NewDays"="ニューデイズ|new[[:space:]]*days",
             "Poplar"="ポプラ|poplar",
             "Save On"="セーブオン|save[[:space:]]*on")
  assigned <- rep(FALSE, length(s))
  for (label in names(rules)) {
    hit <- !assigned & grepl(rules[[label]], s, perl=TRUE)
    out[hit] <- label; assigned[hit] <- TRUE
  }
  out
}

inventory_konbini <- function(pbf=konbini_pbf, root=konbini_root) {
  if (!file.exists(pbf)) stop("Existing Kanto PBF not found: ", pbf,
                              ". Set KONBINI_PBF to its local path.")
  checksum <- unname(tools::md5sum(pbf))
  out <- file.path(root, paste0("points-v1-", checksum))
  dir.create(out, recursive=TRUE, showWarnings=FALSE)
  cache <- file.path(out, "inventory.rds")
  if (file.exists(cache)) {
    message("Reusing ", cache)
    return(readRDS(cache))
  }
  # osmextract may build a points GeoPackage beside the PBF. It reuses a
  # compatible translation when all requested fields are already present.
  message("Reading convenience nodes from existing PBF; first translation may be large.")
  x <- osmextract::oe_read(pbf, layer="points", extra_tags=konbini_tags,
    query="SELECT * FROM points WHERE shop = 'convenience'", quiet=FALSE)
  if (!nrow(x)) stop("No convenience points returned; inspect the source and GDAL schema.")
  required <- c("osm_id","name","brand","name:en","brand:wikidata","operator","shop","opening_hours")
  for (nm in setdiff(required,names(x))) x[[nm]] <- NA_character_
  x <- x[!st_is_empty(x),]
  x$osm_node_id <- as.character(x$osm_id)
  if (anyNA(x$osm_node_id) || anyDuplicated(x$osm_node_id))
    stop("Unexpected missing/duplicate OSM node IDs; inspect extraction.")
  x$brand_group <- normalize_konbini_brand(x$brand,x$name,x[["name:en"]])
  x$brand_evidence <- ifelse(!is.na(x$brand) & nzchar(trimws(x$brand)), "brand",
    ifelse(x$brand_group=="Unclassified","unclassified","name heuristic"))
  x <- st_transform(x,4326)
  xy <- st_coordinates(x)
  x$lon <- xy[,1]; x$lat <- xy[,2]
  tab <- st_drop_geometry(x)
  summary <- count(tab, brand_group, sort=TRUE, name="mapped_nodes")
  raw <- count(tab, brand, name="mapped_nodes", sort=TRUE)
  missing <- data.frame(tag=required,
    missing_nodes=vapply(required,function(nm) sum(is.na(tab[[nm]]) |
      !nzchar(trimws(as.character(tab[[nm]])))),integer(1)))
  write.csv(summary,file.path(out,"brand-counts-all-extract.csv"),row.names=FALSE)
  write.csv(raw,file.path(out,"raw-brand-counts.csv"),row.names=FALSE,na="")
  write.csv(missing,file.path(out,"tag-missingness.csv"),row.names=FALSE)
  write.csv(tab[,c("osm_node_id","name","brand","name:en","brand:wikidata",
    "operator","opening_hours","brand_group","brand_evidence","lon","lat")],
    file.path(out,"point-inventory.csv"),row.names=FALSE,na="")
  result <- list(points=x,brand_counts=summary,raw_brand_counts=raw,missing=missing,
    directory=out,source_md5=checksum,source_path=normalizePath(pbf),
    grain="One mapped OSM node with shop=convenience; not a verified store census",
    attribution="© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright")
  saveRDS(result,cache)
  print(tibble::as_tibble(summary), n=Inf); print(missing)
  message("Inventory (entire extract, before mainland mask): ",nrow(x)," nodes. ",out)
  result
}

konbini_self_test <- function() {
  stopifnot(identical(normalize_konbini_brand(
    c("LAWSON STORE 100",NA,"FamilyMart",NA,"Independent"),
    c(NA,"セブンイレブン東京店",NA,"ナチュラルローソン",NA),rep(NA_character_,5)),
    c("Lawson Store 100","7-Eleven","FamilyMart","Natural Lawson","Independent")))
}
konbini_self_test()
if (!("--self-test" %in% commandArgs(trailingOnly=TRUE))) konbini_inventory <- inventory_konbini()
