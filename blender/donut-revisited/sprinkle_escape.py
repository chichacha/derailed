"""SPRINKLE ESCAPE — a choreographed impact and zero-gravity candy burst.

Run this external file from Blender's Text Editor or the command line.
Uses the existing donut meshes, palettes, and Geometry Nodes candy instances.
No physics cache required: the candy fields are evaluated from scene time.
"""
import importlib
import math
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Euler, Vector

# Creative controls.
FPS = 30
DURATION = 6
IMPACT_SECONDS = 2.0
RELEASE_WINDOW = .20        # sprinkle release spreads over this many seconds
RELEASE_FRACTION = .96      # small percentage stays on the icing
BURST_SPEED = 1.0          # multiplier for the candy launch velocity
DRAG = .65                 # stylized slowing of the airborne candy
# "captured" reproduces the manually edited Principled BSDF from Blender.
# "emission" restores the original flat cobalt background (BACKGROUND_HEX).
BACKDROP_SHADER = "captured"
BACKGROUND_HEX = "#263ab5"
# Blender socket colors are scene-linear RGBA, not sRGB hex values.
# Preserve the captured values directly to avoid a second color conversion.
BACKDROP_PRINCIPLED = {
    "Base Color": (0.34050649404525757, 0.7988739013671875, 0.5522159934043884, 1.0),
    "Metallic": 0.0,
    "Roughness": 0.5,
    "IOR": 1.5,
    "Alpha": 1.0,
    "Thin Wall": False,
    "Diffuse Roughness": 0.376963347196579,
    "Subsurface Weight": 0.0,
    "Subsurface Radius": (6.899999618530273, 0.20000000298023224, 0.10000000149011612),
    "Subsurface Scale": 0.004999999888241291,
    "Subsurface Anisotropy": 0.0,
    "Specular IOR Level": 0.5,
    "Specular Tint": (1.0, 1.0, 1.0, 1.0),
    "Anisotropic": 0.0,
    "Anisotropic Rotation": 0.0,
    "Transmission Weight": 0.0,
    "Transmission Dispersion Scale": 0.0,
    "Transmission Dispersion Abbe Number": 20.0,
    "Coat Weight": 0.0,
    "Coat Roughness": 0.029999999329447746,
    "Coat IOR": 1.5,
    "Coat Tint": (1.0, 1.0, 1.0, 1.0),
    "Sheen Weight": 0.08376963436603546,
    "Sheen Roughness": 0.5,
    "Sheen Tint": (1.0, 0.27659571170806885, 0.056465111672878265, 1.0),
    "Emission Color": (1.0, 0.2769416272640228, 0.21616113185882568, 1.0),
    "Emission Strength": 0.49999988079071045,
    "Thin Film Thickness": 0.0,
    "Thin Film IOR": 1.3300000429153442,
}
FLAVOURS = ["Strawberry", "Classic Chocolate"]
SEEDS = [2021, 2022]
OUTPUT_PRESET = "instagram_reel"
ENGINE = "EEVEE"
CYCLES_SAMPLES = 32
RENDER_ANIMATION = False
OUTPUT_FORMAT = "PNG"       # PNG sequence recommended; MP4 also supported
TAKE = "escape-001"

text = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))
import config, donut_surface, materials, dough, icing, sprinkles, studio

for module in (config, donut_surface, materials, dough, icing, sprinkles, studio):
    importlib.reload(module)


def build_donut(scene, flavour, seed):
    cfg = SimpleNamespace(**{k: v for k, v in vars(config).items() if k.isupper()})
    cfg.PALETTE, cfg.SEED = flavour, seed
    palette = materials.read_palette(flavour)
    candy_materials = materials.sprinkles(palette)
    surface = donut_surface.DonutSurface(cfg)
    body = dough.build(scene, surface, materials.dough())
    glaze = icing.build(scene, surface, materials.icing(palette))
    candy, count = sprinkles.build(scene, surface, cfg, candy_materials)
    for obj, label in [(body, "Dough"), (glaze, "Icing"), (candy, "Attached candy")]:
        for vertex in obj.data.vertices:
            vertex.co.z -= surface.z_center
        obj.data.update()
        obj.name = f"{flavour} | {label}"
    glaze.parent = candy.parent = body
    body["sprinkle_count"] = count
    return body, candy, cfg, candy_materials


def choreography(body, side, impact, end, radius):
    """Directed approach and recoil; impact happens on a known film frame."""
    # Positions are in the front-facing X/Z plane, with a slight depth offset.
    # Scale the staging with the donut radius from config.py.
    size = radius / 1.53
    poses = [
        (1,       (-1.30, -.15,  3.65), (78,  10, -18)),
        (max(2, round(impact*.55)), (-1.03, -.12, 2.58), (83,  5, -10)),
        (impact,  (-.61, -.05,  1.44), (88,  0, -7)),
        (min(end-1, impact+max(1, round(FPS*.45))), (-.65, -.04, 1.55), (85, 7, -13)),
        (end,     (-1.35, -.25, 3.35), (63, 24, -40)),
    ]
    for frame, (x,y,z), (rx,ry,rz) in poses:
        body.location = (side*x*size, side*y*size, side*z*size)
        body.rotation_euler = tuple(math.radians(a) for a in (
            rx if side == 1 else 180-rx, side*ry, side*rz))
        body.keyframe_insert(data_path="location", frame=frame)
        body.keyframe_insert(data_path="rotation_euler", frame=frame)


def set_attribute(mesh, name, datatype, values):
    """Write one named point attribute for Geometry Nodes."""
    attr = mesh.attributes.get(name) or mesh.attributes.new(name, datatype, "POINT")
    if datatype == "FLOAT_VECTOR":
        attr.data.foreach_set("vector", [c for value in values for c in value])
    else:
        attr.data.foreach_set("value", values)


def candy_fields(obj, airborne):
    """Extend the existing instance graph with time-dependent release/flight."""
    tree = obj.modifiers[0].node_group
    nodes, link = tree.nodes, tree.links.new
    def node(kind, label, x, y):
        n = nodes.new(kind)
        n.label, n.location = label, (x, y)
        return n
    def attr(name, kind, x, y):
        n = node("GeometryNodeInputNamedAttribute", name, x, y)
        n.data_type = kind
        n.inputs["Name"].default_value = name
        return n.outputs["Attribute"]
    def calc(op, a, b, x, y):
        n = node("ShaderNodeMath", op, x, y)
        n.operation = op
        for index, value in enumerate((a,b)):
            if isinstance(value, (float,int)):
                n.inputs[index].default_value = value
            else:
                link(value,n.inputs[index])
        return n.outputs[0]
    def vector(op, a, b, x, y):
        n = node("ShaderNodeVectorMath", op, x, y)
        n.operation = op
        link(a, n.inputs[0])
        link(b, n.inputs["Scale"] if op == "SCALE" else n.inputs[1])
        return n.outputs["Vector"]

    inp = next(n for n in nodes if n.bl_idname == "NodeGroupInput")
    instances = [n for n in nodes if n.bl_idname == "GeometryNodeInstanceOnPoints"]
    frame = node("GeometryNodeInputSceneTime", "Film frame", -1100, 700).outputs["Frame"]
    release = attr("release_frame", "FLOAT", -1100, 460)
    before = calc("LESS_THAN", frame, release, -880, 700)
    # Exactly one copy is visible: attached before release, airborne afterwards.
    delete = node("GeometryNodeDeleteGeometry", "Release visibility", -650, 700)
    delete.domain = "POINT"
    link(inp.outputs["Geometry"], delete.inputs["Geometry"])
    selection = before if airborne else calc("SUBTRACT", 1, before, -880, 400)
    link(selection, delete.inputs["Selection"])
    geometry = delete.outputs["Geometry"]
    rotation = None
    if airborne:
        elapsed = calc("MAXIMUM", calc("SUBTRACT", frame, release, -880, 120), 0, -660, 120)
        t = calc("DIVIDE", elapsed, FPS, -440, 120)
        # Integrated exponential drag: distance = v0 * (1 - exp(-drag*t))/drag.
        # DRAG=0 gives constant-velocity zero-gravity trajectories.
        distance = t
        if DRAG > 0:
            exponent = calc("MULTIPLY", t, -DRAG, -440, -100)
            decay = calc("POWER", math.e, exponent, -220, -100)
            distance = calc("DIVIDE", calc("SUBTRACT", 1, decay, 0, -100), DRAG, 220, -100)
        velocity = attr("escape_velocity", "FLOAT_VECTOR", -220, -330)
        offset = vector("SCALE", velocity, distance, 460, 120)
        position = node("GeometryNodeSetPosition", "Airborne drift", 680, 700)
        link(geometry, position.inputs["Geometry"])
        link(offset, position.inputs["Offset"])
        geometry = position.outputs["Geometry"]
        spin = attr("escape_spin", "FLOAT_VECTOR", -220, -560)
        original = attr("candy_rotation", "FLOAT_VECTOR", 0, -800)
        rotation = vector("ADD", original, vector("SCALE", spin, t, 450, -560), 680, -560)
    # Rewire only the points and rotation; original shapes, colour rules,
    # scales, and material assignments remain exactly as in sprinkles.py.
    for instance in instances:
        link(geometry, instance.inputs["Points"])
        if rotation is not None:
            link(rotation, instance.inputs["Rotation"])


def release_candy(scene, body, attached, cfg, candy_materials, impact, end):
    rng = random.Random(cfg.SEED + 8301)
    points = [v.co.copy() for v in attached.data.vertices]
    mesh = attached.data
    count = len(points)
    # Frames beyond the ending frame mean that candy never detaches.
    release = [impact+rng.randint(0, round(FPS*RELEASE_WINDOW))
               if rng.random() < RELEASE_FRACTION else end+1 for _ in points]
    set_attribute(mesh, "release_frame", "FLOAT", release)
    # Record the actual animated donut pose at each scheduled release.
    poses = {}
    for frame in set(release):
        scene.frame_set(min(frame, end))
        poses[frame] = body.matrix_world.copy()
    world_points, rotations, velocities, spins = [], [], [], []
    for i, (p, frame) in enumerate(zip(points, release)):
        transform = poses[frame]
        q = transform.to_quaternion()
        start = transform @ p
        world_points.append(start)
        local = Euler(mesh.attributes["candy_rotation"].data[i].vector)
        rotations.append((q @ local.to_quaternion()).to_euler())
        # Outward from the impact, with a randomized directional bias in
        # the camera plane and smaller depth motion. Seeded per sprinkle.
        radial = Vector((start.x*.62, start.y*.3, start.z*.72))
        radial += Vector((rng.uniform(-1.4,1.4), rng.uniform(-.8,.8), rng.uniform(-1.5,1.5)))
        if radial.length < .001:
            radial = Vector((0,0,1))
        velocity = radial.normalized() * rng.uniform(.65, 2.65) * BURST_SPEED
        velocity.x *= .76
        velocities.append(velocity)
        spins.append(Vector(tuple(rng.uniform(-7,7) for _ in range(3))))

    # Copy point attributes (colour, shape, scale) from the original mesh;
    # place the second copy in world space at its individual release pose.
    air_mesh = mesh.copy()
    for vertex, position in zip(air_mesh.vertices, world_points):
        vertex.co = position
    air_mesh.update()
    set_attribute(air_mesh, "candy_rotation", "FLOAT_VECTOR", rotations)
    set_attribute(air_mesh, "escape_velocity", "FLOAT_VECTOR", velocities)
    set_attribute(air_mesh, "escape_spin", "FLOAT_VECTOR", spins)
    air = bpy.data.objects.new(f"{cfg.PALETTE} | Airborne candy", air_mesh)
    scene.collection.objects.link(air)
    sprinkles.build_nodes(air, cfg, candy_materials)
    candy_fields(attached, False)
    candy_fields(air, True)
    escaped = sum(f <= end for f in release)
    air["escaped_count"] = escaped
    print(f"{cfg.PALETTE}: {escaped}/{count} candy pieces escape", flush=True)


def backdrop_material():
    """Build either the captured lit surface or the original flat emission."""
    if BACKDROP_SHADER not in ("captured", "emission"):
        raise ValueError("BACKDROP_SHADER must be 'captured' or 'emission'")
    captured = BACKDROP_SHADER == "captured"
    mat = bpy.data.materials.new(
        "Backdrop | mint + coral" if captured else "Cobalt | emission"
    )
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    out.location = (340, 0)
    if captured:
        shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
        mat.diffuse_color = BACKDROP_PRINCIPLED["Base Color"]
        for name, value in BACKDROP_PRINCIPLED.items():
            socket = shader.inputs.get(name)
            if socket is None:
                # Principled socket availability differs between Blender releases.
                print(f"Backdrop: unsupported socket {name!r} in Blender "
                      f"{bpy.app.version_string}; skipped", flush=True)
                continue
            socket.default_value = value
        output = shader.outputs["BSDF"]
    else:
        shader = tree.nodes.new("ShaderNodeEmission")
        shader.inputs["Color"].default_value = materials.linear_rgba(BACKGROUND_HEX)
        mat.diffuse_color = shader.inputs["Color"].default_value
        output = shader.outputs[0]
    tree.links.new(output, out.inputs["Surface"])
    return mat


def setup_studio(scene, resolution, impact, end, scale):
    # Camera slowly pushes in at impact, then pulls back for the burst.
    cam = bpy.data.cameras.new("Escape camera")
    cam.type = "ORTHO"
    camera = bpy.data.objects.new("Escape camera", cam)
    scene.collection.objects.link(camera)
    camera.location = (0,-20,0)
    studio.aim(camera, (0,0,0))
    scene.camera = camera
    aspect = resolution[0]/resolution[1]
    for frame, height in [(1,12.8), (impact,10.5), (end,14.0)]:
        # Preserve the portrait framing for other aspect ratios, too.
        width = max(height*.5625, height*aspect)
        cam.ortho_scale = width*max(1,1/aspect)*scale
        cam.keyframe_insert(data_path="ortho_scale", frame=frame)
    world = bpy.data.worlds.new("Cobalt studio world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .3
    scene.world = world
    name = "Mint + coral backdrop" if BACKDROP_SHADER == "captured" else "Cobalt backdrop"
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-80,9,-80),(80,9,-80),(80,9,80),(-80,9,80)], [], [(0,1,2,3)])
    mesh.update()
    back = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(back)
    mesh.materials.append(backdrop_material())
    studio.area(scene,"Escape | key",(-4,-7,6),850,4,(1,.93,.88),(0,0,0))
    studio.area(scene,"Escape | fill",(5,-5,-2),400,5,(.86,.93,1),(0,0,0))
    studio.area(scene,"Escape | rim",(1,3,6),950,4,(1,.95,.90),(0,0,0))
    # Retain the original color management for consistent comparisons.
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = False
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.fps = FPS
    scene.render.fps_base = 1
    if ENGINE == "CYCLES":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = CYCLES_SAMPLES
        scene.cycles.use_denoising = config.DENOISE
    elif ENGINE == "EEVEE":
        for engine in ("BLENDER_EEVEE_NEXT","BLENDER_EEVEE"):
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
    if FPS < 1 or DURATION <= 0 or not 0 < IMPACT_SECONDS < DURATION:
        raise ValueError("Choose a positive duration and an impact within it")
    if not 0 <= RELEASE_FRACTION <= 1 or min(RELEASE_WINDOW, BURST_SPEED, DRAG) < 0:
        raise ValueError("Check release and flight controls")
    if len(FLAVOURS) != 2 or len(SEEDS) != 2:
        raise ValueError("This motion study uses exactly two donuts")
    if OUTPUT_FORMAT not in ("PNG","MP4"):
        raise ValueError("Choose PNG or MP4")
    resolution = config.OUTPUT_PRESETS[OUTPUT_PRESET]
    end = round(FPS*DURATION)
    impact = 1+round(FPS*IMPACT_SECONDS)
    if impact < 4 or impact+2 >= end or impact+round(FPS*RELEASE_WINDOW) >= end:
        raise ValueError("Leave enough frames before and after the impact")
    scene = studio.new_scene()
    scene.name = "DERAILED | Sprinkle Escape"
    scene.gravity = (0,0,0)
    scene.frame_start, scene.frame_end = 1, end
    scene.render.fps, scene.render.fps_base = FPS, 1
    radius = config.MAJOR_RADIUS + config.MINOR_RADIUS
    donuts = [build_donut(scene, flavour, seed) for flavour,seed in zip(FLAVOURS,SEEDS)]
    for side, (body, candy, cfg, candy_materials) in zip((1,-1), donuts):
        choreography(body, side, impact, end, radius)
        release_candy(scene, body, candy, cfg, candy_materials, impact, end)
    setup_studio(scene, resolution, impact, end, radius/1.53)
    scene.timeline_markers.new("Anticipation", frame=1)
    scene.timeline_markers.new("Impact / release", frame=impact)
    scene.timeline_markers.new("Aftermath", frame=min(end,impact+round(FPS*2)))
    scene.frame_set(1)
    folder = ROOT / "renders" / "sprinkle-escape" / TAKE / f"{OUTPUT_PRESET}-{FPS}fps"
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
    print(f"Sprinkle Escape ready: {end} frames at {FPS} fps. Output: {folder}", flush=True)
    if RENDER_ANIMATION:
        bpy.ops.render.render(animation=True, scene=scene.name)
    return scene


if __name__ == "__main__":
    main()
