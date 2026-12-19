"""Open this external file in Blender's Scripting workspace and Run Script."""
import importlib
import sys
from pathlib import Path
import bpy

text = getattr(bpy.context.space_data,"text",None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0,str(ROOT))
import config, donut_surface, materials, dough, icing, sprinkles, studio
for module in (config,donut_surface,materials,dough,icing,sprinkles,studio):
    importlib.reload(module)

if config.MAJOR_RADIUS <= config.MINOR_RADIUS or config.MINOR_RADIUS <= 0:
    raise ValueError("Choose a major radius larger than the positive minor radius.")
if config.SPRINKLE_STYLE not in ("rods","pearls","mixed") or config.COLOUR_RULE not in ("confetti","bands"):
    raise ValueError("Unknown sprinkle style or colour rule in config.py.")
if config.SPRINKLE_COUNT < 0 or min(config.SPRINKLE_RADIUS,config.SPRINKLE_HALF_LENGTH) <= 0:
    raise ValueError("Sprinkle count must be nonnegative and dimensions positive.")

palette=materials.read_palette(config.PALETTE)
surface=donut_surface.DonutSurface(config)
scene=studio.new_scene()
scene["palette"]=config.PALETTE;scene["seed"]=config.SEED
dough_obj=dough.build(scene,surface,materials.dough())
icing_obj=icing.build(scene,surface,materials.icing(palette))
candy_obj,count=sprinkles.build(scene,surface,config,materials.sprinkles(palette))
studio.setup(scene,config,palette,min(v.co.z for v in dough_obj.data.vertices)-.002)
scene["sprinkle_count"]=count
if bpy.context.window:
    bpy.context.view_layer.objects.active=icing_obj
    icing_obj.select_set(True)
print(f"Donut Revisited | {config.PALETTE} | seed {config.SEED} | {count} sprinkles")
slug=f"donut-{config.PALETTE.lower().replace(' ','-')}-{config.SEED}"
if config.RENDER_STILL:
    folder=ROOT/"renders";folder.mkdir(exist_ok=True)
    scene.render.filepath=str(folder/f"{slug}.png")
    bpy.ops.render.render(write_still=True,scene=scene.name)
if config.SAVE_SCENE:
    folder=ROOT/"scenes";folder.mkdir(exist_ok=True)
    path=folder/f"{slug}.blend"
    if path.exists():
        print(f"Scene already exists; use File > Save As to overwrite: {path}")
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(path))
