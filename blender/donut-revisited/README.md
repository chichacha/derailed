# Donut Revisited — 2021 → 2026 🍩

One donut. Five years later. This time, with Python.

An original procedural reconstruction inspired by Chi's own 2021 donut render.
The first study is one pink frosted donut in a Cycles portrait studio, with
editable candy instances, seeded drips, a baked-dough material and palette controls.

## Run in Blender

1. Check out the feature branch and open this folder in Positron.
2. Open `config.py`, choose a palette, seed and sprinkle style, then save.
3. Open Blender's **Scripting** workspace. In the Text Editor use **Text > Open**
   to open the external `build.py` file in this folder. (Do not paste it into an
   unsaved text block; relative paths are needed.)
4. Select **Run Script** (Alt-P). It builds a new independent scene. Your other
   scenes are not deleted. Every re-run creates another scene, so remove old
   generated scenes manually once you no longer need them.
5. Press Numpad 0 for the camera view; F12 renders the still in Cycles.
   To start with a quick preview, reduce RESOLUTION to 512 and CYCLES_SAMPLES
   to 24–32. Increase for your final still.
6. Select `03 | Procedural sprinkles` and open Geometry Nodes to inspect the
   live instance graph. The source is a point mesh with orientation, colour
   and shape attributes. The node graph builds pearls and rods and assigns
   materials; edit the settings in config.py and rebuild to change the points.

If the Blender build lacks a denoiser, set DENOISE=False and increase samples.
The script does not configure your GPU; choose your rendering devices in Blender
Preferences if desired.

## Decoration controls

| Control | What to change |
|---|---|
| SEED | Reproducible dough, icing and candy variation |
| PALETTE | Strawberry, Classic Chocolate, Tokyo Pop, Porcelain or Matcha |
| DOUGH_IRREGULARITY | Small baked-shape perturbations |
| ICING_DRIP_STRENGTH | Set 0 for a simple icing boundary; increase for drips |
| SPRINKLE_COUNT | Target count; very high counts may not fit |
| SPRINKLE_STYLE | rods, pearls or mixed |
| COLOUR_RULE | confetti (seeded colours) or bands (angular sectors) |
| SPRINKLE_RADIUS / HALF_LENGTH | Candy dimensions |
| MAJOR_RADIUS / MINOR_RADIUS | Torus proportions (major must exceed minor) |
| CAMERA_AZIMUTH / ELEVATION | Portrait angle |
| PALETTE JSON | Custom icing, backdrop and sprinkle hex colours |

The controls assume small variations around the default donut proportions;
very large changes could require studio reframing or revised candy spacing.
Placement rejects nearby centres but doesn't guarantee no rod intersections.
The icing is a designed surface, not a fluid simulation.

## Files

- `config.py` — creative controls
- `donut_surface.py` — shared toroidal surface, drip functions, normals
- `dough.py` — closed baked mesh
- `icing.py` — open parametric surface with thickness and soft edges
- `materials.py` — procedural shaders, linear RGB conversion and material palette
- `sprinkles.py` — seeded area-weighted sampling, point attributes, live Geometry Nodes
- `studio.py` — camera, three area lights, ground and Cycles render settings
- `build.py` — orchestrates the scene
- `batch_bake.py` — renders a queue of palettes and seeds to local PNGs
- `palettes.json` — five colour families (Tokyo Pop and Porcelain inspired by
  existing DERAILED palettes)

## Batch baking

Open `batch_bake.py` in Blender's Text Editor and Run Script. The default
order contains Strawberry, Classic Chocolate, Tokyo Pop and Matcha. Porcelain
remains available as an experimental palette. Edit FLAVOURS, SEEDS and BATCH_NAME
in the script to change the queue. PREVIEW produces a small 512 px / 24 sample
render; otherwise the script uses config.py. Results are saved to renders/batch-01/
by default (renders/batch-01-preview/ for previews). Existing PNGs are skipped
unless OVERWRITE is true.

## Saving and publishing

Both SAVE_SCENE and RENDER_STILL are false initially. Enable them for automatic
local output under scenes/ and renders/, or save via Blender's normal UI. Existing
automatically named .blend files are not overwritten. Working files, backups and
renders are ignored by Git; back them up independently.

For publication, select finished web-optimized images (or a film embed) and copy
them into an exhibition under experiments/. The production folder is not a
published gallery.

Terminal alternative, with Blender on PATH:

```sh
blender --background --python-exit-code 1 --python blender/donut-revisited/build.py
```

## Validation

Tested with Blender 4.3.2: default seeded build produced 480 candy points and a
Cycles preview with the expected materials and camera. This Linux build lacks
OpenImageDenoise, so preview denoising was disabled. Blender 5.3 was not available
for direct testing. Rendering and animation remain local; no public exhibit is
created yet.

Future studies: floating donuts, icing variations, meaningful data-driven
decoration and animation. Keep the first render simple and enjoy it.
