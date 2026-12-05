# Urban Fingerprints · Edition 02 — Greater Tokyo / 街の記憶

The road-network companion to Urban Cutouts Tokyo. Twelve familiar places share the exact artistic reference centres in `scripts/tokyo_study_areas.R`: Shibuya (渋谷), Ginza (銀座), Hiroo (広尾), Kamata (蒲田), Yokohama (横浜), Machida (町田), Fujisawa (藤沢), Sangenjaya (三軒茶屋), Tsujido (辻堂), Kamiooka (上大岡), Unoki (鵜の木), Niijima (新島). Edition 01 South Island is unchanged.

## Local workflow

From repository root, after preparing Cutouts' Kanto PBF:

```r
source("scripts/10_prepare_tokyo_fingerprints.R")
```

Optional subset:
```r
Sys.setenv(TOKYO_FINGERPRINT_AREAS="shibuya,ginza")
source("scripts/10_prepare_tokyo_fingerprints.R")
Sys.unsetenv("TOKYO_FINGERPRINT_AREAS")
```

The first run reconstructs the regional highway ways using sf/GDAL and caches a checksum-keyed road GeoPackage in ignored `data/raw/urban-fingerprints-tokyo/`. It reuses `data/raw/osm/kanto/kanto-latest.osm.pbf` without downloading or refreshing it. The building GeoPackage is not a road source. Allow local disk space for the new road cache. Optional Overpass mode is explicit (`TOKYO_FINGERPRINT_SOURCE=overpass`, requires osmdata); do not mix snapshots without noting the different provenance. Missing areas are reported; successful extractions remain on disk.

Generated JSON lives in `experiments/urban-fingerprints-tokyo/data/`. Run `quarto preview`, open the new edition and inspect the twelve presets before publishing. No real road data is bundled by this source-only change. The inherited fallback is clearly marked fictional. Run `Rscript scripts/10_prepare_tokyo_fingerprints.R --self-test` for the no-network geometry check.

## Shared method

The same schema, road classes, five colour rules, orientation flower, length-weighted entropy, Imaginary Atlas, palettes and SVG/PNG/legend exports as Edition 01. UTM 54N (EPSG:32654); 4 km fixed study squares, 1.5 km default crop, 250 m crop increments. Compare at equal crop, orientation bin count, rotation and class filters. Grid north, not true north. Adjacent-vertex segment length is not whole-street length. Blank areas represent no included mapped road geometry, not a land/water classification. Source: OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright.

See [Edition 01 README](../urban-fingerprints/README.md) for the underlying method and interpretation of the Living Legend. Local extraction, browser review and Quarto render are required before merging.
