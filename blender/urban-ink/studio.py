"""Isolated scene, orthographic crop, palette background and optional output."""
import math
import bpy
from mathutils import Vector
from materials import mesh_ink

def new_scene():
    # Preserve existing scenes. Each build gets a fresh, separate scene.
    scene = bpy.data.scenes.new("DERAILED | Urban Ink")
    if bpy.context.window:
        bpy.context.window.scene = scene
    return scene

def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area_light(collection, name, position, target, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = position
    aim(obj, target)
    return obj


def set_render_engine(scene, requested):
    """Resolve EEVEE's version-specific engine identifier without changing renderer."""
    if requested in ("EEVEE", "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        candidates = ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT")
        for engine in candidates:
            try:
                scene.render.engine = engine
                return engine
            except (TypeError, ValueError):
                continue
        raise RuntimeError("EEVEE is not available in this Blender build.")
    scene.render.engine = requested
    return scene.render.engine


def setup(scene, cfg, palette):
    cx, cy = (v*cfg.SCALE for v in cfg.CENTER_M)
    extent = cfg.CROP_M * cfg.SCALE
    if not 0 < cfg.CAMERA_ELEVATION <= 90 or cfg.CAMERA_ZOOM <= 0:
        raise ValueError("CAMERA_ELEVATION must be (0, 90]; CAMERA_ZOOM must be positive.")
    if cfg.MATERIAL_MODE not in ("lit", "flat"):
        raise ValueError("MATERIAL_MODE must be lit or flat.")
    rig = bpy.data.collections.new("Urban Ink | Studio (camera + lights)")
    scene.collection.children.link(rig)
    distance = max(10, extent)
    camera_data = bpy.data.cameras.new("Urban Ink | orthographic")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = extent * cfg.CAMERA_ZOOM
    camera_data.clip_end = max(1000, distance*4)
    cam = bpy.data.objects.new("Urban Ink | Camera", camera_data)
    rig.objects.link(cam)
    if cfg.CAMERA_ELEVATION == 90:
        cam.location = (cx, cy, distance)
        cam.rotation_euler = (0, 0, 0)  # keep north up for map view
    else:
        e, a = map(math.radians, (cfg.CAMERA_ELEVATION, cfg.CAMERA_AZIMUTH))
        cam.location = (cx+distance*math.cos(e)*math.cos(a),
                        cy+distance*math.cos(e)*math.sin(a), distance*math.sin(e))
        aim(cam, (cx,cy,0))
    scene.camera = cam

    target = (cx, cy, 0)
    scale = extent/15
    # Softboxes scale with the crop. All are real, separately editable area lights.
    for name, offset, power, size, color in (
        ("01 | Key Light", (-.38,-.45,.65), cfg.KEY_POWER, .48, (1,.94,.86)),
        ("02 | Fill Light", (.45,-.05,.55), cfg.FILL_POWER, .60, (.85,.93,1)),
        ("03 | Rim Light", (.12,.45,.48), cfg.RIM_POWER, .38, (1,.97,.92))):
        pos = (cx+extent*offset[0], cy+extent*offset[1], extent*offset[2])
        area_light(rig, name, pos, target, power*scale**2, size*extent, color)

    bg = bpy.data.meshes.new("Urban Ink | paper")
    half = extent*max(2, cfg.CAMERA_ZOOM*2)
    # Ink sits just above the paper in lit mode, so close contact shadows
    # are visible. Preserve the original flat illustration as an option.
    if cfg.OUTPUT == "buildings":
        z = -.001  # buildings sit on paper, not above it
    else:
        z = -max(.02, cfg.STROKE_RADIUS_M*cfg.SCALE*1.3) if cfg.MATERIAL_MODE == "lit" else -1
    bg.from_pydata([(cx-half,cy-half,z),(cx+half,cy-half,z),
                    (cx+half,cy+half,z),(cx-half,cy+half,z)], [], [(0,1,2,3)])
    bg.update()
    bg_obj = bpy.data.objects.new("Urban Ink | paper", bg)
    scene.collection.objects.link(bg_obj)
    bg.materials.append(mesh_ink("Urban Ink | background", palette["bg"],
                                 cfg.MATERIAL_MODE, cfg.PAPER_ROUGHNESS))
    world = bpy.data.worlds.new("Urban Ink | studio world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = cfg.WORLD_STRENGTH
    scene.world = world

    engine = set_render_engine(scene, cfg.RENDER_ENGINE)
    if engine == "CYCLES":
        scene.cycles.samples = 64
    if cfg.MATERIAL_MODE == "flat":
        scene.view_settings.view_transform = "Standard"
    else:
        try:
            scene.view_settings.view_transform = cfg.COLOR_MANAGEMENT
        except (TypeError, ValueError):
            scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.resolution_x = scene.render.resolution_y = cfg.RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.frame_set(1)

