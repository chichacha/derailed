# KONBINI / コンビニ

**An atlas of invisible convenience.**

[← Research laboratory](../README.md) · [DERAILED](../../README.md)

Convenience stores are familiar features of everyday life in Japan. But what happens when we stop looking at individual shops and begin looking at their collective geography?

This investigation explores the distribution, relative specialization, abundance and nearest-site territories of mapped convenience stores across Tokyo's 23 special wards. A simple inventory becomes a way to examine the hidden spatial structure of the city.

**Stage:** Phase 01 — Research & Discovery. The notebooks are research artifacts in their own right; a public exhibition is not yet required.

## The atlas

| No. | Notebook | Question | Primary method |
| :---: | :--- | :--- | :--- |
| 01 | [東京二十三景 — Twenty-three Views of Convenience](01_tokyo_23_wards.qmd) | How does convenience vary by ward? | Spatial assignment, counts, composition and brand signatures |
| 02 | [コンビニ王国 — The Convenience Kingdoms](02_convenience_kingdoms.qmd) | Do the three major store concepts have different spatial signatures? | Location quotients, density and Shannon diversity |
| 03 | [コンビニ砂漠とデザート — Desert & Dessert](03_desert_and_dessert.qmd) | Where is mapped convenience scarce or abundant? | A 500 m sampling lattice, nearest distances and radius counts |
| 04 | [コンビニ領土 — The Territories](04_voronoi_territories.qmd) | What territory belongs to each nearest mapped site? | Voronoi geometry, area reconciliation and interactive Leaflet |

```mermaid
flowchart LR
    A["01 · Establish<br/>Geography and composition"] --> B["02 · Differentiate<br/>Kingdoms and signatures"]
    B --> C["03 · Measure<br/>Scarcity and abundance"]
    C --> D["04 · Partition<br/>Invisible territories"]
    classDef atlas fill:#e5e8df,stroke:#839d91,color:#263e3c
    class A,B,C,D atlas
```

This is the conceptual reading order. Notebooks 02–04 use the same [research pantry](research-pantry.R) and can render independently of notebook 01.

## DEFINE THAT — the semantic vocabulary

| Term | Working definition | Not equivalent to |
| :--- | :--- | :--- |
| **Mapped node** | An OpenStreetMap point tagged `shop=convenience` | A verified, currently operating physical store |
| **Store concept** | A provisional `brand_group` inferred from source tags and names | Corporate ownership or a parent-brand family |
| **Abundance** | Count of mapped nodes in a defined geography | Sales or demand |
| **Density** | Count per square kilometre | Convenience per resident |
| **Location quotient (LQ)** | Ward share of a concept divided by its share across all 23 wards | Revenue share or causal preference |
| **Desert** | Straight-line distance from a sample centre to its nearest mapped node | Walking accessibility |
| **Dessert** | Number of mapped nodes within a specified radius | Capacity or customer choice in practice |
| **Geometric site** | One distinct projected coordinate, potentially shared by several nodes | A deduplicated physical-store entity |
| **Territory** | Nearest-site Voronoi cell clipped to the study area | Franchise territory or actual catchment |

> [!IMPORTANT]
> Conventional Lawson, Natural Lawson and Lawson Store 100 are distinct store concepts in the inventory. The simplified five-category view groups the latter two under Other. A Lawson-family rollup is a separate, future semantic lens; do not silently interpret the existing Lawson category as the whole corporate family.

### Geography and measurement

- **Study area:** Tokyo's 23 special wards, official municipal codes 13101–13123, from the January 1, 2026 N03 boundary snapshot.
- **Candidate area:** the full available Kanto inventory for notebooks 03 and 04, including observations outside the study area.
- **Coordinate system:** WGS 84 / UTM zone 54N (EPSG:32654), in metres.
- **Spatial assignment:** strict point-within-ward membership in the ward summaries; boundary-only observations audited separately.
- **Sampling:** 500 m grid centres inside the study mask; count radii of 500 m and 1 km.
- **Tessellation:** one generator per distinct coordinate; assign cells to sites before clipping to the dissolved ward union.

> [!NOTE]
> Study area is not search area. A store outside the 23 wards can still be closest to a location inside them. Retaining external candidate sites reduces artificial edge effects; the Kanto extract is still a finite observation window.

## The pantry — evidence and lineage

| Input | Source | Local location |
| :--- | :--- | :--- |
| Kanto OSM extract | [OpenStreetMap](https://www.openstreetmap.org/copyright), regional PBF | `data/raw/osm/kanto/kanto-latest.osm.pbf` by default |
| Convenience-node inventory | [Script 11](../../scripts/11_inventory_kanto_konbini.R) | `data/raw/konbini-kanto/points-v1-<MD5>/inventory.rds` |
| Official Tokyo ward boundaries | [MLIT N03, 2026](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N03-2026.html), [Script 12b](../../scripts/12b_explore_japan_admin.R) | `data/raw/boundaries/japan/n03/2026/tokyo/extracted/` |

The PBF's checksum identifies the cached inventory. Notebook inputs are fingerprinted separately. Source name, brand, operator and node identifiers are retained; classifications are derived attributes rather than replacements for evidence.

```mermaid
flowchart TD
    O["OSM Kanto PBF"] --> E["11 · Extract and classify"]
    E --> I["Cached inventory.rds"]
    M["MLIT N03 Tokyo archive"] --> B["12b · Download and extract"]
    B --> T["Official boundary file"]
    I --> P["Projected Kanto nodes"]
    T --> W["23 ward geometries"]
    P --> J["Strict ward assignment"]
    W --> J
    J --> C["Ward counts and composition<br/>01 and 02"]
    P --> G["500 m sample grid metrics<br/>03"]
    W --> G
    P --> S["Distinct coordinate sites"]
    S --> V["Voronoi tessellation"]
    W --> V
    V --> L["Clipped territories · 04"]
    I --> N["Node-to-site bridge"]
    S --> N
    N --> H["Interactive store identity"]
    L --> H
    classDef raw fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef prep fill:#dce7e0,stroke:#839d91,color:#263e3c
    classDef curated fill:#dce6ee,stroke:#597e91,color:#263e3c
    class O,M,I,T raw
    class E,B,P,W,J,S,V,N prep
    class C,G,L,H curated
```

The diagram shows the logical dependency paths, not a single executable pipeline. The [interactive lineage explainer](data-lineage.html) provides another view; open that HTML file locally in a browser for the intended experience.

The earlier mainland Kanto [scope](../../scripts/12_scope_kanto_konbini.R) and [scouting](../../scripts/13_scout_kanto_konbini.R) scripts are useful upstream explorations, but are not required intermediates for the Tokyo notebooks.

<details>
<summary><strong>Inspect the analytical objects and their grain</strong></summary>

| Object | Grain / purpose |
| :--- | :--- |
| `konbini_projected` | One mapped OSM node; projected full Kanto inventory |
| `tokyo_23` | One official ward geometry |
| `tokyo_23_konbini` | One node assigned strictly inside a ward |
| `ward_match_audit` | One candidate node; spatial match counts and status |
| `ward_counts` | One ward, including zero-count wards |
| `ward_brand_composition` | One ward × observed store concept |
| `ward_kingdom_lq` | One ward × one of three selected store concepts |
| `grid_metrics` | One retained sample centre |
| `site_node_bridge` | One original node linked to a geometric site |
| `sites` | One distinct coordinate |
| `territories` | One contributing site with positive-area clipped geometry |
| `territory_summary` | One display concept category |

The site bridge is what allows the interactive map to trace a polygon back to its original OSM records, including multiple nodes at one coordinate.

</details>

## A visual research language

| Component | Role |
| :--- | :--- |
| [`_metadata.yml`](_metadata.yml) | Inherited Quarto settings, light/dark themes and field-note navigation |
| [`konbini.scss`](konbini.scss) | Document styling and observation/hypothesis/open-question callouts |
| [`research-pantry.R`](research-pantry.R) | Shared R preparation, ward and brand palettes, chart and map themes |
| Noto Sans JP / Noto Serif JP | Japanese text and atlas typography in R graphics |
| ggplot2 / gt / Leaflet | Static figures, analytical tables and interactive geographic exploration |

In notebook 04, hover over a territory to inspect the mapped name, concept and area. Click for original node identifiers and OpenStreetMap links. The geometry is shared between the static and interactive representations.

> [!TIP]
> Interactive inspection can reveal semantic issues that a static chart does not immediately expose. The Lawson sub-brand distinction is one such example. Keep the original observations available so that a new semantic lens can be applied without rebuilding the evidence.

## Reproduce locally

<details>
<summary><strong>1. Install the research tools</strong></summary>

Install R and Quarto. In R, install missing packages once:

```r
install.packages(c(
  "tidyverse", "fs", "sf", "here", "osmextract", "jsonlite",
  "gt", "systemfonts", "ragg", "leaflet"
))

systemfonts::get_from_google_fonts("Noto Sans JP")
systemfonts::get_from_google_fonts("Noto Serif JP")
```

Restart R if the fonts are not discovered. Package installation and font acquisition are setup activities, not automatic notebook render steps. Leaflet is optional for the interactive map; the static territory research remains available without it. Spatial packages may need platform-specific system dependencies.

</details>

<details>
<summary><strong>2. Prepare the local inputs</strong></summary>

From the repository root, place the Kanto PBF in the default location (or set `KONBINI_PBF` to an existing local extract).

```r
source("scripts/11_inventory_kanto_konbini.R")
source("scripts/12b_explore_japan_admin.R")
```

Script 11 reuses the existing extract and builds/reuses the local inventory cache. Script 12b downloads and extracts official Tokyo and Kanagawa N03 boundaries. See the [data preparation guide](../../scripts/README-konbini-kanto.md) for the wider Kanto exploration.

The notebook pantry expects exactly one cached `inventory.rds` and one selected Tokyo boundary input (GeoJSON preferred, otherwise shapefile). If several snapshots are present, choose deliberately rather than silently mixing them.

</details>

<details>
<summary><strong>3. Render one or all notebooks</strong></summary>

From the repository root:

```bash
cd research
quarto render konbini/01_tokyo_23_wards.qmd
quarto render konbini/02_convenience_kingdoms.qmd
quarto render konbini/03_desert_and_dessert.qmd
quarto render konbini/04_voronoi_territories.qmd
```

Or run `quarto render` from the research directory to render the project. Output is written to `research/_output/`, not the public website's `docs/`.

Notebook 04 may take longer because of tessellation, clipping and geometry validation. A street basemap is optional and requires a network connection when enabled.

</details>

## Research integrity

The notebooks include input fingerprints, environment information and checks on IDs, ward coverage, counts, composition and geometric reconciliation. The following constraints are part of the interpretation, not incidental technical details.

> [!WARNING]
> The inventory is point-only. Stores mapped exclusively as polygons are omitted, and OSM records may be incomplete, out of date or duplicated as real-world entities. Straight-line distance does not account for roads, railways, rivers, access restrictions or travel time. A large territory may cover industrial land or airport grounds, not an underserved residential neighbourhood.

## Discovery log

- [x] Establish ward geography and concept composition.
- [x] Compare spatial signatures of the three major store concepts.
- [x] Measure local scarcity and abundance at two radii.
- [x] Construct and validate nearest-site territories.
- [x] Explore original mapped store identities interactively.
- [ ] Compare store-concept and parent-brand-family views.
- [ ] Investigate socioeconomic and transport context, with appropriate data and denominators.
- [ ] Explore network-distance alternatives and sensitivity to mapping coverage.
- [ ] Decide whether to create an exhibition, an editorial story, or further research.

The unfinished items are possible detours, not commitments. No conclusions about pricing, wealth, retail strategy or customer behaviour have been established by the current notebooks.

## Sources and attribution

- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) — ODbL 1.0. Use appropriate attribution and review database licensing obligations when redistributing derived geographic assets.
- [Ministry of Land, Infrastructure, Transport and Tourism (MLIT), National Land Numerical Information N03](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N03-2026.html) — January 1, 2026 snapshot; CC BY 4.0 as recorded in the notebook attribution.

---

*First discover the geography. Then decide what to make of it.*
