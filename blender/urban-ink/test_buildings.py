"""Offline Blender regression — no external data required.

blender -b --python-exit-code 1 --python blender/urban-ink/test_buildings.py
"""
from pathlib import Path
import sys
import math
from types import SimpleNamespace
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry
import nodes
import materials
import config
import studio

cfg = SimpleNamespace(SCALE=.01, RULE="confetti", MIN_HEIGHT_M=5.,
                      MAX_HEIGHT_M=65., HEIGHT_SEED=42)
groups = dict(area=0, compact=0, type=0, confetti=1, mono=0)
# Square with a square courtyard; area 16 - 4 = 12 Blender units squared.
poly = [[(0,0),(400,0),(400,400),(0,400)],
        [(100,100),(100,300),(300,300),(300,100)]]
feature = dict(id="test1", area_m2=120000, compactness=.5)
poly2 = [[(500,0),(600,0),(600,100),(550,50),(500,100)]]
feature2 = dict(id="test2", area_m2=7500, compactness=.5)
scene = bpy.context.scene
obj = geometry.build_buildings(scene, [(poly,feature,groups),
                                      (poly2,feature2,{**groups,"confetti":2})], cfg)
assert math.isclose(sum(p.area for p in obj.data.polygons), 12.75, rel_tol=1e-5)
assert all(p.normal.z > .99 for p in obj.data.polygons)
for p in obj.data.polygons:
    assert not (1 < p.center.x < 3 and 1 < p.center.y < 3)
palette = {"name":"Test","c":["#FFFFFF","#245983","#42789C"]}
mats = materials.palette_materials(palette, mode="lit", preset="paper")
modifier = nodes.add_building_nodes(obj,cfg,mats)
bpy.context.view_layer.update()
evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
assert evaluated.attributes["building_id"].domain == "FACE"
ids = evaluated.attributes["building_id"].data
heights = {}
for p in evaluated.polygons:
    if p.normal.z > .99 and p.center.z > .01:
        heights.setdefault(ids[p.index].value, set()).add(round(p.center.z,5))
        assert not (1 < p.center.x < 3 and 1 < p.center.y < 3)
assert len(heights)==2 and all(len(h)==1 for h in heights.values()), heights
assert len({next(iter(h)) for h in heights.values()})==2
assert all(.05-1e-5 <= next(iter(h)) <= .65+1e-5 for h in heights.values())
assert all(evaluated.materials[p.material_index] is not None for p in evaluated.polygons)
# Modifier inputs are editable, not baked into the source mesh.
for s in modifier.node_group.interface.items_tree:
    if s.name in ("Min Height (m)", "Max Height (m)"):
        modifier[s.identifier] = 20.
obj.update_tag()
bpy.context.view_layer.update()
evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
assert math.isclose(max(v.co.z for v in evaluated.vertices), .2, abs_tol=1e-5)
# A real replacement material in the modifier changes the evaluated mesh.
replacement = materials.mesh_ink("New paint","#E5876A","lit",preset="painted_plaster")
slot = next(s for s in modifier.node_group.interface.items_tree if s.name == "Palette 02")
modifier[slot.identifier] = replacement
obj.update_tag()
bpy.context.view_layer.update()
evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
assert all(evaluated.materials[p.material_index].name == replacement.name
           for p in evaluated.polygons if evaluated.attributes["group_confetti"].data[p.index].value == 1)
assert any(evaluated.materials[p.material_index].name == replacement.name for p in evaluated.polygons)
assert len([n for n in replacement.node_tree.nodes if n.type=="BUMP"]) == 2
assert any(n.label=="Paint colour — edit me" for n in replacement.node_tree.nodes)
for preset in ("ceramic","metal"):
    mat = materials.mesh_ink(preset,"#12385d","lit",preset=preset)
    assert any(n.type=="BSDF_PRINCIPLED" for n in mat.node_tree.nodes)
print("PASS: courtyard preserved, flat roofs, distinct heights, live controls, palette and material presets")

# Build the default studio without needing external footprint data.
scene = studio.new_scene()
studio.setup(scene, config, {"bg":"#EDE4DA"})
assert scene.camera.data.type == "PERSP"
assert (scene.render.resolution_x, scene.render.resolution_y) == (1080,1440)
assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1,192,24)
wide = scene.camera.location.copy()
scene.frame_set(96)
assert (scene.camera.location-wide).length > 1
assert scene.camera.data.lens > config.CAMERA_LENS_MM
assert scene.camera.constraints[0].target is not None
print("PASS: painted plaster, replaceable palette slot, animated camera and 3:4 portrait output")
