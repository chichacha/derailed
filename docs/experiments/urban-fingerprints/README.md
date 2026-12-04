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

## Orientation flower

The Living Legend sits below the portrait and adapts to all five colour rules. The live orientation flower is a stylistic legend for Street orientation only. Other colour rules display their corresponding length legend; orientation groups, rotation controls and the flower are hidden. Switching back restores the previous axis count and rotation. The ring shows categories against fixed grid north; opposite petals share one axial bin, with radius proportional to the square root of its length share relative to the largest bin. The flower is recalculated from clipped road lengths and current class filters. The dominant axis and normalized Shannon entropy (0–1, dependent on bins and rotation) accompany exact shares. Empty crops display no petals. Export the current Living Legend separately as SVG (including the flower and its values, or the appropriate non-orientation legend), with source attribution. Only the rotation slider remains in the composer.

Experimental analog finishes are parked in the source for future research. The composer uses clean vector rendering and no grain by default, including in exports. No change to existing JSON or R preparation is required.

## Imaginary Atlas / City Generator

In Data, generate fictional grid, organic, radial, intersecting-grid or coastal street networks. Choose density (1–10) and a 32-bit integer seed, then Generate city; Shuffle selects a different seed without applying it until Generate is pressed. Shared lattice/radial vertices create coherent geometric networks with road hierarchy, service links and paths where appropriate. These are artistic procedural networks, not a calibrated urban simulation. All five colour rules, crop controls, legends and exports work on the same schema as real geometry. Generated JSON can be saved and reloaded via the upload control. All fictional exports and on-screen portraits are labelled as such. Return to real data with the study area selector or Reload selected study area. No new R work is needed. Paths/tracks are visible by default (including Reset style). Twelve curated palettes are provided.

## Reading the Living Legend

Road hierarchy uses the five simplified OSM tag groups defined in the R preparation script, not official municipal road classifications. Short definitions now sit alongside the bars and appear in the SVG export. Segment-length colouring is based on adjacent vertices after the initial R clip, so mapping granularity and curvature affect the appearance; it is not an estimate of city-block length or average street length. The orientation flower explains normalized length-weighted entropy and the need to keep comparison settings fixed. See https://wiki.openstreetmap.org/wiki/Highway_classification and https://wiki.openstreetmap.org/wiki/Way for source geometry and tags.
