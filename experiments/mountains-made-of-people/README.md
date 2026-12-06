# Mountains Made of People / 人がつくる山脈

Room 05 — a Three.js sculpture of estimated residential population, inspired by population spike maps. No build step. The gallery entry opens an actual rotatable WebGL exhibit.

## Quick start

From the repository root, run `python -m http.server 8000` and open http://localhost:8000/experiments/mountains-made-of-people/. Internet access is needed for the pinned Three.js CDN modules. A clearly labeled procedural studio preview is shown if the real asset cannot be loaded.

## Real data

1. Download the Japan GeoPackage from [Kontur Population on HDX](https://data.humdata.org/dataset/kontur-population-japan) and decompress it if necessary. Keep the raw GeoPackage outside the repo.
2. Install R packages: `install.packages(c("sf","h3jsr","data.table","jsonlite"))`.
3. From the repository root: `Rscript experiments/mountains-made-of-people/scripts/prepare_population.R "/path/to/kontur_population_JP.gpkg"`.
4. Review the nine generated JSON assets under `data/`, reload the exhibit and test the controls. Commit the desired assets when ready. The script accepts an optional output directory and layer name as arguments 2 and 3.
5. For initial testing, use Japan resolution 6, then Kanto resolution 8. Full Japan resolution 8 can be large: check file size, loading time and mobile GPU memory before publishing. GitHub Pages does not require a build step.

## Design and semantics

- The source is resolution 8. Coarser cells aggregate using H3 parent IDs; totals are checked before exporting. Regional views use rectangular bounds applied to source-cell centres (not official regional boundaries).
- The projection is Lambert azimuthal equal-area centred on Japan. Columns are approximate regular hexagonal prisms rather than exact projected H3 boundaries. Unpopulated cells are omitted; no separate coastline is drawn.
- Population per cell and population per full H3 cell area are distinct measures. Full cell area includes water; regional parent cells can be partial. Each view normalizes colour and height to its own maximum. Linear, sqrt and log transforms change visual emphasis only.
- Rendering uses a single InstancedMesh per view. Select a column using raycasting, orbit/pan/zoom with OrbitControls, tune height/width, switch palettes, reset camera and save the displayed canvas as PNG.
- PNG export is at current rendered canvas resolution, not a print-resolution exporter. LOD selection is manual in v0; automatic zoom-based loading and exact H3 polygon geometry are future work.
- Kontur Population is attributed to Kontur via HDX, CC BY 4.0; retain the original dataset release filename and cite the actual release metadata when publishing. No real population files are bundled in this initial implementation.

## Validation

The R script validates unique resolution-8 IDs, finite nonnegative counts and population conservation on aggregation. Browser and R end-to-end validation require the actual GeoPackage and local preview; the synthetic preview is not empirical data.
