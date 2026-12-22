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
if config.OUTPUT not in ("buildings", "geometry_nodes", "grease_pencil"):
    raise ValueError("Unknown OUTPUT in config.py")
is_buildings = config.OUTPUT == "buildings"
if is_buildings and not 0 <= config.MIN_HEIGHT_M <= config.MAX_HEIGHT_M:
    raise ValueError("Expected 0 <= MIN_HEIGHT_M <= MAX_HEIGHT_M")
if config.MATERIAL_PRESET not in ("painted_plaster", "paper", "ceramic", "metal"):
    raise ValueError("Unknown MATERIAL_PRESET in config.py")
items = urban_data.select_polygons(data, config) if is_buildings else urban_data.select_rings(data, config)

scene = studio.new_scene()
scene["source"] = data["meta"]["source"]
scene["attribution"] = data["meta"]["attribution"]
scene["license"] = data["meta"]["license"]
scene["location"] = config.LOCATION
scene["palette"] = config.PALETTE
scene["rule"] = config.RULE
scene["polygon_count" if is_buildings else "stroke_count"] = len(items)
scene["height_semantics"] = "Artistic random heights, not observed" if is_buildings else "None"

is_grease = config.OUTPUT == "grease_pencil"
if config.MATERIAL_MODE not in ("lit", "flat"):
    raise ValueError("MATERIAL_MODE must be lit or flat.")
inks = materials.palette_materials(palette, grease=is_grease,
                                  mode=config.MATERIAL_MODE, roughness=config.INK_ROUGHNESS,
                                  preset=config.MATERIAL_PRESET if is_buildings else None,
                                  paint_options=dict(variation=config.PAINT_VARIATION,
                                                     grain_scale=config.PAINT_GRAIN_SCALE,
                                                     bump_strength=config.PAINT_BUMP_STRENGTH,
                                                     bump_distance=config.PAINT_BUMP_DISTANCE))
if is_grease:
    obj = grease.build_grease(scene, items, config, inks)
elif is_buildings:
    obj = geometry.build_buildings(scene, items, config)
    modifier = nodes.add_building_nodes(obj, config, inks)
    obj.modifiers.active = modifier
else:
    obj = geometry.build_source(scene, items, config)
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
scene["material_preset"] = config.MATERIAL_PRESET if is_buildings else "ink"
if not is_grease:
    print(f"Select '{obj.name}' and open Geometry Nodes in scene '{scene.name}'. "
          f"Modifier: '{modifier.name}'.")
print(f"Urban Ink: {len(items):,} {'polygons' if is_buildings else 'rings'} | {config.PALETTE} | {config.RULE} | {config.OUTPUT}")

slug = f"{config.LOCATION}-{config.PALETTE.lower().replace(' ', '-')}-{config.RULE}-{config.OUTPUT}-{config.MATERIAL_MODE}"
if is_buildings:
    slug += f"-{config.MATERIAL_PRESET}"
folder = ROOT / "renders"
folder.mkdir(exist_ok=True)
still_path = folder / f"{slug}.png"
if config.CAMERA_ANIMATION == "flyover":
    sequence = folder / f"{slug}-flyover-{config.RESOLUTION_X}x{config.RESOLUTION_Y}-{config.FPS}fps"
    sequence.mkdir(exist_ok=True)
    scene.render.filepath = str(sequence / "frame_")
else:
    scene.render.filepath = str(still_path)
animation_path = scene.render.filepath
if config.RENDER_STILL:
    scene.render.filepath = str(still_path)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    scene.render.filepath = animation_path
if config.RENDER_ANIMATION:
    if config.CAMERA_ANIMATION != "flyover":
        raise ValueError("RENDER_ANIMATION requires CAMERA_ANIMATION = flyover.")
    bpy.ops.render.render(animation=True, scene=scene.name)
if config.SAVE_SCENE:
    folder = ROOT / "scenes"
    folder.mkdir(exist_ok=True)
    path = folder / f"{slug}.blend"
    if path.exists():
        print(f"Scene already exists; use File > Save As to overwrite: {path}")
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(path))
