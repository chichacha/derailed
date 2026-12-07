# Mountains Made of People / 人がつくる山脈

Room 05 — a Three.js sculpture of estimated residential population, inspired by population spike maps. No build step. The gallery entry opens an actual rotatable WebGL exhibit.

## Quick start

From the repository root, run `python -m http.server 8000` and open http://localhost:8000/experiments/mountains-made-of-people/. Internet access is needed for the pinned Three.js CDN modules. A clearly labeled procedural studio preview is shown if the real asset cannot be loaded.

## Real data

1. Download the Japan GeoPackage from [Kontur Population on HDX](https://data.humdata.org/dataset/kontur-population-japan) and decompress it if necessary. Place the raw GeoPackage in the shared repository-root `data/raw/kontur/` directory. The root `.gitignore` already excludes `data/raw/`. The current default file is `kontur_population_JP_20261201.gpkg`.
2. Install R packages: `install.packages(c("tidyverse", "sf", "h3jsr", "DBI", "RSQLite", "jsonlite"))`.
3. In Positron (or RStudio), use the repository root as your working directory and open `scripts/prepare_population.R` (inside this exhibit). Run the nine numbered sections in order. The default `input_file` points to the inspected December 1 release; adjust it for other releases or leave it blank to choose the file interactively.
4. The interactive default exports only Japan at resolution 6. Inspect the intermediate tibbles and optional ggplot previews. To explore Kanto at resolution 8 next, set `regions_to_make <- "kanto"` and `resolutions_to_make <- 8L` in Step 05, then rerun Steps 05–09. For all nine assets, use `regions_to_make <- c("japan", "kanto", "kansai")` and `resolutions_to_make <- 6:8`.
5. Review `export_summary` for cell counts, population totals and JSON file sizes. Reload the exhibit and select the generated geography and resolution. Missing assets fall back to a clearly labelled synthetic preview.
6. Full Japan resolution 8 can be large: check file size, loading time and mobile GPU memory before publishing. Commit the desired generated JSON assets only; `data/.gitkeep` is an empty placeholder that lets Git track the directory before data is generated.

The terminal batch workflow remains available and generates all nine assets:

```bash
Rscript experiments/mountains-made-of-people/scripts/prepare_population.R "/path/to/kontur_population_JP.gpkg"
```

Optional arguments 2 and 3 specify output directory and SQLite source table name respectively (default: `population`).

## Design and semantics

- Source discovery in `scripts/scratch.R` found `fid`, `geom`, `h3` and `population`. The inspected release declares generic geometry in EPSG:3857, but `sf::st_read()` failed in the local environment. The preparation script reads only `h3` and `population` using a read-only RSQLite connection and reconstructs H3 centres. The exact cause of the original geometry error is unconfirmed.

- The source is resolution 8. Coarser cells aggregate using H3 parent IDs; totals are checked before exporting. Regional views use rectangular bounds applied to source-cell centres (not official regional boundaries).
- The projection is Lambert azimuthal equal-area centred on Japan. Columns are approximate regular hexagonal prisms rather than exact projected H3 boundaries. Unpopulated cells are omitted; no separate coastline is drawn.
- Population per cell and population per full H3 cell area are distinct measures. Full cell area includes water; regional parent cells can be partial. Each view normalizes colour and height to its own maximum. Linear, sqrt and log transforms change visual emphasis only.
- Rendering uses a single InstancedMesh per view. Select a column using raycasting, orbit/pan/zoom with OrbitControls, tune height/width, switch palettes, reset camera and save the displayed canvas as PNG.
- PNG export is at current rendered canvas resolution, not a print-resolution exporter. LOD selection is manual in v0; automatic zoom-based loading and exact H3 polygon geometry are future work.
- Kontur Population is attributed to Kontur via HDX, CC BY 4.0; retain the original dataset release filename and cite the actual release metadata when publishing. No real population files are bundled in this initial implementation.

## Validation

The R script validates unique resolution-8 IDs, finite nonnegative counts and population conservation on aggregation. Browser and R end-to-end validation require the actual GeoPackage and local preview; the synthetic preview is not empirical data.
