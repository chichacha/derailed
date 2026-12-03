# Urban Fingerprints / Edition 01 — Streets of Direction

A reusable R → JavaScript pipeline. Victoria Inner Harbour is the first study area; no fabricated OSM geometry is shipped.

## Run from the repository root

```r
install.packages(c("sf", "osmdata", "jsonlite"))
```

```sh
Rscript scripts/05_prepare_urban_fingerprints.R --self-test
Rscript scripts/05_prepare_urban_fingerprints.R
quarto preview
```

Open `experiments/urban-fingerprints/index.html` in the preview server. Running the R script writes `experiments/urban-fingerprints/data/victoria-inner-harbour.json`. Quarto already copies the experiments directory to docs. If Overpass is unavailable, retry later; the app explicitly labels the synthetic fallback. Use the Data tab to load a local JSON without re-rendering. Run with `--refresh` to fetch a new OSM snapshot. The raw OSM and clipped geometry with OSM IDs are cached under ignored `data/raw/urban-fingerprints/`.

## Method

- Study centre: Victoria Harbour (48.424666, -123.3707), EPSG:32610; 8 km square, UTM grid north.
- Query highway ways in a padded geographic bounding box; project and clip in metres. Exclude construction and unlisted highway classes. Include paths as an optional layer.
- One output row per adjacent vertex pair, after clipping: [x1,y1,x2,y2,class_id,length_m,orientation_deg]. Coordinates are centre-relative, y north. Class IDs 0–4: arterial, collector, local, service, path. The axial orientation is atan2(dx,dy) modulo 180; not true north.
- Browser clips segments again to the chosen crop, weights legend by visible length, and draws Canvas and exportable SVG. Street segment lengths are not whole-street lengths. Radial colours use the clipped segment midpoint relative to the maximum centre-to-corner distance.
- The source is OpenStreetMap, ODbL 1.0 (https://www.openstreetmap.org/copyright). Preserve attribution and licence metadata with the exported database and artwork. Raw snapshots and clipped data are local; the rendering JSON is the distributable derived database under ODbL. Attribution appears on the live map and in SVG/PNG exports.
- No land polygon is included: blank areas mean no included road geometry, not necessarily water.

## Extend

Add a row to `study_areas` in the R script; unique ID, label, coordinates, local metric EPSG, and extent. Load its generated JSON through the Data tab. Compare equal crop dimensions and road-class settings. The generated data directory contains only derived publication assets; don't copy raw caches into the site.

## Validation

R self-test exercises known bearings and classification without requesting data. The actual OSM request and sf pipeline must be run locally. Synthetic test mode is explicitly labeled in both display and export.
