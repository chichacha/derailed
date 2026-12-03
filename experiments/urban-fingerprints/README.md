# Urban Fingerprints / Edition 01 — Streets of Direction

A reusable R → JavaScript pipeline. The South Island collection includes Victoria Inner Harbour, Sidney, Colwood, Langford and Sooke; no fabricated OSM geometry is shipped.

## Run from the repository root

```r
install.packages(c("sf", "jsonlite"))
```

```sh
Rscript scripts/05_prepare_urban_fingerprints.R --self-test
Rscript scripts/05_prepare_urban_fingerprints.R
quarto preview
```

Open `experiments/urban-fingerprints/index.html` in the preview server. Running the R script writes five separate JSONs under `experiments/urban-fingerprints/data/`. Use the Colour tab study-area selector to switch between them. To preserve an existing Victoria JSON and generate only the four new areas in R, run:

```r
Sys.setenv(URBAN_AREAS = "sidney,colwood,langford,sooke")
source("scripts/05_prepare_urban_fingerprints.R")
Sys.unsetenv("URBAN_AREAS")
```

All five share the same cached PBF/GeoPackage; `--refresh` only refreshes the shared extract once during a successful batch. The renderer preserves the crop and styling between successfully loaded real study areas. Missing files are reported explicitly; the last real portrait stays visible. Quarto already copies the experiments directory to docs. The default downloads Geofabrik’s Island Administrative Region OSM PBF (about 105 MB at the time of writing) once, converts highway lines to a cached GeoPackage using sf/GDAL, then clips the existing 8 km window. No live Overpass query is needed. The app explicitly labels its synthetic fallback. Use the Data tab to load a local JSON without re-rendering. Run with `--refresh` to fetch a new extract. PBF, checksum-keyed road GeoPackage, retrieval metadata and clipped geometry are cached under ignored `data/raw/urban-fingerprints/`. If download fails, rerun or manually download from https://download.geofabrik.de/north-america/canada/british-columbia/island-admreg.html and save as `data/raw/urban-fingerprints/island-admreg-latest.osm.pbf`. Optional Overpass mode: install `osmdata`, set `Sys.setenv(URBAN_OSM_SOURCE="overpass")` before sourcing, and restore default with `Sys.unsetenv("URBAN_OSM_SOURCE")`. The acquisition date is not the extract snapshot date.

## Method

- Study centres: original Victoria Inner Harbour plus approximate municipal reference points for Sidney, Colwood, Langford and Sooke from BC Geographical Names (URLs stored in the R registry and JSON metadata). EPSG:32610; 8 km squares, UTM grid north. These are deliberately overlapping geographic windows, not municipal outlines.
- Read highway ways from the local regional GeoPackage in a padded geographic bounding box (or query Overpass in optional mode); project and clip in metres. Exclude construction and unlisted highway classes. Include paths as an optional layer.
- One output row per adjacent vertex pair, after clipping: [x1,y1,x2,y2,class_id,length_m,orientation_deg]. Coordinates are centre-relative, y north. Class IDs 0–4: arterial, collector, local, service, path. The axial orientation is atan2(dx,dy) modulo 180; not true north.
- Browser clips segments again to the chosen crop, weights legend by visible length, and draws Canvas and exportable SVG. Street segment lengths are not whole-street lengths. Radial colours use the clipped segment midpoint relative to the maximum centre-to-corner distance.
- The source is OpenStreetMap, ODbL 1.0 (https://www.openstreetmap.org/copyright). Preserve attribution and licence metadata with the exported database and artwork. Raw snapshots and clipped data are local; the rendering JSON is the distributable derived database under ODbL. Attribution appears on the live map and in SVG/PNG exports.
- No land polygon is included: blank areas mean no included road geometry, not necessarily water.

## Extend

Add a row to `study_areas` in the R script; unique ID, label, coordinates, local metric EPSG, extent, and `pbf_url` covering the study area. Load its generated JSON through the Data tab. Compare equal crop dimensions and road-class settings. The generated data directory contains only derived publication assets; don't copy raw caches into the site.

## Validation

R self-test exercises known bearings and classification without requesting data. The PBF download, GDAL translation and sf pipeline must be run locally. Synthetic test mode is explicitly labeled in both display and export.

## Material and orientation studio

The Finish tab offers Clean, Paper ink (default), Thread and Pencil, with handmade character and paper tooth controls. The deterministic vector bends keep segment endpoints unchanged; neither styling nor grain affects measured orientation or length. Canvas and SVG use the same paths, ink layers and seeded grain marks. PNG includes the rendered finish. Return to clean vector removes grain as well as layered ink.

The live orientation flower sits beside the colour-wheel rotation controls. The ring always shows orientation categories against fixed grid north; the opposite petals share one axial bin, with radius proportional to the square root of its length share relative to the largest bin. The flower is recalculated from clipped road lengths and current class filters, even when the map is coloured by another rule. In that case the flower explicitly uses an independent orientation palette. The dominant axis and normalized Shannon entropy (0–1, dependent on bins and rotation) accompany exact shares. Empty crops display no petals. Export the flower separately as SVG with source attribution. Map exports retain their existing square format.
