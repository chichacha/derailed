# Urban Cutouts · Edition 01 — Shapes of Dwelling

A building-footprint sibling to Urban Fingerprints. South Island collection: Victoria, Sidney, Colwood, Langford and Sooke. Same centres and nominal 8 km windows as Urban Fingerprints; default 2 km crop. No fabricated real building data.

From the repo root, with sf and jsonlite installed:
```r
source("scripts/06_prepare_urban_cutouts.R")
```
Then run `quarto preview` and open `experiments/urban-cutouts/index.html`. The script requires the existing `data/raw/urban-fingerprints/island-admreg-latest.osm.pbf`; it never downloads or refreshes it. It caches a checksum-keyed regional building GeoPackage and local full-feature RDS under `data/raw/urban-cutouts/`. It writes one compact rendering JSON per selected study area in the experiment data directory. All areas reuse the same cached regional building GeoPackage. The script does not modify road data. For a no-network self-test: `Rscript scripts/06_prepare_urban_cutouts.R --self-test`.

## Method
- GDAL OSM multipolygons with non-null building tag other than no; both way and relation identifiers retained, prefixed w/r.
- Select nearby polygons, project to EPSG:32610, repair invalid geometries, retain features intersecting the 8 km study square. Keep full footprint geometry and metrics before cropping; Canvas and SVG clip the view. Holes and multipart features retained. No attempt to deduplicate spatially overlapping OSM features.
- Polygon JSON: each feature has id, type, area_m2, compactness, polygons (array of polygons, each an array of closed rings, each an array of [x,y] pairs in local metres; y north). Area and perimeter of whole feature, compactness 4πA/P². Counts refer to loaded features, not exact visible counts.
- OSM building tags are incomplete and not a verified building-use classification. Footprint area is not floor area. Seeded colour is artistic only.
- Real OSM attribution in artwork exports; derived geometry under ODbL 1.0. See https://www.openstreetmap.org/copyright and https://gdal.org/en/stable/drivers/vector/osm.html.

## Status
South Island expansion. Generate the missing study-area JSONs locally before publishing. Browser shows an explicit missing-data notice; no synthetic replacement. Clean flat fills default; optional shadow and outline. Source-only branch until local render.

## Explore the collection

To preserve the existing Victoria JSON and generate only the four new areas:

```r
Sys.setenv(CUTOUT_AREAS="sidney,colwood,langford,sooke")
source("scripts/06_prepare_urban_cutouts.R")
Sys.unsetenv("CUTOUT_AREAS")
```

Drag the portrait or click/drag its overview navigator to move the crop. Arrow keys pan the focused portrait or overview; plus/minus zoom. Crop ranges from 250 m to 8 km and is clamped to the loaded study square. New cities reset the crop centre but preserve the scale and colour style. Reset style preserves crop position and extent; Recentre view resets the centre. Exports use the current crop offsets and include them in the filename and caption. Nine palettes include unchanged Tokyo Pop and Porcelain, plus brighter new combinations.
