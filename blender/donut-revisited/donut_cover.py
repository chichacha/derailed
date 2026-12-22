"""Donut Diaries — landscape specimen plate for the DERAILED journal card.

Open this external script in Blender's Text Editor and Run Script.
It creates a separate scene, using the same procedural anatomy recipe as
donut_anatomy.py (including the original Cycles materials).
"""
import importlib
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector

# Art direction --------------------------------------------------------------
FLAVOUR = "Classic Chocolate"
SEED = 20261219
BACKGROUND_HEX = "#28685E"      # deep diner teal, contrasting pastel candy
REFERENCE_HEX = "#CEE8D8"       # pale mint wire
SHOW_REFERENCE = True
SPACING = 3.65                  # horizontally arrange the actual layers
CAMERA_ELEVATION = 53
RESOLUTION = (1440, 600)        # landscape journal-card crop
PREVIEW = False                 # half-size, fewer Cycles samples
CYCLES_SAMPLES = 64
DENOISE = True                  # disable if unavailable in your Blender build
RENDER_STILL = True             # save a PNG in renders/donut-cover/
TAKE = "anatomy-knolling"

text = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))
import config, donut_surface, materials, dough, icing, sprinkles, studio
for module in (config, donut_surface, materials, dough, icing, sprinkles, studio):
    importlib.reload(module)


def reference_torus(scene, cfg):
    """A lightly flattened ideal torus, as used in the anatomy plate."""
    nu, nv = 48, 16
    verts, faces = [], []
    for i in range(nu):
        u = math.tau * i / nu
        for j in range(nv):
            v = math.tau * j / nv
            r = cfg.MAJOR_RADIUS + cfg.MINOR_RADIUS * math.cos(v)
            verts.append((r*math.cos(u), r*math.sin(u),
                          cfg.MINOR_RADIUS*(.94+.84*math.sin(v))))
            faces.append((i*nv+j, ((i+1)%nu)*nv+j,
                          ((i+1)%nu)*nv+(j+1)%nv, i*nv+(j+1)%nv))
    mesh = bpy.data.meshes.new("Ideal torus")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Reference | topology", mesh)
    scene.collection.objects.link(obj)
    mat, _ = materials.base("Reference | ink", REFERENCE_HEX, .53)
    mesh.materials.append(mat)
    wire = obj.modifiers.new("Topology", "WIREFRAME")
    wire.thickness = .014
    wire.use_even_offset = True
    return obj


def build():
    cfg = SimpleNamespace(**{k:v for k,v in vars(config).items() if k.isupper()})
    cfg.PALETTE, cfg.SEED = FLAVOUR, SEED
    palette = materials.read_palette(FLAVOUR)
    for key, setting in (("count","SPRINKLE_COUNT"),("style","SPRINKLE_STYLE"),
                         ("radius","SPRINKLE_RADIUS")):
        if key in palette.get("decoration", {}):
            setattr(cfg, setting, palette["decoration"][key])
    if cfg.SPRINKLE_COUNT <= 0:
        raise ValueError("Choose a decorated donut palette.")
    surface = donut_surface.DonutSurface(cfg)
    scene = studio.new_scene()
    scene.name = "DERAILED | Donut Diaries cover"
    body = dough.build(scene, surface, materials.dough())
    glaze = icing.build(scene, surface, materials.icing(palette))
    candy, count = sprinkles.build(scene, surface, cfg, materials.sprinkles(palette))
    if not count:
        raise RuntimeError("No sprinkles placed.")
    parts = [body, glaze, candy]
    if SHOW_REFERENCE:
        parts.insert(0, reference_torus(scene, cfg))
    # Keep matching orientations, reveal the same physical construction as
    # the web explainer, but compose horizontally for the homepage thumbnail.
    mid = (len(parts)-1)/2
    for i, obj in enumerate(parts):
        obj.location = ((i-mid)*SPACING, 0, .19 if obj == candy else .14)
    width = (len(parts)-1)*SPACING + 2*(cfg.MAJOR_RADIUS+cfg.MINOR_RADIUS)
    # A large teal paper-like stage receiving the floating layer shadows.
    floor_mesh = bpy.data.meshes.new("Teal paper backdrop")
    floor_mesh.from_pydata([(-100,-100,0),(100,-100,0),(100,100,0),(-100,100,0)],
                           [],[(0,1,2,3)])
    floor_mesh.update()
    floor = bpy.data.objects.new("Studio | teal", floor_mesh)
    scene.collection.objects.link(floor)
    floor_mat, _ = materials.base("Studio | teal paper", BACKGROUND_HEX, .85)
    floor_mesh.materials.append(floor_mat)
    camera_data = bpy.data.cameras.new("Landscape plate")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = width + 1.25
    camera = bpy.data.objects.new("Cover | camera", camera_data)
    scene.collection.objects.link(camera)
    elev = math.radians(CAMERA_ELEVATION)
    target = Vector((0,0,.45))
    camera.location = target + Vector((0,-math.cos(elev),math.sin(elev)))*22
    studio.aim(camera,target)
    scene.camera = camera
    # Broad key, softer fill and rim; preserve chocolate and pastel candy hues.
    studio.area(scene,"Cover | key",(-3,-6,8),1700,7,(1,.94,.86),(0,0,0))
    studio.area(scene,"Cover | fill",(5,-2,6),1000,8,(.86,.95,1),(0,0,0))
    studio.area(scene,"Cover | rim",(0,6,7),1250,8,(1,.96,.90),(0,0,0))
    world = bpy.data.worlds.new("Cover | ambient")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .32
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16 if PREVIEW else CYCLES_SAMPLES
    scene.cycles.use_denoising = DENOISE
    scene.render.resolution_x, scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 50 if PREVIEW else 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene["flavour"], scene["seed"], scene["sprinkles"] = FLAVOUR, SEED, count
    folder = ROOT / "renders" / "donut-cover"
    folder.mkdir(parents=True, exist_ok=True)
    suffix = "-preview" if PREVIEW else ""
    scene.render.filepath = str(folder / f"{TAKE}{suffix}.png")
    if RENDER_STILL:
        bpy.ops.render.render(write_still=True, scene=scene.name)
    print("Cover ready:", scene.render.filepath)
    return scene


if __name__ == "__main__":
    build()
