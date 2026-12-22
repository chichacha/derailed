# Urban Ink — 街の筆跡

A computational illustration series based on the mapped building footprints in
Urban Cutouts Greater Tokyo. No duplicate data, no inferred building heights.

## First run (Blender)

1. Check out this feature branch locally.
2. Open this folder in Positron and edit `config.py`.
3. Open Blender and switch to the Scripting workspace.
4. In the Text Editor choose **Text > Open**, then open the external
   `blender/urban-ink/build.py` file (do not paste it into an unnamed text).
5. Choose **Run Script** (Alt-P). The script creates a new isolated scene,
   leaving your previous scenes untouched.
6. Press Numpad 0 for the orthographic camera view, then F12 to render.
   Use Rendered viewport shading to see the scene lights. For editing nodes:
   select **Urban Ink | footprint outlines** in the Outliner (not the
   camera, paper or lights). Confirm the scene is **DERAILED | Urban Ink**
   (or its numbered copy) and the wrench tab shows **Urban Ink | live strokes**.
   Open the Geometry Nodes workspace. If the editor is pinned, unpin it;
   use Modifier mode, not Tool mode. Hover over the node editor and press
   Home to frame the existing node group. Do not click New: the modifier
   already has its node tree. OUTPUT must be geometry_nodes, not grease_pencil.

You can edit all Python files in Positron, save them, and run the script again.
Reload the external build.py text from disk if you edit the entry point itself.
Each run creates another scene intentionally; remove earlier generated scenes
manually once you no longer need them.

## Controls

The default is Shibuya, Porcelain, area grouping, a 1.5 km square crop,
and editable Geometry Nodes strokes. Use another location slug matching a
JSON file in `experiments/urban-cutouts-tokyo/data/`.

- PALETTE: any of the eleven original web composer palettes in palettes.json.
- RULE: area (same thresholds as web), compact, type, confetti or mono.
- SEED: the original stable FNV-1a colour assignment seed.
- OUTPUT: geometry_nodes (mesh ink) or grease_pencil (native editable strokes).
- CENTER_M, CROP_M, MIN_AREA_M2: crop coordinates and footprint filter.
- STROKE_RADIUS_M: stroke radius, in geographic metres, before scaling.
- MATERIAL_MODE: lit (default, Principled BSDF ink and paper) or flat (original
  emission-based look; scene lights have no effect on those materials).
- CAMERA_ELEVATION, CAMERA_AZIMUTH, CAMERA_ZOOM: initial orthographic framing;
  elevation 90 = north-up overhead and 60 = oblique. Higher zoom values
  widen the frame.
- KEY_POWER, FILL_POWER, RIM_POWER, WORLD_STRENGTH: initial light settings.
  Select each named area light in the Studio collection and edit its light
  data (power, color, size) and transform interactively.
- RENDER_ENGINE: EEVEE or Cycles; COLOR_MANAGEMENT applies to lit mode.
  Native Grease Pencil retains its own material/stroke pipeline.
- RENDER_STILL, SAVE_SCENE: optional automatic local output. Both are off
  by default; F12 and File > Save As work normally. Save scene output will not
  overwrite an existing named .blend file without your action.

## Modules

| File | Responsibility |
| --- | --- |
| config.py | Experiment knobs |
| urban_data.py | Read source, select crop, classify, convert sRGB |
| materials.py | Eight palette-backed mesh or Grease Pencil ink materials |
| geometry.py | One edge mesh with named point attributes; closed rings |
| nodes.py | Mesh to Curve, circular profile, Curve to Mesh, rule-based Set Material |
| grease.py | Native Grease Pencil drawing, stroke radius and palette material indices |
| studio.py | Scene, paper, camera, three area lights and render settings |
| build.py | Orchestrate the steps |

Geometry Nodes: the radius is exposed in the modifier. The Named Attribute
node reads group_area, group_compact, group_type, group_confetti or group_mono.
Changing its name changes the colour rule without rebuilding the mesh. Each
ring's group is constant across every point, allowing the colour to propagate
through the Curve to Mesh conversion. Native Grease Pencil is a separate
illustration path: rebuild with config.py when changing its assignment rule.
The first series retains the original flat ink option and adds lit linework
for light, shadow and material experiments; physical building heights are
still not inferred.

## Data and credits

The source is the existing Urban Cutouts JSON (OSM; UTM 54N local metre
coordinates), not a copy. Coordinates are scaled by 0.01 Blender units/metre.
The crop uses feature bounding-box overlap, with camera clipping. Interior
loops are preserved as outlines, not filled polygons. The source has no
verified heights or current building uses. Palette definitions mirror the
existing composer.js; keep them aligned if the web palettes change.

© OpenStreetMap contributors · ODbL 1.0
https://www.openstreetmap.org/copyright

Include attribution with published renders.

## Validation

The scripts were syntax-checked and smoke-tested in Blender 4.3.2 against
106 sampled real Shibuya footprints, producing 112 closed rings. Mesh
evaluation produced material assignments across all five area groups; the
native Grease Pencil drawing contained 112 strokes across the same five
groups. Blender 5.3 is the intended user environment but was not available
for a direct test. Check the generated scene before publishing. The updated studio was
smoke-tested with the same sampled source in Blender 4.3.2, including an
active Geometry Nodes modifier, the camera, three lights and a Cycles render.

Optional terminal execution (with Blender on PATH):

```sh
blender --background --python-exit-code 1 --python blender/urban-ink/build.py
```

Turn on RENDER_STILL in config.py if you want an automatic render.
