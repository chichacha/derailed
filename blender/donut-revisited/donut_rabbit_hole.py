"""DONUT REVISITED — DOWN THE RABBIT HOLE.

One returning strawberry donut falls into a teal opening, shedding its
sprinkles like ideas. An original motion study using the existing asset and
sprinkle-escape modules. Open this external script in Blender and Run Script.
"""
import importlib
import math
import sys
from pathlib import Path

import bpy

# Creative controls.
FPS = 30
DURATION = 7
RELEASE_SECONDS = 2.0
RELEASE_WINDOW = .30
RELEASE_FRACTION = .96
BURST_SPEED = 1.25
DRAG = .62
FLAVOUR = "Strawberry"
SEED = 20261219
FLOOR_HEX = "#19786f"
WALL_HEX = "#95d0c1"
TUNNEL_HEX = "#123c43"
OUTPUT_PRESET = "instagram_reel"
ENGINE = "EEVEE"
CYCLES_SAMPLES = 48
RENDER_ANIMATION = False
OUTPUT_FORMAT = "PNG"
TAKE = "rabbit-hole-001"

text = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))

import sprinkle_escape as escape
importlib.reload(escape)
config, materials, studio = escape.config, escape.materials, escape.studio


def mesh_object(scene, name, vertices, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    return obj


def portal(scene, radius):
    """Build a real hole in the floor, an inset lip and a tapering shaft."""
    steps = 160
    outer = 70
    floor_mat, _ = materials.base("Teal | matte floor", FLOOR_HEX, .68)
    wall_mat, _ = materials.base("Teal | curved wall", WALL_HEX, .82)
    tunnel_mat, _ = materials.base("Teal | deep shaft", TUNNEL_HEX, .66)
    rim_mat, _ = materials.base("Teal | portal edge", "#236d69", .4)
    # Build an annulus rather than painting a black ellipse onto a plane.
    verts = [(r*math.cos(2*math.pi*i/steps), r*math.sin(2*math.pi*i/steps), 0)
             for r in (radius, outer) for i in range(steps)]
    faces = [(i, steps+i, steps+(i+1)%steps, (i+1)%steps) for i in range(steps)]
    mesh_object(scene, "Teal floor | real aperture", verts, faces, floor_mat)

    # Smooth, dark shaft. The lower section is wider than the donut until
    # after it disappears beneath the opening; no intersection at the rim.
    levels = [(radius, 0), (radius-.04, -.15), (radius-.07, -1.5),
              (radius-.10, -4.5), (radius*.72, -8.0)]
    verts = [(r*math.cos(2*math.pi*i/steps), r*math.sin(2*math.pi*i/steps), z)
             for r,z in levels for i in range(steps)]
    faces = [(j*steps+i, j*steps+(i+1)%steps, (j+1)*steps+(i+1)%steps, (j+1)*steps+i)
             for j in range(len(levels)-1) for i in range(steps)]
    shaft = mesh_object(scene, "Portal | recessed shaft", verts, faces, tunnel_mat)
    for polygon in shaft.data.polygons:
        polygon.use_smooth = True
    dark_mat, _ = materials.base("Portal | depth", "#051719", .9)
    verts = [(radius*math.cos(2*math.pi*i/steps), radius*math.sin(2*math.pi*i/steps), -8.01)
             for i in range(steps)]
    mesh_object(scene, "Portal | dark bottom", verts, [tuple(range(steps))], dark_mat)
    # Rounded narrow rim, generated as a toroidal mesh at the aperture.
    minor, major, rings = .065, radius+.01, 12
    verts = [((major+minor*math.cos(2*math.pi*j/rings))*math.cos(2*math.pi*i/steps),
              (major+minor*math.cos(2*math.pi*j/rings))*math.sin(2*math.pi*i/steps),
              -.025+minor*math.sin(2*math.pi*j/rings))
             for i in range(steps) for j in range(rings)]
    faces = [(i*rings+j, ((i+1)%steps)*rings+j,
              ((i+1)%steps)*rings+(j+1)%rings, i*rings+(j+1)%rings)
             for i in range(steps) for j in range(rings)]
    rim = mesh_object(scene, "Portal | rounded lip", verts, faces, rim_mat)
    for polygon in rim.data.polygons:
        polygon.use_smooth = True

    # A gently curved cyclorama catches real light. The floor and the
    # background are separate teal materials, not a flat emission image.
    section = [(7, .01)]
    for i in range(1, 25):
        a = math.pi/2*i/24
        section.append((7+4*math.sin(a), .01+4*(1-math.cos(a))))
    section.append((11, 16))
    verts = [(x,y,z) for y,z in section for x in (-35,35)]
    faces = [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(section)-1)]
    wall = mesh_object(scene, "Teal | cyclorama", verts, faces, wall_mat)
    for polygon in wall.data.polygons:
        polygon.use_smooth = True


def fall(body, release, end, scale):
    """Animate a gentle hesitation followed by an accelerated descent."""
    # The hole is centred at the world origin. The donut turns rather than
    # repeating the reference still's arrangement of three identical donuts.
    # Fractions after release make timing responsive to DURATION.
    poses = [
        (1, (-.65,.16,5.7), (58, -18, -30)),
        (max(2, round(release*.55)), (-.30,.12,4.9), (80, -8, -14)),
        (release, (-.10,.02,3.0), (72, 10, 12)),
        (release+round((end-release)*.24), (0,0,1.45), (59, 20, 28)),
        (release+round((end-release)*.50), (0,0,-1.5), (36, 15, 65)),
        (release+round((end-release)*.74), (0,0,-4.6), (23, -12, 105)),
        (end, (0,0,-6.5), (12, -20, 150)),
    ]
    for frame, position, rotation in poses:
        body.location = tuple(v*scale for v in position)
        body.rotation_euler = tuple(math.radians(a) for a in rotation)
        body.keyframe_insert(data_path="location", frame=frame)
        body.keyframe_insert(data_path="rotation_euler", frame=frame)


def setup_studio(scene, resolution, release, end, scale):
    camera_data = bpy.data.cameras.new("Rabbit hole | camera")
    camera_data.type = "PERSP"
    camera = bpy.data.objects.new("Rabbit hole | camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (5.0*scale, -17.5*scale, 9.0*scale)
    scene.camera = camera
    aspect = resolution[0]/resolution[1]
    # For a vertical reel, give the opening breathing room at the bottom.
    # The camera tilts down as the donut falls, then gently pushes closer.
    for frame, target, lens in [(1, (0,0,2.7), 50),
                                (release, (0,0,2.4), 52),
                                (end, (0,0,.8), 56)]:
        studio.aim(camera, tuple(v*scale for v in target))
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)
        camera_data.lens = lens * min(1, aspect/.5625)
        camera_data.keyframe_insert(data_path="lens", frame=frame)
    world = bpy.data.worlds.new("Rabbit hole | world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (.45,.65,.64,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .15
    scene.world = world
    # Strong directional key creates a visible donut-shaped shadow.
    studio.area(scene, "Rabbit hole | key", (-6,-3,8), 2200, 1.1, (1,.94,.85), (0,0,1.5))
    studio.area(scene, "Rabbit hole | fill", (6,-4,6), 300, 5, (.81,.96,1), (0,0,2))
    studio.area(scene, "Rabbit hole | rim", (1,5,9), 800, 4, (.75,1,.93), (0,0,2.0))
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.view_settings.view_transform = "AgX"
    scene.render.film_transparent = False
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
            raise RuntimeError("EEVEE is unavailable")
    else:
        raise ValueError("Choose EEVEE or CYCLES")


def main():
    if FPS < 1 or not 0 < RELEASE_SECONDS < DURATION:
        raise ValueError("Choose a release time within the duration")
    if not 0 <= RELEASE_FRACTION <= 1 or min(RELEASE_WINDOW, BURST_SPEED, DRAG) < 0:
        raise ValueError("Check candy release controls")
    if OUTPUT_FORMAT not in ("PNG","MP4"):
        raise ValueError("Choose PNG or MP4")
    end = round(FPS*DURATION)
    release = 1+round(FPS*RELEASE_SECONDS)
    if release < 4 or end-release < 12 or release+round(FPS*RELEASE_WINDOW) >= end:
        raise ValueError("Leave enough frames before and after release")
    resolution = config.OUTPUT_PRESETS[OUTPUT_PRESET]
    scene = studio.new_scene()
    scene.name = "DERAILED | Down the Rabbit Hole"
    scene.frame_start, scene.frame_end = 1, end
    scene.render.fps, scene.render.fps_base = FPS, 1
    scale = (config.MAJOR_RADIUS+config.MINOR_RADIUS)/1.53
    portal(scene, 1.93*scale)
    body, candy, cfg, candy_materials = escape.build_donut(scene, FLAVOUR, SEED)
    fall(body, release, end, scale)

    # Reuse the attached/airborne Geometry Nodes fields and seeded trajectories.
    # The coordinates at the release pose make the sprinkles rise and scatter
    # while the donut continues falling. DRAG is an artistic time control.
    escape.FPS, escape.RELEASE_WINDOW = FPS, RELEASE_WINDOW
    escape.RELEASE_FRACTION, escape.BURST_SPEED, escape.DRAG = RELEASE_FRACTION, BURST_SPEED, DRAG
    escape.release_candy(scene, body, candy, cfg, candy_materials, release, end)
    setup_studio(scene, resolution, release, end, scale)
    scene.timeline_markers.new("Return", frame=1)
    scene.timeline_markers.new("Ideas explode", frame=release)
    scene.timeline_markers.new("Into the rabbit hole", frame=release+round((end-release)*.5))
    scene.timeline_markers.new("Aftermath", frame=release+round((end-release)*.74))
    scene.frame_set(1)
    folder = ROOT/"renders"/"rabbit-hole"/TAKE/f"{OUTPUT_PRESET}-{FPS}fps"
    folder.mkdir(parents=True, exist_ok=True)
    if OUTPUT_FORMAT == "PNG":
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(folder/"frame_")
        scene.render.use_overwrite = False
    else:
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.filepath = str(folder/f"{TAKE}-{OUTPUT_PRESET}-{FPS}fps.mp4")
    print(f"Rabbit Hole ready: {end} frames at {FPS} fps. Output: {folder}", flush=True)
    if RENDER_ANIMATION:
        bpy.ops.render.render(animation=True, scene=scene.name)
    return scene


if __name__ == "__main__":
    main()
