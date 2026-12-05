# Urban Cutouts · Edition 02 — Greater Tokyo / 街のかたち

Twelve candidates for The Familiar, a growing collection of personal geography: Shibuya, Ginza, Hiroo, Kamata, Yokohama (Chinatown/Kannai), Machida (Haramachida), Fujisawa, Sangenjaya, Tsujido, Kamiooka, Unoki and Niijima (Honson). Niijima is optional until local extract coverage is confirmed. Approximate artistic reference centres, not official station or district boundaries. Shibuya and Ginza retain their original centres; Shinjuku and Tokyo Station datasets are archived in place but no longer featured. Nominal 4 km study squares (overlap allowed), default 1.5 km crop. UTM 54N, EPSG:32654. Reuses the Edition 01 polygon schema and composer; Edition 01 remains unchanged.

## First run
From the repository root, with sf and jsonlite installed:

```r
source("scripts/07_prepare_tokyo_cutouts.R")
```

The script downloads the Geofabrik Kantō PBF only if absent, to `data/raw/osm/kanto/kanto-latest.osm.pbf`. Manual download: https://download.geofabrik.de/asia/japan/kanto.html (save the exact filename at that path). The full regional building GeoPackage is reconstructed once and cached by PBF checksum under `data/raw/urban-cutouts-tokyo/`; it can be large. Local RDS assets contain the full selected polygons and metrics. Subsequent runs reuse the PBF and regional GeoPackage. No automatic refresh. The same raw PBF can feed a future Tokyo road study. Raw caches are gitignored.

Generate the new mainland candidates using the cached region (if the earlier five are missing, generate them too):

```r
Sys.setenv(TOKYO_AREAS="sangenjaya,tsujido,kamiooka,unoki")
source("scripts/07_prepare_tokyo_cutouts.R")
Sys.unsetenv("TOKYO_AREAS")
```

Try Niijima separately so missing island coverage cannot interrupt the mainland workflow:
```r
Sys.setenv(TOKYO_AREAS="niijima")
source("scripts/07_prepare_tokyo_cutouts.R")
Sys.unsetenv("TOKYO_AREAS")
```
If the local Kanto PBF does not cover Honson, the script reports missing geometry; do not invent buildings or replace the cached snapshot automatically. The audition sheet will label Niijima as missing.

Then `quarto preview` and open `experiments/urban-cutouts-tokyo/index.html`. Missing JSON is explicit; no fabricated geometry. Generate every featured candidate before publishing; omit any unavailable candidate from the published dropdown. If files came from different PBF checksums, regenerate the featured areas together. To audition them before committing to the exhibition, run `source("scripts/09_audition_greater_tokyo.R")`. It creates a local contact sheet at `data/raw/urban-cutouts-tokyo/greater-tokyo-audition.png` using the same 1.5 km crop and monochrome treatment for every candidate. The new centres are provisional; use the composer overview and pan to refine them after reviewing the actual footprints. The scout remains an independent, unchanged research tool. A no-network self-test is available with `Rscript scripts/07_prepare_tokyo_cutouts.R --self-test`.

## Geometry and composition
- Full selected building polygons retained with holes, multipart geometry, OSM feature IDs, footprint area and compactness. Bounding-box candidate count is not an exact intersecting-building count or density estimate. Full footprint metrics are not clipped to the crop. No spatial deduplication.
- Colour by area, compactness, building tag, stable seeded colour or monochrome; eleven palettes including two Tokyo-specific additions. Default seeded colour and Tokyo Pop.
- Pan directly or use overview and keyboard; zoom 250 m to 4 km. SVG/PNG use the same viewport and include attribution. Windows overlap and do not represent administrative boundaries.
- Source: OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright. Building coverage and tag completeness vary. No claim of complete building inventory.
- Local R extraction, contact-sheet review and Quarto render required before publication. Do not merge with missing candidate JSON. Generated docs are refreshed locally by the usual render workflow.

## Kantō Scout v0 — let the geometry choose

After script 07 has created the regional building GeoPackage, run:
~~~r
source("scripts/08_scout_kanto_cutouts.R")
scout_result$directory
scout_result$shortlist[,c("archetype","rank_in_selection","lat","lon","n","score")]
~~~

This is an independent local R&D utility; no website changes and no additional download. The default search covers an approximate greater Tokyo/Yokohama rectangle (139.25°E–140.05°E, 35.30°N–35.95°N), not all Kantō. It scans a stable, non-overlapping 2 km UTM grid with 4x4-window tiles and spatially filtered reads from the existing checksum-keyed GeoPackage. It caches grid metrics under data/raw/urban-cutouts-tokyo/scout-v0/; all results stay gitignored.

Outputs: grid-metrics.csv (all cells), ranked-windows.csv (eligible cells and all five scores), shortlist.csv (unique selected windows, centre coordinates and OSM links), contact-sheet.png (up to 20 real footprint portraits), scout-result.rds. Each portrait uses the same footprint-area colour bins and Tokyo Pop palette for visual comparison. The R object scout_result is available after sourcing.

Five heuristic archetypes: Swarm (high count/small median area), Giant among Small Things (P90/P10 area contrast), Maze (low compactness and compactness variation), Carved Void (moderate empty centroid subcells and patchiness), Collision (size contrast, patchiness and shape variation). Rankings are relative to the eligible cells in this scan. No universal beauty score. Maze and Collision are proxies, not measures of street topology or orientation. The contact sheet renders actual polygons intersecting the window; metrics assign full footprints by centroid, so counts/area sums are approximate and may differ from visible polygons. Empty centroid subcells do not establish parks, water, or true built coverage; overlapping OSM features are not spatially deduplicated. All portraits and source data carry OSM attribution.

Optional controls:
~~~r
Sys.setenv(SCOUT_WINDOW_M="2500", SCOUT_TOP="3",
           SCOUT_BBOX="139.25,35.30,140.05,35.95",
           SCOUT_MIN_BUILDINGS="100")
source("scripts/08_scout_kanto_cutouts.R")
Sys.unsetenv(c("SCOUT_WINDOW_M","SCOUT_TOP","SCOUT_BBOX","SCOUT_MIN_BUILDINGS"))
~~~
For a quick trial, use SCOUT_BBOX="139.62,35.58,139.82,35.77" and SCOUT_TOP="2". Widen bounds after checking the first results; broad scans can be expensive. Grid cache is keyed by PBF checksum, bounds and window size. Delete grid-metrics.rds if you deliberately want to recompute metrics. A no-data test: Rscript scripts/08_scout_kanto_cutouts.R --self-test.

v0 deliberately does not add winners to the browser composer automatically. Curate promising frames from the contact sheet first, then promote selected coordinates to the edition. Orientation and exact union/clipped area are later improvements.
