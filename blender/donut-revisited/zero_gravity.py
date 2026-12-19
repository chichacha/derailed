"""ZERO G 001 — four procedural donuts, launched into a gravity-free studio.

Open this external script in Blender's Text Editor and Run Script.
The short rigid-body simulation is baked to transform keyframes so it can
be scrubbed, saved in a .blend, and rendered without a physics cache.
"""
import importlib
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector, Euler

# Motion and production controls (edit in Positron).
FPS = 30
DURATION = 6                 # seconds, excluding the hidden launch frames
MOTION_SPEED = 1.0          # scales launch velocity and spin
OUTPUT_PRESET = "instagram_reel"  # use "preview" for fast vertical tests
FRAME_MARGIN = .10          # minimum fraction of frame left clear at each edge
ENGINE = "EEVEE"             # EEVEE for motion studies; CYCLES for final film
CYCLES_SAMPLES = 32
BACKGROUND_HEX = "#e9dcd5"
RENDER_ANIMATION = False    # build and preview first; True renders all frames
OUTPUT_FORMAT = "PNG"       # PNG sequence (recommended) or MP4
TAKE = "zero-g-001"
# Each tuple: palette, seed, XYZ position, XYZ orientation (degrees),
# linear velocity (units/sec), angular velocity (degrees/sec).
DONUTS = [
    ("Strawberry",       2021, (-1.9, -.3,  3.8), (72,  14, -15), ( .68, .04, -.06), ( 12,  8, 18)),
    ("Classic Chocolate",2022, ( 1.9,  .2,  2.9), (99, -18,  12), (-.60,-.04, -.11), (-14,  8,-16)),
    ("Matcha",           2023, (-1.9,  .3, -2.9), (65, -20,  21), ( .59,-.04,  .09), ( 16,-10, 12)),
    ("Tokyo Pop",        2024, ( 1.9, -.3, -3.8), (112, 20, -8), (-.65, .03, -.06), (-12, 12,-20)),
]

text = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))
import config, donut_surface, materials, dough, icing, sprinkles, studio

for module in (config, donut_surface, materials, dough, icing, sprinkles, studio):
    importlib.reload(module)


def build_donut(scene, recipe):
    flavour, seed, position, rotation, velocity, spin = recipe
    cfg = SimpleNamespace(**{k: v for k, v in vars(config).items() if k.isupper()})
    cfg.PALETTE, cfg.SEED = flavour, seed
    palette = materials.read_palette(flavour)
    surface = donut_surface.DonutSurface(cfg)
    body = dough.build(scene, surface, materials.dough())
    glaze = icing.build(scene, surface, materials.icing(palette))
    candy, count = sprinkles.build(scene, surface, cfg, materials.sprinkles(palette))
    # Move all three meshes to the same local centre so the torus tumbles
    # about its centre of mass, not its bottom. Child meshes follow the dough.
    for obj, label in [(body, "Dough"), (glaze, "Icing"), (candy, "Sprinkles")]:
        for v in obj.data.vertices:
            v.co.z -= surface.z_center
        obj.data.update()
        obj.name = f"{flavour} | {label}"
    glaze.parent = candy.parent = body
    body["palette"], body["seed"], body["sprinkles"] = flavour, seed, count
    body.rotation_mode = "QUATERNION"
    base = Euler(tuple(math.radians(a) for a in rotation)).to_quaternion()
    body.location = position
    body.rotation_quaternion = base
    # The actual Blender Bullet rigid-body solver handles the collisions.
    with bpy.context.temp_override(object=body, active_object=body):
        bpy.ops.rigidbody.object_add()
    rb = body.rigid_body
    rb.collision_shape = "CONVEX_HULL"   # approximate outer envelope; no hole threading
    rb.mass = 1.0
    rb.friction = .12
    rb.restitution = .85
    rb.linear_damping = rb.angular_damping = 0.0
    rb.use_deactivation = False
    rb.use_margin = True
    rb.collision_margin = .025
    # A brief kinematic launch supplies velocity to the solver. Frames 1–3
    # are preroll and not part of the film. Release on frame 4.
    for frame in (1, 2, 3):
        t = (frame - 3) / FPS * MOTION_SPEED
        body.location = Vector(position) + Vector(velocity) * t
        body.rotation_quaternion = base @ Euler(tuple(math.radians(a*t) for a in spin)).to_quaternion()
        body.keyframe_insert(data_path="location", frame=frame)
        body.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    rb.kinematic = True
    rb.keyframe_insert(data_path="kinematic", frame=1)
    rb.keyframe_insert(data_path="kinematic", frame=3)
    rb.kinematic = False
    rb.keyframe_insert(data_path="kinematic", frame=4)
    return body


def bake_motion(scene, bodies):
    """Record the solver in order, then replace the simulation with keyframes."""
    end = 3 + round(FPS * DURATION)
    scene.frame_start, scene.frame_end = 1, end
    world = scene.rigidbody_world
    world.substeps_per_frame = 10
    world.solver_iterations = 20
    world.point_cache.frame_start = 1
    world.point_cache.frame_end = end
    samples = {body.name: [] for body in bodies}
    for frame in range(1, end + 1):
        scene.frame_set(frame)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        if frame >= 4:
            for body in bodies:
                matrix = body.evaluated_get(depsgraph).matrix_world.copy()
                samples[body.name].append((matrix.translation.copy(), matrix.to_quaternion()))
    for body in bodies:
        with bpy.context.temp_override(object=body, active_object=body):
            bpy.ops.rigidbody.object_remove()
        body.animation_data_clear()
        previous = None
        for frame, (location, rotation) in enumerate(samples[body.name], 1):
            if previous is not None:
                rotation.make_compatible(previous)
            previous = rotation.copy()
            body.location, body.rotation_quaternion = location, rotation
            body.keyframe_insert(data_path="location", frame=frame)
            body.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        distance = (samples[body.name][-1][0]-samples[body.name][0][0]).length
        print(f"{body.name}: simulated displacement {distance:.2f}", flush=True)
    scene.frame_start, scene.frame_end = 1, end - 3
    scene.frame_set(1)

    # Fit the complete animation, not just its initial pose. A bounding
    # sphere for each donut includes the icing and the instanced candy.
    # The extra .15 gives room for the candy geometry and bevels.
    left, right, bottom, top = math.inf, -math.inf, math.inf, -math.inf
    for body in bodies:
        radius = max(v.co.length for obj in (body, *body.children)
                     for v in obj.data.vertices) + .15
        for position, _ in samples[body.name]:
            left = min(left, position.x - radius)
            right = max(right, position.x + radius)
            bottom = min(bottom, position.z - radius)
            top = max(top, position.z + radius)
    return left, right, bottom, top


def setup_studio(scene, bounds, resolution):
    # Front-facing orthographic camera: the donuts float in the X/Z plane.
    camera = bpy.data.cameras.new("Zero G camera")
    width, height = resolution
    aspect = width / height
    left, right, bottom, top = bounds
    # Blender's orthographic scale is the longest side of the frame.
    # Fit both axes and keep a margin throughout the baked motion.
    available = 1 - 2 * FRAME_MARGIN
    view_width = max((right-left)/available, (top-bottom)*aspect/available)
    camera.type = "ORTHO"
    camera.ortho_scale = view_width * max(1, 1/aspect)
    centre_x, centre_z = (left+right)/2, (bottom+top)/2
    obj = bpy.data.objects.new("Zero G camera", camera)
    scene.collection.objects.link(obj)
    obj.location = (centre_x, -20, centre_z)
    studio.aim(obj, (centre_x, 0, centre_z))
    scene.camera = obj
    world = bpy.data.worlds.new("Zero G world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .35
    scene.world = world
    # Emissive backdrop is a visual studio surface, not a collision object.
    mesh = bpy.data.meshes.new("Zero G backdrop")
    mesh.from_pydata([(-30, 7, -30), (30, 7, -30), (30, 7, 30), (-30, 7, 30)], [], [(0, 1, 2, 3)])
    mesh.update()
    backdrop = bpy.data.objects.new("Zero G backdrop", mesh)
    scene.collection.objects.link(backdrop)
    mat = bpy.data.materials.new("Zero G neutral background")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = materials.linear_rgba(BACKGROUND_HEX)
    emission.inputs["Strength"].default_value = .8
    out = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(emission.outputs[0], out.inputs["Surface"])
    mesh.materials.append(mat)
    studio.area(scene, "Soft key", (-5,-8,7), 2000, 6, (1,.91,.85), (0,0,0))
    studio.area(scene, "Soft fill", (6,-5,1), 1200, 6, (.83,.91,1), (0,0,0))
    studio.area(scene, "Rim", (1,3,6), 1800, 5, (1,.97,.9), (0,0,0))
    if ENGINE == "CYCLES":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = CYCLES_SAMPLES
        scene.cycles.use_denoising = config.DENOISE
    elif ENGINE == "EEVEE":
        for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                scene.render.engine = engine
                break
            except TypeError:
                pass
        else:
            raise RuntimeError("EEVEE is unavailable in this Blender build")
    else:
        raise ValueError("Choose EEVEE or CYCLES")
    scene.render.fps = FPS
    scene.render.fps_base = 1
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.render.film_transparent = False


def main():
    if FPS < 1 or DURATION <= 0 or MOTION_SPEED < 0:
        raise ValueError("Check FPS, DURATION and MOTION_SPEED")
    if OUTPUT_FORMAT not in ("PNG", "MP4"):
        raise ValueError("Choose PNG or MP4")
    if OUTPUT_PRESET not in config.OUTPUT_PRESETS:
        raise ValueError(f"Unknown output preset: {OUTPUT_PRESET}")
    if not 0 <= FRAME_MARGIN < .5:
        raise ValueError("FRAME_MARGIN must be between 0 and .5")
    resolution = config.OUTPUT_PRESETS[OUTPUT_PRESET]
    scene = studio.new_scene()
    scene.name = "DERAILED | Zero G 001"
    scene.gravity = (0, 0, 0)
    scene.render.fps = FPS
    scene.render.fps_base = 1
    bodies = [build_donut(scene, recipe) for recipe in DONUTS]
    bounds = bake_motion(scene, bodies)
    setup_studio(scene, bounds, resolution)
    scene["output_preset"] = OUTPUT_PRESET
    # Isolate different resolutions and frame rates, including older square renders.
    folder = ROOT / "renders" / "zero-gravity" / TAKE / f"{OUTPUT_PRESET}-{FPS}fps"
    folder.mkdir(parents=True, exist_ok=True)
    if OUTPUT_FORMAT == "PNG":
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(folder / "frame_")
        scene.render.use_overwrite = False
    else:
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.filepath = str(folder / f"{TAKE}-{OUTPUT_PRESET}-{FPS}fps.mp4")
    print(f"Zero G ready: {scene.frame_end} frames at {FPS} fps, {resolution[0]}x{resolution[1]}. Output: {folder}", flush=True)
    if RENDER_ANIMATION:
        bpy.ops.render.render(animation=True, scene=scene.name)
    return scene


if __name__ == "__main__":
    main()
