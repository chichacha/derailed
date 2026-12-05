# Compare the familiar places before curating Edition 02.
# Run from repository root after script 07. Uses local JSON; no downloads or scout.
suppressPackageStartupMessages(library(jsonlite))
audition_greater_tokyo <- function() {
  ids <- c("shibuya","ginza","hiroo","kamata","yokohama","machida","fujisawa","sangenjaya","tsujido","kamiooka","unoki","niijima")
  paths <- file.path("experiments","urban-cutouts-tokyo","data",paste0(ids,".json"))
  missing <- !file.exists(paths)
  # Optional island candidate: do not block the mainland contact sheet.
  if(any(missing & ids!="niijima")) stop("Run script 07 for missing areas: ",
    paste(ids[missing & ids!="niijima"],collapse=", "))
  if(any(missing)) warning("Niijima JSON unavailable; leaving a labelled placeholder.")
  datasets <- lapply(seq_along(paths),function(i)
    if(missing[i]) NULL else read_json(paths[i],simplifyVector=FALSE))
  for(i in seq_along(ids)) {
    d <- datasets[[i]]
    if(is.null(d)) next
    stopifnot(identical(d$meta$id,ids[i]),d$meta$extent_m==4000,
      length(d$features)>0)
  }
  checksums <- vapply(datasets[!missing],function(d) as.character(d$meta$source_md5),character(1))
  if(length(unique(checksums))!=1L) stop("Mixed PBF snapshots; regenerate the available candidates with script 07.")
  out <- file.path("data","raw","urban-cutouts-tokyo","greater-tokyo-audition.png")
  dir.create(dirname(out),recursive=TRUE,showWarnings=FALSE)
  grDevices::png(out,width=2400,height=1900,res=150,bg="#f5efe2")
  on.exit(grDevices::dev.off(),add=TRUE)
  par(mfrow=c(3,4),mar=c(.5,.5,1.8,.5),oma=c(2,0,2,0),xaxs="i",yaxs="i",pty="s")
  h <- 750
  for(d in datasets) {
    plot.new()
    if(is.null(d)) {
      title(main="Niijima (Honson)",cex.main=1.1)
      text(.5,.5,"Geometry not generated",cex=.85,col="#62636b")
      next
    }
    plot.window(xlim=c(-h,h),ylim=c(-h,h),asp=1)
    rect(-h,-h,h,h,col="#f5efe2",border=NA)
    clip(-h,h,-h,h)
    for(f in d$features) for(poly in f$polygons) {
      rings <- lapply(poly,function(ring) do.call(rbind,lapply(ring,unlist)))
      exterior <- rings[[1]]
      if(max(exterior[,1]) < -h || min(exterior[,1]) > h ||
         max(exterior[,2]) < -h || min(exterior[,2]) > h) next
      xy <- do.call(rbind,lapply(rings,function(r) rbind(r,c(NA_real_,NA_real_))))
      xy <- xy[-nrow(xy),,drop=FALSE]
      polypath(xy[,1],xy[,2],col="#253b52",border=NA,rule="evenodd")
    }
    box(col="#b8b0a2")
    title(main=d$meta$label,cex.main=1.1)
  }
  mtext("DERAILED. / URBAN CUTOUTS 02 / COMPOSITION AUDITION / 1.5 KM",side=3,outer=TRUE,line=.5,cex=.9)
  mtext("© OpenStreetMap contributors · openstreetmap.org/copyright",side=1,outer=TRUE,line=.5,cex=.8)
  message("Wrote ",out)
  invisible(out)
}
audition_greater_tokyo()
