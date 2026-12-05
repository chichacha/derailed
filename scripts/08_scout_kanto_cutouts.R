# Kanto Scout v0 — discover compositions, not famous places.
# Run at repository root, after 07_prepare_tokyo_cutouts.R.
# No downloads, no regional full-table read, no changes to published geometry.
# Dependencies: sf (already used by Urban Cutouts); base R graphics.
suppressPackageStartupMessages(library(sf))

scout_config <- function() {
  bbox <- as.numeric(strsplit(Sys.getenv("SCOUT_BBOX","139.25,35.30,140.05,35.95"),",",fixed=TRUE)[[1]])
  window <- as.numeric(Sys.getenv("SCOUT_WINDOW_M","2000"))
  top <- as.integer(Sys.getenv("SCOUT_TOP","4"))
  min_n <- as.integer(Sys.getenv("SCOUT_MIN_BUILDINGS","100"))
  if(length(bbox)!=4L || any(!is.finite(bbox)) ||
     bbox[1]>=bbox[3] || bbox[2]>=bbox[4] ||
     bbox[1]<137 || bbox[3]>142 || bbox[2]<34 || bbox[4]>38)
    stop("SCOUT_BBOX must be west,south,east,north in degrees, near Kanto.")
  if(!is.finite(window)||window<500||window>4000||window%%250!=0)
    stop("SCOUT_WINDOW_M must be 500..4000 in 250 m increments.")
  if(is.na(top)||top<1||top>12||is.na(min_n)||min_n<10)
    stop("SCOUT_TOP must be 1..12; SCOUT_MIN_BUILDINGS must be >=10.")
  list(bbox=bbox,window=window,top=top,min_n=min_n,epsg=32654L,tile_cells=4L)
}
scout_source <- function() {
  pbf <- "data/raw/osm/kanto/kanto-latest.osm.pbf"
  if(!file.exists(pbf)) stop("Kanto PBF missing. Run script 07 first.")
  md5 <- unname(tools::md5sum(pbf))
  gpkg <- file.path("data/raw/urban-cutouts-tokyo",paste0("kanto-buildings-",substr(md5,1,12),".gpkg"))
  if(!file.exists(gpkg)) stop("Building GeoPackage for this snapshot missing. Run script 07 first: ",gpkg)
  list(gpkg=gpkg,md5=md5)
}
scout_box <- function(x0,y0,x1,y1,crs=32654L) {
  st_as_sfc(st_bbox(c(xmin=x0,ymin=y0,xmax=x1,ymax=y1),crs=st_crs(crs)))
}
scout_read <- function(source,box) {
  # Spatial filter on the indexed regional GeoPackage, not on raw OSM nodes.
  bb <- st_bbox(st_transform(st_buffer(box,250),4326))
  b <- st_read(source$gpkg,layer="buildings",wkt_filter=st_as_text(st_as_sfc(bb)),quiet=TRUE)
  if(!nrow(b)) return(b)
  b <- st_transform(b,32654)
  b <- st_make_valid(b)
  b <- suppressWarnings(st_collection_extract(b,"POLYGON",warn=FALSE))
  b <- b[!st_is_empty(b),,drop=FALSE]
  suppressWarnings(st_cast(b,"MULTIPOLYGON",warn=FALSE))
}
scout_metric <- function(x,y,area,compact,x0,y0,w) {
  n <- length(area)
  # A single representative centroid per full footprint, with half-open cell bounds.
  # Area sum is an approximate intensity, NOT a clipped/union coverage fraction.
  if(!n) return(c(n=0,area_sum_m2=0,area_intensity=0,median_area_m2=NA,
    size_contrast=NA,shape_irregularity=NA,shape_diversity=NA,empty_subcell_share=1,
    texture_contrast=NA,large_footprint_share=NA))
  q <- unname(quantile(area,c(.1,.5,.9),type=7))
  # Relative occupancy of a 8 x 8 grid of centroid locations.
  ix <- pmax(0,pmin(7,floor(8*(x-x0)/w)))
  iy <- pmax(0,pmin(7,floor(8*(y-y0)/w)))
  bins <- tabulate(as.integer(ix+8*iy+1),nbins=64)
  c(n=n,area_sum_m2=sum(area),area_intensity=sum(area)/w^2,
    median_area_m2=q[2],size_contrast=log10(q[3]/q[1]),
    shape_irregularity=1-median(compact),
    shape_diversity=IQR(compact),
    empty_subcell_share=mean(bins==0),
    texture_contrast=sd(bins)/mean(bins),
    large_footprint_share=sum(area[area>=1500])/sum(area))
}
scout_grid <- function(cfg,source) {
  geo <- scout_box(cfg$bbox[1],cfg$bbox[2],cfg$bbox[3],cfg$bbox[4],4326)
  bb <- st_bbox(st_transform(geo,cfg$epsg))
  w <- cfg$window
  # Align windows to a stable UTM lattice; scan the enclosing projected rectangle.
  xs <- seq(floor(bb[["xmin"]]/w)*w,ceiling(bb[["xmax"]]/w)*w-w,by=w)
  ys <- seq(floor(bb[["ymin"]]/w)*w,ceiling(bb[["ymax"]]/w)*w-w,by=w)
  grid <- expand.grid(x0=xs,y0=ys)
  grid$id <- sprintf("kanto-%dm-e%.0f-n%.0f",w,grid$x0,grid$y0)
  grid$cx <- grid$x0+w/2;grid$cy <- grid$y0+w/2
  # 4x4 windows per tile limits memory while retaining spatial-index benefits.
  tx <- (match(grid$x0,xs)-1L)%/%cfg$tile_cells
  ty <- (match(grid$y0,ys)-1L)%/%cfg$tile_cells
  tiles <- split(seq_len(nrow(grid)),paste(tx,ty,sep=":"))
  template <- scout_metric(numeric(),numeric(),numeric(),numeric(),0,0,w)
  metrics <- matrix(NA_real_,nrow(grid),length(template),dimnames=list(NULL,names(template)))
  message("Scanning ",nrow(grid)," non-overlapping ",w," m windows in ",length(tiles)," tiles.")
  for(t in seq_along(tiles)) {
    rows <- tiles[[t]]
    x0 <- min(grid$x0[rows]); y0 <- min(grid$y0[rows])
    x1 <- max(grid$x0[rows])+w; y1 <- max(grid$y0[rows])+w
    message(sprintf("Tile %d/%d",t,length(tiles)))
    b <- scout_read(source,scout_box(x0,y0,x1,y1))
    for(i in rows) metrics[i,] <- template
    if(!nrow(b)) next
    geom <- st_geometry(b)
    a <- as.numeric(st_area(geom))
    p <- as.numeric(st_length(st_boundary(geom)))
    xy <- st_coordinates(st_centroid(geom))[,1:2,drop=FALSE]
    ok <- is.finite(a)&a>0&is.finite(p)&p>0&
      is.finite(xy[,1])&is.finite(xy[,2])&
      xy[,1]>=x0&xy[,1]<x1&xy[,2]>=y0&xy[,2]<y1
    if(!any(ok)) next
    a <- a[ok];p <- p[ok];xy <- xy[ok,,drop=FALSE]
    comp <- pmin(1,4*pi*a/p^2)
    # Assign each feature to exactly one grid cell by its representative centroid.
    nx <- as.integer(round((x1-x0)/w))
    key <- as.integer(floor((xy[,1]-x0)/w)+nx*floor((xy[,2]-y0)/w))
    groups <- split(seq_along(a),key)
    for(i in rows){
      k <- as.character(as.integer(round((grid$x0[i]-x0)/w)+nx*round((grid$y0[i]-y0)/w)))
      idx <- groups[[k]]
      if(length(idx)) metrics[i,] <- scout_metric(xy[idx,1],xy[idx,2],a[idx],comp[idx],grid$x0[i],grid$y0[i],w)
    }
    rm(b,geom,xy,a,p,comp,groups)
  }
  ans <- cbind(grid,as.data.frame(metrics))
  points <- st_as_sf(ans,coords=c("cx","cy"),crs=cfg$epsg,remove=FALSE)
  lonlat <- st_coordinates(st_transform(points,4326))
  ans$lon <- lonlat[,1];ans$lat <- lonlat[,2]
  ans$window_m <- w
  ans
}
scout_rank <- function(grid,cfg) {
  # Percentile ranks within this scan; heuristic weights, not universal beauty.
  ok <- grid$n>=cfg$min_n & is.finite(grid$size_contrast)&is.finite(grid$shape_irregularity)
  d <- grid[ok,,drop=FALSE]
  if(!nrow(d)) stop("No windows pass the minimum building-count filter.")
  pct <- function(x) if(length(x)==1) rep(.5,length(x)) else (rank(x,ties.method="average")-1)/(length(x)-1)
  density <- pct(d$n); small <- pct(-d$median_area_m2)
  contrast <- pct(d$size_contrast); large <- pct(d$large_footprint_share)
  irregular <- pct(d$shape_irregularity); diversity <- pct(d$shape_diversity)
  patchy <- pct(d$texture_contrast)
  # Moderate empty-space fraction is interesting; all-empty and all-full are not.
  void_balance <- pmax(0,1-abs(d$empty_subcell_share-.35)/.65)
  scores <- list(
    Swarm=.65*density+.35*small,
    "Giant among Small Things"=.65*contrast+.20*large+.15*density,
    Maze=.50*irregular+.25*diversity+.25*density,
    "Carved Void"=.55*void_balance+.30*patchy+.15*density,
    Collision=.40*contrast+.35*patchy+.25*diversity
  )
  # No repeated windows in the final contact sheet. Scores in full table
  # remain independently available for each archetype.
  for(nm in names(scores)) d[[paste0("score_",gsub(" ","_",tolower(nm)))]] <- scores[[nm]]
  used <- character()
  picked <- list()
  for(nm in names(scores)){
    order_idx <- order(-scores[[nm]],d$id)
    ix <- head(order_idx[!d$id[order_idx]%in%used],cfg$top)
    if(!length(ix)) next
    row <- d[ix,,drop=FALSE];row$archetype <- nm;row$score <- scores[[nm]][ix]
    row$rank_in_selection <- seq_len(nrow(row))
    row$maps_url <- sprintf("https://www.openstreetmap.org/?mlat=%.6f&mlon=%.6f#map=15/%.6f/%.6f",
                            row$lat,row$lon,row$lat,row$lon)
    used <- c(used,row$id)
    picked[[nm]] <- row
  }
  list(ranked=d,shortlist=do.call(rbind,picked))
}
scout_sheet <- function(shortlist,cfg,source,path) {
  pal <- c("#f9c32a","#f25586","#72dec6","#a5b8ff","#fd854f")
  bg <- "#18234b"
  cols <- min(4,cfg$top)
  rows <- ceiling(nrow(shortlist)/cols)
  png(path,width=cols*520,height=rows*590+110,res=110,bg="#fff8ec")
  on.exit(dev.off(),add=TRUE)
  par(mfrow=c(rows,cols),mar=c(2.0,.4,3.0,.4),oma=c(3.0,0,3.0,0),pty="s",xpd=FALSE)
  for(i in seq_len(nrow(shortlist))) {
    v <- shortlist[i,];w <- cfg$window
    box <- scout_box(v$x0,v$y0,v$x0+w,v$y0+w)
    b <- scout_read(source,box)
    if(nrow(b)) b <- b[lengths(st_intersects(b,box))>0,,drop=FALSE]
    plot.new()
    plot.window(xlim=c(v$x0,v$x0+w),ylim=c(v$y0,v$y0+w),asp=1,xaxs="i",yaxs="i")
    rect(v$x0,v$y0,v$x0+w,v$y0+w,col=bg,border=NA)
    if(nrow(b)){
      a <- as.numeric(st_area(b))
      color <- pal[findInterval(a,c(50,150,500,1500))+1L]
      plot(st_geometry(b),add=TRUE,col=color,border=NA)
    }
    title(main=paste(v$archetype,v$rank_in_selection,sep=" · "),cex.main=.85,line=.5)
    mtext(sprintf("%.4f, %.4f | %s centres",v$lat,v$lon,format(v$n,big.mark=",")),
      side=1,line=.5,cex=.66)
  }
  mtext(sprintf("KANTŌ SCOUT / v0 — %g km frames",cfg$window/1000),outer=TRUE,side=3,line=1,cex=1.5,font=2)
  mtext("Same scale, area colours and Tokyo Pop background throughout. © OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright",
    outer=TRUE,side=1,line=1,cex=.75)
}
scout_self_test <- function(){
  a <- scout_metric(c(1,5,90),c(1,5,90),c(10,100,1000),c(.9,.7,.5),0,0,100)
  z <- scout_metric(numeric(),numeric(),numeric(),numeric(),0,0,100)
  stopifnot(a[["n"]]==3,a[["median_area_m2"]]==100,
    abs(a[["area_intensity"]]-.111)<1e-12,a[["size_contrast"]]>0,
    a[["empty_subcell_share"]]==62/64,z[["n"]]==0,z[["empty_subcell_share"]]==1)
  d <- data.frame(id=letters[1:6],n=101:106,median_area_m2=seq(10,60,10),
    size_contrast=seq(.1,.6,.1),shape_irregularity=seq(.1,.6,.1),
    shape_diversity=seq(.05,.30,.05),texture_contrast=1:6,
    empty_subcell_share=seq(.1,.6,.1),large_footprint_share=seq(.1,.6,.1),
    lat=rep(35.6,6),lon=rep(139.7,6))
  ranked <- scout_rank(d,list(min_n=100,top=1))
  stopifnot(nrow(ranked$shortlist)==5,!anyDuplicated(ranked$shortlist$id),
    all(ranked$shortlist$score>=0&ranked$shortlist$score<=1))
  message("Scout metric and ranking self-test passed.")
}
run_scout <- function(){
  cfg <- scout_config();source <- scout_source()
  out <- file.path("data/raw/urban-cutouts-tokyo/scout-v0",
    paste0(substr(source$md5,1,12),"-",cfg$window,"m-",paste(cfg$bbox,collapse="_")))
  dir.create(out,recursive=TRUE,showWarnings=FALSE)
  cached <- file.path(out,"grid-metrics.rds")
  if(file.exists(cached)){
    message("Reusing cached grid metrics: ",cached)
    grid <- readRDS(cached)
  } else {
    grid <- scout_grid(cfg,source)
    saveRDS(grid,cached)
  }
  ranked <- scout_rank(grid,cfg)
  write.csv(grid,file.path(out,"grid-metrics.csv"),row.names=FALSE)
  write.csv(ranked$ranked,file.path(out,"ranked-windows.csv"),row.names=FALSE)
  write.csv(ranked$shortlist,file.path(out,"shortlist.csv"),row.names=FALSE)
  saveRDS(list(config=cfg,source=source,shortlist=ranked$shortlist),file.path(out,"scout-result.rds"))
  scout_sheet(ranked$shortlist,cfg,source,file.path(out,"contact-sheet.png"))
  message("Scout output: ",out)
  invisible(list(directory=out,grid=grid,shortlist=ranked$shortlist))
}
scout_self_test()
if(!("--self-test" %in% commandArgs(trailingOnly=TRUE))) scout_result <- run_scout()
