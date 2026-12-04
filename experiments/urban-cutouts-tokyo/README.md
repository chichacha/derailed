# Urban Cutouts · Edition 02 — The Art of Crowding / 密集の美学

Four station-centred Tokyo portraits: Shibuya, Shinjuku, Ginza and Tokyo Station. Approximate artistic reference centres, not official station or district boundaries. Nominal 4 km study squares (overlap allowed), default 1.5 km crop. UTM 54N, EPSG:32654. Reuses the Edition 01 polygon schema and composer; Edition 01 remains unchanged.

## First run
From the repository root, with sf and jsonlite installed:

```r
source("scripts/07_prepare_tokyo_cutouts.R")
```

The script downloads the Geofabrik Kantō PBF only if absent, to `data/raw/osm/kanto/kanto-latest.osm.pbf`. Manual download: https://download.geofabrik.de/asia/japan/kanto.html (save the exact filename at that path). The full regional building GeoPackage is reconstructed once and cached by PBF checksum under `data/raw/urban-cutouts-tokyo/`; it can be large. Local RDS assets contain the full selected polygons and metrics. Subsequent runs reuse the PBF and regional GeoPackage. No automatic refresh. The same raw PBF can feed a future Tokyo road study. Raw caches are gitignored.

Generate Shibuya first if preferred:

```r
Sys.setenv(TOKYO_AREAS="shibuya")
source("scripts/07_prepare_tokyo_cutouts.R")
Sys.unsetenv("TOKYO_AREAS")
```

Then `quarto preview` and open `experiments/urban-cutouts-tokyo/index.html`. Missing JSON is explicit; no fabricated geometry. Generate all four before publishing. A no-network self-test is available with `Rscript scripts/07_prepare_tokyo_cutouts.R --self-test`.

## Geometry and composition
- Full selected building polygons retained with holes, multipart geometry, OSM feature IDs, footprint area and compactness. Bounding-box candidate count is not an exact intersecting-building count or density estimate. Full footprint metrics are not clipped to the crop. No spatial deduplication.
- Colour by area, compactness, building tag, stable seeded colour or monochrome; eleven palettes including two Tokyo-specific additions. Default seeded colour and Tokyo Pop.
- Pan directly or use overview and keyboard; zoom 250 m to 4 km. SVG/PNG use the same viewport and include attribution. Windows overlap and do not represent administrative boundaries.
- Source: OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright. Building coverage and tag completeness vary. No claim of complete building inventory.
- First-pass source-only branch; local R extraction and visual review required before publication.
