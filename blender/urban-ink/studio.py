"""Isolated studio, editable camera/flyover, palette background and output."""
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


def camera_position(target, distance, elevation, azimuth):
    e, a = map(math.radians, (elevation, azimuth))
    return (target[0]+distance*math.cos(e)*math.cos(a),
            target[1]+distance*math.cos(e)*math.sin(a),
            target[2]+distance*math.sin(e))


def setup_camera(scene, rig, cfg, cx, cy, extent):
    if cfg.CAMERA_TYPE not in ("ORTHO","PERSP"):
        raise ValueError("CAMERA_TYPE must be ORTHO or PERSP.")
    if cfg.CAMERA_ANIMATION not in ("none","flyover"):
        raise ValueError("CAMERA_ANIMATION must be none or flyover.")
    if cfg.CAMERA_LENS_MM <= 0 or cfg.FPS <= 0 or cfg.FLYOVER_SECONDS <= 0:
        raise ValueError("Camera lens, FPS and duration must be positive.")
    if not 0 < cfg.FLYOVER_CLOSEUP <= 1 or not 0 <= cfg.FLYOVER_SWEEP <= 1:
        raise ValueError("FLYOVER_CLOSEUP must be (0,1]; FLYOVER_SWEEP must be [0,1].")
    data = bpy.data.cameras.new("Urban Ink | Camera optics")
    data.type = cfg.CAMERA_TYPE
    data.lens = cfg.CAMERA_LENS_MM
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    data.ortho_scale = extent * cfg.CAMERA_ZOOM
    # Perspective overview is wide enough to encompass a rotated square crop.
    distance = (extent * cfg.CAMERA_ZOOM * 1.65 * data.lens/data.sensor_width
                if data.type == "PERSP" else max(10, extent))
    distance = max(distance, 1)
    data.clip_start = .005
    data.clip_end = max(1000, distance*4)
    cam = bpy.data.objects.new("Urban Ink | Camera", data)
    rig.objects.link(cam)
    scene.camera = cam
    center = (cx,cy,0)
    cam.location = camera_position(center, distance, cfg.CAMERA_ELEVATION, cfg.CAMERA_AZIMUTH)
    if cfg.CAMERA_ELEVATION == 90:
        cam.rotation_euler = (0,0,0)
    else:
        aim(cam, center)
    scene.render.fps = cfg.FPS
    scene.render.fps_base = 1
    scene.frame_start = 1
    scene.frame_end = 1
    if cfg.CAMERA_ANIMATION == "none":
        return cam

    # Movable target keeps the city in focus while the camera travels.
    target = bpy.data.objects.new("Urban Ink | Flyover target", None)
    target.empty_display_type = "PLAIN_AXES"
    target.empty_display_size = max(.1, extent*.035)
    rig.objects.link(target)
    constraint = cam.constraints.new("TRACK_TO")
    constraint.name = "Look at flyover target"
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"
    count = max(5, round(cfg.FLYOVER_SECONDS*cfg.FPS))
    scene.frame_end = count
    lower = max(20, min(cfg.CAMERA_ELEVATION, cfg.CAMERA_ELEVATION*.65))
    sweep = cfg.FLYOVER_SWEEP*extent
    # Overview -> dolly in -> glide across -> pull back. Distances are
    # relative to crop size, so the rig is reusable across cities.
    shots = [
        (0.00, 0, 0, 1., cfg.CAMERA_ELEVATION, -12, 1.),
        (.25, -.45, .30, max(cfg.FLYOVER_CLOSEUP,.70), lower+8, -5, 1.04),
        (.50, 0, 0, cfg.FLYOVER_CLOSEUP, lower, 0, 1.12),
        (.75, .45, -.30, max(cfg.FLYOVER_CLOSEUP,.65), lower+6, 8, 1.06),
        (1.00, 0, 0, 1., cfg.CAMERA_ELEVATION, 15, 1.),
    ]
    for fraction, dx, dy, dist, elev, yaw, lens in shots:
        frame = 1 + round((count-1)*fraction)
        target.location = (cx+dx*sweep, cy+dy*sweep, 0)
        cam.location = camera_position(target.location, distance*dist, elev,
                                       cfg.CAMERA_AZIMUTH+yaw)
        target.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="location", frame=frame)
        if data.type == "PERSP":
            data.lens = cfg.CAMERA_LENS_MM*lens
            data.keyframe_insert(data_path="lens", frame=frame)
        else:
            data.ortho_scale = extent*cfg.CAMERA_ZOOM*dist
            data.keyframe_insert(data_path="ortho_scale", frame=frame)
    scene.frame_set(1)
    return cam


def setup(scene, cfg, palette):
    cx, cy = (v*cfg.SCALE for v in cfg.CENTER_M)
    extent = cfg.CROP_M * cfg.SCALE
    if not 0 < cfg.CAMERA_ELEVATION <= 90 or cfg.CAMERA_ZOOM <= 0:
        raise ValueError("CAMERA_ELEVATION must be (0, 90]; CAMERA_ZOOM must be positive.")
    if cfg.MATERIAL_MODE not in ("lit", "flat"):
        raise ValueError("MATERIAL_MODE must be lit or flat.")
    rig = bpy.data.collections.new("Urban Ink | Studio (camera + lights)")
    scene.collection.children.link(rig)
    setup_camera(scene, rig, cfg, cx, cy, extent)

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
    half = extent*max(5, cfg.CAMERA_ZOOM*5)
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
    scene.render.resolution_x = cfg.RESOLUTION_X
    scene.render.resolution_y = cfg.RESOLUTION_Y
    scene.render.resolution_percentage = cfg.RESOLUTION_PERCENTAGE
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.frame_set(1)

