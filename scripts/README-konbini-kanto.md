# KONBINI / コンビニ — Desert or Dessert?
An R-first analysis branch. Discover the geography before deciding what to exhibit. No HTML, gallery entries, rendered assets or generated datasets are committed.

## Run from the repository root

Install missing packages once:
```r
install.packages(c("tidyverse", "fs", "sf", "osmextract", "jsonlite"))
```

The scripts are numbered, commented RStudio walkthroughs using tidyverse and fs. No custom named functions to unpack. Run sections in sequence, or source a complete script from the repository root. Intermediate objects are deliberately visible in the Environment pane. Script 11 reuses the existing inventory cache; delete that cache only if you deliberately want to inspect or rerun the extraction and brand-classification steps. Restart the R session when changing source files or boundaries to avoid reusing stale in-memory objects.

### 01. Inventory the existing extract
```r
source("scripts/11_inventory_kanto_konbini.R")
konbini_inventory$brand_counts
konbini_inventory$missing
konbini_inventory$directory
```
Default source: `data/raw/osm/kanto/kanto-latest.osm.pbf`, shared with Urban Cutouts and Fingerprints. No OSM downloads or refreshes. Set KONBINI_PBF if the file is elsewhere. First run can take disk space and time because osmextract translates the points layer into a GeoPackage. The original PBF is preserved. Repeated runs use a checksum-keyed RDS inventory. Delete that inventory directory to rerun extraction deliberately.

Grain is **one mapped OSM node tagged shop=convenience**, not one independently verified physical store. Polygon-mapped stores are deliberately deferred. Keep raw name, brand, Wikidata, operator and OSM node ID. Brand aliases are provisional; inspect raw-brand counts, unknowns and inferred name matches before defining a canonical brand. Natural Lawson and Lawson Store 100 stay separate. All-extract counts may include islands. No market-share or census claims.

### 02. DEFINE THAT: mainland Kanto
Use a local prefecture polygon dataset in the default location (`data/raw/konbini-kanto/boundaries/japan-adm1.geojson`) or set KONBINI_BOUNDARY to a local file. Default prefecture name field is shapeName; override via KONBINI_PREF_FIELD if necessary. The optional alternative below downloads a separate Japan ADM1 boundary once from geoBoundaries gbOpen (not another OSM PBF).
```r
Sys.setenv(KONBINI_FETCH_BOUNDARY = "1")
source("scripts/12_scope_kanto_konbini.R")
Sys.unsetenv("KONBINI_FETCH_BOUNDARY")
konbini_scope$counts
```
Tokyo, Kanagawa, Chiba, Saitama, Ibaraki, Tochigi and Gunma are selected explicitly. Use the largest connected land polygon of their union; Niijima and other detached islands are excluded. Review the resulting boundary and excluded point counts before treating it as authoritative: a boundary dataset may contain cartographic artifacts or generalized coastlines. Prefecture names must match after transliteration; the script fails rather than quietly omitting a prefecture. Prefecture shares are shares of mapped nodes, including unclassified nodes, not sales or true store shares.

### 03. Scout the art
```r
source("scripts/13_scout_kanto_konbini.R")
head(konbini_scout$desert)
head(konbini_scout$dessert)
head(konbini_scout$oasis)
```
Default 2 km grid, 1 km search radius, 30 candidates per shortlist. Optional controls before sourcing script 13:
```r
Sys.setenv(KONBINI_GRID_M="1000", KONBINI_RADIUS_M="500", KONBINI_TOP="20")
source("scripts/13_scout_kanto_konbini.R")
Sys.unsetenv(c("KONBINI_GRID_M","KONBINI_RADIUS_M","KONBINI_TOP"))
```
- Desert: land grid centres farthest from a mapped mainland node. Approximate search, not the exact largest empty circle. Mountain/forest locations are valid artistic candidates, not necessarily inhabited places.
- Dessert: mapped nodes within radius, then distinct known brand groups as tie breaker. Nearby grid centres may share stores.
- Oasis: largest mainland-clipped Voronoi cells, one generator per distinct coordinate. Collocated nodes are retained as a count, with Mixed label for conflicting brands.
- Projected UTM 54N straight-line distances, not walking distance. Boundary flags identify where excluded stores could change grid scores. External stores and mapping gaps can inflate apparent deserts and Voronoi territories. Voronoi cells are geometric nearest-site territories, not actual catchments.

All results stay under gitignored data/raw/konbini-kanto/ (CSV summaries, scoped sf objects, reusable Voronoi geometry, RDS cache); no website or Quarto render required. Inspect shortlists, coordinates, and OSM links before choosing an artwork. Next: real-store entity reconciliation, hexbin brand composition, Delaunay neighbours, exact/constrained largest empty circle, optional station proximity and interactive exhibition.

For interactive inspection, try `View(konbini_table)`, `View(prefecture_lookup)`, `View(excluded_points)`, `View(grid_metrics)`, or `View(oasis)`. Plotting suggestions at the end of each script are commented out; no artwork is produced automatically. Voronoi site IDs are local to each run and can differ from the original script’s ordering; use OSM node IDs and coordinates for comparison.

Data: © OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright. Optional boundary: geoBoundaries, https://www.geoboundaries.org/; preserve the downloaded metadata and its source/license when publishing.
