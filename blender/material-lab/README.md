# DERAILED Material Lab

A small library of editable, procedural Blender materials. No images, external
texture files, add-ons or Python packages are required.

| Recipe | Surface |
| --- | --- |
| `plaster.py` | Matte plaster with cloudy pigment and two scales of bump |
| `linen.py` | Woven linen-inspired crosshatch, fine fibre texture and sheen |
| `wood.py` | Sanded wood-inspired long, directional grain |
| `brushed_brass.py` | Metallic coloured reflection and fine brushing |

## Experiment in Blender

1. Select a mesh, then open the Scripting workspace.
2. Open any of the four Python files in the Text Editor.
3. Change `COLOR` to a hex colour such as `"#2266AA"`.
4. Click **Run Script**, then view the result in Material Preview or Rendered mode.
5. Open the Shading workspace. All shader nodes are editable; the node labelled
   **Base colour (edit me)** holds the main colour.

Each run creates a new material rather than rebuilding an old one, preserving
prior UI edits. By default it assigns the new material to the active material
slot of the active mesh only. Set `APPLY_TO_ACTIVE_OBJECT = False` to create just
the material. The fake user flag keeps it when the blend file is saved.

## Common controls

- `COLOR`: sRGB hex string; automatically converted to scene-linear RGB.
- `SCALE`: positive texture-frequency multiplier; larger values give finer detail.
- `ROUGHNESS`: 0–1, from glossy to diffuse reflections.
- `BUMP_STRENGTH`: 0–1; 0 disables simulated relief.
- `COLOR_VARIATION`: 0–1; 0 uses the chosen colour without texture-driven shading.

Textures use object-local coordinates, so object size and unapplied transforms
affect apparent scale. Adjust SCALE for your model. Grain in wood and brass
runs along local X. Linen's crossed thread pattern is designed primarily for
surfaces in the local XY plane. These are artistic approximations, not scanned
or physically measured surfaces; bump does not change silhouettes. Brass
anisotropic highlights also depend on UV tangent direction. Studio lighting,
especially large area lights, helps metallic and fabric finishes read clearly.

## Reuse from another script

Inside Blender's Python environment, add the directory to Python's import path
and import whichever recipe you want. Replace the path with your clone's path.

```python
import sys
sys.path.insert(0, "/absolute/path/to/derailed/blender/material-lab")

from plaster import create_material as plaster
from linen import create_material as linen
from wood import create_material as wood
from brushed_brass import create_material as brass

mat = plaster(color="#D94F30", scale=1.5, bump_strength=0.35)
# Assign explicitly to the active mesh if desired:
import bpy
bpy.context.view_layer.objects.active.active_material = mat
```

All recipes share the same function signature, so swapping finishes or looping
through your favourite palettes is simple. Each is self-contained so it can
also run directly from the Blender Text Editor. Keep UI experiments in a
.blend file; changing node parameters there does not rewrite the Python source.
