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
- `zero_gravity.py` — six-second zero-gravity motion study with baked physics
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

## Motion Lab — Zero G 001

Open `zero_gravity.py` as an external script in Blender and Run Script.
The script makes a new scene with four donuts from the existing asset modules,
a soft neutral studio, and zero gravity. A short kinematic launch supplies
initial velocities to Blender's rigid-body solver. The dough is the rigid body;
icing and sprinkle geometry follow it. The collision hull approximates the
donut's outer shape (other objects cannot pass through the hole).

The solver runs before playback and samples the motion into transform
keyframes. This means the baked animation can be scrubbed and saved in a
.blend without relying on a live physics cache. To change the physics or
launch parameters, edit the script and rerun it. It is not a seamless loop.

- Press Numpad 0 to view the camera, then Space to play the timeline.
- Edit FPS, DURATION, MOTION_SPEED, and the per-donut recipes to experiment.
- EEVEE is the default engine; choose CYCLES for a final render if desired.
- By default RENDER_ANIMATION is false: the script builds the scene only.
  Use Render > Render Animation when ready, or set RENDER_ANIMATION = True and rerun.
- PNG output goes into renders/zero-gravity/zero-g-001/frame_0001.png and
  onward. Use a new TAKE for changed settings; existing PNGs are skipped.
- OUTPUT_FORMAT = "MP4" requests an H.264 movie instead, if supported by
  the installed Blender build. PNG sequences are safer for long renders.
- Optional conversion of the PNG sequence using FFmpeg (if installed):

```sh
ffmpeg -framerate 24 -i blender/donut-revisited/renders/zero-gravity/zero-g-001/frame_%04d.png -c:v libx264 -pix_fmt yuv420p blender/donut-revisited/renders/zero-gravity/zero-g-001/zero-g-001.mp4
```

The new scene can be saved locally with File > Save As; other scenes are not
deleted. The render directory stays Git-ignored.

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
