# A Cloud of People / 人の粒子

Room 05, No. 19. Sister exhibition to [Mountains Made of People](../mountains-made-of-people/README.md). Population as atmosphere rather than terrain.

## Preview

From repository root:

```sh
python -m http.server 8000
```

Open http://localhost:8000/experiments/a-cloud-of-people/. The page requires WebGL and internet access for the pinned Three.js, H3 JS and Proj4js browser libraries. No R script, build step or duplicated JSON assets are required. Use 40,000 particles and resolution 6 on slower devices.

## Shared data and method

The page reads the existing sibling Japan r6/r7 JSON files directly. Both have schema 1, the same LAEA projection and modeled residential population (Kontur via HDX, CC BY 4.0). The original preparation lineage lives in the Mountains exhibit. Missing or invalid data produces an explicit error, never synthetic substitutes.

The Tokyo and Osaka/Kyoto views select whole cells by their projected centres inside rectangles of 160 × 150 km and 150 × 130 km, respectively. They are study windows, not administrative boundaries.

For selected cells with population P, allocate a fixed budget N by cumulative proportional rounding with a seeded random offset. Every particle represents approximately P/N people; individual cell allocations are rounded to integers (absolute error below one dot). The allocation conserves N, not exact individual cell counts. Sparse cells may get no particles.

Generate seeded positions uniformly inside planar triangles formed by projected H3 boundary vertices and their cell centre. This is a modeled visualization, not observed individual positions; no land, building or coastline mask is applied. Vertical displacement is artistic and independent of population density. Density colour uses full H3 cell area, square-root scaling and the current view maximum; do not compare colours across views without adjusting for that normalization.

## Controls

Choose geography, source resolution, particle budget and seed. Adjust particle thickness, size, opacity, palette and colour encoding without resampling. Top-down switches to a flat dot map. Orbit, pan, zoom, slowly rotate or save a PNG at the displayed canvas resolution.

## Validation

Both repository assets reconciled to 123,367,000 modeled residents. The allocation algorithm was tested with 40k, 140k and 320k dots on both datasets; all six allocations conserve the requested total and have per-cell errors below one dot. JavaScript syntax and literal DOM IDs were checked. Live WebGL rendering, projected polygon sampling and CDN availability still require browser testing.

Cover illustration in the gallery is procedural, not an empirical map.
