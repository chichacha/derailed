# KONBINI / 03: R-only spatial analysis. No artwork or public outputs.
suppressPackageStartupMessages({library(sf); library(dplyr)})
if (!exists("konbini_scope")) source("scripts/12_scope_kanto_konbini.R")
positive_env <- function(key,default) {
  n <- suppressWarnings(as.numeric(Sys.getenv(key,as.character(default))))
  if (length(n)!=1L || !is.finite(n) || n<=0) stop("Invalid ",key)
  n
}
grid_m <- positive_env("KONBINI_GRID_M",2000)
radius_m <- positive_env("KONBINI_RADIUS_M",1000)
top_n <- as.integer(positive_env("KONBINI_TOP",30))
if (top_n<1L) stop("KONBINI_TOP must be at least 1.")
x <- konbini_scope$points
mask <- konbini_scope$mask
if (nrow(x)<3L) stop("Need at least three mapped points.")
out <- file.path(konbini_scope$directory,paste0("scout-grid",grid_m,"-radius",radius_m))
dir.create(out,recursive=TRUE,showWarnings=FALSE)

# Grid sampling: approximate Desert and Dessert; no claim of global optimum.
# Restrict candidate centres to land, not necessarily inhabited or walkable.
centres <- st_make_grid(mask,cellsize=grid_m,what="centers")
centres <- centres[lengths(st_intersects(centres,mask))>0L]
if (!length(centres)) stop("No grid centres within mask.")
grid <- st_sf(grid_id=seq_along(centres),geometry=centres)
nearest <- st_nearest_feature(grid,x)
grid$nearest_node <- x$osm_node_id[nearest]
grid$nearest_brand <- x$brand_group[nearest]
grid$nearest_m <- as.numeric(st_distance(grid,x[nearest,],by_element=TRUE))
grid$boundary_m <- as.numeric(st_distance(grid,st_boundary(mask)))
# Query slightly enlarged buffers for candidates; then exact projected distance.
# Process chunks to avoid excessive memory use for larger search grids.
xy <- st_coordinates(x); gxy <- st_coordinates(grid)
grid$nodes_in_radius <- 0L; grid$brand_groups_in_radius <- 0L
for (start in seq(1L,nrow(grid),by=1000L)) {
  ids <- seq.int(start,min(start+999L,nrow(grid)))
  candidates <- st_intersects(st_buffer(st_geometry(grid[ids,]),radius_m*1.001,
                                      nQuadSegs=30),x)
  for (j in seq_along(ids)) {
    i <- ids[j]; k <- candidates[[j]]
    if (length(k)) {
      delta <- sweep(xy[k,1:2,drop=FALSE],2,gxy[i,1:2])
      k <- k[rowSums(delta^2)<=radius_m^2]
    }
    grid$nodes_in_radius[i] <- length(k)
    grid$brand_groups_in_radius[i] <- length(unique(x$brand_group[k][x$brand_group[k]!="Unclassified"]))
  }
}
# Boundary flags: excluded external stores may alter the apparent scores.
grid$desert_edge_sensitive <- grid$boundary_m <= grid$nearest_m
grid$dessert_edge_sensitive <- grid$boundary_m <= radius_m
ll <- st_coordinates(st_transform(grid,4326))
grid$lon <- ll[,1]; grid$lat <- ll[,2]
grid$osm_link <- sprintf("https://www.openstreetmap.org/?mlat=%.6f&mlon=%.6f#map=15/%.6f/%.6f",
                         grid$lat,grid$lon,grid$lat,grid$lon)
tab <- st_drop_geometry(grid)
desert <- tab |> arrange(desc(nearest_m),grid_id) |> head(top_n)
dessert <- tab |> arrange(desc(nodes_in_radius),desc(brand_groups_in_radius),grid_id) |> head(top_n)
write.csv(tab,file.path(out,"grid-metrics.csv"),row.names=FALSE)
write.csv(desert,file.path(out,"desert-shortlist.csv"),row.names=FALSE)
write.csv(dessert,file.path(out,"dessert-shortlist.csv"),row.names=FALSE)

# OASIS: one site per distinct coordinate. Keep collocated node count and
# competing brand labels; do not assume a physical-store identity resolution.
site_key <- paste(format(xy[,1],digits=17,scientific=FALSE,trim=TRUE),
                  format(xy[,2],digits=17,scientific=FALSE,trim=TRUE),sep="|")
idx <- split(seq_len(nrow(x)),site_key)
site <- x[vapply(idx,function(i)i[1],integer(1)),c("osm_node_id","brand_group")]
site$site_id <- seq_len(nrow(site))
site$mapped_nodes <- lengths(idx)
site$brand_group <- vapply(idx,function(i) {
  b <- unique(x$brand_group[i]); if(length(b)==1L) b else "Mixed"
},character(1))
if (nrow(site)<3L) stop("Need at least three unique spatial sites.")
# Map GEOS cells to the generating site BEFORE clipping; never assume order.
envelope <- st_as_sfc(st_bbox(mask))
cellgeom <- st_collection_extract(st_voronoi(st_union(st_geometry(site)),
                                            envelope=envelope),"POLYGON")
cellgeom <- st_cast(cellgeom,"POLYGON")
cell_hits <- st_intersects(cellgeom,site)
if (length(cellgeom)!=nrow(site) || any(lengths(cell_hits)!=1L))
  stop("Voronoi site assignment is ambiguous; inspect duplicate coordinates or GEOS precision.")
assign_idx <- vapply(cell_hits,function(i)i[1],integer(1))
if (anyDuplicated(assign_idx)) stop("Voronoi mapping not one-to-one.")
cells <- st_sf(site_id=site$site_id[assign_idx],geometry=cellgeom)
cells <- suppressWarnings(st_intersection(cells,mask))
cells <- cells[!st_is_empty(cells)&st_dimension(cells)==2,]
# Aggregate disconnected clipped pieces back to the generating site.
cells <- cells |> group_by(site_id) |> summarise(do_union=TRUE,.groups="drop")
cells$area_km2 <- as.numeric(st_area(cells))/1e6
oasis <- st_drop_geometry(site) |> left_join(st_drop_geometry(cells),by="site_id")
ll <- st_coordinates(st_transform(site,4326))
oasis$lon <- ll[,1]; oasis$lat <- ll[,2]
oasis <- oasis |> arrange(desc(area_km2),site_id)
oasis$osm_link <- sprintf("https://www.openstreetmap.org/?mlat=%.6f&mlon=%.6f#map=15/%.6f/%.6f",
                          oasis$lat,oasis$lon,oasis$lat,oasis$lon)
write.csv(oasis,file.path(out,"oasis-all-sites.csv"),row.names=FALSE)
write.csv(head(oasis,top_n),file.path(out,"oasis-shortlist.csv"),row.names=FALSE)
konbini_scout <- list(grid=grid,desert=desert,dessert=dessert,sites=site,
  voronoi=cells,oasis=oasis,directory=out,grid_m=grid_m,radius_m=radius_m,
  source_md5=konbini_scope$source_md5,boundary_md5=konbini_scope$boundary_md5,
  attribution=konbini_scope$attribution,
  interpretation="Mapped-node analysis; projected straight-line distances; mainland-only sites; grid approximation; not market share, accessibility or actual service areas.")
saveRDS(konbini_scout,file.path(out,"scout-result.rds"))
message("Desert candidates:"); print(head(desert[,c("lat","lon","nearest_m","desert_edge_sensitive")],10))
message("Dessert candidates:"); print(head(dessert[,c("lat","lon","nodes_in_radius","brand_groups_in_radius")],10))
message("Oasis candidates:"); print(head(oasis[,c("lat","lon","brand_group","area_km2")],10))
message("Local analysis saved under ",out)
