# Run from repo root: Rscript experiments/mountains-made-of-people/scripts/prepare_population.R /path/to/japan.gpkg
# Dependencies: install.packages(c("sf","h3jsr","data.table","jsonlite"))
suppressPackageStartupMessages({library(sf);library(h3jsr);library(data.table);library(jsonlite)})
args <- commandArgs(trailingOnly=TRUE)
if(length(args)<1L) stop("Supply the extracted Kontur Japan GeoPackage path.")
input <- normalizePath(args[1], mustWork=TRUE)
out <- if(length(args)>=2L) args[2] else "experiments/mountains-made-of-people/data"
dir.create(out, recursive=TRUE, showWarnings=FALSE)
layer <- if(length(args)>=3L) args[3] else st_layers(input)$name[1]
raw <- st_drop_geometry(st_read(input, layer=layer, quiet=TRUE))
pick <- function(candidates) { n <- match(tolower(candidates),tolower(names(raw))); n <- n[!is.na(n)]; if(!length(n)) stop("Missing required column: ",paste(candidates,collapse="/")); names(raw)[n[1]] }
id_col <- pick(c("h3","h3_id","h3_index","h3index"))
pop_col <- pick(c("population","pop"))
d <- data.table(id=tolower(as.character(raw[[id_col]])), population=as.numeric(raw[[pop_col]]))
rm(raw)
if(anyNA(d$id)||any(!grepl("^88[0-9a-f]{13}$",d$id))||anyDuplicated(d$id)) stop("Expected unique native resolution-8 H3 identifiers.")
if(any(!is.finite(d$population)|d$population<0)) stop("Invalid population values.")
# Region filters are applied to the native source-cell centres, prior to parent aggregation.
ll <- st_coordinates(cell_to_point(d$id))
d[, ':='(lon=ll[,1],lat=ll[,2])]
rm(ll)
# Equal-area projection centred on Japan. All assets share the same coordinate reference.
crs <- "+proj=laea +lat_0=37 +lon_0=138 +datum=WGS84 +units=m +no_defs"
regions <- list(japan=d,kanto=d[lon>=138.5 & lon<=141 & lat>=34.8 & lat<=37],kansai=d[lon>=134.2 & lon<=137.2 & lat>=33.4 & lat<=35.9])
for(region in names(regions)){
  source <- regions[[region]]
  if(!nrow(source)) stop("No cells for ",region)
  total <- sum(source$population)
  for(res in 6:8){
    ids <- if(res==8L) source$id else get_parent(source$id,res=res)
    a <- data.table(id=ids,population=source$population)[,.(population=sum(population)),by=id]
    stopifnot(isTRUE(all.equal(sum(a$population),total,tolerance=1e-9)))
    a <- a[population>0]
    setorder(a,id)
    xy <- st_coordinates(st_transform(cell_to_point(a$id),crs))/1000
    area <- cell_area(a$id,units="km2")
    stopifnot(all(is.finite(area)&area>0),all(is.finite(xy)))
    # Compact array rows; use a list per record so H3 IDs remain strings and numbers stay numeric.
    rows <- lapply(seq_len(nrow(a)),function(i) list(a$id[i],round(xy[i,1],4),round(-xy[i,2],4),a$population[i],round(area[i],6)))
    asset <- list(schema=1L,synthetic=FALSE,region=region,resolution=res,source="Kontur Population via HDX (CC BY 4.0)",input=basename(input),prepared=as.character(Sys.Date()),projection=crs,columns=c("h3","x_km","z_km","population","cell_area_km2"),total_population=total,rows=rows)
    path <- file.path(out,paste0(region,"-r",res,".json"))
    write_json(asset,path,auto_unbox=TRUE,digits=NA,pretty=FALSE)
    message(path,": ",nrow(a)," cells; population ",format(total,big.mark=","))
  }
}
