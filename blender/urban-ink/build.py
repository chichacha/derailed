"""Open this file from Blender's Scripting workspace, then Run Script."""
from pathlib import Path
import sys
import importlib
import bpy

# Both a terminal --python invocation and an external Blender text are supported.
text = getattr(getattr(bpy.context, "space_data", None), "text", None)
if text and text.filepath:
    ROOT = Path(bpy.path.abspath(text.filepath)).resolve().parent
else:
    ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import config
import urban_data
import materials
import geometry
import nodes
import grease
import studio
# Reload edited external modules when the script is run again.
for module in (config, urban_data, materials, geometry, nodes, grease, studio):
    importlib.reload(module)

data = urban_data.read_source(config.LOCATION)
palette = urban_data.read_palette(config.PALETTE)
rings = urban_data.select_rings(data, config)
if config.OUTPUT not in ("geometry_nodes", "grease_pencil"):
    raise ValueError("Unknown OUTPUT in config.py")

scene = studio.new_scene()
scene["source"] = data["meta"]["source"]
scene["attribution"] = data["meta"]["attribution"]
scene["license"] = data["meta"]["license"]
scene["location"] = config.LOCATION
scene["palette"] = config.PALETTE
scene["rule"] = config.RULE
scene["stroke_count"] = len(rings)

is_grease = config.OUTPUT == "grease_pencil"
if config.MATERIAL_MODE not in ("lit", "flat"):
    raise ValueError("MATERIAL_MODE must be lit or flat.")
inks = materials.palette_materials(palette, grease=is_grease,
                                  mode=config.MATERIAL_MODE, roughness=config.INK_ROUGHNESS)
if is_grease:
    obj = grease.build_grease(scene, rings, config, inks)
else:
    obj = geometry.build_source(scene, rings, config)
    modifier = nodes.add_ink_nodes(obj, config, inks)
    obj.modifiers.active = modifier
studio.setup(scene, config, palette)

if bpy.context.window:
    # Only select the artwork, never the camera, paper or lighting rig.
    bpy.context.view_layer.update()
    for other in bpy.context.view_layer.objects:
        if other != obj and other.select_get():
            other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
scene["material_mode"] = config.MATERIAL_MODE
if not is_grease:
    print(f"Select '{obj.name}' and open Geometry Nodes in scene '{scene.name}'. "
          f"Modifier: '{modifier.name}'.")
print(f"Urban Ink: {len(rings):,} rings | {config.PALETTE} | {config.RULE} | {config.OUTPUT}")

slug = f"{config.LOCATION}-{config.PALETTE.lower().replace(' ', '-')}-{config.RULE}-{config.OUTPUT}-{config.MATERIAL_MODE}"
if config.RENDER_STILL:
    folder = ROOT / "renders"
    folder.mkdir(exist_ok=True)
    scene.render.filepath = str(folder / f"{slug}.png")
    bpy.ops.render.render(write_still=True, scene=scene.name)
if config.SAVE_SCENE:
    folder = ROOT / "scenes"
    folder.mkdir(exist_ok=True)
    path = folder / f"{slug}.blend"
    if path.exists():
        print(f"Scene already exists; use File > Save As to overwrite: {path}")
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(path))
